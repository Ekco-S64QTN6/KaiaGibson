"""What stands where. The city has no end: every tower, and every bit of traffic, comes from its place alone."""
from __future__ import annotations

import math

import numpy as np

from .board import HALF, KINDS, LOTS, T

REACH = 78.0                            # how far there is anything
TOWER, STREAK, DART = 0.0, 1.0, 2.0     # what an instance is
BEACON = 4.0                            # a tower's own mark: the roof that blinks


def noise(*k) -> np.ndarray:
    """0..1 from whole numbers, the same every time."""
    h = np.uint64(0x9E3779B97F4A7C15)
    for a in k:
        h = (h ^ (np.asarray(a).astype(np.int64).astype(np.uint64) + np.uint64(0x9E3779B97F4A7C15))) * np.uint64(0xBF58476D1CE4E5B9)
        h ^= h >> np.uint64(29)
    h = h * np.uint64(0x94D049BB133111EB)
    h ^= h >> np.uint64(32)
    return (h >> np.uint64(11)).astype(np.float64) / 2.0 ** 53


def smooth(x, z, size: float, seed: int) -> np.ndarray:
    """The same, but slowly changing from place to place."""
    x, z = np.asarray(x) / size, np.asarray(z) / size
    ix, iz = np.floor(x), np.floor(z)
    u, v = x - ix, z - iz
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b, c, d = (noise(ix + i, iz + j, seed) for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)))
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def heights(x, z, ix, iz) -> np.ndarray:
    """How tall the tower on a lot is; 0 for none."""
    n = noise(ix, iz, 1)
    h = 5.2 + 3.6 * smooth(x, z, 21, 2) + 1.5 * noise(ix, iz, 3)
    h = np.where(n < .07, 1.7 + 1.5 * noise(ix, iz, 4), h)          # a stump
    h = np.where(n > .965, h + 4.5, h)                              # one that stands out
    # Here and there the city opens up: lower, with room to see the board.
    open_ = np.clip((smooth(x, z, 37, 13) - .56) / .16, 0, 1)
    h = h * (1 - .42 * open_ * (n < .965))
    return np.where((n > .07) & (n < .115 + .43 * open_), 0, h)     # an empty lot


HIGHEST = 5.2 + 3.6 + 1.5 + 4.5


class City:
    """The towers around one place, kept until the camera is in another square."""

    def __init__(self):
        self.at = None
        self.towers = self.squares = np.zeros((0, 8), np.float32)

    def around(self, x: float, z: float):
        here = (math.floor(x / T + .5), math.floor(z / T + .5))
        if here == self.at:
            return
        self.at = here
        n = math.ceil(REACH / T) + 1
        tx, tz = (a.ravel() for a in np.meshgrid(np.arange(-n, n + 1) + here[0], np.arange(-n, n + 1) + here[1]))
        off = np.array([a * s for s in (-1, 1) for a in LOTS])
        ox, oz = (a.ravel() for a in np.meshgrid(off, off))
        X, Z = (tx[:, None] * T + ox).ravel(), (tz[:, None] * T + oz).ravel()
        ix, iz = np.round(X * 8).astype(np.int64), np.round(Z * 8).astype(np.int64)
        h = heights(X, Z, ix, iz)
        slim = np.where(noise(ix, iz, 5) < .12, .74, 1.0)
        kind = np.where(noise(ix, iz, 6) < .012, BEACON, TOWER)
        t = np.stack([X, Z, HALF * slim, h, noise(ix, iz, 7) * 977, smooth(X, Z, 33, 8) * .7 + noise(ix, iz, 9) * .3, np.zeros_like(X), kind], 1)
        self.towers = t[h > 0].astype(np.float32)
        kindof = np.floor(noise(tx, tz, 11) * KINDS)
        self.squares = np.stack([tx * T, tz * T, kindof, np.floor(noise(tx, tz, 12) * 8)], 1).astype(np.float32)

    def seen(self, eye, look, wide: float) -> np.ndarray:
        """The towers a camera can see. `wide`: the cosine half its view's corners make with `look`."""
        t = self.towers
        d = np.stack([t[:, 0] - eye[0], t[:, 3] / 2 - eye[1], t[:, 1] - eye[2]], 1)
        far = np.sqrt((d * d).sum(1))
        r = t[:, 3] / 2 + 1.2
        ahead = d @ look
        lat = np.sqrt(np.maximum(far * far - ahead * ahead, 0))
        tan = math.sqrt(1 / wide ** 2 - 1)
        return t[(np.hypot(d[:, 0], d[:, 2]) < REACH) & (ahead > -r) & (lat < ahead * tan + r / wide)]

    def squares_seen(self, eye, look, wide: float) -> np.ndarray:
        s = self.squares
        d = np.stack([s[:, 0] - eye[0], np.full(len(s), -eye[1]), s[:, 1] - eye[2]], 1)
        ahead, r = d @ look, T * .72
        lat = np.sqrt(np.maximum((d * d).sum(1) - ahead * ahead, 0))
        return s[(np.hypot(d[:, 0], d[:, 2]) < REACH) & (ahead > -r) & (lat < ahead * math.sqrt(1 / wide ** 2 - 1) + r / wide)]


# Traffic: straight up and down every avenue, those going one way on one side.
# (across, height, gap between them, speed, length, width)
AIR = ((1.02, .45, 11.0, 6.0, .9, .011), (.66, 1.5, 13.0, 8.5, 1.2, .011), (1.3, 2.7, 15.0, 7.0, 1.0, .012), (.8, 4.4, 19.0, 9.5, 1.5, .012),
       (.4, 10.6, 41.0, 12.0, 2.2, .014), (1.1, 13.4, 57.0, 10.0, 2.0, .014))
# On the board: fewer, faster, brighter, along the wide run of lines in the middle.
DARTS = ((.26, .035, 46.0, 13.0, 1.5, .03), (.39, .035, 61.0, 17.0, 2.1, .026))


TABLE = np.random.default_rng(1995).random(1 << 16)

# Every lane there is: off the middle, height, gap, speed, length, half width, kind, the way it runs, the avenue's axis, its number.
LANES = np.array([(off, high, gap, speed, length, half, kind, way, axis, li + 10 * axis + 100 * (way > 0) + 1000 * kind)
                  for kind, lanes in ((STREAK, AIR), (DART, DARTS)) for li, (off, high, gap, speed, length, half) in enumerate(lanes)
                  for way in (-1, 1) for axis in (0, 1)])


def dice(*k) -> np.ndarray:
    """noise(), but quick and good enough for traffic."""
    h = np.zeros((), np.int64)
    for a, m in zip(k, (73856093, 19349663, 83492791)):
        h = h ^ (np.asarray(a).astype(np.int64) * m)
    return TABLE[(h ^ (h >> 16)) & 0xFFFF]


def traffic(eye, now: float) -> np.ndarray:
    """Every streak within reach, as instances. Arrays are (lane, avenue, place in the lane)."""
    off, high, gap, speed, length, half, kind, way, axis, number = LANES.T[:, :, None]
    middle, along = np.where(axis == 0, eye[0], eye[2]), np.where(axis == 0, eye[2], eye[0])
    n = math.ceil(REACH / T)
    roads = np.arange(-n, n + 1) + np.floor(middle / T + .5)
    own = dice(roads, number + 7)                                   # each road's own clock, so that they don't march in step
    shift = own * gap * 7 + way * speed * (.85 + .3 * own) * now
    m = math.ceil(REACH / gap.min()) + 1
    k = np.floor((along - shift) / gap)[:, :, None] + np.arange(-m, m + 1)
    here = dice(k, roads[:, :, None], number[:, :, None])
    p = k * gap[:, :, None] + shift[:, :, None] + (here * 37 % 1) * gap[:, :, None] * .8
    across = roads * T + way * off * np.where(axis == 0, 1, -1)
    lane, road, _ = at = np.nonzero((np.abs(p - along[:, :, None]) < REACH) & (here < np.where(kind == STREAK, .74, .6)[:, :, None])
                                    & (np.abs(across - middle) < REACH)[:, :, None])
    a, p, h, q = across[lane, road], p[at], here[at], LANES[lane]
    down = q[:, 8] == 0
    return np.stack([np.where(down, a, p), np.where(down, p, a), q[:, 7] * q[:, 4] * (.6 + .8 * (h * 91 % 1)), q[:, 1] * np.where(q[:, 6] == STREAK, .9 + .2 * (h * 53 % 1), 1),
                     h * 977 % 1, q[:, 5], q[:, 8], q[:, 6]], 1).astype(np.float32)


def in_order(things: np.ndarray, eye) -> np.ndarray:
    """Farthest first. A line of sight crosses a grid of squares by ever more steps, so counting
    the steps, not measuring the distance, is what gets glass behind glass right."""
    key = np.abs(things[:, 0] - eye[0]) + np.abs(things[:, 1] - eye[2])
    return things[np.argsort(-key, kind="stable")]
