"""The ground: a circuit board, one square of it, in four versions that fit each other at every edge.

A square is one crossing: two avenues, and the quarter of a block in each corner with four
towers on it. Lines are kept as segments, with the length of the trace so far at each end,
so light can run along them.
"""
from __future__ import annotations

import math
import random

import numpy as np

T = 12.0                                # a square's side
ROAD = 1.875                            # an avenue's half width
LOTS = (2.625, 4.875)                   # tower centres, from the avenue's middle, either way
HALF = .75                              # a tower's half width
KINDS = 4                               # versions
VIOLET, CYAN, DIM, AMBER = range(4)
GRID = 24                               # cells a unit, for keeping lines apart

DIRS = [np.array([math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)]) for k in range(8)]


class Square:
    def __init__(self, rng: random.Random):
        self.rng = rng
        self.seg: list[tuple] = []
        n = int(T * GRID)
        self.taken = np.zeros((n, n), bool)
        for x in LOTS + tuple(-a for a in LOTS):
            for z in LOTS + tuple(-a for a in LOTS):
                self.claim_box(x - HALF, z - HALF, x + HALF, z + HALF, .06)

    # Room
    def strip(self, a, b, r):
        """The cells under a band of half width r from a to b, as two index arrays."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        far = np.hypot(*(b - a))
        d = (b - a) / far if far else np.array([1.0, 0])
        t = np.linspace(0, far, max(2, int(far * GRID * 1.6)))[:, None, None]
        o = np.linspace(-r, r, max(2, int(2 * r * GRID * 1.6)))[None, :, None]
        c = np.floor((a + d * t + np.array([-d[1], d[0]]) * o + T / 2) * GRID).astype(int).reshape(-1, 2)
        return c[:, 0], c[:, 1]

    def free(self, a, b, r) -> bool:
        x, z = self.strip(a, b, r)
        n = len(self.taken)
        return bool(min(x.min(), z.min()) >= 2 and max(x.max(), z.max()) < n - 2 and not self.taken[x, z].any())

    def claim(self, a, b, r):
        x, z = self.strip(a, b, r)
        n = len(self.taken)
        ok = (x >= 0) & (z >= 0) & (x < n) & (z < n)
        self.taken[x[ok], z[ok]] = True

    def claim_box(self, x0, z0, x1, z1, pad=0.0):
        lo = np.floor((np.array([x0, z0]) - pad + T / 2) * GRID).astype(int).clip(0)
        hi = np.ceil((np.array([x1, z1]) + pad + T / 2) * GRID).astype(int)
        self.taken[lo[0]:hi[0], lo[1]:hi[1]] = True

    # Ink
    def line(self, pts, half=.022, kind=VIOLET, seed=None, start=0.0, rank=0, light=1.0):
        """A trace through `pts`, its corners mitred."""
        pts = [np.asarray(p, float) for p in pts]
        closed = len(pts) > 3 and np.allclose(pts[0], pts[-1])
        d = [(b - a) / max(1e-9, np.hypot(*(b - a))) for a, b in zip(pts, pts[1:])]
        nrm = [np.array([-v[1], v[0]]) for v in d]
        mit = []
        for i in range(len(pts)):
            p = nrm[i - 1] if i else (nrm[-1] if closed else nrm[0])
            q = nrm[i] if i < len(nrm) else (nrm[0] if closed else nrm[-1])
            mit.append((p + q) / max(.35, 1 + p @ q))
        seed = self.rng.random() if seed is None else seed
        s = start
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            e = s + np.hypot(*(b - a))
            self.seg.append((*a, *b, *mit[i], *mit[i + 1], s, e, half, kind, seed, 0, rank, light))
            s = e

    def ring(self, at, r, half=.02, kind=VIOLET, light=1.0, rank=1):
        self.seg.append((*at, r, 0, 0, 0, 0, 0, 0, 0, half, kind, self.rng.random(), 1, rank, light))

    def bundle(self, pts, n, pitch=.1, half=.022, kind=VIOLET, seeds=None, rank=0, ends=False, light=1.0):
        """`n` lines side by side along `pts`, bending together."""
        pts = [np.asarray(p, float) for p in pts]
        d = [(b - a) / np.hypot(*(b - a)) for a, b in zip(pts, pts[1:])]
        nrm = [np.array([-v[1], v[0]]) for v in d]
        mit = [nrm[0]] + [(p + q) / (1 + p @ q) for p, q in zip(nrm, nrm[1:])] + [nrm[-1]]
        for k in range(n):
            off = (k - (n - 1) / 2) * pitch
            line = [p + m * off for p, m in zip(pts, mit)]
            if ends:                                        # staggered, each on its own pad
                back = d[-1] * (.10 * (k % 2) + .02)
                line[-1] = line[-1] - back
            self.line(line, half, kind, None if seeds is None else seeds[k], rank=rank, light=light)
            if ends:
                self.ring(line[-1] + d[-1] * .035, .035, .015, kind, light)

    def chip(self, x, z, w, h, pins=.1, kind=VIOLET):
        self.line([(x - w, z - h), (x + w, z - h), (x + w, z + h), (x - w, z + h), (x - w, z - h)], .016, kind, rank=1)
        if w > .16 and h > .16:
            self.ring((x - w + .08, z - h + .08), .022, .012, kind)
        for a in np.arange(-w + .08, w - .05, pins):
            for s in (-1, 1):
                self.line([(x + a, z + s * h), (x + a, z + s * (h + .09))], .018, kind, rank=1)
        self.claim_box(x - w, z - h - .1, x + w, z + h + .1, .05)

    # The board
    def avenues(self, variant: int):
        """What crosses an edge is the same in every version: 9 lines in the middle, 3 on either side."""
        e, r = T / 2, self.rng
        mid, side = [.07 * k for k in range(9)], [.5, .6, .7]
        # Straight through, north to south.
        jog = r.choice((0, .2, -.2))
        z = r.uniform(2.2, 3.6)
        self.bundle([(0, -e), (0, -z - .5), (jog, -z - .5 + abs(jog)), (jog, z), (0, z + abs(jog)), (0, e)] if jog else [(0, -e), (0, e)], 9, .125, .021, VIOLET, mid)
        self.claim((0, -e), (0, e), .62)
        if jog:
            self.claim((jog, -z), (jog, z), .62)
        # The other avenue's lines turn aside and end in chips, or run down beside them.
        for s in (-1, 1):
            q = 1.0 + r.choice((0, .1))
            if variant % 2:
                self.chip(s * q, 0, .2, .62, .13)
                self.bundle([(s * e, 0), (s * (q + .34), 0)], 9, .125, .021, VIOLET, mid)
            else:
                self.bundle([(s * e, 0), (s * 1.75, 0)], 9, .125, .021, VIOLET, mid, ends=True)
                self.claim((s * 1.75, 0), (s * 1.6, 0), .6)
            self.claim((s * e, 0), (s * (q + .2 if variant % 2 else 1.6), 0), .62)
        for s in (-1, 1):
            for t in (-1, 1):
                # At the kerbs: round the corner, from one avenue into the other.
                a = 1.02
                self.bundle([(s * a, t * e), (s * a, t * (a + .55)), (s * (a + .55), t * a), (s * e, t * a)], 3, .12, .019, CYAN, side)
                self.claim((s * a, t * e), (s * a, t * (a + .5)), .19)
                self.claim((s * (a + .5), t * a), (s * e, t * a), .19)
                self.claim((s * a, t * (a + .55)), (s * (a + .55), t * a), .19)

    def feet(self):
        """The pins each tower stands on, and where their traces go."""
        r = self.rng
        towers = [(x, z) for x in LOTS + tuple(-a for a in LOTS) for z in LOTS + tuple(-a for a in LOTS)]
        r.shuffle(towers)
        for x, z in towers:
            for k in (0, 2, 4, 6):
                d = DIRS[k]
                side = np.array([-d[1], d[0]])
                best = None                                 # the farthest that still finds a way
                for n in (7, 5, 4, 3):
                    reach = (n - 1) / 2 * .1 + .05
                    for _ in range(22):
                        at = np.array([x, z]) + side * r.uniform(-HALF + reach, HALF - reach)
                        way, pts, total = k, [at + d * HALF], 0.0
                        for step in range(r.randrange(3, 9)):
                            go = r.uniform(.14, .34) if step == 0 else r.choice((.15, .22, .3)) if way % 2 else r.choice((.5, .9, 1.4, 2.2, 3.0))
                            b = pts[-1] + DIRS[way] * go
                            if not self.free(at + d * (HALF + .12) if step == 0 else pts[-1], b, reach):
                                break
                            pts.append(b)
                            total += go
                            turn = r.choice((-1, 1)) if way % 2 == 0 else (1 if (pts[-2] - pts[-3]) @ DIRS[(way + 1) % 8] < .7 * np.hypot(*(pts[-2] - pts[-3])) else -1) \
                                if r.random() < .7 and len(pts) > 2 else r.choice((-1, 1))
                            if abs((way + turn - k + 4) % 8 - 4) > 2:
                                turn = -turn
                            way = (way + turn) % 8
                        if len(pts) > 1:
                            if len(pts) > 2 and np.hypot(*(pts[-1] - pts[-2])) < .32:
                                total -= .2                 # a stub of an end looks unfinished
                            score = total * n ** .45
                            if best is None or score > best[0]:
                                best = (score, pts, n, reach)
                if best:
                    _, pts, n, reach = best
                    self.bundle(pts, n, .1, .016, CYAN if r.random() < .25 else VIOLET, rank=1, ends=True)
                    for a, b in zip(pts, pts[1:]):
                        self.claim(a, b, reach + .02)

    def fill(self):
        r = self.rng
        for _ in range(500):
            w, h = r.choice(((.12, .2), (.2, .12), (.3, .18), (.18, .3), (.07, .12)))
            x, z = r.uniform(-5.6, 5.6), r.uniform(-5.6, 5.6)
            if self.free((x - w, z), (x + w, z), h + .14):
                self.chip(x, z, w, h, kind=r.choice((VIOLET, VIOLET, CYAN)))
        for _ in range(700):
            a = np.array([r.uniform(-5.8, 5.8), r.uniform(-5.8, 5.8)])
            b = a + DIRS[r.randrange(8)] * r.choice((.3, .5, .9))
            if self.free(a, b, .07):
                self.line([a, b], .014, DIM, rank=1)
                self.ring(a, .035, .013, DIM)
                self.ring(b, .035, .013, DIM)
                self.claim(a, b, .07)

    def place(self, r):
        """A free spot of radius r on the kerb side, or None."""
        for _ in range(6000):
            p = np.array([self.rng.uniform(-5.2, 5.2), self.rng.uniform(-5.2, 5.2)])
            if np.abs(p).min() > 1.3 and self.free(p - (r * 1.4, 0), p + (r * 1.4, 0), r + .05):
                self.claim(p - (r * 1.6, 0), p + (r * 1.6, 0), r + .04)
                return p
        return None

    def cat(self):
        """A chip somebody drew ears on."""
        p = self.place(.2)
        if p is None:
            return False
        k = .19
        head = [(-1, -1), (-.55, -.45), (.55, -.45), (1, -1), (1, .45), (.6, .85), (-.6, .85), (-1, .45), (-1, -1)]
        self.line([p + np.array(q) * k for q in head], .013, VIOLET, rank=1)
        for s in (-1, 1):
            self.ring(p + np.array([s * .45, .08]) * k, .026, .012, AMBER, 1.3)
            for w in (.32, .55):
                self.line([p + np.array([s * 1.0, w - .12]) * k, p + np.array([s * 1.5, w - .2]) * k], .009, VIOLET, rank=1)
        return True

    def iris(self):
        p = self.place(.2)
        if p is None:
            return False
        for r, half, kind, light in ((.038, .025, AMBER, 1.2), (.083, .008, AMBER, .9), (.166, .01, CYAN, 1.0), (.195, .005, CYAN, .7)):
            self.ring(p, r, half, kind, light)
        for i in range(28):
            a = i / 28 * 2 * math.pi
            u = np.array([math.cos(a), math.sin(a)])
            self.line([p + u * .1, p + u * (.141 + .012 * (i % 3))], .005, CYAN, rank=1, light=.8)
        return True


def make(seed: int = 7) -> tuple[np.ndarray, int]:
    """(segments [version, n, 16] as float32, how many of each are the avenues' own)."""
    squares = []
    for v in range(KINDS):
        s = Square(random.Random(seed * 101 + v))
        s.avenues(v)
        s.hidden = {1: s.cat, 2: s.iris}.get(v, lambda: False)()
        s.feet()
        s.fill()
        s.seg.sort(key=lambda q: q[14])
        squares.append(s.seg)
    far = max(sum(1 for q in s if q[14] == 0) for s in squares)
    n = max(map(len, squares))
    out = np.zeros((KINDS, n, 16), np.float32)
    for v, s in enumerate(squares):
        out[v, :len(s)] = s
    return out, far
