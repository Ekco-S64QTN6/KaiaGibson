"""The sheets of text the towers are covered with: tall pages of listings, dumps, logs and plans.

All of it is real (source.py): code with its path, its line numbers and its colours; bytes at the
addresses they have; the commits with their hashes; classes with their methods. What is not is in
eggs.py.
"""
from __future__ import annotations

import random

import numpy as np

from . import eggs
from .glyphs import pitch, width, write
from .source import LIGHT, Source, lights

W, H, PAGES = 1024, 4096, 24
CELL, FINE = 16, 4                      # the map of blocks, and the map of how bright each letter is, are this much coarser
SMALL, MIDDLE, LARGE = 1.42, 2.1, 2.8   # sizes whose letters are 8, 12 and 16 wide, so that they fall on the fine map
STEP = {SMALL: 16, MIDDLE: 24, LARGE: 32}
L, R = 40, W - 40
FILM = "PERSONNEL FORECASTS ACCOUNTS ROUTINGS REPORTS RESEARCH BUDGETS OPERATIONS KINEMATICS COMPANY.STATUS EXPENDITURE GARBAGE LOCATIONS".split()


class Page:
    def __init__(self, rng: random.Random, source: Source):
        self.rng, self.source = rng, source
        self.ink = np.zeros((H, W), np.uint8)
        self.block = np.zeros((H // CELL, W // CELL), np.uint8)
        self.light = np.full((H // FINE, W // FINE), LIGHT["plain"], np.uint8)
        self.eggs: list[str] = []

    # What everything below is made with.
    def mark(self, x0, y0, x1, y1):
        """Give a block a number of its own: the shader lights whole blocks."""
        self.block[max(0, int(y0) // CELL):int(y1) // CELL + 1, max(0, int(x0) // CELL):int(x1) // CELL + 1] = self.rng.randrange(1, 255)

    def text(self, x: int, y: int, lines: list[str], bright: list[bytes] | int, unit: float, room: int):
        """Lines of text, and how bright: one number, or one for every letter."""
        step, w = STEP[unit], pitch(unit)
        lines = lines[:max(0, (H - 12 - y) // step)]
        if not lines:
            return y
        write(self.ink, x, y, lines, unit, step, room)
        if isinstance(bright, int):
            b = np.full((len(lines), room), bright, np.uint8)
        else:
            b = np.array([np.frombuffer(bytes(s[:room]).ljust(room, bytes([LIGHT["plain"]])), np.uint8) for s in bright[:len(lines)]])
        fine = b.repeat(step // FINE, 0).repeat(w // FINE, 1)
        a, c = y // FINE, x // FINE
        spot = self.light[a:a + fine.shape[0], c:c + fine.shape[1]]
        spot[:] = fine[:spot.shape[0], :spot.shape[1]]
        return y + len(lines) * step

    def box(self, x0, y0, x1, y1, t=2):
        x0, y0, x1, y1 = (int(a) for a in (x0, y0, x1, y1))
        for s in (np.s_[y0:y0 + t, x0:x1], np.s_[y1 - t:y1, x0:x1], np.s_[y0:y1, x0:x0 + t], np.s_[y0:y1, x1 - t:x1]):
            self.ink[s] = 255

    def arrow(self, x, y, size):
        for i in range(size):
            n = int((1 - abs(i / (size - 1) - .5) * 2) * size * .8) + 1
            self.ink[y + i, int(x):int(x) + n] = 255

    def top(self) -> int:
        return self.rng.randrange(2, 24) * FINE

    def gap(self, y: int, least=2, most=5) -> int:
        return (y + self.rng.randrange(least, most) * 16) // FINE * FINE

    # Columns. Each fills x0..x1 from the top of the page to its foot.
    def code(self, x0: int, x1: int, unit: float = SMALL):
        """A listing, as an editor shows it."""
        r, y, room = self.rng, self.top(), (x1 - x0) // pitch(unit)
        while y < H - 320:
            f, a, b = self.source.excerpt(r, r.randrange(24, 90) if unit == SMALL else r.randrange(14, 44))
            begin = y
            y = self.text(x0, y, [f.path], LIGHT["head"], unit, room) + 8
            y = self.text(x0, y, [f"{i + 1:4d}  {f.lines[i]}" for i in range(a, b)],
                          [bytes([LIGHT["gutter"]]) * 6 + lights(f.lines[i], f.quoted[i]) for i in range(a, b)], unit, room)
            self.mark(x0, begin, x1, y - 4)
            y = self.gap(y)

    def bytes(self, x0: int, x1: int):
        """A dump: address, bytes, and what they spell where there is room. Now and then the bits."""
        r, y, room = self.rng, self.top(), (x1 - x0) // pitch(SMALL)
        n = 16 if room >= 78 else 8 if room >= 33 else 4
        spell = room >= 12 + n * 4
        while y < H - 260:
            f, begin, count = r.choice(self.source.files), y, r.randrange(8, 40)
            at = r.randrange(0, max(1, len(f.raw) // n - count)) * n
            if room > 24 and r.random() < .5:
                y = self.text(x0, y, [f.path], LIGHT["head"], SMALL, room) + 4
            rows = [(i, f.raw[i:i + n]) for i in range(at, min(len(f.raw), at + count * n), n)]
            if r.random() < .22:
                each = max(1, (room - 10) // 9)
                rows = [(at + k * each, f.raw[at + k * each:at + k * each + each]) for k in range(count)]
                lines = [f"{i:08x}  " + " ".join(f"{b:08b}" for b in raw) for i, raw in rows if raw]
            else:
                lines = [f"{i:08x}  {' '.join(f'{b:02x}' for b in raw):{n * 3 - 1}}" + (f"  |{''.join(chr(b) if 32 <= b < 127 else '.' for b in raw)}|" if spell else "") for i, raw in rows]
            shades = [bytes([LIGHT["quiet"]]) * 10 + bytes([LIGHT["plain"]]) * (n * 3 - 1) + bytes([LIGHT["key"]]) * (room if spell else 0) for _ in lines]
            y = self.text(x0, y, lines, shades, SMALL, room)
            self.mark(x0, begin, x1, y - 4)
            y = self.gap(y, 1, 7)

    def index(self, x0: int, x1: int):
        """The functions of a file, with the lines they are on; or the last changes, by their hashes."""
        r, y, room = self.rng, self.top(), (x1 - x0) // pitch(SMALL)
        while y < H - 200:
            begin = y
            if self.source.log and r.random() < .35:
                at, n = r.randrange(len(self.source.log)), r.randrange(4, 14)
                lines = [f"{h} {day}"[:room] for h, day, _ in self.source.log[at:at + n]]
                shades = [bytes([LIGHT["key"]]) * 8 + bytes([LIGHT["quiet"]]) * room for _ in lines]
            else:
                f = r.choice(self.source.files)
                names = [(i, s) for i, s in f.functions() if len(s) <= room - 5]
                at = r.randrange(max(1, len(names) - 8))
                lines = [f"{i:4d} {s}" for i, s in names[at:at + r.randrange(4, 18)]]
                shades = [bytes([LIGHT["quiet"]]) * 5 + bytes([r.choice((168, 168, 200, 255))]) * room for _ in lines]
            if not lines:
                continue
            y = self.text(x0, y, lines, shades, SMALL, room)
            self.mark(x0, begin, x1, y - 4)
            y = self.gap(y, 1, 9)

    def changes(self, x0: int, x1: int):
        """The commit log."""
        r, y, room = self.rng, self.top(), (x1 - x0) // pitch(SMALL)
        log = self.source.log
        if not log:
            return self.code(x0, x1)
        while y < H - 260:
            at, n, begin = r.randrange(len(log)), r.randrange(8, 34), y
            rows = log[at:at + n]
            y = self.text(x0, y, [f"{h} {day} {s}" for h, day, s in rows],
                          [bytes([LIGHT["key"]]) * 9 + bytes([LIGHT["quiet"]]) * 11 + bytes([LIGHT["head"]]) * (s.find("]") + 1) + bytes([LIGHT["plain"]]) * room for _, _, s in rows], SMALL, room)
            self.mark(x0, begin, x1, y - 4)
            y = self.gap(y)

    def folders(self, x0: int, x1: int):
        """The film's directory: right-aligned names, an arrow after each. These are her modules, with one or two of the film's."""
        r, y, unit = self.rng, self.top() + 20, 3.3
        while y < H - 620:
            where = r.choice(sorted(self.source.folders))
            names = [s for s in self.source.folders[where] if width(s, 2.6) < x1 - x0 - 30]
            names = r.sample(names, min(len(names), r.randrange(6, 12)))
            for i in r.sample(range(len(names)), min(len(names), r.choice((0, 1, 1, 2)))):
                names[i] = r.choice([s for s in FILM if s not in names])
            begin = y
            for s in names:
                u = unit if width(s, unit) < x1 - x0 - 30 else 2.6
                write(self.ink, x1 - 26 - width(s, u), y, s, u, weight=1.25)
                self.arrow(x1 - 18, y + 4, 17)
                y += 38
            self.light[begin // FINE:y // FINE, x0 // FINE:x1 // FINE] = 235
            self.mark(x0, begin, x1, y - 38)
            y = self.gap(y, 1, 3)
            if r.random() < .8:                                 # then something smaller, so that no list follows a list
                begin, room = y, (x1 - x0) // pitch(SMALL)
                f = r.choice(self.source.files)
                lines = [f"{i:4d} {s}" for i, s in f.functions()][:r.randrange(10, 40)]
                y = self.text(x0, y, [f.path[-room:]] + lines, [bytes([LIGHT["head"]]) * room] + [bytes([LIGHT["quiet"]]) * 5 + bytes([LIGHT["plain"]]) * room for _ in lines], SMALL, room)
                self.mark(x0, begin, x1, y - 4)
            y = self.gap(y, 3, 9)

    def plan(self, x0: int, x1: int):
        """A class and what it can do, as boxes on a line."""
        r, y, step = self.rng, self.gap(20, 0, 9), 16
        files = self.source.with_classes
        if not files:
            return self.index(x0, x1)
        fits = (x1 - x0 - 44) // pitch(SMALL)
        while y < H - 460:
            name, methods = r.choice(r.choice(files).classes())
            methods = [m for m in methods if len(m) <= fits]
            if len(methods) < 3 or len(name) > fits + 2:
                continue
            at = r.randrange(max(1, len(methods) - 6))
            methods, begin, mids = methods[at:at + r.randrange(4, 15)], y, []
            self.box(x0, y, x0 + width(name, SMALL) + 16, y + step + 9)
            self.text(x0 + 8, y + 7, [name], LIGHT["head"], SMALL, len(name))
            y += step + 9 + 12
            while methods:
                k = min(len(methods), r.randrange(1, 4))
                some, methods = methods[:k], methods[k:]
                self.box(x0 + 24, y, x0 + 24 + max(width(s, SMALL) for s in some) + 16, y + k * step + 7)
                self.text(x0 + 32, y + 6, some, LIGHT["call"], SMALL, max(map(len, some)))
                mids.append(y + (k * step + 7) // 2)
                y += k * step + 7 + r.choice((8, 12, 20))
            self.ink[begin + step + 9:mids[-1] + 2, x0 + 8:x0 + 10] = 255
            for m in mids:
                self.ink[m:m + 2, x0 + 8:x0 + 24] = 255
            self.mark(x0, begin, x1, y)
            y = self.gap(y, 2, 8)

    def egg(self, text: str) -> bool:
        """One line of its own, in the ordinary lettering, in some gap."""
        w, h = width(text, SMALL) + 8, 17
        for _ in range(6000):
            x, y = self.rng.randrange(11, (W - 44 - w) // FINE) * FINE, self.rng.randrange(50, H // FINE - 50) * FINE
            if not self.ink[y - 6:y + h, x - 8:x + w].any():
                self.text(x, y, [text], LIGHT["key"], SMALL, len(text))
                self.eggs.append(text)
                return True
        return False


PLANS = (
    lambda p: p.code(L, R),
    lambda p: (p.folders(L, 372), p.index(400, 640), p.bytes(664, R)),
    lambda p: (p.code(L, 640), p.plan(676, R)),
    lambda p: (p.bytes(L, 676), p.index(716, R)),
    lambda p: p.code(L, R, MIDDLE),
    lambda p: (p.plan(L, 344), p.changes(376, R)),
    lambda p: (p.code(L, 500), p.code(532, R)),
    lambda p: (p.index(L, 240), p.code(264, 760), p.bytes(784, R)),
    lambda p: (p.bytes(L, 404), p.plan(436, 700), p.index(732, R)),
    lambda p: p.code(L, R, LARGE),
    lambda p: (p.changes(L, 660), p.folders(690, R)),
    lambda p: (p.index(L, 260), p.plan(290, 560), p.bytes(596, R)),
)


def make(seed: int = 1) -> list[Page]:
    rng, source = random.Random(seed), Source()
    pages = []
    for i in range(PAGES):
        p = Page(rng, source)
        PLANS[i % len(PLANS)](p)
        pages.append(p)
    lines = [t for t, _ in eggs.LINES]
    rng.shuffle(lines)
    for i, t in enumerate(lines):
        any(pages[(i * 5 + k) % PAGES].egg(t) for k in range(PAGES))
    return pages


