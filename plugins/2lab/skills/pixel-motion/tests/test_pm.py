#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""pm.py on pictures whose right answer is known.  uv run tests/test_pm.py"""
import contextlib, io, json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageCms

sys.dont_write_bytecode = True
SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import pm

TMP = Path(tempfile.mkdtemp())
SOURCE = SKILL / "examples/clawd/source.png"
HEX = {".": "#17181b", "a": "#c0714f", "b": "#f4e8c8", "c": "#3a78c8"}

# 16x16, outlined nowhere on a common grid: one-pixel eyes, feet and antenna
BUG = """
.......b........
.......b........
....aaaaaaaa....
...aaaaaaaaaa...
...aacaaaacaa...
..aaacaaaacaaa..
..aaaaaaaaaaaa..
.aaaaaabbaaaaaa.
.aaaaaabbaaaaaa.
..aaaaaaaaaaaa..
...aaaaaaaaaa...
....aaaaaaaa....
....ab....ba....
....a......a....
...ba......ab...
................"""
ROWS = BUG.split()
INK = [r[1:15] for r in ROWS[:15]]         # trimmed to the sprite


def picture(rows, scale=1, clear=None):
    px = np.array([[(*bytes.fromhex(HEX[c][1:]), 0 if c == clear else 255) for c in r] for r in rows], np.uint8)
    im = Image.fromarray(px)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def run(fn, *args, **kw):
    """(what it printed, what it returned or its exit message)"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            got = fn(*args, **kw)
        except SystemExit as e:
            got = e.code
    return out.getvalue(), got


def read(im, name="x.png", **kw):
    """Runs pm.read; returns (head lines as a dict, sprite rows in the letters of HEX, printed text)."""
    if isinstance(im, Image.Image):
        im.convert("RGB" if name.endswith("jpg") else "RGBA").save(TMP / name, quality=80)
        im = TMP / name
    said, _ = run(pm.read, im, TMP / "read", **kw)
    lines = (TMP / "read/sprite.txt").read_text().splitlines()
    i, j = lines.index("sprite"), lines.index("parts")
    head = dict(s.split() for s in lines[:i])
    known = {c: np.array(pm.rgb(np.array(pm.unhex(h)))) for c, h in HEX.items() if c != "."}
    names = {k: min(known, key=lambda c: abs(known[c] - pm.rgb(np.array(pm.unhex(v)))).sum())
             for k, v in head.items() if len(k) == 1}
    return head, ["".join(names.get(c, ".") for c in r) for r in lines[i + 1:j]], said


def raises(kind, text, fn, *args, **kw):
    try:
        fn(*args, **kw)
    except kind as e:
        assert text in str(e), str(e)
        return
    raise AssertionError(f"{fn} raised nothing")


SPRITE = """
# a comment
cell 4x4
split 1x1
offset 4,4
bg #17181b
a #c0714f
b #f4e8c8
over E A

sprite
.aaaaaa.
.abaaba.
aaaaaaaa
.aaaaaa.
.bb..aa.
parts
.AAAAAA.
.AEAAEA.
LAAAAAAR
.AAAAAA.
.11..22.
"""
MOVES = """
from pm import *
import pm
assert pm.MOTIONS == {} and pm.W == W == 8 and H == 5      # the running module, not a second copy
stage(20, 12, 2)

@motion('nod', 'Nod </script>', ms=100)
def nod():
    f = frame().put(P())
    yield f
    f.put(P().squash(1)); yield f, 60                       # the same frame again: must be a snapshot
    yield frame().put(P('A12')).limb(P('R'), tip=(2, -2), side='right').put(P('E'), 0, 1), 60
    yield frame().put(P()).rect(left(), H, right() - left(), 1, 'b').dot(right(), 0, 'a', off=True)
"""


def project(motions, sprite=SPRITE, clear=None):
    d = Path(tempfile.mkdtemp(dir=TMP))
    (d / "sprite.txt").write_text(sprite)
    (d / "motions.py").write_text(motions)
    rows = sprite.split("sprite\n")[1].split("parts")[0].split()
    picture(["." * 10, *(f".{r}." for r in rows), "." * 10], 4, clear).save(d / "source.png")
    return d


def rig():
    """Loads SPRITE and gives a stage, for tests of the drawing API alone."""
    pm.load_sprite(project("") / "sprite.txt")
    pm.stage(40, 40, 10)


def drawn(f):
    """{(x, y): colour} of a frame in sprite coordinates"""
    return {(int(x) + pm.left(), int(y) + pm.top()): int(f.px[y, x]) for y, x in np.argwhere(f.px >= 0)}


def art_px(a):
    return {(int(x) + a.x, int(y) + a.y): int(a.px[y, x]) for y, x in np.argwhere(a.px >= 0)}


# ---------------------------------------------------------------- read

def test_real_source():
    head, rows, said = read(SOURCE)
    assert (head["cell"], head["split"], head["offset"]) == ("4x9", "2x4", "4,8"), head
    assert "rebuilt from cells: 0 of 5135 px differ" in said and "WARN" not in said, said
    body = pm.rgb(np.array(pm.unhex(head["a"]))) - pm.rgb(np.array(0xd77757))
    assert abs(body).max() <= 2, head["a"]                  # display colours, not the raw #c0714f
    assert (len(rows[0]), len(rows)) == (17, 5)
    assert [r.count(".") for r in rows] == [4, 4, 0, 4, 13]
    assert "icc_profile" not in Image.open(TMP / "read/source.png").info


def test_native_size_stays():
    head, rows, said = read(picture(ROWS))
    assert (head["cell"], head["split"]) == ("1x1", "1x1"), head    # 14x15 ink: one step is under a tenth of it
    assert rows == INK and ": 0 of 256" in said, said
    wide = [r + r for r in ROWS] + [r + r for r in ROWS]            # 16+ both ways needs none
    assert read(picture(wide))[0]["split"] == "1x1"


def test_upscaled():
    head, rows, said = read(picture(ROWS, 5))
    assert head["cell"] == "5x5" and head["offset"] == "5,0" and rows == INK, head
    head, rows, _ = read(picture(ROWS, 5), crop=(3, 0, 74, 78))
    assert head["cell"] == "5x5" and head["offset"] == "2,0" and rows == INK, head


def test_close_shades_survive():
    im = np.array(picture(ROWS, 5))
    im[(im[..., 0] == 0xc0) & (np.arange(80)[:, None] >= 40)] = (0xb8, 0x6a, 0x4a, 255)
    head, _, said = read(Image.fromarray(im))
    assert {"#c0714f", "#b86a4a"} <= set(head.values()) and ": 0 of" in said, head


def test_transparent():
    head, rows, said = read(picture(ROWS, 5, clear="."))
    assert head["bg"] == "none" and head["cell"] == "5x5" and rows == INK and ": 0 of" in said, said


def test_given_background():
    im = np.array(picture(ROWS, 5))
    im[:, :2] = im[:, -2:] = im[:2] = im[-2:] = (90, 90, 90, 255)       # a frame wins the border count
    head, rows, _ = read(Image.fromarray(im), bg=HEX["."], crop=(1, 1, 78, 78))
    assert head["bg"] == HEX["."] and "#5a5a5a" in head.values(), head
    head, rows, said = read(picture(ROWS, 5), bg="none")
    assert head["bg"] == "none" and HEX["."] in head.values() and "." not in "".join(rows), head
    assert len(rows) == 16 and ": 0 of" in said, said
    assert "no pixel is close" in run(pm.read, TMP / "x.png", TMP / "read", bg="#00ff00")[1]


def test_jpeg():
    head, rows, _ = read(picture(ROWS, 5), "x.jpg")
    assert head["cell"] == "5x5" and rows == INK, (head, rows)


def test_resized():
    big = picture(ROWS, 5)
    for factor in (1.23, 1.7):
        n = round(80 * factor)
        for mode in (Image.BICUBIC, Image.NEAREST):
            head, rows, _ = read(big.resize((n, n), mode))
            assert rows == INK, (factor, mode, head, rows)
    head, rows, _ = read(big.resize((98, 98), Image.BICUBIC), cell=(6.125, 6.125))
    assert rows == INK and head["cell"] == "6.125x6.125", head


def test_wrong_cell_warns():
    _, _, said = read(picture(ROWS, 5), cell=(7, 7))
    assert "WARN" in said, said


def test_profile():
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    im = picture(ROWS, 5, clear=".")
    im.save(TMP / "icc.png", icc_profile=icc)
    head, rows, _ = read(TMP / "icc.png")
    out = Image.open(TMP / "read/source.png")
    assert rows == INK and head["bg"] == "none" and "icc_profile" not in out.info
    assert (np.array(out)[..., 3] == np.array(im)[..., 3]).all()


# ---------------------------------------------------------------- API

def test_parts():
    rig()
    want = {(x, y): pm.unhex(HEX[c]) for y, r in enumerate(SPRITE.split("sprite\n")[1].split("parts")[0].split())
            for x, c in enumerate(r) if c != "."}
    assert art_px(pm.P()) == want and (pm.W, pm.H) == (8, 5)
    a, e = pm.P("A"), pm.P("E")
    assert (a.x, a.y, a.w, a.h) == (1, 0, 6, 4) and (a.px == pm.unhex(HEX["a"])).all()     # no hole left
    assert (e.x, e.y, e.w, e.h) == (2, 1, 4, 1) and (e.px >= 0).sum() == 2
    raises(ValueError, "unknown part 'Z'; known parts: A, E, L, R, 1, 2", pm.P, "AZ")
    raises(ValueError, "unknown colour 'z'; known letters: q, a, b", pm.art, "z", q="#fff")


def test_over_chain():
    text = SPRITE.replace("over E A", "over L E\nover E A")
    pm.load_sprite(project("", text) / "sprite.txt")
    assert (0, 2) in art_px(pm.P("A")) and pm.SPRITE.order[:3] == ["A", "E", "L"]    # L covers A through E
    said, code = run(pm.load_sprite, project("", text.replace("over L E", "over A E")) / "sprite.txt")
    assert "circle" in code


def test_art():
    rig()
    a = pm.art("""
        .xx.
        x  b

        a""", x="#010203")
    assert (a.w, a.h, a.x, a.y) == (4, 4, 0, 0)
    assert art_px(a) == {(1, 0): 0x010203, (2, 0): 0x010203, (0, 1): 0x010203,
                         (3, 1): pm.unhex(HEX["b"]), (0, 3): pm.unhex(HEX["a"])}
    assert art_px(a.recolor({"a": "b", "b": "a"}))[0, 3] == pm.unhex(HEX["b"])             # swap
    assert art_px(a.flip())[3, 3] == pm.unhex(HEX["a"])
    raises(ValueError, "assignment", a.px.__setitem__, (0, 0), 1)
    t = pm.art("ab\naa\naa").to(5, 5)
    assert (t.turn(1).w, t.turn(1).h, t.turn(1).y + t.turn(1).h) == (3, 2, 8)
    assert t.turn(1).px[1, 2] == t.px[0, 1] and art_px(t.turn(1).turn(3)) == art_px(t)
    s = pm.art("a").shift(-1) + pm.art("b")
    assert (s.x, s.w, s.px[0, 1]) == (-1, 2, pm.unhex(HEX["b"]))


def test_fixed_edges():
    rig()
    a = pm.art("\n".join("a" * 7 for _ in range(6))).to(3, 10)
    for n in (-4, -1, 0, 1, 2, 5):
        b = a.squash(n)
        assert (b.x, b.w, b.h, b.y + b.h) == (3, 7, 6 - n, 16)
        b = a.widen(n)
        assert (b.y, b.h, b.w) == (10, 6, 7 + n) and b.widen(-n).x == 3
        assert 0 <= (b.x + b.w - 10) - (3 - b.x) <= 1 or n < 0       # the odd column goes right
        b = a.lean(n)
        rows = [[x for x, y in art_px(b) if y == r] for r in range(10, 16)]
        assert min(rows[-1]) == 3 and min(rows[0]) == 3 + n and all(len(r) == 7 for r in rows)
        steps = np.diff([min(r) for r in rows])
        assert (abs(steps) <= 1).all() and [min(r) for r in rows] == [6 - min(
            x for x, y in art_px(a.lean(-n)) if y == r) for r in range(10, 16)]               # mirrors
    raises(ValueError, "leaves nothing", a.squash, 6)


def test_where():
    rig()
    a = pm.P("A")
    assert all(a.where(x, y) == (x, y) for x in range(-2, 12) for y in range(-2, 9))
    # every pixel its own colour, so it can be found again after the change
    a = pm.Art(np.arange(1, 14 * 11 + 1).reshape(11, 14), 5, 3)
    changes = dict(
        shift=lambda a: a.shift(3, -2), to=lambda a: a.to(-4, 9), squash=lambda a: a.squash(4),
        tall=lambda a: a.squash(-5), widen=lambda a: a.widen(5), narrow=lambda a: a.widen(-3),
        lean=lambda a: a.lean(6), back=lambda a: a.lean(-4), flip=lambda a: a.flip(),
        turn=lambda a: a.turn(1), turn3=lambda a: a.turn(3), rig=lambda a: a.squash(3).lean(2).widen(3).shift(1, 1),
        sum=lambda a: a.squash(2) + pm.art("a").to(-9, -9))
    for name, change in changes.items():
        b = change(a)
        now = {}
        for p, c in art_px(b).items():
            now.setdefault(c, []).append(p)
        for (x, y), c in art_px(a).items():
            wx, wy = b.where(x, y)
            assert c not in now or min(max(abs(wx - u), abs(wy - v)) for u, v in now[c]) <= 1, (name, x, y)
    assert a.squash(3).where(4, 8)[0] == 4 and a.widen(4).where(4, 8)[0] == a.widen(4).x - 1     # outside
    assert a.lean(5).where(5, 13) == (5, 13) and a.lean(5).where(5, 3) == (10, 3)


def solid(cells):
    """True when the pixels hang together by sides and corners."""
    left, todo = set(cells), [next(iter(cells))]
    while todo:
        x, y = todo.pop()
        near = {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & left
        left -= near
        todo += near
    return not left


def test_limb():
    rig()
    leg = pm.art("ab\naa\nab\naa\nbb").to(3, 5)                       # shoe on the last row
    arm = pm.art("aab\nbaa\naaa").to(3, 5)                           # as long as it is thick
    thin = pm.art("a\na\na\nb").to(3, 5)
    shoe = pm.unhex(HEX["b"])
    sides = {"bottom": leg, "top": leg.turn(2), "left": leg.turn(1), "right": leg.turn(3)}
    for side, part in [*sides.items(), *((s, arm) for s in sides), ("bottom", thin)]:
        assert drawn(pm.frame().limb(part, side=side)) == art_px(part), side
        moved = drawn(pm.frame().limb(part, root=(2, 1), tip=(2, 1), side=side))
        assert moved == art_px(part.shift(2, 1)), side
        for tip in [(6, -4), (-7, 0), (0, 5), (3, 9), (-1, -2)]:
            got = drawn(pm.frame().limb(part, tip=tip, side=side))
            assert solid(got), (side, tip)
    kick = drawn(pm.frame().limb(leg, tip=(7, -3)))                  # leg goes level: still 2 px thick
    assert all(len({y for x, y in kick if x == c}) >= 2 for c in range(3, 12)), kick
    assert kick[10, 6] == kick[11, 6] == shoe                        # and it keeps its shoe
    short = drawn(pm.frame().limb(leg, tip=(0, -3)))                 # no way left between the ends
    assert set(short) == {(3, 5), (4, 5), (3, 6), (4, 6)} and short[3, 6] == short[4, 6] == shoe
    raises(ValueError, "side 'up'", pm.frame().limb, leg, side="up")


def test_tube():
    rig()
    f = pm.frame().tube([(10, 0), (10, 4)], "a", "b", tip="#ffffff")
    px = f.px[-1 - pm.top():6 - pm.top(), 9 - pm.left():12 - pm.left()]
    ink, fill = pm.colour("b"), pm.colour("a")
    assert (px[1:6, 0] == ink).all() and (px[1:6, 2] == ink).all() and px[0, 1] == px[6, 1] == ink
    assert (px[1:5, 1] == fill).all() and px[5, 1] == pm.colour("#ffffff")
    f = pm.frame().tube([(0, 0), (9, -5), (14, 3)], "a", "b")                  # slants stay in one piece
    ys, xs = np.nonzero(f.px == fill)
    left, todo = set(zip(ys.tolist(), xs.tolist())), [(ys[0], xs[0])]
    while todo:
        y, x = todo.pop()
        if (y, x) in left:
            left.discard((y, x)); todo += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    assert not left, left


def test_frame():
    rig()
    f = pm.frame().line(0, 0, 5, -3, "a", t=2)
    assert solid(drawn(f)) and {(0, 0), (1, 1), (5, -3), (6, -2)} <= set(drawn(f))
    f = pm.frame().rect(pm.right() - 1, 0, 3, 2, "a").dot(pm.left() - 1, 0, "b", off=True)
    assert len(f.stray) == 4 and len(f.beyond) == 5
    assert (pm.left(), pm.right(), pm.top(), pm.bottom()) == (-16, 24, -25, 15)
    raises(TypeError, "integer", f.dot, 1.5, 0, "a")


# ---------------------------------------------------------------- build

KINDS = ("rest pose", "gif", "off stage", "slides only", "seam", "ms")


def verdicts(said):
    return {k: {s.split()[0] for s in said.splitlines() if s.split(" ", 1)[1:] and
                s.split(" ", 1)[1].startswith(k + ":")} for k in KINDS}


def test_build():
    d, page = project(MOVES), TMP / "page.html"
    page.write_text("<script>const D = /*DATA*/null;</script>")
    real, pm.PAGE = pm.PAGE, page
    try:
        said, code = run(pm.build, d)
        assert code == 0 and all(v == {"PASS"} for k, v in verdicts(said).items() if k != "seam"), said
        html = (d / "out/page.html").read_text()
        data = json.loads(html.split("const D = ")[1].split(";</script>")[0])
        assert html.count("</script>") == 1 and data["motions"][0]["title"] == "Nod </script>"
        assert (data["px"], data["w"], data["h"], data["sourceSize"]) == ([1, 1], 20, 12, [40, 28])
        assert data["name"] == d.name and data["motions"][0]["ms"] == [100, 60, 60, 100]
        import base64
        sheet = Image.open(io.BytesIO(base64.b64decode(data["motions"][0]["sheet"].split(",")[1])))
        assert sheet.size == (80, 12) and sheet.getpixel((0, 0))[3] == 0
        gif = Image.open(d / "out/nod.gif")
        assert (gif.size, gif.n_frames, gif.info["loop"]) == ((640, 384), 4, 0)
        assert Image.open(d / "out/look/nod.png").width <= 1600
        (d / "out/page.html").unlink()
        said, code = run(pm.build, d, only=["nod"])
        assert code == 0 and not (d / "out/page.html").exists()
        pm.PAGE = TMP / "missing.html"
        assert run(pm.build, d)[1] == 0 and not (d / "out/page.html").exists()
    finally:
        pm.PAGE = real
    assert "no motion x; known: nod" in run(pm.build, d, only=["x"])[1]


def test_build_transparent():
    d = project(MOVES.replace(".rect(left()", ".dot(0, -2, '#000').rect(left()"),
                SPRITE.replace("bg #17181b", "bg none"), clear=".")
    said, code = run(pm.build, d)
    assert code == 0, said
    alphas = [a[..., 3] for a, _ in pm.read_gif(d / "out/nod.gif")]
    assert len(alphas) == 4 and all((a == 0).any() and (a == 255).any() for a in alphas)
    last = list(pm.read_gif(d / "out/nod.gif"))[-1][0]
    assert ((last == (0, 0, 0, 255)).all(-1)).sum() == 32 * 32          # drawn black is not "clear"


def test_build_from_jpeg():
    """What `read` could not rebuild exactly must not fail the rest pose later."""
    d = project(MOVES.replace("assert", "0 and").replace("P('A12')", "P('A')").replace("P('R')", "P('A')")
                .replace("P('E')", "P('A')").replace("stage(20, 12, 2)", "stage(60, 40, 4)"))
    picture(ROWS, 5).convert("RGB").save(d / "x.jpg", quality=80)
    (d / "sprite.txt").unlink()
    said, _ = run(pm.read, d / "x.jpg", d)
    n = int(said.split("cells: ")[1].split()[0])
    said, code = run(pm.build, d)
    assert n > 0 and code == 0 and f"PASS rest pose: {n} px differ from source.png, {n} allowed" in said, (n, said)


def test_read_keeps_named_parts():
    d = project(MOVES)
    picture(ROWS, 5).save(d / "x.png")
    before = (d / "sprite.txt").read_text()
    assert "parts named by hand" in run(pm.read, d / "x.png", d)[1]
    assert (d / "sprite.txt").read_text() == before
    (d / "sprite.txt").unlink()
    run(pm.read, d / "x.png", d)
    assert run(pm.read, d / "x.png", d)[1] is None              # nobody has touched the parts yet: read again


def test_broken_motions_leave_no_page():
    d = project(MOVES)
    run(pm.build, d)
    assert (d / "out/page.html").is_file()
    bad = "".join(f"\n@motion('bad{i}', 'Bad')\ndef bad{i}():\n    yield frame().put(P('?'))\n" for i in range(3))
    (d / "motions.py").write_text(MOVES + bad)
    said, code = run(pm.build, d)
    assert code == 1 and not (d / "out/page.html").exists()
    assert said.count("raised: ValueError: unknown part") == 3 and said.count("Traceback") == 1, said


def test_command_line():
    """As a user runs it: there pm.py is __main__, and motions.py must still get that same module."""
    d = project(MOVES + "\n@motion('bad', 'Bad')\ndef bad():\n    yield frame().put(P('?'))\n")
    r = subprocess.run([sys.executable, "-B", SKILL / "scripts/pm.py", "build", d], capture_output=True, text=True)
    assert r.returncode == 1 and "FAIL motion bad raised" in r.stdout, r.stdout + r.stderr
    assert "motions.py\", line" in r.stdout and "known parts: A" in r.stdout, r.stdout
    assert "PASS gif: nod" in r.stdout and "FAIL" not in r.stdout.split("rest pose")[1], r.stdout


def broken(body, kind, text, ms=100):
    """Builds one bad motion; exactly the check `kind` must fail, and say `text`."""
    said, code = run(pm.build, project(
        f"from pm import *\nstage(20, 12, 2)\n@motion('bad', 'Bad', ms={ms})\ndef bad():\n    {body}\n"))
    fails = [k for k, v in verdicts(said).items() if "FAIL" in v]
    assert code == 1 and fails == [kind] and text in said, said


def test_fail_off_stage():
    broken("yield frame().put(P()); yield frame().put(P().squash(1)).rect(-7, 0, 3, 1, 'a')",
           "off stage", "bad: drawing 1: 1 px past the left edge")


def test_fail_slides_only():
    broken("yield frame().put(P()); yield frame().put(P(), 2, 0); yield frame().put(P(), 2, -1)",
           "slides only", "bad: only slides, no part moves")
    broken("yield frame().put(P()); yield frame().put(P(), 9, 0, off=True)",            # out of the picture
           "slides only", "bad: only slides, no part moves")


def test_fail_ms():
    broken("yield frame().put(P()), 30; yield frame().put(P().squash(1))", "ms", "bad: drawing 0: 30 ms")


def test_fail_rest_pose():
    d = project(MOVES)
    im = Image.open(d / "source.png")
    im.putpixel((8, 14), (0, 255, 0, 255))
    im.save(d / "source.png")
    assert run(pm.build, d)[1] == 0                 # one stray pixel is what `read` had as well
    text = (d / "sprite.txt").read_text()
    (d / "sprite.txt").write_text(text.replace("aaaaaaaa", "aaaabaaa"))
    said, code = run(pm.build, d)
    assert code == 1 and "FAIL rest pose: 17 px differ from source.png, 1 allowed" in said, said


def test_warn_original():
    said, code = run(pm.build, project(MOVES))
    assert code == 0 and "PASS original" in said, said
    d = project("""
from pm import *
stage(20, 12, 2)
@motion('nod', 'Nod')
def nod():
    yield frame().put(P().recolor({'b': '#123456'}))
    yield frame().put(P().squash(1))
""")
    f = pm.frame().put(pm.P())
    drawing = lambda f: {"x": [pm.Drawing(f.px, {}, set(), 100)]}
    assert pm.check_identity(drawing(f)) == []
    assert pm.check_identity(drawing(f.dot(0, 0, "#123456")))                    # one stray pixel in an empty corner
    (d / "out").mkdir(); (d / "out/old.gif").write_bytes(b"")
    said, code = run(pm.build, d)
    assert code == 0 and "WARN original: no drawing shows" in said and "NOTE out/old.gif" in said, said


def test_warn_seam():
    said, code = run(pm.build, project(MOVES.split("@motion")[0] + """
@motion('drift', 'Drift')
def drift():
    for n in range(4):
        yield frame().put(P()).rect(-4, -4, 1 + n * 3, 1, 'b')
"""))
    assert code == 0 and "WARN seam: drift: last to first changes 9 px, the most inside is 3" in said, said


if __name__ == "__main__":
    tests = [(k, v) for k, v in list(globals().items()) if k.startswith("test_")]
    for name, test in tests:
        test()
        print("ok", name[5:])
    print(f"{len(tests)} tests passed")
