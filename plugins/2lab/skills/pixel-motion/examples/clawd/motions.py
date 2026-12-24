"""Twelve motions for the 17x5-cell crab. One drawing = pose() + props, held for ms."""
from pm import *

stage(64, 40, floor=5)

SKIN = C['a']
DARK = '#b85c40'    # one step darker than the body: arms in front of it, the side when it turns
LINE = '#3b3d43'    # ground
DUST = '#6d6f76'
WHITE = '#f4f1ea'
X4 = range(4)       # the four legs, left to right

EYES = {
    'open':  art("bb\nbb\nbb\nbb"),
    'blink': art("bbbb").shift(-1, 3),
    'happy': art(".bb.\nb..b\nb..b").shift(-1, 1),
    'wide':  art("bbbb\nbwwb\nbwwb\nbbbb\nbbbb", w=WHITE).shift(-1, -1),
    'tight': art("b..\n.b.\n..b\n.b.\nb.."),
}


def ground(f, scroll=0):
    """Ground line; with scroll, gaps in it run to the left so the walk covers distance."""
    f.rect(left(), H, right() - left(), 1, LINE)
    if scroll is not None:
        for x in range(left() - 16, right() + 16, 16):
            f.rect(x - scroll % 16, H + 2, 3, 1, LINE, off=True)
            f.rect(x + 7 - scroll % 16, H + 3, 1, 1, LINE, off=True)


def pose(f, dx=0, dy=0, squash=0, widen=0, lean=0, eyes='open', look=(0, 0),
         L=(0, 0), R=(0, 0), feet=((0, 0),) * 4, arms='LR', legs='1234'):
    """Body moves, feet stay where they are told: legs stretch between the two.

    dx, dy    body offset (dy > 0 is lower)      L, R   where each hand goes, from its rest
    squash    rows the body loses                feet   offset of each foot from its rest
    """
    b = P('A').squash(squash).widen(widen).lean(lean).shift(dx, dy)
    for i, name in enumerate(legs):
        hx, hy = b.where(X_LEG[i], 15)
        f.limb(P(name), root=(hx - X_LEG[i], hy - 15), tip=feet[i])
    f.put(b)
    for name, x, side, hand in (('L', 4, 'left', L), ('R', 29, 'right', R)):
        if name in arms:
            sx, sy = b.where(x, 8)
            f.limb(P(name), root=(sx - x, sy - 8), tip=(sx - x + hand[0], sy - 8 + hand[1]), side=side)
    face(f, b, eyes, look)
    return b


X_LEG = (4, 8, 24, 28)


def face(f, b, eyes='open', look=(0, 0)):
    for x in (8, 24):
        ex, ey = b.where(x, 4)
        e = EYES[eyes]
        f.put(e.flip() if eyes == 'tight' and x == 24 else e, ex + look[0], ey + look[1])


def dust(f, x, t, way=1, y=None):
    """A puff that spreads for three drawings (t = 0, 1, 2) and is gone."""
    y = H - 1 if y is None else y
    for px, py, s in ([(0, 0, 2), (2, -1, 1)], [(2, -1, 2), (5, -2, 1), (1, 0, 1)], [(5, -2, 1), (8, -3, 1), (3, 0, 1)])[t] if t < 3 else []:
        f.rect(x + way * px, y + py - s + 1, s, s, DUST, off=True)


@motion('idle', '숨쉬기')
def idle():
    for eyes, squash, ms in [('open', 0, 500), ('open', 1, 160), ('open', 2, 420), ('open', 1, 160),
                             ('open', 0, 320), ('blink', 0, 90), ('open', 0, 110), ('blink', 0, 90)]:
        f = frame(); ground(f)
        pose(f, squash=squash, eyes=eyes, L=(0, squash), R=(0, squash))
        yield f, ms


@motion('walk', '걷기', ms=110)
def walk():
    # A foot on the ground moves back exactly as fast as the ground does, or it skates.
    step = [(2, 0), (1, 0), (0, 0), (-1, 0), (-2, -1), (-1, -3), (1, -3), (2, -1)]
    for t in range(16):
        f = frame(); ground(f, t)
        up = (0, 0, -1, -1)[t % 4]
        swing = (0, 1, 2, 1, 0, -1, -2, -1)[t % 8]
        feet = [step[(t + k) % 8] for k in (0, 4, 0, 4)]
        pose(f, dy=up, lean=1, look=(1, 0), feet=feet, L=(0, swing), R=(0, -swing))
        yield f


@motion('run', '달리기', ms=70)
def run():
    # back pair, front pair, height, lean of the body
    beats = [((-7, -3), (7, -3), -4, 5), ((-5, -4), (6, -1), -3, 5), ((1, -3), (3, 0), 0, 4),
             ((4, 0), (-3, 0), 0, 3), ((2, 0), (-1, -3), 0, 4), ((-4, 0), (4, -4), -2, 5)]
    for t, (back, front, up, lean) in enumerate(beats):
        f = frame(); ground(f, t * 16 // 3)
        for i, y in enumerate((-1, 5, 11)):
            x = left() + (i * 9 - t * 5) % 14
            f.rect(x, y, 4 + i % 2 * 2, 1, LINE)
        if t in (4, 5, 0):
            dust(f, -2, (t - 4) % 6, way=-1)
        pose(f, dy=up, lean=lean, squash=1 if t == 3 else 0, look=(2, 0),
             feet=(back, back, front, front), L=(-1, 3 if t < 3 else -2), R=(1, -3 if t < 3 else 2))
        yield f


@motion('jump', '점프')
def jump():
    up = ((0, 0),) * 4
    yield pose_only(), 260
    for squash, widen, dy, feet, hand, eyes, ms in [
            (4, 2, 0, up, 2, 'open', 90), (7, 4, 0, up, 3, 'tight', 170),          # gather
            (-3, -2, -5, ((0, -2),) * 4, 3, 'open', 60),                           # push off
            (-2, -2, -10, ((1, -8), (0, -8), (0, -8), (-1, -8)), 0, 'open', 70),
            (0, 0, -12, ((2, -11), (0, -10), (0, -10), (-2, -11)), -4, 'happy', 190),  # hang
            (-1, 0, -8, ((0, -6),) * 4, -5, 'happy', 70)]:
        f = frame(); ground(f)
        pose(f, dy=dy, squash=squash, widen=widen, feet=feet, eyes=eyes, L=(0, hand), R=(0, hand))
        yield f, ms
    for t, (squash, widen, ms) in enumerate([(8, 6, 100), (5, 3, 80), (2, 1, 80), (-1, 0, 80), (0, 0, 420)]):
        f = frame(); ground(f)
        dust(f, 1, t, -1); dust(f, 32, t, 1)
        pose(f, squash=squash, widen=widen, eyes='tight' if t == 0 else 'open', L=(0, squash // 3), R=(0, squash // 3))
        yield f, ms


def pose_only(**kw):
    f = frame(); ground(f); pose(f, **kw)
    return f


@motion('wave', '손 흔들기', ms=130)
def wave():
    yield pose_only(), 300
    yield pose_only(squash=1, R=(0, 2)), 100
    for hand in [(3, -5), (6, -7), (3, -11), (6, -7), (3, -11), (6, -7), (3, -11)]:
        yield pose_only(lean=-2, eyes='happy', look=(-1, 0), R=hand, L=(0, 1))
    yield pose_only(R=(2, -4)), 90


NOTE = art("""
    .nnnn
    .n..n
    .n..n
    nn.nn
    nn.nn""", n='#e9c46a')
NOTE2 = art("""
    .nn
    .n.
    .n.
    nn.
    nn.""", n='#7fb8d6')


@motion('dance', '춤추기', ms=130)
def dance():
    side = [  # one side of the step; the other is its mirror
        dict(squash=3, widen=2, dx=1, L=(0, 2), R=(0, 2), eyes='open'),
        dict(dy=-1, dx=3, lean=4, L=(-1, -7), R=(1, 4), feet=((-5, -3), (0, 0), (0, 0), (0, 0)), eyes='happy'),
        dict(dy=0, dx=3, lean=3, L=(-1, -5), R=(1, 3), feet=((-4, -2), (0, 0), (0, 0), (0, 0)), eyes='happy'),
        dict(dy=-1, dx=3, lean=4, L=(-1, -7), R=(1, 4), feet=((-6, -4), (0, 0), (0, 0), (0, 0)), eyes='happy'),
    ]
    for t in range(8):
        k = dict(side[t % 4])
        if t >= 4:
            k['dx'] = -k['dx']; k['lean'] = -k.get('lean', 0)
            l, r = k['L'], k['R']
            k['L'], k['R'] = (-r[0], r[1]), (-l[0], l[1])
            if 'feet' in k:
                k['feet'] = tuple((-x, y) for x, y in reversed(k['feet']))
        f = frame(); ground(f)
        a, b = t % 8, (t + 4) % 8
        if a < 5:
            f.put(NOTE, 39 + (a % 2), 2 - a * 2)
        if b < 5:
            f.put(NOTE2, -10 - (b % 2), 3 - b * 2)
        pose(f, **k)
        yield f


@motion('spin', '한 바퀴 돌기', ms=80)
def spin():
    # The body is a box 26 wide and 12 deep; every part is a point on it, turned about the middle.
    from math import cos, sin, pi
    yield pose_only(), 420
    yield pose_only(squash=3, widen=2, L=(0, 2), R=(0, 2), look=(-1, 0)), 120
    hops = (-2, -4, -5, -5, -5, -4, -2)
    for i, hop in enumerate(hops, 1):
        a = 2 * pi * i / 8
        c, s = cos(a), sin(a)
        f = frame(); ground(f)
        mid = W // 2

        def across(x, z):
            return round(mid + x * c + z * s)
        for x, z in ((-12, 3), (-8, -3), (8, -3), (12, 3)):
            f.limb(P('1'), root=(across(x, z) - 1 - 4, hop), tip=(across(x, z) - 1 - 4, hop + (1 if hop > -4 else 0)))
        half = abs(13 * c) + abs(6 * s)
        x0, x1 = round(mid - half), round(mid + half)
        # arm on the far side first, the near one after the body
        arms = sorted(((x, -x * s) for x in (-15, 15)), key=lambda p: p[1])
        def arm(x, near):
            w = max(4, round(4 * abs(c) + 4 * abs(s)))
            f.rect(across(x, 0) - w // 2, 8 + hop, w, 4, SKIN)
        arm(arms[0][0], False)
        f.rect(x0, hop, x1 - x0, 16, SKIN)
        if abs(s) > .1:
            sidew = round(abs(12 * s))
            on_right = (c > 0) == (s < 0)
            f.rect(x1 - sidew if on_right else x0, hop, sidew, 16, DARK)
        if c > .1:                                    # eyes only while the front can be seen
            for x in (-8, 8):
                f.rect(across(x, 6) - 1, 4 + hop, 2, 4, 'b')
        elif abs(c) < .1:                             # in profile, one of them at the front edge
            f.rect(x1 - 2 if s > 0 else x0, 4 + hop, 2, 4, 'b')
        arm(arms[1][0], True)
        yield f
    yield pose_only(squash=4, widen=3, L=(0, 2), R=(0, 2)), 90
    yield pose_only(squash=1, eyes='happy'), 240


SCARF, SCARF2 = '#2f9e8f', '#e8f3ee'
BOOT, BLADE = '#eef1f5', '#9fb0c2'
ICE, SHINE, EDGE = '#24425a', '#4f7da0', '#a9d3f0'


@motion('skate', '스케이트')
def skate():
    K = (0, 0)
    beats = [  # feet, body dx dy, lean, hands, flutter of the scarf, ms
        ((K, K, K, K), 0, 1, 0, (0, 1), (0, 1), 0, 150),
        (((-4, 0), K, K, K), 1, 1, 2, (0, 1), (0, -1), 0, 110),                   # push
        (((-9, -3), K, K, K), 2, -1, 4, (-2, -3), (2, -2), 1, 110),               # kick, then a long glide
        (((-11, -5), K, K, K), 2, -2, 5, (-2, -4), (2, -3), 2, 240),
        (((-11, -5), K, K, K), 2, -2, 5, (-2, -4), (2, -2), 1, 240),
        (((-11, -5), K, K, K), 2, -2, 5, (-2, -3), (2, -3), 2, 240),
        (((-10, -4), K, K, K), 2, -1, 4, (-2, -3), (2, -2), 1, 240),
        (((-5, -1), K, K, K), 1, 0, 2, (0, -1), (0, 0), 0, 110),
    ]
    n = len(beats)
    for t, (feet, dx, dy, lean, L, R, tail, ms) in enumerate(beats):
        f = frame()
        f.rect(left(), H, right() - left(), bottom() - H, ICE)
        f.rect(left(), H, right() - left(), 1, EDGE)
        for i in range(4):                                                       # scratches slide by
            f.rect(left() - 8 + (i * 16 - t * 2) % 64, H + 2 + i % 2, 7, 1, SHINE, off=True)
        for i in range(8):                                                       # snow, one full fall per loop
            f.dot(left() + (i * 23 - t) % 64, top() + (i * 13 + t * 5) % 40 % (H - top()), '#8d9bb0')
        lifted = tuple((x, y - 3) for x, y in feet)                              # the boots lift it
        b = pose(f, dx=dx, dy=dy - 3, lean=lean, look=(1, 0), feet=lifted, L=L, R=R)
        for i, (x, y) in enumerate(feet):
            bx, by = X_LEG[i] + x, H - 4 + y
            if y > -2:                                                           # standing: blade along the ice
                f.rect(bx - 1 + i % 2, by, 3, 3, BOOT)
                f.rect(bx - 2 + i % 2, by + 3, 5, 1, BLADE)
            else:                                                                # kicked back: blade stands up
                f.rect(bx - 2, by - 1, 3, 3, BOOT)
                f.rect(bx - 3, by - 2, 1, 5, BLADE)
        for i in range(3):                                                       # scarf across the body
            x0, y0 = b.where(4, 9 + i)
            for k in range(26):
                f.dot(x0 + k, y0, SCARF2 if (k // 2) % 5 == 4 else SCARF)
        sx, sy = b.where(3, 9)
        wave = ([0, 0, 1, 1, 2, 3, 3], [0, -1, -1, 0, 0, 1, 1], [0, 0, -1, -2, -2, -1, -1])[tail]
        for k, w in enumerate(wave):
            f.rect(sx - k * 2 - 1, sy + w - k // 2, 2, 3, SCARF2 if k in (4, 6) else SCARF)
        if t in (1, 2, 3):                                                       # ice thrown up by the push
            for px, py in ((-3, -1), (-5, -3), (-8, -2)):
                f.dot(px - t * 2, H + py - (0, 0, 2, 1)[t], EDGE, off=True)
        yield f, ms


CODE = [art("..c\n.c.\nc..\n.c.\n..c", c='#e9c46a'),
        art("..c\n..c\n.c.\nc..\nc..", c='#7fb8d6'),
        art("c..\n.c.\n..c\n.c.\nc..", c='#8fcf9a')]


@motion('type', '타이핑', ms=90)
def typing():
    lap, lid = '#c9ccd3', '#8f949e'
    tap = [(0, 2), (2, 0), (0, 1), (1, 2), (2, 0), (0, 2), (1, 0), (2, 1), (0, 0), (0, 0)]
    look = [-1, -1, 0, 0, 1, 1, 1, 0, -1, -1]
    for t, (l, r) in enumerate(tap):
        f = frame(); ground(f)
        pose(f, dy=1, squash=1 if t % 5 == 4 else 0, look=(look[t], t != 9), arms='',
             eyes='blink' if t == 9 else 'open')
        for x, up, way in ((2, l, 1), (32, r, -1)):                              # forearm, then the hand over the keys
            f.rect(x - 2, 9, 4, 4, SKIN)
            f.rect(x - 1 + way, 12 - up // 2, 3, 5, DARK)
            f.rect(x - 2 + way * 4, 15 - up, 4, 2, DARK)
        f.rect(6, 9, 22, 9, lap); f.rect(7, 10, 20, 7, lid)                      # lid, seen from behind
        f.rect(16, 12, 2, 2, lap)
        f.rect(4, 18, 26, 2, lap); f.rect(4, 19, 26, 1, lid)
        for k, glyph in enumerate(CODE):                                         # code floats off the screen
            f.put(glyph, (5, 15, 25)[k], -6 - (t + (0, 6, 3)[k]) % 10)
        yield f


ZED = art("zzzzz\n...z.\n..z..\n.z...\nzzzzz", z='#9fb4d8')
ZED_S = art("zzzz\n..z.\n.z..\nzzzz", z='#6f7f9e')


@motion('sleep', '잠자기', ms=360)
def sleep():
    for t, breath in enumerate([0, 1, 2, 2, 1, 0]):
        f = frame(); ground(f)
        b = pose(f, dy=4, squash=4 + breath, widen=breath, eyes='blink', look=(0, -1), arms='', legs='')
        for x, w in ((4, -1), (29, 1)):
            sx, _ = b.where(x, 8)
            f.rect(sx - 3 if w < 0 else sx, H - 4, 4, 4, SKIN)
        for k in range(2):
            age = (t + k * 3) % 6
            z = ZED if age > 2 else ZED_S
            if age < 5:
                f.put(z, 31 + age * 2 + (age % 2), 3 - age * 3)
        yield f


BANG = art("rr\nrr\nrr\nrr\n..\nrr", r='#f2c14e')


@motion('surprise', '깜짝 놀라기')
def surprise():
    yield pose_only(), 420
    yield pose_only(look=(2, 0)), 260
    yield pose_only(squash=4, widen=2, look=(1, 0)), 70
    for dy, foot, hand, ms in [(-3, -2, -5, 70), (-5, -4, -6, 130), (-2, -1, -6, 60)]:
        f = frame(); ground(f)
        f.put(BANG, 16, -15)
        pose(f, dy=dy, squash=-2, widen=-2, eyes='wide', L=(-1, hand), R=(1, hand), feet=((-1, foot), (0, foot), (0, foot), (1, foot)))
        yield f, ms
    for t, dx in enumerate((0, 1, -1, 1, -1, 0)):
        f = frame(); ground(f)
        if t < 4:
            f.put(BANG, 16, -12)
        dust(f, 1, t, -1); dust(f, 32, t, 1)
        f.dot(33 + dx, -2 + t, '#7fb8d6'); f.rect(33 + dx, -1 + t, 1, 2, '#7fb8d6')
        pose(f, dx=dx, squash=3 if t == 0 else 1, widen=2 if t == 0 else 0, eyes='wide', L=(0, -3), R=(0, -3))
        yield f, 70 if t < 5 else 300


@motion('lift', '역기 들기')
def lift():
    BAR, IRON, RIM = '#aeb4bd', '#565b66', '#7b818d'

    def barbell(f, y):
        f.rect(-7, y, 48, 1, BAR)
        for x in (-11, 41):
            f.rect(x, y - 5, 4, 11, IRON); f.rect(x, y - 5, 4, 1, RIM)
        for x in (-7, 39):
            f.rect(x, y - 3, 2, 7, IRON); f.rect(x, y - 3, 2, 1, RIM)

    down = 14
    beats = [  # bar height, squash, widen, eyes, shake, ms
        (down, 0, 0, 'open', 0, 380), (down, 5, 2, 'open', 0, 220), (down, 6, 4, 'tight', 0, 160),
        (9, 4, 2, 'tight', 0, 110), (7, 3, 2, 'tight', 1, 90), (7, 3, 2, 'tight', -1, 90), (7, 5, 4, 'tight', 0, 130),
        (-2, -1, -2, 'tight', 0, 70), (-5, 0, 0, 'tight', 1, 90), (-5, 0, 0, 'tight', -1, 90),
        (-5, 0, 0, 'happy', 0, 460), (3, 1, 0, 'open', 0, 60), (down, 2, 0, 'wide', 0, 90), (down - 2, 0, 0, 'open', 0, 80)]
    for t, (y, squash, widen, eyes, dx, ms) in enumerate(beats):
        f = frame(); ground(f)
        holding = 0 < t < 11
        b = pose(f, dx=dx, squash=squash, widen=widen, eyes=eyes, look=(0, 1 if t < 3 else 0), arms='' if holding else 'LR')
        barbell(f, y)
        if holding:
            for x, way in ((4, -1), (29, 1)):                                   # from the shoulder to the bar
                sx, sy = b.where(x, 9)
                f.line(sx + (-3 if way < 0 else 1), sy, sx + (-4 if way < 0 else 2), y - 1, SKIN if y < 6 or y > 9 else DARK, t=3)
        if t in (12, 13):
            dust(f, -8, t - 12, -1); dust(f, 40, t - 12, 1)
        yield f, ms
