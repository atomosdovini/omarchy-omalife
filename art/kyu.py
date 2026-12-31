#!/usr/bin/env python3
"""Draws Kyu, an original nine-tailed fox, straight from shapes. Standard library only.

    python3 art/kyu.py skins/kyu

Like zuzu.py, every frame is drawn anew: the tails sway one after another while
Kyu sits, stream behind while it walks and wrap it into a wheel when it rolls.
"""
import json, math, os, sys
from zuzu import STEPS, foot, write_png

N = 40                          # the canvas, in art pixels
K = N / 60                      # Shapes are given on a grid of 60, the fox in 0..56 with room around it, and
MID, FLOOR = 28, 55             # drawn K times that size. Marks (dots, boxes) are in art pixels, always crisp.
REST = 24                       # frames of sitting still: two slow waves through the tails, one blink
ROLLS = 16
C = dict(line="#2a1420", fur="#f28a35", deep="#d0642a", seam="#8f3b22", cream="#fff1d8", creamlo="#ecd0ae",
         sock="#5a2c33", socklo="#43212b", ear="#5a2c33", blush="#f7a17e", mark="#c23a34", eye="#2a1420",
         white="#ffffff", mouth="#a23b3f", tongue="#f08a8a", gold="#ffc94a", water="#4db8ff", glass="#e8f6ff",
         fire="#8a86ff", firehi="#e6e2ff", tear="#6cc8ff")


def oval(cx, cy, rx, ry):
    return lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1


def poly(*pts):
    def inside(x, y):
        hit = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                hit = not hit
        return hit
    return inside


def limb(x0, y0, x1, y1, r):
    d = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1

    def near(x, y):
        t = max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / d))
        return (x - x0 - t * (x1 - x0)) ** 2 + (y - y0 - t * (y1 - y0)) ** 2 <= r * r
    return near


def both(*shapes):
    return lambda x, y: any(s(x, y) for s in shapes)


def place(x, y):
    """From the grid of the shapes to art pixels."""
    return N / 2 + (x - MID) * K, N + (y - FLOOR - 1) * K


class Pic:
    def __init__(self):
        self.px, self.fx = {}, {}
        self.turn()

    def turn(self, angle=0, cx=MID, cy=MID, dx=0, dy=0):
        """What is drawn next is turned clockwise around cx, cy and then moved, by whole art pixels."""
        a = math.radians(angle)
        self.at = math.cos(a), math.sin(a), *place(cx, cy), round(dx * K), round(dy * K)

    def area(self, inside):
        """The art pixels whose middle, turned back, is inside."""
        cos, sin, cx, cy, dx, dy = self.at
        out = set()
        for y in range(N):
            for x in range(N):
                u, v = x + .5 - dx - cx, y + .5 - dy - cy
                if inside(u * cos + v * sin + cx, -u * sin + v * cos + cy):
                    out.add((x, y))
        return out

    def shape(self, inside):
        return self.area(lambda x, y: inside((x - N / 2) / K + MID, (y - N) / K + FLOOR + 1))

    def part(self, inside, color, edge="line"):
        """A piece with its own edge where it lies over others; the outer line comes last, in save()."""
        area = inside if isinstance(inside, set) else self.shape(inside)
        if edge:
            for x, y in area:
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if q not in area and q in self.px:
                        self.px[q] = C[edge]
        for q in area:
            self.px[q] = C[color]
        return area

    def on(self, area, inside, color):
        """Paints a marking, only on the given piece."""
        for q in self.shape(inside) & area:
            self.px[q] = C[color]

    def dots(self, points, color, fx=False):
        """Single art pixels, given by their corner."""
        points = set(points)
        for q in self.area(lambda x, y: (math.floor(x + 1e-6), math.floor(y + 1e-6)) in points):
            (self.fx if fx else self.px)[q] = C[color]

    def box(self, x, y, w, h, color, fx=False):
        self.dots([(i, j) for i in range(x, x + w) for j in range(y, y + h)], color, fx)

    def save(self, path):
        out = dict(self.fx)
        for x, y in self.px:
            for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if q not in self.px:
                    out[q] = C["line"]
        out.update(self.px)
        write_png(path, N, {q: c for q, c in out.items() if 0 <= min(q) and max(q) < N})


# ---- tails

def tail(p, base, mid, tip, width):
    """A brush along a bent line: thin at the root, full near the end, a pale pointed tip."""
    best = {}
    count = 40
    base, mid, tip, width = place(*base), place(*mid), place(*tip), width * K
    for n in range(count + 1):
        u = n / count
        a, b, c = (1 - u) ** 2, 2 * u * (1 - u), u * u
        x, y = (a * base[k] + b * mid[k] + c * tip[k] for k in (0, 1))
        r = max(.5, width * (max(.3, (u / .62) ** .9) if u < .62 else ((1 - u) / .38) ** .62))
        for j in range(math.floor(y - r), math.ceil(y + r) + 1):
            for i in range(math.floor(x - r), math.ceil(x + r) + 1):
                d = math.hypot(i + .5 - x, j + .5 - y) / r
                if d <= 1 and j < N - 1 and d < best.get((i, j), (9,))[0]:
                    best[i, j] = d, u, i + .5 - x, j + .5 - y
    for x, y in list(best):                                    # no lone pixels at the tip
        if not any(q in best for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            del best[x, y]
    p.part(set(best), "fur", "seam")
    for q, (d, u, dx, dy) in best.items():
        shade = dx * .5 + dy > .45 * width
        if u + .07 * ((q[0] // 2 + q[1]) % 2) > .74:                 # a ragged edge between fur and tip
            p.px[q] = C["creamlo" if shade else "cream"]
        elif shade:
            p.px[q] = C["deep"]


def fan(p, t=0, base=(MID, 47), spread=1.0, lift=1.0, amp=2.2):
    """Nine tails behind a sitting fox, the outer ones first. t runs 0..1 through the sway."""
    for k in (4, 3, 2, 1, 0):
        for side in ((-1, 1) if k else (1,)):
            n = side * k
            a = math.radians(n * 22 * spread)
            sway = amp * math.sin(2 * math.pi * (2 * t - n / 9))
            rx, ry = 21.5, 41 * lift
            # the tip curls up at the sides and outward at the top
            tip = base[0] + rx * math.sin(a) + side * min(k, 1) * 1.5 + sway * math.cos(a), base[1] - 3 - ry * math.cos(a) - k + sway * math.sin(a)
            mid = base[0] + 1.2 * rx * math.sin(a * 1.1) - sway * .5, base[1] + 1 - ry * .36 * math.cos(a)
            tail(p, base, mid, tip, 5.1 - (k == 4) * .7)


# ---- the fox from the front

def head(p, dx=0, dy=0, eyes="open", mouth="smile", ears=0, look=0, tilt=0, pivot=40):
    """ears: 0 up, 1 flicked, 2 drooping, 3 tucked in; look: the face turned to a side."""
    p.turn(tilt, MID, pivot, dx, dy)
    for side in (-1, 1):
        def m(*pts):
            return poly(*[(MID + side * x, y) for x, y in pts])
        if ears == 2:
            outer, inner = m((4, 21), (10, 17), (18, 25), (13, 29)), m((9, 21), (15, 25), (11, 27))
        elif ears == 3:
            outer, inner = m((3.5, 22), (11, 15), (13.5, 28)), m((7, 21), (10.8, 17.5), (12.2, 25))
        elif ears == 1 and side > 0:
            outer, inner = m((3.5, 22), (15.5, 14.5), (13.7, 28)), m((7.5, 21), (13.7, 17), (12.6, 25))
        else:
            outer, inner = m((3.5, 22), (12.8, 12), (13.7, 28)), m((7, 21), (12, 15.5), (12.4, 25))
        p.on(p.part(outer, "fur"), inner, "ear")
    skull = p.part(both(oval(MID, 30, 13.9, 10.2), poly((MID - 12, 29), (MID - 16.8, 36), (MID - 9, 39), (MID + 9, 39), (MID + 16.8, 36), (MID + 12, 29))), "fur")
    p.turn(tilt, MID, pivot, dx + look, dy)
    for side in (-1, 1):                                       # pale cheeks that leave a stripe down to the nose
        p.on(skull, oval(MID + side * 8, 35.6, 7.4, 5.2), "cream")
    p.on(skull, oval(MID, 37.6, 5.6, 5.4), "cream")
    mid, row = N // 2, math.floor(place(MID, 30)[1])

    def d(points, color):                                      # marks on the right half, mirrored to the left
        p.dots([(mid + i, row + j) for x, j in points for i in (x, -1 - x)], color)
    d(((0, -5), (0, -4), (0, -3)), "mark")
    d(((4, -4), (5, -4)), "cream")                             # brows
    if eyes == "open" or eyes == "wide":
        top = -3 if eyes == "wide" else -2
        d([(i, j) for i in (3, 4, 5) for j in range(top, 2)], "eye")
        for x in (mid - 6, mid + 3):
            p.box(x, row + top, 2 if eyes == "wide" else 1, 2, "white")
    elif eyes == "happy":
        d(((3, 1), (4, 0), (5, 0), (6, 1)), "eye")
    elif eyes == "shut":
        d(((3, 0), (4, 1), (5, 1), (6, 0)), "eye")
    elif eyes == "sad":
        d(((2, -1), (3, -1), *((i, j) for i in (3, 4, 5) for j in (0, 1))), "eye")
        for x in (mid - 6, mid + 3):
            p.box(x, row, 1, 1, "white")
    d(((6, 3), (7, 3)), "blush")
    d(((0, 1),), "eye")                                        # nose
    if mouth == "smile":
        d(((1, 3), (0, 4)), "mouth")
    elif mouth == "grin":
        d(((0, 3), (1, 3)), "mouth")
        d(((0, 4),), "tongue")
    elif mouth == "oh":
        d(((0, 3), (0, 4)), "mouth")
    elif mouth == "sad":
        d(((1, 4), (0, 3)), "mouth")
    p.turn()


def sit(p, paws=None):
    """A sitting body; paws are where raised front paws go, instead of the ground."""
    for side in (-1, 1):
        p.part(oval(MID + side * 7, 52.5, 3.8, 2.4), "sock")
    body = p.part(both(oval(MID, 48, 9, 7), oval(MID, 43, 7, 6)), "fur")
    p.on(body, both(oval(MID, 42, 5.4, 6), poly((MID - 4, 45), (MID, 51), (MID + 4, 45))), "cream")
    for side in (-1, 1):
        if paws and paws[side > 0]:
            continue
        leg = p.part(limb(MID + side * 2.5, 47, MID + side * 2.5, 53, 2.1), "fur", "seam")
        p.on(leg, lambda x, y: y > 50, "sock")


def arm(p, x0, y0, x1, y1):
    leg = p.part(limb(x0, y0, x1, y1, 2.2), "fur", "seam")
    p.on(leg, oval(x1, y1, 3.2, 3.2), "sock")


def flame(p, x, y):
    """Foxfire in the air; its forked tip tells it from a drop of water."""
    for j, row in enumerate(("..#...", "..##..", "#.##.#", "##++##", "#++++#", "#++++#", ".#++#.")):
        for i, c in enumerate(row):
            if c != ".":
                p.box(x + i, y + j, 1, 1, "fire" if c == "#" else "firehi", True)


def star(p, x, y, big=False):
    r = 2 if big else 1
    p.box(x - r, y, 2 * r + 1, 1, "gold", True)
    p.box(x, y - r, 1, 2 * r + 1, "gold", True)
    if big:
        p.box(x - 1, y - 1, 3, 3, "gold", True)


# ---- frames

def rest(n):
    """Sitting still: a wave runs through the tails, an ear flicks, one blink."""
    p, t = Pic(), n / REST
    fan(p, t)
    sit(p)
    head(p, 0, 1 if math.sin(4 * math.pi * t) > 0 else 0, "happy" if n == REST - 4 else "open", ears=1 if n in (9, 11) else 0)
    return p


def step(n):
    """Walking left on four legs, the tails streaming behind."""
    p, t = Pic(), n / STEPS

    def up(at):                                                # 1 while a foot that lands at `at` carries the weight
        return 1 if math.cos(4 * math.pi * (t - at - .25)) > 0 else 0
    rise, nod = up(0) / K, up(.25) / K
    x, y = 38, 43 - rise
    for k in (0, 8, 1, 7, 2, 6, 3, 5, 4):                      # from over the back round to the ground behind
        a = math.radians((-36, -13, 9, 29, 46, 61, 75, 88, 100)[k])
        sway = 1.6 * math.sin(2 * math.pi * (t + k / 9))
        tip = x + 16 * math.sin(a) + sway * math.cos(a), y - 37 * math.cos(a) + sway * math.sin(a)
        tail(p, (x, y), (x + 16 * math.sin(a * 1.1), y + 3 - 14 * math.cos(a)), tip, 4.4)

    def leg(hip, at, fur, sock):
        back, lift = (v / K for v in foot(t + at))
        shape = p.part(both(limb(hip, 45 - rise, hip + back, 52 - lift, 2.2),
                            lambda x, y: hip + back - 3.4 <= x < hip + back + 2 and 52 - lift <= y < FLOOR - lift), fur, "seam")
        p.on(shape, lambda x, y: y > 50 - lift, sock)
    leg(38, .5, "deep", "socklo")
    leg(21, .75, "deep", "socklo")
    body = p.part(both(oval(29, 43 - rise, 12.5, 6), oval(20, 42 - rise, 6, 6)), "fur")
    p.on(body, oval(29, 49 - rise, 12, 2.6), "deep")
    p.on(body, oval(17, 44 - rise, 5, 5), "cream")
    leg(36, 0, "fur", "sock")
    leg(19, .25, "fur", "sock")
    head(p, -10.5, -nod, look=-2)
    return p


def roll(angle):
    """A wheel of nine tails around the face; it rolls on a radius of a third of the canvas."""
    p = Pic()
    cx, cy, r = MID, FLOOR - 19, 19
    for k in range(9):
        def at(turn, far):
            a = math.radians(angle + 40 * k + turn)
            return cx + far * math.sin(a), cy - far * math.cos(a)
        tail(p, at(0, 5), at(12, 19), at(62, r - 1), 5)
    head(p, 0, cy - 30, "happy", "grin", ears=3, tilt=angle, pivot=30)
    return p


def stand(p, arms, feet=(0, 0)):
    """Up on the hind legs; arms: where the two front paws are."""
    for side in (-1, 1):
        lift = feet[side > 0]
        p.part(both(limb(MID + side * 4.5, 48, MID + side * 5, 52 - lift, 2.6), oval(MID + side * 5.5, 53 - lift, 3.4, 2)), "sock")
    body = p.part(both(oval(MID, 46, 8, 6.5), oval(MID, 39, 6.5, 7)), "fur")
    p.on(body, oval(MID, 42, 4.6, 8), "cream")
    for side, (x, y) in zip((-1, 1), arms):
        arm(p, MID + side * 6, 38, x, y)


def poses():
    def make(fn):
        p = Pic()
        fn(p)
        return p

    def call(p):
        fan(p, .1); sit(p, (False, True)); head(p, mouth="grin")
        arm(p, 34, 45, 47, 35)
        p.box(N - 3, 1, 2, 5, "gold", True); p.box(N - 3, 7, 2, 2, "gold", True)

    def alert(p):
        fan(p, amp=0, spread=1.03); sit(p); head(p, 0, -1, "wide", "oh")
        for x, y in ((3, 4), (4, 5), (1, 9), (2, 9)):
            p.box(x, y, 1, 1, "gold", True); p.box(N - 1 - x, y, 1, 1, "gold", True)

    def drink(p):
        fan(p, .3); sit(p, (True, True)); head(p, eyes="happy", mouth="none")
        p.part(lambda x, y: 24 <= x < 32 and 36 <= y < 45, "glass")
        p.box(N // 2 - 2, 29, 4, 3, "water")
        arm(p, 21, 46, 22, 42); arm(p, 35, 46, 34, 42)

    def neck(p):
        fan(p, .2); sit(p); head(p, 2, 1, "shut", tilt=16)

    def reach(p):
        fan(p, .4); stand(p, ((10, 32), (46, 32))); head(p, 0, -5, "happy", "grin")
        arm(p, 9, 31, 8, 19); arm(p, 47, 31, 48, 19)

    def cheer(p):
        fan(p, .15, amp=3); stand(p, ((13, 30), (43, 30)), (2, 2)); head(p, 0, -6, "happy", "grin")
        arm(p, 21, 38, 10, 31); arm(p, 35, 38, 46, 31)
        flame(p, 1, 1); flame(p, N - 7, 1); star(p, 2, 10); star(p, N - 3, 10)

    def sad(p):
        fan(p, .1, lift=.34, amp=1); sit(p); head(p, 0, 3, "sad", "sad", ears=2)
        p.box(27, 27, 1, 3, "tear")

    def sleep(p):
        for a in (68, 50, 32, 14, -4, -22):                    # a blanket of tails
            a = math.radians(a)
            tail(p, (42, 50), (42 + 16 * math.sin(a), 46 - 12 * math.cos(a)), (40 + 14 * math.sin(a) - 9 * math.cos(a), 46 - 21 * math.cos(a)), 4.8)
        p.part(oval(33, 47.5, 15, 7.4), "fur")
        head(p, -11, 15, "shut")
        for x, y in ((25, 38), (27, 44), (28, 51)):
            tail(p, (50, 49), (42, y + 4), (x, y), 4.6)

    def proud(p):
        fan(p, spread=1.02, amp=0); sit(p); head(p, 0, -1, "happy"); star(p, N - 4, 4, True); flame(p, 1, 1)

    return {"idle": rest(0), "blink": rest(REST - 4), "call": make(call), "alert": make(alert), "drink": make(drink),
            "neck": make(neck), "reach": make(reach), "walk": step(0), "cheer": make(cheer), "sad": make(sad),
            "sleep": make(sleep), "proud": make(proud)}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "skins/kyu"
    os.makedirs(out, exist_ok=True)

    def save(name, pics):
        files = ["%s%d.png" % (name, n) for n in range(len(pics))]
        for file, pic in zip(files, pics):
            pic.save(os.path.join(out, file))
        return files
    frames = {}
    for name, pic in poses().items():
        frames[name] = name + ".png"
        pic.save(os.path.join(out, frames[name]))
    skin = dict(name="Kyu", author="Himanshu Koshti", license="MIT", size=N, accent=C["fire"], frames=frames,
                roll=save("roll", [roll(n * 360 / ROLLS) for n in range(ROLLS)]),
                stride=STEPS, steps=save("step", [step(n) for n in range(STEPS)]),
                rest=save("rest", [rest(n) for n in range(REST)]))
    with open(os.path.join(out, "skin.json"), "w") as f:
        json.dump(skin, f, indent=2)
        f.write("\n")
