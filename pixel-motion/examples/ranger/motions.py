"""Twelve motions for the 11x20-cell ranger in the red hat.

How to move a sprite that has an outline and several colours: squash() and limb() would smear the ink, so the
body is lowered and the limbs are redrawn with tube(). Only the hat and the face are taken from the picture.
"""
from math import ceil, cos, floor, pi, sin
from pm import *

stage(41, 33, floor=3)
X0, X1, G = left(), right(), H
OX = 0                                  # where the character stands in this drawing, set by scene()

INK, BLUE, NAVY, SKIN, BROWN = 'a', 'b', 'e', 'c', 'f'
WHITE, GOLD, RED = 'h', 'i', 'd'
SOIL, SOIL2, DUST, AIR = '#93a58c', '#bccab3', '#b9a98a', '#a9bba3'
MAW = '#6e2a33'


# ------------------------------------------------------------------ drawing where the character stands

def near(v):
    return floor(v + .5)               # one rounding for everything, or neighbours drift a pixel apart


def box(f, x, y, w, h, c, off=False):
    f.rect(near(x + OX), near(y), near(w), near(h), c, off=off)


def put(f, a, x, y, off=False):
    f.put(a, near(x + OX), near(y), off=off)


def tube(f, pts, fill, tip=None):
    f.tube([(x + OX, y) for x, y in pts], fill, INK, tip)


def thread(f, pts, c, off=False):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, ceil(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            box(f, floor(x0 + (x1 - x0) * i / n + .5), floor(y0 + (y1 - y0) * i / n + .5), 1, 1, c, off=off)


# ------------------------------------------------------------------ the character

BOOT = art("affa\naaaa")
TORSO = ["abbbba", "abbbba", "abbiba", "abbbba", "aeeeea", "abbbba"]
SHUT = [(3, 5, BROWN), (4, 5, BROWN), (6, 5, BROWN), (7, 5, BROWN)]
EYES = {
    'open':  [(3, 5, WHITE), (4, 5, INK), (6, 5, WHITE)],                          # the original
    'back':  [(3, 5, INK), (4, 5, WHITE), (6, 5, INK), (7, 5, WHITE)],
    'shut':  SHUT,
    'half':  [(4, 5, INK), (7, 5, INK), (3, 4, BROWN), (4, 4, BROWN), (6, 4, BROWN), (7, 4, BROWN), (3, 5, WHITE), (6, 5, WHITE)],
    'wide':  [(3, 4, WHITE), (4, 4, WHITE), (3, 5, WHITE), (4, 5, INK), (6, 4, WHITE), (7, 4, WHITE), (6, 5, WHITE), (7, 5, INK)],
    'fright': [(3, 4, WHITE), (4, 4, WHITE), (3, 5, INK), (4, 5, WHITE), (6, 4, WHITE), (7, 4, WHITE), (6, 5, INK), (7, 5, WHITE)],
    'tight': [(3, 4, INK), (4, 5, INK), (7, 4, INK), (6, 5, INK)],
}
MOUTH = {
    'rest':  [(4, 7, 'g'), (5, 7, 'g'), (6, 7, 'g')],                              # the original
    'smile': [(3, 7, WHITE), (4, 7, WHITE), (5, 7, WHITE), (6, 7, WHITE), (4, 8, 'g'), (5, 8, 'g')],
    'snore': [(4, 7, MAW), (5, 7, MAW)],
    'laugh': [(3, 7, MAW), (4, 7, MAW), (5, 7, MAW), (6, 7, MAW), (4, 8, 'g'), (5, 8, 'g')],
    'oh':    [(4, 7, MAW), (5, 7, MAW), (4, 8, MAW), (5, 8, MAW)],
    'small': [(5, 7, 'g')],
    'grit':  [(4, 7, WHITE), (5, 7, WHITE), (6, 7, WHITE)],
}


def hat(f, x=0, y=0, face=1):
    a = P('T')
    put(f, a if face > 0 else a.flip().shift(-1), x, y)


def head(f, x=0, y=0, eyes='open', mouth='rest', face=1, on=(0, 0)):
    """on = where the hat sits from its rest, None = bare head (the hair under the hat is made up)."""
    if on is None or on[1] <= 0:                       # a hat pulled down hides all of it
        box(f, x + 2, y + 1, 6, 1, INK); box(f, x + 1, y + 2, 8, 2, INK)
        box(f, x + 2, y + 2, 6, 2, BROWN)
    skin = P('F')
    put(f, skin if face > 0 else skin.flip(), x, y)
    for cx, cy, c in EYES[eyes] + MOUTH[mouth]:
        box(f, x + (cx if face > 0 else 9 - cx), y + cy, 1, 1, c)
    if on is not None:
        hat(f, x + on[0], y + on[1], face)


def boot(f, x, y, way=1, turn=0):
    """Boot on the ankle cell (x, y). way = side of the toe; turn 1 = kicked up behind, 3 = toe up."""
    if turn == 0:
        put(f, BOOT, x - (1 if way > 0 else 2), y + 1)
    elif turn == 1:
        put(f, BOOT.turn(1).to(0, 0), x - 2, y - 1)
    else:
        put(f, BOOT.turn(3).to(0, 0), x + 1, y - 2)


def leg(f, hip, foot, way=1, knee=None, turn=0, fill=BLUE):
    tube(f, [hip, knee, foot] if knee else [hip, foot], fill)
    boot(f, *foot, way, turn)


def torso(f, x, y, lean=0):
    for r, row in enumerate(TORSO):
        dx = near(lean * (5 - r) / 5)
        for i, c in enumerate(row):
            box(f, x + 2 + i + dx, y + 9 + r, 1, 1, c)


def arm(f, name, hand, elbow=None, x=0, y=0, lean=0, fill=BLUE):
    pts = [((1 if name == 'L' else 8) + x + near(lean * .8), 10 + y)]
    tube(f, pts + [(p[0] + x, p[1] + y) for p in (elbow, hand) if p], fill, SKIN)


def pose(f, x=0, y=0, lean=0, nod=(0, 0), L=(1, 13), R=(8, 13), eL=None, eR=None, arms='LR', behind='',
         feet=((3, 17), (7, 17)), way=(-1, 1), hips=(3, 6), knees=(None, None), turn=(0, 0), far=None,
         legs=True, **face):
    """Body at (x, y) from rest; feet and knees go where they are told, hands and elbows with the body.

    behind = arms drawn behind the body; far = the leg (0, 1) on the far side, drawn first and darker.
    """
    reach = dict(L=(L, eL), R=(R, eR))
    for name in behind:
        arm(f, name, *reach[name], x, y, lean, NAVY if far is not None else BLUE)
    if legs:
        for i in (1, 0) if far != 0 else (0, 1):
            leg(f, (hips[i] + x, 15 + y), feet[i], way[i], knees[i], turn[i], NAVY if i == far else BLUE)
    torso(f, x, y, lean)
    head(f, x + lean + nod[0], y + nod[1], **face)
    for name in arms:
        if name not in behind:
            arm(f, name, *reach[name], x, y, lean)


def mirror(k):
    """The same pose seen in a mirror that stands on the middle of the body (x -> 9 - x)."""
    k = dict(k)

    def m(p):
        return p and (9 - p[0], p[1])
    k['x'], k['lean'], k['face'] = -k.get('x', 0), -k.get('lean', 0), -k.get('face', 1)
    n = k.get('nod', (0, 0)); k['nod'] = (-n[0], n[1])
    k['L'], k['R'] = m(k.get('R', (8, 13))), m(k.get('L', (1, 13)))
    k['eL'], k['eR'] = m(k.get('eR')), m(k.get('eL'))
    a, b = k.get('feet', ((3, 17), (7, 17))); k['feet'] = (m(b), m(a))
    a, b = k.get('knees', (None, None)); k['knees'] = (m(b), m(a))
    a, b = k.get('way', (-1, 1)); k['way'] = (-b, -a)
    return k


# ------------------------------------------------------------------ the place

def scene(scroll=0, ox=0, period=12, x0=X0, x1=X1):
    global OX
    OX = 0
    f = frame()
    box(f, x0, G, x1 - x0, 1, SOIL)
    for i in range(-3, 6):
        for dx, dy, w in ((0, 2, 2), (period / 2 - 1, 1.5, 1)):
            x = i * period + dx - scroll % period
            if x >= x0 and x + w <= x1 or x1 == X1:
                box(f, x, G + dy, w, 1, SOIL2, off=True)
    OX = ox
    return f


def shot(scroll=0, ox=0, **k):
    f = scene(scroll, ox); pose(f, **k)
    return f


def shade(f, x, w):
    """Shadow on the ground while the character is in the air."""
    box(f, near(x - w / 2), G, near(w), 1, '#748770')


def dust(f, x, t, way=1):
    """A puff that spreads for three drawings (t = 0, 1, 2) and is gone."""
    for px, py, s in [[(0, 0, 2), (2, 0, 1)], [(2, -1, 2), (4, 0, 1)], [(4, -2, 1), (6, -1, 1)]][t] if 0 <= t < 3 else []:
        box(f, x + (px if way > 0 else -px - s), G + py - s, s, s, DUST, off=True)


NOTE = art(".nnnn\n.n..n\n.n..n\nnn.nn\nnn.nn", n='#c9577a')
NOTE2 = art(".nn\n.n.\n.n.\nnn.\nnn.", n='#3f8f86')


# ------------------------------------------------------------------ at rest

@motion('idle', '숨쉬기')
def idle():
    for y, nod, eyes, ms in [(0, 0, 'open', 420), (0, .5, 'open', 140), (.5, .5, 'open', 380), (0, .5, 'open', 140),
                             (0, 0, 'back', 420), (0, 0, 'shut', 90), (0, 0, 'open', 120), (0, 0, 'shut', 90)]:
        yield shot(y=y, nod=(0, nod), eyes=eyes), ms


ZED = art("zzzzz\n...z.\n..z..\n.z...\nzzzzz", z='#6f86a8')
ZED_S = art("zzzz\n..z.\n.z..\nzzzz", z='#93a6bf')


@motion('sleep', '잠자기', ms=340)
def sleep():
    for t, breath in enumerate((0, .5, 1, 1, .5, 0)):
        f = scene(ox=-4)
        leg(f, (7, 17), (13, 17), turn=3, fill=NAVY)
        leg(f, (6, 18), (12, 18), turn=3)
        pose(f, y=5, legs=False, nod=(0, breath), eyes='shut', mouth='small' if t < 3 else 'snore', on=(1, 2),
             eL=(0, 13), L=(4, 12 + near(breath)), eR=(9, 13), R=(6, 12 + near(breath)))
        for k in range(2):
            age = (t + k * 3) % 6
            if age < 5:
                put(f, ZED if age > 1 else ZED_S, 11 + age * 2 + age % 2, 4 - age * 3)
        yield f


# ------------------------------------------------------------------ getting about

@motion('walk', '걷기', ms=110)
def walk():
    # Ground and grounded foot both go back one and a half cells a drawing.
    step = [(3, 0), (1.5, 0), (0, 0), (-1.5, 0), (-3, 0), (-2.5, -1.5), (0, -2), (2.5, -1)]
    for t in range(8):
        f = scene(t * 1.5)
        close, far = step[t], step[(t + 4) % 8]
        s = (1, .7, 0, -.7, -1, -.7, 0, .7)[t]                  # near leg forward = near arm back
        up = (0, -.5, -1, -.5)[t % 4]
        pose(f, y=up, hips=(4, 5), far=1, way=(1, 1), behind='R',
             feet=((4 + close[0], 17 + close[1]), (5 + far[0], 17 + far[1])),
             L=(near(1 - 2.5 * s), 13 - abs(s) // 1), R=(near(8 + 2.5 * s), 13 - abs(s) // 1))
        yield f


@motion('run', '달리기', ms=80)
def run():
    # Two drawings on the ground (four cells apart, like the ground itself), four in the air.
    step = [((3, 0), 0), ((-1, 0), 0), ((-3, -1), 1), ((-3, -3), 1), ((1, -2), 0), ((4, -1), 0)]
    for t in range(6):
        f = scene(t * 4)
        for i, y in enumerate((3, 9, 14)):
            box(f, -14 + (i * 5 - t * 4) % 12, y, 3 + i % 2, 1, AIR)
        (close, kick), (far, kick2) = step[t], step[(t + 3) % 6]
        up = (1, 0, -1)[t % 3]
        fore, aft = ((3, 13), (6, 11)), ((-2, 11), (-3, 13))   # elbow, hand
        fore2, aft2 = ((11, 12), (13, 10)), ((7, 12), (7, 13))
        swing, swing2 = [(aft, fore2), (aft, fore2), (fore, aft2), (fore, aft2), (fore, aft2), (aft, fore2)][t]
        if t % 3 < 2:
            dust(f, 0, t % 3 + 1, -1)
        pose(f, y=up, lean=2, hips=(4, 5), far=1, way=(1, 1), behind='R', turn=(kick, kick2), mouth='grit',
             on=(0, (0, 0, -1)[t % 3]),
             feet=((4 + close[0], 17 + close[1]), (5 + far[0], 17 + far[1])),
             eL=swing[0], L=swing[1], eR=swing2[0], R=swing2[1])
        yield f


@motion('jump', '점프')
def jump():
    yield shot(), 260
    yield shot(y=1, L=(-1, 12), R=(10, 12), feet=((2, 17), (8, 17))), 90
    yield shot(y=2, L=(-3, 11), R=(12, 11), feet=((2, 17), (8, 17)), eyes='tight', mouth='grit', nod=(0, 1)), 170
    for y, feet, hand, on, eyes, mouth, ms in [
            (-2, ((3, 16), (6, 16)), 7, 0, 'open', 'oh', 60),                                # push off
            (-5, ((2, 12), (7, 13)), 4, 0, 'open', 'laugh', 70),
            (-6, ((1, 11), (8, 11)), 3, -1, 'shut', 'laugh', 210),                         # hang
            (-4, ((2, 14), (7, 14)), 2, -3, 'wide', 'laugh', 80)]:                             # the hat stays up
        f = scene(); shade(f, 5, 12 + y)
        pose(f, y=y, feet=feet, L=(-3, hand), eL=(-2, 9), R=(12, hand), eR=(11, 9), on=(0, on), eyes=eyes, mouth=mouth)
        yield f, ms
    for t, (y, hand, on, eyes, mouth, ms) in enumerate([(2, 10, -4, 'tight', 'grit', 90), (2, 12, 0, 'shut', 'grit', 100),
                                                        (1, 13, 0, 'open', 'smile', 80), (0, 13, 0, 'open', 'smile', 380)]):
        f = scene(); dust(f, 0, t, -1); dust(f, 10, t)
        wide = (4, 2, 1, 0)[t]
        pose(f, y=y, L=(1 - wide, hand), R=(8 + wide, hand), on=(0, on), eyes=eyes, mouth=mouth,
             feet=((3 - (t < 2), 17), (7 + (t < 2), 17)))
        yield f, ms


BOARD = art("o...........o\n.ooooooooooo.\n..aa.....aa..", o='#e0a13c')
BOARD_UP = art("""
    ..........ooo
    .......oooo..
    ....oooo.aa..
    .oooo........
    oo.aa........""", o='#e0a13c')


@motion('skate', '스케이트보드')
def skate():
    # One cell of ground passes every 25 ms, so drawings held longer move it further.
    now = 0
    stand = ((2, 15), (8, 15))
    beats = [  # body y, feet, turn of the first, hands, board height, more, ms
        (-1, stand, 0, (-2, 11), (12, 11), 0, {}, 150),
        (0, ((1, 17), (6, 15)), 0, (-2, 12), (11, 10), 0, {}, 100),                    # foot down
        (0, ((-3, 17), (6, 15)), 0, (-1, 13), (12, 11), 0, {}, 100),                   # push
        (-1, ((-4, 14), (6, 15)), 1, (1, 13), (12, 12), 0, dict(lean=2), 150),      # kick
        (-1, ((-1, 13), (6, 15)), 0, (-1, 12), (12, 11), 0, dict(lean=1), 100),
        (-1, stand, 0, (-2, 11), (12, 11), 0, {}, 150),
        (1, stand, 0, (-3, 11), (12, 11), 0, dict(eyes='tight', mouth='grit'), 150),   # gather
        (-4, ((1, 13), (7, 10)), 0, (-3, 6), (12, 6), 3, dict(mouth='oh'), 50),         # pop
        (-6, ((1, 10), (8, 10)), 0, (-4, 5), (13, 5), 5, dict(eyes='shut', mouth='laugh', on=(0, -1)), 200),
        (-4, ((2, 12), (8, 12)), 0, (-3, 6), (12, 6), 3, dict(mouth='laugh', on=(0, -2)), 50),
        (1, stand, 0, (-3, 10), (12, 10), 0, dict(eyes='shut', mouth='grit', on=(0, -1)), 100),
        (0, stand, 0, (-2, 11), (12, 11), 0, dict(mouth='smile'), 100),
        (-1, stand, 0, (-2, 11), (12, 11), 0, dict(mouth='smile'), 100)]
    for t, (y, feet, turn, L, R, up, more, ms) in enumerate(beats):
        f = scene(now / 25)
        now += ms
        if up:
            shade(f, 5, 11 - up)
        if up == 3 and t == 7:
            put(f, BOARD_UP, -1, 13)
        else:
            put(f, BOARD, -1, 17 - up)
        if t in (10, 11, 12):
            dust(f, -1, t - 10, -1)
        if t in (2, 3):
            dust(f, -4 - (t - 2) * 4, t - 2, -1)
        pose(f, y=y, feet=feet, way=(1, 1), turn=(turn, 0), L=L, R=R, **more)
        yield f, ms


# ------------------------------------------------------------------ feelings

@motion('greet', '모자 벗어 인사')
def greet():
    yield shot(), 280
    yield shot(R=(10, 5), eR=(11, 9), mouth='smile'), 130
    for hx, hy, eyes, mouth, ms in [(4, -3, 'open', 'smile', 80), (6, -5, 'shut', 'laugh', 170), (9, -3, 'shut', 'laugh', 110),
                                    (5, -5, 'shut', 'laugh', 110), (9, -3, 'shut', 'laugh', 110), (5, -5, 'shut', 'laugh', 130)]:
        f = scene()
        lean = -1 if hy < -3 else 0
        pose(f, on=None, eyes=eyes, mouth=mouth, arms='L', lean=lean)
        hat(f, hx, hy)
        arm(f, 'R', (hx + 5, hy + 4), (12, 8), lean=lean)
        yield f, ms
    for nod, hx, hy, ms in ((1, 10, 3, 90), (3, 11, 9, 440), (1, 10, 3, 90)):   # a deep bow, hat held out to the side
        f = scene()
        pose(f, on=None, nod=(0, nod), eyes='shut', mouth='smile', arms='')
        box(f, 2, 4 + nod, 6, 1, BROWN)                # more of the crown shows
        arm(f, 'L', (4, 13), (-1, 12))
        hat(f, hx, hy)
        arm(f, 'R', (hx + 4, hy + 4), (11, 12))
        yield f, ms
    yield shot(R=(10, 4), eR=(11, 9), on=(1, -1), mouth='smile'), 120
    yield shot(mouth='smile'), 260


BANG = art("rr\nrr\nrr\nrr\n..\nrr", r='#d6483c')
SWEAT = '#7fb8d6'


@motion('surprise', '깜짝 놀라기')
def surprise():
    yield shot(), 380
    yield shot(eyes='back'), 260
    yield shot(y=1, eyes='back', L=(0, 12), R=(9, 12)), 80
    for y, on, feet, ms in [(-2, -2, ((1, 15), (8, 15)), 60), (-4, -5, ((0, 13), (9, 13)), 160), (-1, -6, ((1, 16), (8, 16)), 60)]:
        f = scene(); shade(f, 5, 11 + y)
        put(f, BANG, 15, -6)
        pose(f, y=y, eyes='fright', mouth='oh', on=(0, on), feet=feet, eL=(-2, 8), L=(-4, 5), eR=(11, 8), R=(13, 5))
        yield f, ms
    for t, (dx, on) in enumerate([(0, (0, -4)), (.5, (1, -1)), (-.5, (1, 0)), (.5, (1, 0)), (-.5, (1, 0))]):
        f = scene(); dust(f, 0, t, -1); dust(f, 10, t)
        if t < 3:
            put(f, BANG, 15, -5)
        for k in (0, 1):
            box(f, (-3.5, 13)[k], 3 + (t + k * 2) % 4, 1, 2, SWEAT)
        pose(f, x=dx, y=2 if t == 0 else 1, eyes='fright', mouth='grit', on=on,
             eL=(-1, 11), L=(2, 9), eR=(10, 11), R=(7, 9), feet=((2, 17), (8, 17)))
        yield f, 80
    yield shot(eyes='shut', mouth='small', on=(1, 0), nod=(0, 1)), 420


@motion('dance', '춤추기', ms=140)
def dance():
    akimbo = dict(eL=(-3, 12), L=(1, 14))
    side = [
        dict(y=1, L=(-1, 12), R=(10, 12), nod=(0, 1), eyes='shut', mouth='smile', feet=((2, 17), (7, 17))),
        dict(x=1, y=0, lean=1, R=(15, 3), eR=(12, 8), feet=((-1, 16), (7, 17)), mouth='laugh', **akimbo),
        dict(x=1, y=1, lean=1, R=(13, 5), eR=(12, 9), feet=((-1, 17), (7, 17)), mouth='laugh', eyes='shut', **akimbo),
        dict(x=1, y=0, lean=1, R=(15, 3), eR=(12, 8), feet=((-2, 16), (7, 17)), mouth='laugh', **akimbo)]
    lamps = ['#e7a9a1', '#f0d79a', '#a9c3e6', '#b6d7b0']
    for t in range(8):
        f = scene()
        for i in range(11):                                                    # dance floor
            box(f, X0 - 1.5 + i * 4, G + 1, 4, 2, lamps[(i + t // 2 * 3) % 4], off=True)
        for a, note, x, way in ((t, NOTE, 19, 1), ((t + 4) % 8, NOTE2, -13, -1)):
            if a < 5:
                put(f, note, x + way * (a % 2), 6 - a * 3)
        pose(f, **(side[t % 4] if t < 4 else mirror(side[t % 4])))
        yield f


# ------------------------------------------------------------------ with things

ROPE, ROPE2 = '#c08a4a', '#7d5630'


@motion('lasso', '올가미 돌리기', ms=80)
def lasso():
    for t in range(8):
        a = 2 * pi * t / 8
        f = scene(ox=-3)
        sway = near(cos(a) * 1.4) / 2                                            # the whole body
        hx, hy = 12 + sway, 1 + near(sin(a) * .6)
        cx, cy, rx, ry = 12, -5.5, 10, 2.6

        def at(b):
            return cx + rx * cos(b), cy + ry * sin(b) + 1.2 * cos(b - a)       # the ring tips as it goes round
        ring = {}
        for i in range(96):
            b = 2 * pi * i / 96
            x, y = at(b)
            ring[floor(x + .5), floor(y + .5)] = b
        for (x, y), b in ring.items():
            box(f, x, y, 1, 1, ROPE if (b - a) % (pi / 2) > pi / 5 else ROPE2)
        x, y = at(a)
        thread(f, [(hx, hy), (x, y)], ROPE)
        box(f, near(x), near(y), 2, 2, ROPE2)              # the knot
        pose(f, x=sway, arms='L', eL=(-2, 12), L=(1, 14), mouth='smile', 
             eyes='shut' if t == 5 else 'open', feet=((2, 17), (8, 17)))
        for i, (dx, dy) in enumerate([(0, 14), (-1, 14), (-2, 15), (-2, 16), (-1, 17), (0, 17), (1, 16), (1, 15), (0, 15)]):
            box(f, dx + sway, dy + 1, 1, 1, ROPE2 if i % 3 == 0 else ROPE)       # the rest of the rope, coiled
        arm(f, 'R', (12, hy), (12, 7), sway)
        yield f


GUITAR = art("""
    ..aaaakaaa..
    .awwwwkwwwa.
    alwwwwwwwwwa
    akwwwwwaawwa
    akwwwwwaawwa
    .awwwwkwwwa.
    ..aaaakaaa..""", w='#c8803a', l='#e8b06a', k='#6b4226')


@motion('guitar', '기타 치기', ms=150)
def guitar():
    strum = (0, 2, 3, 1, 0, 2, 3, 1)
    for t in range(8):
        f = scene()
        y, sway = (0, .5, 1, .5)[t % 4], (0, 0, .5, .5, 0, 0, -.5, -.5)[t]
        pose(f, x=sway, y=y, arms='', nod=(0, (0, 0, 1, 0)[t % 4]), eyes=('shut', 'shut', 'shut', 'shut', 'open', 'open', 'back', 'back')[t],
             mouth=('laugh', 'oh', 'laugh', 'smile')[t % 4], feet=((3, 17), (7, 17 - t % 2)))
        gx, gy = sway - 3, y + 10
        tube(f, [(gx + 11, gy + 3), (gx + 18, gy - 1)], '#8a5a30')
        box(f, gx + 18, gy - 3, 3, 3, INK); box(f, gx + 19, gy - 2, 1, 1, GOLD)
        put(f, GUITAR, gx, gy)
        fret = (14, 14, 14, 14, 16, 16, 15, 15)[t]
        arm(f, 'R', (fret - 3, 12 - (fret - 13) // 2), (10, 12), sway, y)
        arm(f, 'L', (2, 11 + strum[t]), (-3, 11), sway, y)
        for a, note, x in ((t, NOTE, 14), ((t + 4) % 8, NOTE2, 20)):
            if a < 6:
                put(f, note, x + a % 2, 1 - a * 2)
        yield f


FISH = art("""
    ..aaaa..aa
    .aooooaaoa
    aoaooooooa
    aooollooaa
    .aollaaaoa
    ..aaaa..aa""", o='#e88f3f', l='#f7c98a')
WATER, WAVE, FOAM = '#6fa6c4', '#a5cbdd', '#86bcd6'
ROD, LINE = '#7d5630', '#8b9a94'


@motion('fish', '낚시하기')
def fish():
    SHORE = 3

    def place(t):
        global OX
        f = scene(ox=0, x1=SHORE)
        box(f, SHORE, G, X1 - SHORE, 3, WATER)
        for i in range(6):
            box(f, SHORE + 1 + (i * 4 + t % 4) % 21, G + i % 3, 2, 1, WAVE)
        OX = -10
        return f

    def angler(f, tip, bend=0, **k):
        """Both hands on the rod; bend pulls its middle up and its end down."""
        x, y, lean = k.get('x', 0), k.get('y', 0), k.get('lean', 0)
        hands = k.pop('hands', (9, 12))
        pose(f, arms='', **k)
        hx, hy = hands[0] + x, hands[1] + y
        mid = ((hx + tip[0]) / 2, (hy + tip[1]) / 2 - bend)
        thread(f, [(hx - 2, hy + 1), (hx, hy), mid, tip], ROD)
        arm(f, 'R', hands, (10, 12), x, y, lean)
        arm(f, 'L', (hands[0] - 3, hands[1] + 1), (2, 13), x, y, lean)

    def bobber(f, x, y):
        box(f, x, y, 2, 1, RED)
        if y < G:
            box(f, x, y + 1, 2, 1, WHITE)

    for t, (dy, eyes, nod, ms) in enumerate([(0, 'half', 0, 320), (1, 'half', 0, 320), (0, 'shut', 1, 420)]):
        f = place(t)
        angler(f, (20, 3), eyes=eyes, nod=(0, nod), mouth='small')
        thread(f, [(20, 4), (24, 17 + dy)], LINE); bobber(f, 24, 18 + dy)
        yield f, ms
    f = place(3)                                                                 # a bite
    angler(f, (20, 5), 1, eyes='wide', mouth='oh', on=(0, -1))
    thread(f, [(20, 6), (24, 18)], LINE); bobber(f, 24, 20)
    box(f, 22, 19, 1, 1, FOAM); box(f, 27, 19, 1, 1, FOAM); put(f, BANG, 11, -6)
    yield f, 160
    for t, dx in enumerate((0, -.5, 0)):                                         # the fight
        f = place(4 + t)
        angler(f, (20, 9 + t % 2), 4, x=-1 + dx, y=1, lean=-2, eyes='tight', mouth='grit', feet=((1, 17), (8, 17)), hands=(9, 11))
        thread(f, [(20, 10 + t % 2), (24 - t % 2, 20)], LINE)
        for k, (x, y) in enumerate([(21, 18), (26, 17), (28, 19), (23, 16)]):
            box(f, x + t % 2, y - (t + k) % 2, 1, 1, FOAM)
        yield f, 100
    f = place(7)                                                                 # out it comes
    angler(f, (17, 0), x=-1, lean=-2, eyes='tight', mouth='laugh', feet=((1, 17), (8, 17)), hands=(9, 9))
    thread(f, [(17, 1), (24, 9)], LINE)
    put(f, FISH.turn(1).to(0, 0), 21, 9)
    for x, y in [(20, 18), (22, 16), (29, 16), (31, 18), (26, 19), (24, 19)]:
        box(f, x, y, 1, 1, FOAM)
    yield f, 90
    for t in range(4):                                                           # look at that
        f = place(8 + t)
        swing = (0, 1, 0, 2)[t]
        angler(f, (18, 0), eyes='shut' if t % 2 else 'open', mouth='laugh', hands=(9, 10), y=t % 2 / 2)
        thread(f, [(18, 1), (18 + swing, 5)], LINE)
        a = FISH.turn(1)
        put(f, (a if t % 2 else a.flip()).to(0, 0), 15 + swing, 5)
        for k in range(2):
            box(f, 17 + k * 3, 15 + (t * 2 + k * 3) % 5, 1, 1, FOAM)
        yield f, 180
    f = place(12)                                                                # gone again
    angler(f, (19, 0), eyes='wide', mouth='oh', hands=(9, 10))
    thread(f, [(19, 1), (22, 6)], LINE)
    put(f, FISH.turn(3).to(0, 0), 23, 10)
    yield f, 90
    f = place(13)
    angler(f, (20, 3), eyes='open', mouth='small', nod=(0, 1))
    thread(f, [(20, 4), (24, 18)], LINE)
    for x, y in [(21, 18), (22, 16), (28, 16), (29, 18), (25, 15)]:
        box(f, x, y, 1, 2, FOAM)
    bobber(f, 24, 19)
    yield f, 260
