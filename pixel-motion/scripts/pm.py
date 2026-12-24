#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""pixel-motion: turn one pixel-art picture into looping animations.

  pm.py read IMAGE --out DIR [--cell WxH] [--crop x,y,w,h] [--bg '#rrggbb'|none]
  pm.py build DIR [--only id,id]     DIR/sprite.txt + DIR/motions.py -> DIR/out/
"""
import argparse, base64, io, json, operator, re, string, sys, textwrap, traceback
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms, ImageDraw, ImageOps

# motions.py says `from pm import *`. Run as a script this module is called __main__, so without
# this line that import would load a second copy with its own empty stage and motion list.
sys.modules["pm"] = sys.modules[__name__]
__all__ = ["W", "H", "C", "stage", "left", "right", "top", "bottom", "P", "art", "frame", "motion"]

NEAR = 24          # RGB distance under which two colours are the same colour
LETTERS = string.ascii_lowercase + string.ascii_uppercase + string.digits
GIF_W, LOOK_W = 640, 1600
PAGE, TOKEN = Path(__file__).with_name("page.html"), "/*DATA*/null"
W = H = 0          # sprite size at rest, in fine pixels
C = {}             # palette letter -> hex
SPRITE = STAGE = None
MOTIONS = {}       # id -> (title, default ms, generator function)


def die(msg):
    sys.exit(f"pm: {msg}")


# ---------------------------------------------------------------- pictures
# A drawing is an int array: 0xRRGGBB per pixel, -1 where nothing is drawn.

def unhex(s):
    if not re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", s):
        raise ValueError(f"{s!r} is not a colour like #c0714f")
    return int(s[1:] if len(s) == 7 else "".join(c * 2 for c in s[1:]), 16)


def tohex(v):
    return f"#{int(v):06x}"


def rgb(codes):
    return np.stack([codes >> 16 & 255, codes >> 8 & 255, codes & 255], -1)


def rgba(codes, bg=None):
    """RGBA bytes; clear pixels show bg, or stay transparent when bg is None."""
    codes = codes if bg is None else np.where(codes < 0, bg, codes)
    return np.dstack([rgb(np.maximum(codes, 0)), np.where(codes < 0, 0, 255)]).astype(np.uint8)


def to_srgb(img):
    """RGBA in sRGB. Screenshots carry the display's profile; a GIF cannot, so its colours would go dull."""
    out, icc = img.convert("RGBA"), img.info.get("icc_profile")
    if icc:
        try:
            flat = img if img.mode in ("L", "CMYK") else out.convert("RGB")
            flat = ImageCms.profileToProfile(flat, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                             ImageCms.createProfile("sRGB"), outputMode="RGB")
            flat.putalpha(out.getchannel("A"))
            return flat
        except ImageCms.PyCMSError as e:
            print(f"WARN colour profile not usable, colours taken as sRGB: {e}")
    return out


def flatten(codes):
    """Collapse colours into a more common near one. Returns (codes, clean).

    Few colours means the picture is flat already; close shades are then the artist's, so keep them.
    """
    ink = codes >= 0
    vals, inv, n = np.unique(codes[ink], return_inverse=True, return_counts=True)
    if len(vals) <= len(LETTERS):
        return codes, True
    c, to = rgb(vals).astype(float), np.full(len(vals), -1)
    for i in np.argsort(-n, kind="stable"):
        if to[i] < 0:
            to[(to < 0) & (((c - c[i]) ** 2).sum(1) <= NEAR ** 2)] = i
    out = codes.copy()
    out[ink] = vals[to[inv.ravel()]]
    return out, False


def load(img, bg):
    """bg: None = find it, 'none' = transparent, or hex. Returns (original, flat, bg code, clean)."""
    a = np.array(img.convert("RGBA")).astype(np.int64)
    orig = np.where(a[..., 3] < 128, -1, a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2])
    if bg not in (None, "none"):
        orig[orig < 0] = unhex(bg)
    flat, clean = flatten(orig)
    if bg == "none" or (flat < 0).any():
        return orig, flat, None, clean
    if bg is None:
        rim = np.concatenate([flat[0], flat[-1], flat[:, 0], flat[:, -1]])
        code = Counter(rim.tolist()).most_common(1)[0][0]
    else:
        vals = np.unique(flat)
        d = ((rgb(vals) - rgb(np.array(unhex(bg)))) ** 2).sum(1)
        if d.min() > NEAR ** 2:
            die(f"no pixel is close to the background {bg}")
        code = int(vals[d.argmin()])
    return orig, np.where(flat == code, -1, flat), code, clean


# ---------------------------------------------------------------- finding the cells

def edges(c):
    """Colour edges along each line of c: (positions, strengths, share of the change they explain).

    A run of changing pixels is one edge at its middle, as strong as the step from end to end. So a
    blurred edge counts once, and a bump that comes back to the same colour counts for nothing.
    """
    step = np.sqrt((np.diff(c, axis=1) ** 2).sum(-1))
    on = np.pad(step > 0, ((0, 0), (1, 1)))
    y, a = np.nonzero(on[:, 1:-1] & ~on[:, :-2])
    _, b = np.nonzero(on[:, 1:-1] & ~on[:, 2:])
    total, moment = (np.pad(np.cumsum(v, 1), ((0, 0), (1, 0)))
                     for v in (step, step * np.arange(1, step.shape[1] + 1)))
    at = (moment[y, b + 1] - moment[y, a]) / (total[y, b + 1] - total[y, a])
    size = np.sqrt(((c[y, b + 1] - c[y, a]) ** 2).sum(-1))
    return at, size, size.sum() / max(step.sum(), 1e-9)


def lattice(c, clean, pitch=None):
    """(cell size, phase, doubt) along the lines of c; doubt 0 = exact, 2 = weak."""
    line = np.flatnonzero((c[:, 1:] != c[:, :-1]).any((0, 2))) + 1
    if pitch is None and clean and len(line) > 1 and (g := int(np.gcd.reduce(np.diff(line)))) > 1:
        return g, int(line[0] % g), 0
    at, size, share = edges(c)
    if len(line) < 2 or not size.sum():
        return pitch or 1, line[0] % pitch if pitch and len(line) else 0, 0
    n = 64 * c.shape[1]                                 # edges binned to a quarter pixel, padded
    bins = np.bincount(np.round(at * 4).astype(int), size, minlength=n) / size.sum()
    at = np.flatnonzero(bins)
    size, at = bins[at], at / 4

    def phase(p):
        return -np.angle((size * np.exp(-2j * np.pi * at / p)).sum()) / (2 * np.pi) * p % p
    if pitch is None:
        # How well the edges repeat at each pitch from 2.5 px up, fractions included: 1 = perfectly.
        fits = np.append(np.abs(np.fft.rfft(bins))[:n // 10 + 1], 0)
        k = np.arange(1, len(fits) - 1)
        k = k[(fits[k] >= fits[k - 1]) & (fits[k] >= fits[k + 1]) & (k * (at[-1] - at[0]) > n / 1.6)]
        best = max(0.85 if clean else 0.75, fits[k].max(initial=0))
        for p in n / 4 / k[fits[k] >= 0.97 * best]:     # largest first: half the pitch fits as well
            off = np.abs((at - phase(p) + p / 2) % p - p / 2)
            if size[off <= min(0.75, p / 6)].sum() > 0.9:
                pitch = p
                break
        else:
            return 1, 0, 0                              # edges fall anywhere: this is native size
        if abs(pitch - round(pitch)) * c.shape[1] / pitch < 0.5:
            pitch = round(pitch)                        # under half a pixel off over the whole picture
    whole = pitch == round(pitch)
    # one-pixel details, which are the change that edges() leaves out, speak for native size
    return pitch, round(phase(pitch)) % pitch if whole else phase(pitch), 1 if share > 0.95 else 2


def find_cell(c, clean, cell):
    """[(pitch, phase) of the columns, of the rows]"""
    lines = c, c.transpose(1, 0, 2)
    found = [lattice(v, clean, p) for v, p in zip(lines, cell or (None, None))]
    p, q = found[0][0], found[1][0]
    if cell or abs(p / q - 1) < 0.05:
        pass                                            # two axes that agree are proof enough
    elif clean:
        found = [f if f[2] <= (other != 1) else (1, 0) for f, other in zip(found, (q, p))]
    elif 1 in (p, q):                                   # blurry and seen on one axis: take it as square
        found = [lattice(v, clean, max(p, q)) for v in lines]
    return [f[:2] for f in found]


def sample(flat, cell, origin, clean):
    """Majority colour of every cell. Returns (cells, column and row number of the first cell)."""
    ids, first, count = [], [], []
    for size, p, o in zip(flat.shape[::-1], cell, origin):
        t = (np.arange(size) + 0.5 - o) / p
        k = np.floor(t + 1e-9).astype(int)
        first.append(int(k[0]))
        count.append(int(k[-1] - k[0] + 1))
        # a blurry picture mixes colours near the cell edges, so ask only the middle half
        ids.append(np.where(clean | (p < 2) | (np.abs(t - k - 0.5) <= 0.25 + 1e-9), k - k[0], -1))
    x, y = np.meshgrid(*ids)
    use = (x >= 0) & (y >= 0)
    vals, inv = np.unique(flat[use], return_inverse=True)
    pair, n = np.unique((y * count[0] + x)[use] * len(vals) + inv.ravel(), return_counts=True)
    pair = pair[np.lexsort((n, pair // len(vals)))]     # the last write per cell is its majority
    cells = np.full(count[0] * count[1], -1)
    cells[pair // len(vals)] = vals[pair % len(vals)]
    if not clean:                                       # what is left of the noise, now per cell
        vals, n = np.unique(cells[cells >= 0], return_counts=True)
        for v in vals[np.argsort(n)]:                   # rarest first, into the commonest near one
            d = ((rgb(vals) - rgb(v)) ** 2).sum(1)
            cells[cells == v] = vals[np.where(d <= NEAR ** 2, n, 0).argmax()]
    return cells.reshape(count[1], count[0]), first


def differ(cells, size, origin, orig, bg):
    """Paint cells of `size` px at `origin` back to picture size; count pixels that are not orig."""
    x, y = np.meshgrid(*(np.floor((np.arange(n) + 0.5 - o) / p + 1e-9).astype(int)
                         for n, p, o in zip(orig.shape[::-1], size, origin)))
    ok = (x >= 0) & (y >= 0) & (x < cells.shape[1]) & (y < cells.shape[0])
    new = np.full(orig.shape, -1)
    new[ok] = cells[y[ok], x[ok]]
    if bg is not None:
        new[new < 0] = bg
    far = ((rgb(new) - rgb(orig)) ** 2).sum(-1) > NEAR ** 2
    return np.where((new < 0) | (orig < 0), (new < 0) != (orig < 0), far)


def fringe(shape, size, origin):
    """The pixels within one of a cell edge, where JPEG and resizing leave their noise."""
    near_edge = [np.abs((np.arange(n) + 0.5 - o + p / 2) % p - p / 2) < 1.5
                 for n, p, o in zip(shape[::-1], size, origin)]
    return near_edge[1][:, None] | near_edge[0][None, :]


def split_for(cell, cols, rows):
    """How finely to cut a cell: not at all, unless one step would be a tenth of the sprite or more."""
    fits = [(sx * sy, abs(np.log(a)), sx, sy) for sx in range(1, 13) for sy in range(1, 13)
            if 0.8 <= (a := cell[0] / sx / (cell[1] / sy)) <= 1.25]
    big = [f for f in fits if cols * f[2] > 10 and rows * f[3] > 10]
    return min(big)[2:] if big else max(fits)[2:] if fits else (1, 1)


def num(v):
    return f"{round(float(v), 4):.10g}"


def read(image, out, cell=None, crop=None, bg=None):
    kept = Path(out) / "sprite.txt"
    if kept.is_file() and re.search(r"(?ms)^parts$.*[^A.\s]", kept.read_text(encoding="utf-8")):
        die(f"{kept} has parts named by hand; delete it, or use another --out, to read again")
    try:
        img = to_srgb(ImageOps.exif_transpose(Image.open(image)))
    except (OSError, Image.DecompressionBombError) as e:
        die(e)
    if crop:
        x, y, w, h = crop
        if min(x, y) < 0 or min(w, h) < 1 or x + w > img.width or y + h > img.height:
            die(f"--crop {x},{y},{w},{h} is not inside the {img.width}x{img.height} picture")
        img = img.crop((x, y, x + w, y + h))
    orig, flat, bgc, clean = load(img, bg)
    # clear pixels need a colour of their own for the edge strength; -255 is far from every other
    grid = find_cell(np.where(flat[..., None] < 0, -255.0 if bgc is None else rgb(np.array(bgc)), rgb(flat)),
                     clean, cell)
    cell = [round(p, 4) for p, _ in grid]
    cells, first = sample(flat, cell, [o for _, o in grid], clean)
    ys, xs = np.nonzero(cells >= 0)
    if not len(ys):
        die("nothing but background; pass --bg or --crop")
    cells = cells[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    offset = [round(o + (f + t) * p, 4) for (_, o), p, f, t in zip(grid, cell, first, (xs.min(), ys.min()))]
    split = split_for(cell, cells.shape[1], cells.shape[0])
    vals, n = np.unique(cells[cells >= 0], return_counts=True)
    if len(vals) > len(LETTERS):
        die(f"{len(vals)} colours, at most {len(LETTERS)}: is this pixel art? try --cell or --crop")
    names = {int(vals[i]): LETTERS[j] for j, i in enumerate(np.argsort(-n, kind="stable"))}
    rows = ["".join(names.get(v, ".") for v in r) for r in cells.tolist()]
    text = "\n".join([
        f"cell {num(cell[0])}x{num(cell[1])}", f"split {split[0]}x{split[1]}",
        f"offset {num(offset[0])},{num(offset[1])}", f"bg {'none' if bgc is None else tohex(bgc)}",
        *(f"{k} {tohex(v)}" for v, k in names.items()),
        "sprite", *rows, "parts", *(re.sub(r"[^.]", "A", r) for r in rows)]) + "\n"
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.array(img)).save(out / "source.png")     # pixels only: no profile, no EXIF
    (out / "sprite.txt").write_text(text, encoding="utf-8")
    wrong = differ(cells, cell, offset, orig, bgc)
    off, inside = int(wrong.sum()), int((wrong & ~fringe(orig.shape, cell, offset)).sum())
    print(f"rebuilt from cells: {off} of {orig.size} px differ"
          + (f", {off - inside} of them along cell edges (JPEG or resize noise)" if off and not clean else ""))
    if (off if clean or min(cell) < 5 else inside) > 0.02 * orig.size:
        print("WARN over 2 % differs: the cell size may be wrong; pass --cell WxH, or --crop to the sprite")
    if not clean and cell == [1, 1]:
        print("WARN noisy or blurry, and no cell grid found; pass --cell WxH")
    print(text, end="")


# ---------------------------------------------------------------- sprite.txt

@dataclass
class Sprite:
    cell: tuple
    split: tuple
    offset: tuple
    bg: int            # None = transparent
    px: np.ndarray     # fine pixels
    parts: np.ndarray  # part letter per fine pixel, '.' where clear
    under: dict        # part -> parts that lie on top of it, directly or through another
    order: list        # parts, lower ones first


def load_sprite(file):
    global W, H, C, SPRITE
    if not file.is_file():
        die(f"{file} not found; run `pm.py read` first")
    lines = [s for s in map(str.rstrip, file.read_text(encoding="utf-8").splitlines())
             if s and not s.startswith("# ")]
    if "sprite" not in lines or "parts" not in lines:
        die(f"{file} needs a `sprite` map and a `parts` map")
    i, j = lines.index("sprite"), lines.index("parts")
    maps, head, pal, over = [lines[i + 1:j], lines[j + 1:]], {}, {}, []
    for s in lines[:i]:
        k, *v = s.split()
        if k == "over" and len(v) == 2:
            over.append(v)
        elif len(k) == 1 and len(v) == 1:
            pal[k] = tohex(unhex(v[0]))
        elif k in ("cell", "split", "offset", "bg") and len(v) == 1:
            head[k] = v[0]
        else:
            die(f"cannot read this line of {file}: {s}")
    if missing := {"cell", "split", "offset", "bg"} - set(head):
        die(f"{file} lacks {', '.join(sorted(missing))}")
    sizes = [[len(r) for r in m] for m in maps]
    if sizes[0] != sizes[1] or len(set(sizes[0])) != 1:
        die(f"{file}: `sprite` and `parts` must have the same number of rows, all equally long")
    sp, pt = (np.array([list(r) for r in m]) for m in maps)
    if bad := set(sp.ravel().tolist()) - set(pal) - {"."}:
        die(f"{file}: unknown colour {', '.join(sorted(bad))}; known: {', '.join(pal)}")
    for y, x in np.argwhere((sp == ".") != (pt == ".")):
        die(f"{file}: row {y + 1}, column {x + 1} is empty in only one of `sprite` and `parts`")
    letters = list(dict.fromkeys(pt[pt != "."].tolist()))
    if bad := {c for o in over for c in o} - set(letters):
        die(f"{file}: `over` names unknown part {', '.join(sorted(bad))}; known: {', '.join(letters)}")
    under = {p: {a for a, b in over if b == p} for p in letters}
    for _ in letters:                                  # E over A over B: E covers B too
        under = {p: u.union(*(under[q] for q in u)) for p, u in under.items()}
    if any(p in u for p, u in under.items()):
        die(f"{file}: the `over` lines go round in a circle")
    split = tuple(int(v) for v in head["split"].split("x"))
    codes = np.array([[-1 if c == "." else unhex(pal[c]) for c in r] for r in sp.tolist()], np.int64)
    fine = [np.repeat(np.repeat(m, split[1], 0), split[0], 1) for m in (codes, pt)]
    # more parts above it = lower down; ties keep the order of first appearance
    SPRITE = Sprite(tuple(float(v) for v in head["cell"].split("x")), split,
                    tuple(float(v) for v in head["offset"].split(",")),
                    None if head["bg"] == "none" else unhex(head["bg"]), *fine, under,
                    sorted(letters, key=lambda p: -len(under[p])))
    (H, W), C = codes.shape, pal
    W, H = W * split[0], H * split[1]


# ---------------------------------------------------------------- API for motions.py

def colour(c, extra={}):
    if c in extra:
        return colour(extra[c])
    if c in C:
        return unhex(C[c])
    if isinstance(c, str) and c.startswith("#"):
        return unhex(c)
    raise ValueError(f"unknown colour {c!r}; known letters: {', '.join([*extra, *C])}, or hex")


def nearest(a, b):
    """a / b to the nearest whole number, halves away from zero, so left and right mirror."""
    return (1 if a >= 0 else -1) * ((2 * abs(a) + b) // (2 * b)) if b else 0


def half(n):
    """n / 2 towards zero, so doing and undoing a change ends where it began."""
    return -(-n // 2) if n < 0 else n // 2


def fit(i, old, new):
    """Where pixel i of a row of `old` lands when the row is stretched to `new` (by its middle)."""
    return (2 * i + 1) * new // (2 * old)


def path(x0, y0, x1, y1):
    n = max(abs(x1 - x0), abs(y1 - y0))
    return [(x0 + nearest((x1 - x0) * i, n), y0 + nearest((y1 - y0) * i, n)) for i in range(n + 1)]


@dataclass(frozen=True, eq=False)
class Art:
    px: np.ndarray
    x: int = 0
    y: int = 0
    home: tuple = None     # its top-left when P() or art() made it
    trail: tuple = ()      # for each change since: pixel of the drawing before -> pixel after

    def __post_init__(self):
        px, x, y = np.array(self.px, np.int64), operator.index(self.x), operator.index(self.y)
        px.flags.writeable = False
        for k, v in dict(px=px, x=x, y=y, home=self.home or (x, y)).items():
            object.__setattr__(self, k, v)

    w = property(lambda self: self.px.shape[1])
    h = property(lambda self: self.px.shape[0])

    def _next(self, px, x, y, *move):
        return Art(px, x, y, self.home, self.trail + move)

    def where(self, x, y):
        x, y = operator.index(x) - self.home[0], operator.index(y) - self.home[1]
        for move in self.trail:
            x, y = move(x, y)
        return x + self.x, y + self.y

    def shift(self, dx, dy=0):
        return self._next(self.px, self.x + dx, self.y + dy)

    def to(self, x, y):
        return self._next(self.px, x, y)

    def squash(self, n):
        old, new = self.h, self.h - n
        if new < 1:
            raise ValueError(f"squash({n}) leaves nothing of a drawing {old} high")
        return self._next(self.px[fit(np.arange(new), new, old)], self.x, self.y + n,
                          lambda x, y: (x, fit(y, old, new)))

    def widen(self, n):
        old, new = self.w, self.w + n
        if new < 1:
            raise ValueError(f"widen({n}) leaves nothing of a drawing {old} wide")
        return self._next(self.px[:, fit(np.arange(new), new, old)], self.x - half(n), self.y,
                          lambda x, y: (fit(x, old, new), y))

    def lean(self, n):
        last = self.h - 1

        def dx(r):
            return nearest(n * (last - r), last) - min(n, 0)
        px = np.full((self.h, self.w + abs(n)), -1)
        for r in range(self.h):
            px[r, dx(r):dx(r) + self.w] = self.px[r]
        return self._next(px, self.x + min(n, 0), self.y, lambda x, y: (x + dx(y), y))

    def flip(self):
        w = self.w
        return self._next(self.px[:, ::-1], self.x, self.y, lambda x, y: (w - 1 - x, y))

    def turn(self, k):
        a = self
        for _ in range(k % 4):
            a = a._next(np.rot90(a.px, -1), a.x, a.y, lambda x, y, h=a.h: (h - 1 - y, x))
        return a.to(self.x + half(self.w - a.w), self.y + self.h - a.h)

    def recolor(self, colors):
        px = self.px.copy()
        for a, b in colors.items():
            px[self.px == colour(a)] = colour(b)       # compared with the old pixels, so swaps work
        return self._next(px, self.x, self.y)

    def __add__(self, other):
        x, y = min(self.x, other.x), min(self.y, other.y)
        px = np.full((max(self.y + self.h, other.y + other.h) - y,
                      max(self.x + self.w, other.x + other.w) - x), -1)
        for a in (self, other):
            here = px[a.y - y:a.y - y + a.h, a.x - x:a.x - x + a.w]
            here[a.px >= 0] = a.px[a.px >= 0]
        dx, dy = self.x - x, self.y - y
        return self._next(px, x, y, lambda x, y: (x + dx, y + dy))


def P(letters=None):
    s = SPRITE
    letters = letters or s.order
    if bad := [p for p in letters if p not in s.under]:
        raise ValueError(f"unknown part {', '.join(map(repr, bad))}; known parts: {', '.join(s.order)}")
    px = np.full((H, W), -1)
    for p in letters:
        own = s.parts == p
        px[own] = s.px[own]
        ys, xs = np.nonzero(own)
        for y, x in np.argwhere(np.isin(s.parts, list(s.under[p]))):     # the hole under a part
            i = ((ys - y) ** 2 + (xs - x) ** 2).argmin()
            px[y, x] = s.px[ys[i], xs[i]]
    ys, xs = np.nonzero(px >= 0)
    return Art(px[ys.min():ys.max() + 1, xs.min():xs.max() + 1], xs.min(), ys.min())


def art(text, **colors):
    rows = [r.rstrip() for r in textwrap.dedent(text).splitlines()]
    while rows and not rows[0]:
        rows.pop(0)
    while rows and not rows[-1]:
        rows.pop()
    if not rows:
        raise ValueError("art() got an empty drawing")
    w = max(map(len, rows))
    return Art([[-1 if c in ". " else colour(c, colors) for c in r.ljust(w)] for r in rows])


def stage(w, h, floor):
    global STAGE
    STAGE = tuple(map(operator.index, (w, h, floor)))


def on_stage():
    if not STAGE:
        raise ValueError("call stage(w, h, floor) at the top of motions.py first")
    return STAGE


def left():
    return -((on_stage()[0] - W) // 2)


def right():
    return left() + STAGE[0]


def top():
    return bottom() - STAGE[1]


def bottom():
    return H + on_stage()[2]


class Frame:
    def __init__(self):
        w, h, _ = on_stage()
        self.px = np.full((h, w), -1)
        self.beyond = {}       # (x, y) -> colour of what was drawn outside the stage
        self.stray = set()     # those of them that nobody allowed with off=True

    def _blit(self, px, x, y, off=False):
        ys, xs = np.nonzero(px >= 0)
        c, xs, ys = px[ys, xs], xs + operator.index(x) - left(), ys + operator.index(y) - top()
        on = (xs >= 0) & (ys >= 0) & (xs < self.px.shape[1]) & (ys < self.px.shape[0])
        self.px[ys[on], xs[on]] = c[on]
        out = list(zip(xs[~on].tolist(), ys[~on].tolist()))
        self.beyond.update(zip(out, c[~on].tolist()))
        if not off:
            self.stray.update(out)
        return self

    def put(self, art, dx=0, dy=0, off=False):
        return self._blit(art.px, art.x + dx, art.y + dy, off)

    def rect(self, x, y, w, h, color, off=False):
        return self._blit(np.full((max(h, 0), max(w, 0)), colour(color)), x, y, off)

    def dot(self, x, y, color, off=False):
        return self.rect(x, y, 1, 1, color, off)

    def line(self, x0, y0, x1, y1, color, t=1, off=False):
        for x, y in path(x0, y0, x1, y1):
            self.rect(x, y, t, t, color, off)
        return self

    def limb(self, part, root=(0, 0), tip=(0, 0), side="bottom"):
        if side not in ("bottom", "top", "left", "right"):
            raise ValueError(f"side {side!r} is not bottom, left, right or top")
        flat, back = side in ("left", "right"), side in ("left", "top")
        t = min(part.w, part.h)
        far = (part.w if flat else part.h) - t         # how far the slice travels at rest
        a, b = (far, 0) if back else (0, far)          # where the root and tip slices start
        steps = path(part.x + root[0] + a * flat, part.y + root[1] + a * (not flat),
                     part.x + tip[0] + b * flat, part.y + tip[1] + b * (not flat))
        for i, (x, y) in enumerate(steps):             # root first: the tip ends up on top
            k = nearest(i * far, len(steps) - 1) if len(steps) > 1 else far
            k = far - k if back else k
            self._blit(part.px[:, k:k + t] if flat else part.px[k:k + t], x, y)
        return self


    def tube(self, points, fill, ink, tip=None):
        """A limb of an outlined sprite: one pixel of colour along a bent line, ink all round it."""
        pts = [tuple(int(np.floor(v + 0.5)) for v in p) for p in points]
        line = pts[:1]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            for x, y in path(x0, y0, x1, y1)[1:]:
                a, b = line[-1]
                if x != a and y != b and abs(x1 - x0) > 1:      # corner to corner a slant falls apart into dots
                    line.append((x, b) if abs(x1 - x0) >= abs(y1 - y0) else (a, y))
                line.append((x, y))
        for x, y in line:
            self.rect(x - 1, y, 3, 1, ink).rect(x, y - 1, 1, 3, ink)
        for x, y in line:
            self.dot(x, y, fill)
        return self.dot(*line[-1], tip) if tip else self


def frame():
    return Frame()


def motion(id, title, ms=150):
    if not re.fullmatch(r"[\w-]+", id):
        raise ValueError(f"motion id {id!r} becomes a file name: use letters, digits, - and _")
    if id in MOTIONS:
        raise ValueError(f"two motions are called {id!r}")

    def keep(fn):
        MOTIONS[id] = (title, ms, fn)
        return fn
    return keep


# ---------------------------------------------------------------- writing

@dataclass
class Drawing:
    px: np.ndarray
    beyond: dict
    stray: set
    ms: int


def play(fn, ms):
    out = []
    for got in fn():
        f, t = got if isinstance(got, tuple) else (got, ms)
        if not isinstance(f, Frame):
            raise TypeError(f"yield a frame() or (frame(), ms), not {got!r}")
        out.append(Drawing(f.px.copy(), dict(f.beyond), set(f.stray), t))   # the frame may be reused
    if not out:
        raise ValueError("it yields no drawings")
    return out


def blocks(px, bw, bh):
    return np.repeat(np.repeat(px, bh, 0), bw, 1)


def timeline(shots):
    """[picture, ms] with neighbours that look the same joined, which is how a GIF stores them."""
    out = []
    for px, ms in shots:
        if out and np.array_equal(out[-1][0], px):
            out[-1][1] += ms
        else:
            out.append([px, ms])
    return out


def write_gif(file, drawings, bw, bh):
    bg = SPRITE.bg
    shots = timeline([(d.px if bg is None else np.where(d.px < 0, bg, d.px), d.ms) for d in drawings])
    pal = np.unique(np.concatenate([px.ravel() for px, _ in shots] + [[-1 if bg is None else bg]]))
    if len(pal) > 256:
        raise ValueError(f"{len(pal)} colours; a GIF holds 256")
    ims = []
    for px, _ in shots:
        im = Image.fromarray(blocks(np.searchsorted(pal, px), bw, bh).astype(np.uint8))
        im.putpalette(rgb(np.maximum(pal, 0)).astype(np.uint8).tobytes())
        ims.append(im)
    clear = dict(transparency=0, disposal=2) if bg is None else {}      # -1 sorts first: index 0
    ims[0].save(file, save_all=True, append_images=ims[1:], loop=0, optimize=False,
                duration=[max(1, round(ms / 10)) * 10 for _, ms in shots], **clear)


def read_gif(file):
    with Image.open(file) as im:
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            yield np.array(im.convert("RGBA")), im.info.get("duration", 0)


def write_look(file, drawings, ratio, biggest):
    h, w = drawings[0].px.shape
    for s in range(biggest, 0, -1):        # the largest scale at which the sheet is still easy to view
        bw, bh = s, max(1, round(s * ratio[1] / ratio[0]))
        tw, th = max(w * bw, 60) + 8, h * bh + 20
        cols = max(1, min(len(drawings), (LOOK_W - 8) // tw))
        rows = -(-len(drawings) // cols)
        if cols * tw + 8 <= LOOK_W and rows * th <= LOOK_W:
            break
    sheet = Image.new("RGB", (cols * tw + 8, rows * th + 8), "#ffffff")
    pen = ImageDraw.Draw(sheet)
    for i, d in enumerate(drawings):
        x, y = 8 + i % cols * tw, 8 + i // cols * th
        shown = blocks(rgba(d.px, 0x808080 if SPRITE.bg is None else SPRITE.bg), bw, bh)
        sheet.paste(Image.fromarray(shown[..., :3]), (x, y))
        pen.text((x, y + h * bh + 1), f"{i}  {d.ms} ms", fill="#000000")
    sheet.save(file)


def data_uri(png):
    return "data:image/png;base64," + base64.b64encode(png).decode()


def write_page(file, name, played, ratio, source):
    html = PAGE.read_text(encoding="utf-8")
    if TOKEN not in html:
        die(f"{PAGE} has no {TOKEN} to fill")
    motions = []
    for id, drawings in played.items():
        png = io.BytesIO()
        Image.fromarray(rgba(np.hstack([d.px for d in drawings]))).save(png, "PNG")
        motions.append(dict(id=id, title=MOTIONS[id][0], ms=[d.ms for d in drawings],
                            sheet=data_uri(png.getvalue())))
    with Image.open(source) as im:
        size = list(im.size)
    data = dict(name=name, px=ratio, w=STAGE[0], h=STAGE[1],
                bg=None if SPRITE.bg is None else tohex(SPRITE.bg),
                source=data_uri(source.read_bytes()), sourceSize=size, motions=motions)
    file.write_text(html.replace(TOKEN, json.dumps(data).replace("</", "<\\/")), encoding="utf-8")


# ---------------------------------------------------------------- checks

def check_rest(source):
    s = SPRITE
    with Image.open(source) as im:
        orig, flat, bg, clean = load(im, "none" if s.bg is None else tohex(s.bg))
    cells, first = sample(flat, s.cell, s.offset, clean)
    allowed = int(differ(cells, s.cell, [o + f * p for o, f, p in zip(s.offset, first, s.cell)], orig, bg).sum())
    a, px = P(), np.full((H, W), -1)
    px[a.y:a.y + a.h, a.x:a.x + a.w] = a.px
    n = int(differ(px, [p / k for p, k in zip(s.cell, s.split)], s.offset, orig, bg).sum())
    note = f"{n} px differ from source.png" + (f", {allowed} allowed" if allowed else "")
    return note, n > allowed


def check_gif(file, drawings, bw, bh):
    want = timeline([(rgba(blocks(d.px, bw, bh), SPRITE.bg), d.ms) for d in drawings])
    got = timeline(read_gif(file))
    if len(want) != len(got):
        return [f"holds {len(got)} drawings, the motion has {len(want)}"]
    bad = []
    for i, ((a, t), (b, u)) in enumerate(zip(want, got)):
        n = ((a != b).any(-1) & ((a[..., 3] > 0) | (b[..., 3] > 0))).sum() if a.shape == b.shape else a.size
        if n or t != u:
            bad.append(f"stored drawing {i}: {n} px differ, {u} ms instead of {t}")
    return bad


def check_stage(drawings):
    h, w = drawings[0].px.shape
    for i, d in enumerate(drawings):
        sides = Counter("left" if x < 0 else "right" if x >= w else "top" if y < 0 else "bottom"
                        for x, y in d.stray)
        for side, n in sides.items():
            yield f"drawing {i}: {n} px past the {side} edge (off=True if meant)"


def check_slides(drawings):
    shapes = set()
    for d in drawings:           # with what lies beyond the stage, or walking out would pass as a change
        ys, xs = np.nonzero(d.px >= 0)
        p = np.array([*zip(xs.tolist(), ys.tolist(), d.px[ys, xs].tolist()),
                      *((x, y, c) for (x, y), c in d.beyond.items())], np.int64).reshape(-1, 3)
        if len(p):
            p[:, :2] -= p[:, :2].min(0)
        shapes.add(p[np.lexsort(p.T)].tobytes())
    return [] if len(shapes) > 1 else ["only slides, no part moves"]


def check_seam(drawings):
    jumps = [int((a.px != b.px).sum()) for a, b in zip(drawings, drawings[1:] + drawings[:1])]
    inside = max(jumps[:-1], default=0)
    return [f"last to first changes {jumps[-1]} px, the most inside is {inside}"] if jumps[-1] > 1.25 * inside else []


def check_identity(played):
    """A redrawn rig drifts away from the picture unnoticed; one drawing at least must show the original."""
    a = P()          # its whole box, clear pixels too: an arm drawn twice must not pass
    y, x = np.argwhere(a.px >= 0)[0]
    for drawings in played.values():
        for d in drawings:
            for dy in range(d.px.shape[0] - a.h + 1):
                for dx in range(d.px.shape[1] - a.w + 1):
                    if d.px[dy + y, dx + x] == a.px[y, x] and (d.px[dy:dy + a.h, dx:dx + a.w] == a.px).all():
                        return []
    return ["no drawing shows the original pose; a rig at rest must equal P()"]


def check_ms(drawings):
    return [f"drawing {i}: {d.ms} ms; use 40 or more, in steps of 10"
            for i, d in enumerate(drawings) if d.ms < 40 or d.ms % 10]


def build(folder, only=None):
    global STAGE
    folder = Path(folder).resolve()
    source, script, out = folder / "source.png", folder / "motions.py", folder / "out"
    load_sprite(folder / "sprite.txt")
    for f in (source, script):
        if not f.is_file():
            die(f"{f} not found")
    STAGE = None
    MOTIONS.clear()
    exec(compile(script.read_text(encoding="utf-8"), str(script), "exec"),
         {"__name__": "motions", "__file__": str(script)})
    if not MOTIONS:
        die(f"{script} defines no @motion")
    if bad := [i for i in only or [] if i not in MOTIONS]:
        die(f"--only: no motion {', '.join(bad)}; known: {', '.join(MOTIONS)}")
    s = SPRITE
    r = Fraction(s.cell[0] / s.split[0] / (s.cell[1] / s.split[1])).limit_denominator(16)
    ratio = [r.numerator, r.denominator]
    k = max(1, GIF_W // (on_stage()[0] * ratio[0]))
    bw, bh = ratio[0] * k, ratio[1] * k
    played, failed, traces = {}, False, set()
    (out / "look").mkdir(parents=True, exist_ok=True)
    if not only:
        (out / "page.html").unlink(missing_ok=True)         # a failed build must not leave the old page
    for id, (title, ms, fn) in MOTIONS.items():
        if only and id not in only:
            continue
        try:
            drawings = play(fn, ms)
            write_gif(out / f"{id}.gif", drawings, bw, bh)
            write_look(out / "look" / f"{id}.png", drawings, ratio, bw)
            played[id] = drawings
        except Exception:
            failed = True
            *trace, last = traceback.format_exc().rstrip().splitlines()
            print(f"FAIL motion {id} raised: {last}")
            if last not in traces:                          # one shared helper breaks every motion the same way
                print("\n".join(trace))
            traces.add(last)
    if PAGE.is_file() and not only and not failed:
        write_page(out / "page.html", folder.name, played, ratio, source)

    note, bad = check_rest(source)
    print(f"{'FAIL' if bad else 'PASS'} rest pose: {note}")
    failed |= bad
    if played and not only:
        for msg in (bad := check_identity(played)):
            print(f"WARN original: {msg}")
        if not bad:
            print("PASS original: the untouched picture appears in the motions")
        for f in sorted([*out.glob("*.gif"), *(out / "look").glob("*.png")]):
            if f.stem not in MOTIONS:
                print(f"NOTE {f.relative_to(folder)} is not from this build")
    for name, level, check in (
            ("gif", "FAIL", lambda id, d: check_gif(out / f"{id}.gif", d, bw, bh)),
            ("off stage", "FAIL", lambda id, d: check_stage(d)),
            ("slides only", "FAIL", lambda id, d: check_slides(d)),
            ("seam", "WARN", lambda id, d: check_seam(d)),
            ("ms", "FAIL", lambda id, d: check_ms(d))):
        bad = [f"{id}: {msg}" for id, d in played.items() for msg in check(id, d)]
        for msg in bad:
            print(f"{level} {name}: {msg}")
        if not bad and played:
            print(f"PASS {name}: {', '.join(played)}")
        failed |= level == "FAIL" and bool(bad)
    return int(failed)


def numbers(sep, n, kind):
    def number(s):                     # argparse shows this name when it raises
        v = tuple(kind(p) for p in s.lower().split(sep))
        if len(v) != n or kind is float and not min(v) >= 1:
            raise ValueError
        return v
    return number


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read")
    r.add_argument("image")
    r.add_argument("--out", required=True)
    r.add_argument("--cell", type=numbers("x", 2, float), metavar="WxH")
    r.add_argument("--crop", type=numbers(",", 4, int), metavar="x,y,w,h")
    r.add_argument("--bg", metavar="'#rrggbb'|none")
    b = sub.add_parser("build")
    b.add_argument("dir")
    b.add_argument("--only", type=lambda s: s.split(","), metavar="id,id")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        return build(a.dir, a.only)
    if a.bg not in (None, "none"):
        try:
            unhex(a.bg)
        except ValueError as e:
            die(e)
    read(a.image, a.out, a.cell, a.crop, a.bg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
