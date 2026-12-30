"""The camera. It is flown the way a second unit would shoot a city: one long take made of moves.

Down in the avenues, along the glass, through the slits between the towers, up past the roofs to
see how far it goes, over them on a long lens, and down again. Every move has its own height, speed
and lens, and each runs into the next; the camera leans into its turns and looks where it is going
before it gets there.
"""
from __future__ import annotations

import math
import random

import numpy as np

from .board import T

STEP = .1                               # how fine the path is
TURN = 33.0                             # degrees a second, at most (nearly)
SLIT = 3.75                             # the middle of the gap between two rows of towers, from an avenue's
BEND, TIGHT, SWEEP = 2.3, 1.55, 11.0    # radius of a turn: at a crossing, into a slit, over the roofs
ROOFS = 16.4                            # above everything

# name: (height, down (degrees), speed, to the side (degrees), lens (degrees across), squares)
MOVES = {
    "street": (1.5, 0, 3.3, 5, 74, (1, 2)),         # between the towers, at the height of the traffic
    "low": (.42, -5, 4.7, 2, 86, (1, 2)),           # skimming the board, wide and fast
    "slit": (2.3, -3, 3.3, 3, 84, (1, 1)),          # between two rows, glass a hand away on both sides
    "glass": (3.0, 1, 2.3, 47, 62, (1, 2)),         # travelling, looking at what is written on them
    "tilt": (.8, -17, 2.3, 9, 80, (1, 1)),          # looking up
    "climb": (ROOFS, 13, 3.9, 4, 74, (2, 2)),        # up the middle and out over the top
    "glide": (ROOFS, 27, 3.1, 11, 54, (1, 2)),      # over the roofs, any way it likes, on a long lens
    "line": (ROOFS, 26, 2.9, 3, 60, (1, 1)),        # back over an avenue
    "dive": (.6, -2, 5.6, 1, 84, (2, 2)),           # and down into it
    "ridge": (8.2, 22, 2.7, 13, 66, (1, 2)),        # along the tops
}
AFTER = {
    "street": ("low", "glass", "slit", "climb", "ridge", "climb"), "low": ("street", "slit", "climb", "tilt", "glass"),
    "slit": ("glass", "tilt", "street", "low", "climb"), "glass": ("low", "slit", "climb", "street"), "tilt": ("climb", "climb", "low"),
    "climb": ("glide",), "glide": ("line",), "line": ("dive",), "dive": ("low", "slit", "street", "tilt"), "ridge": ("street", "low", "climb"),
}
WAYS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def soften(a: np.ndarray, length: float) -> np.ndarray:
    """A Gaussian of that length along the path."""
    n = int(length / STEP * 3)
    k = np.exp(-.5 * (np.arange(-n, n + 1) * STEP / length) ** 2)
    k /= k.sum()
    size = len(a) + 2 * n
    fast = 2 ** math.ceil(math.log2(size + len(k)))
    fk = np.fft.rfft(k, fast)
    cols = [np.fft.irfft(np.fft.rfft(np.pad(c, n, mode="edge"), fast) * fk, fast)[2 * n:2 * n + len(a)] for c in (a.T if a.ndim > 1 else [a])]
    return np.stack(cols, 1) if a.ndim > 1 else cols[0]


class Flight:
    """`minutes` of it. at(t) gives where the eye is and which way it looks; lens(t) how wide it sees.

    `moves` names them one after another instead (a shot for a film): it ends when they do."""

    def __init__(self, seed: int, minutes: float = 40, first: str = "street", start=(0, 0), moves=None, way: int | None = None):
        rng = random.Random(seed)
        self.seed = seed
        self.route(rng, minutes * 60 * 3.0, first, start, moves, way)
        path, starts = self.round(self.corners)
        n = len(path)
        dist = np.arange(n) * STEP
        which = np.clip(np.searchsorted(starts, dist, "right") - 1, 0, len(self.shots) - 1)
        self.starts = starts
        table = np.array([[*MOVES[m][:3], MOVES[m][3] * side, MOVES[m][4]] for m, side in self.shots], float)[which]
        high, down, speed, side, lens = table.T
        self.high = soften(high, 5.0)
        self.high += .10 * np.sin(dist * .21 + seed) * np.minimum(self.high, 3)
        down, side, self.wide = soften(down, 3.4), soften(side, 3.0), soften(lens, 5.0)
        speed = soften(speed, 3.2)
        # The way: a straight run ahead of the path before the path is there.
        self.path = np.pad(path, ((0, 0), (0, 0)))
        self.path = path[0] + soften(path - path[0], .5) if n > 40 else path
        d = np.gradient(self.path, STEP, axis=0)
        head = np.unwrap(np.arctan2(d[:, 0], d[:, 1]))
        ahead = np.minimum(np.arange(n) + int(1.5 / STEP), n - 1)
        turn = np.gradient(soften(head, 1.6), STEP)
        # It leans into its turns, and is never quite level.
        self.lean = -soften(turn, 1.7) * math.radians(74)
        most = math.radians(25)
        self.lean = most * np.tanh(self.lean / most)
        self.lean += math.radians(6.5) * np.sin(dist * .047 + seed * 2.3) * (.6 + .4 * np.sin(dist * .019 + seed))
        wander = np.sin(dist * .061 + seed * 1.7) * .7 + np.sin(dist * .023 + seed) * .5
        looks = np.abs(side) > 25
        self.head = soften(head[ahead], 1.5) + np.radians(np.where(looks, side, side * wander))
        self.head = soften(self.head, .8)
        rise = np.arctan(np.gradient(soften(self.high, .8), STEP))
        # Down where it is going, but on the way up at what falls away below, not at the empty sky.
        rise_ = np.where(rise > 0, rise * -.16, rise * .74)
        self.down = np.radians(down) - soften(rise_[ahead], 1.8)
        # Slower round a corner, and never whipping round.
        speed = speed * (1 - .25 * np.minimum(1, np.abs(soften(turn, 1.2)) / .3)) * np.cos(rise) * (1 + .35 * np.sin(np.clip(-rise, 0, 1)))
        swing = soften(np.hypot(np.gradient(self.head, STEP), np.gradient(self.down, STEP)), .6)
        slow = np.maximum(1 / speed, swing / math.radians(TURN))
        slow = np.lib.stride_tricks.sliding_window_view(np.pad(slow, 9, mode="edge"), 19).max(1)
        speed = 1 / soften(slow, 1.1)
        self.when = np.concatenate([[0], np.cumsum(STEP / speed[1:])])
        self.length = float(self.when[-1])

    def route(self, rng, far, first, start, moves, way):
        """The corners, each with its radius, and the move that begins at each."""
        way = rng.randrange(4) if way is None else way
        at = np.array([start[0] * T, start[1] * T], float)
        self.corners, self.shots = [(at, 0.0)], []
        todo, name, gone = list(moves or ()), first, 0.0
        if todo:
            name = todo.pop(0)
        while name and gone < far:
            d = np.array(WAYS[way], float)
            squares, side = rng.randint(*MOVES[name][5]), rng.choice((-1, 1))
            turn = rng.choice((-1, 1))
            if name == "slit":                              # on past the crossing, into the first gap; out again at the next avenue
                e = np.array(WAYS[(way + turn) % 4], float)
                a = at + d * SLIT
                b = a + e * T * squares
                self.leg(a, TIGHT, "street" if not self.shots else self.shots[-1][0], side)
                self.leg(b, TIGHT, "slit", side)
                back = rng.random() < .5                    # it comes out half way between two crossings
                way = (way + (2 if back else 0)) % 4
                at = b + np.array(WAYS[way], float) * (SLIT if back else T - SLIT)
                gone += T * squares + 12
                name = todo.pop(0) if todo else None if moves else rng.choice(AFTER[name])
                self.leg(at, BEND, name or "street", side)
                way = (way + rng.choice((-1, 1))) % 4 if name not in ("slit", "climb") else way
                continue
            if name == "glide":                             # across the roofs and back to some avenue
                e = np.array(WAYS[(way + turn) % 4], float)
                k, m = rng.randint(1, 2), rng.randint(*MOVES[name][5])
                b = at + d * 6 + e * 6 * k + (d + e) * T * m / 2
                c = np.round(b / T) * T
                c = np.where(np.abs(e) > 0, c, c + d * T)
                self.leg(at + d * 5, SWEEP, "glide", side)
                self.leg(b, SWEEP, "glide", side)
                self.leg(c, SWEEP, "glide", side)
                at, gone = c, gone + 40
                name = todo.pop(0) if todo else None if moves else "line"
                continue
            after = todo.pop(0) if todo else None if moves else rng.choice(AFTER[name])
            to = at + d * T * squares
            self.leg(to, BEND, name, side)
            gone += T * squares
            at = to
            # Straight on where the next move wants it, and otherwise a corner.
            if name not in ("climb", "line", "tilt") and after not in ("slit", "climb", "dive") and rng.random() < .8:
                way = (way + turn) % 4
            name = after

    def leg(self, to: np.ndarray, radius: float, name: str, side: int):
        if np.hypot(*(to - self.corners[-1][0])) > .01:
            self.corners.append((to, radius))
            self.shots.append((name, side))

    @staticmethod
    def round(corners) -> tuple[np.ndarray, np.ndarray]:
        """The path with its corners as arcs, a point every STEP; and how far along it each leg begins."""
        p, r = np.array([c[0] for c in corners]), [c[1] for c in corners]
        out, mark = [p[:1]], [0]
        for i in range(1, len(p) - 1):
            a, b = p[i - 1] - p[i], p[i + 1] - p[i]
            la, lb = np.hypot(*a), np.hypot(*b)
            a, b = a / la, b / lb
            half = math.acos(max(-1.0, min(1.0, float(a @ b)))) / 2         # half the angle between the two legs
            if half > 1.55:
                mark.append(sum(map(len, out)))
                out.append(p[i:i + 1])
                continue
            back = min(r[i] / math.tan(half), la * .48, lb * .48)
            u = np.linspace(0, 1, 40)[:, None]
            # A curve that begins and ends straight, so that a turn is entered and left softly.
            s, e = p[i] + a * back, p[i] + b * back
            radius = back * math.tan(half)
            c = p[i] + (a + b) / np.hypot(*(a + b)) * radius / math.sin(half)
            t = math.pi - 2 * half
            x, y = (s - c) / radius, a * -1
            arc = c + radius * (x * np.cos(u * t) + y * np.sin(u * t))
            arc[-1] = e
            mark.append(sum(map(len, out)) + 20)
            out.append(arc)
        out.append(p[-1:])
        q = np.concatenate(out)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        at = np.arange(0, s[-1], STEP)
        return np.stack([np.interp(at, s, q[:, 0]), np.interp(at, s, q[:, 1])], 1), s[mark]

    def where(self, t: float) -> tuple[int, float]:
        f = np.interp(t % self.length, self.when, np.arange(len(self.when)))
        i = min(int(f), len(self.path) - 2)
        return i, f - i

    def at(self, t: float):
        """(eye, right, up, look) at t seconds."""
        i, u = self.where(t)
        get = lambda a: a[i] * (1 - u) + a[i + 1] * u       # noqa: E731
        x, z = get(self.path)
        # An aircraft is never still: a breath of movement on everything.
        shake = [math.sin(t * a + b) * .6 + math.sin(t * a * 2.17 + b * 3) * .4 for a, b in ((.83, self.seed), (1.07, self.seed * 1.3), (.71, self.seed * .7))]
        head, down, lean = get(self.head) + shake[0] * .0045, get(self.down) + shake[1] * .0045, get(self.lean) + shake[2] * .007
        look = np.array([math.sin(head) * math.cos(down), -math.sin(down), math.cos(head) * math.cos(down)])
        right = np.array([-math.cos(head), 0, math.sin(head)])
        up = np.cross(right, look)
        c, s = math.cos(lean), math.sin(lean)
        return np.array([x, get(self.high), z]), right * c + up * s, up * c - right * s, look

    def lens(self, t: float) -> float:
        i, u = self.where(t)
        return float(self.wide[i] * (1 - u) + self.wide[i + 1] * u)

    def shot(self, t: float) -> str:
        i, _ = self.where(t)
        return self.shots[min(len(self.shots) - 1, max(0, int(np.searchsorted(self.starts, i * STEP, "right")) - 1))][0]
