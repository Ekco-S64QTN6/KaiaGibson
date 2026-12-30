"""The lettering on the towers: a wide, squared alphabet drawn as strokes, so there is no font to ship.

A letter is a few lines on a grid 4 across and 6 down, "xy xy xy;xy xy". Where a line turns a
square corner the corner is cut, which is what makes it look like 1995 looking at the future.
"""
from __future__ import annotations

import functools

import numpy as np
from PIL import Image, ImageDraw

STROKES = {
    "A": "06 00 40 46;03 43", "B": "00 40 43 03;00 06;43 46 06", "C": "40 00 06 46", "D": "00 40 46 06;00 06", "E": "40 00;00 06;06 46;03 33",
    "F": "40 00;00 06;03 33", "G": "40 00 06 46 43 23", "H": "00 06;40 46;03 43", "I": "20 26", "J": "40 46 06 04", "K": "00 06;03 13;13 40;13 46",
    "L": "00 06;06 46", "M": "06 00 40 46;20 23", "N": "06 00;00 46;46 40", "O": "00 40 46 06 00", "P": "06 00;00 40 43 03",
    "Q": "00 40 46 06 00;24 47", "R": "06 00;00 40 43 03;23 46", "S": "40 00 03 43 46 06", "T": "00 40;20 26", "U": "00 06 46 40",
    "V": "00 26;26 40", "W": "00 06 46 40;22 26", "X": "00 46;40 06", "Y": "00 23;40 23;23 26", "Z": "00 40;40 06;06 46",
    "0": "00 40 46 06 00;14 32", "1": "11 20;20 26", "2": "00 40 43 03 06;06 46", "3": "00 40 46 06;13 43", "4": "00 03 43;40 46",
    "5": "40 00;00 03;03 43 46 06", "6": "40 00 06 46 43 03", "7": "00 40;40 26", "8": "00 40 46 06 00;03 43", "9": "43 03 00 40 46 06",
    ".": "25 26", ",": "25 17", ":": "22 23;25 26", ";": "22 23;25 17", "-": "13 33", "_": "06 46", "=": "02 42;04 44", "+": "03 43;21 25",
    "/": "06 40", "\\": "00 46", "(": "30 21;21 25;25 36", ")": "10 21;21 25;25 16", "[": "30 10;10 16;16 36", "]": "10 30;30 36;36 16",
    "{": "30 20 26 36;13 23", "}": "10 20 26 16;23 33", "<": "31 03;03 35", ">": "11 43;43 15", "'": "20 21", '"': "10 11;30 31",
    "*": "21 25;12 34;32 14", "#": "10 16;30 36;02 42;04 44", "@": "46 06 00 40 44 24 22 42", "!": "20 24;25 26", "?": "00 40 43 23 24;25 26",
    "%": "06 40;00 01;45 46", "&": "46 01 20 31 04 06 26 44", "|": "20 26", "~": "03 12;12 34;34 43", "^": "12 20;20 32", "$": "40 00 03 43 46 06;20 26", "`": "10 21",
    "a": "02 42 46 06 04 44", "b": "00 06 46 42 02", "c": "42 02 06 46", "d": "40 46 06 02 42", "e": "46 06 02 42 44 04", "f": "40 20 26;02 42",
    "g": "45 05 02 42 47 07", "h": "00 06;02 42 46", "i": "12 22 26;20 20", "j": "22 32 37 07;30 30", "k": "00 06;42 04;14 46", "l": "10 20 26 36",
    "m": "06 02 42 46;22 26", "n": "06 02 42 46", "o": "02 42 46 06 02", "p": "07 02 42 45 05", "q": "47 42 02 05 45", "r": "06 02 42",
    "s": "42 02 04 44 46 06", "t": "10 16 36;02 32", "u": "02 06 46 42", "v": "02 26;26 42", "w": "02 06 46 42;23 26", "x": "02 46;42 06",
    "y": "02 05 45;42 47 07", "z": "02 42;42 06;06 46",
}
WIDE, ADVANCE = 4, 5.7


@functools.lru_cache(None)
def letter(ch: str, unit: float, weight: float) -> np.ndarray | None:
    """One letter as coverage 0..255, its box `ADVANCE` units wide and 8 high."""
    lines = STROKES.get(ch)
    if lines is None:
        return None
    k = 4                                                   # drawn large, then averaged down
    w, h = max(3, round(ADVANCE * unit)), max(4, round(8 * unit))
    im = Image.new("L", (w * k, h * k))
    d = ImageDraw.Draw(im)
    pen, u = max(1, round(weight * unit * k)), unit * k
    at = lambda p: ((p[0] + .8) * u, (p[1] + .8) * u)       # noqa: E731
    for line in lines.split(";"):
        pts = [np.array([int(c) for c in p], float) for p in line.split()]
        closed = len(pts) > 2 and (pts[0] == pts[-1]).all()
        out = []
        for i, p in enumerate(pts):
            before = pts[i - 1] if i else pts[-2] if closed else None
            after = pts[i + 1] if i + 1 < len(pts) else pts[1] if closed else None
            if before is None or after is None or abs(np.dot(before - p, after - p)) > 1e-6:
                out.append(p)
                continue
            a, b = before - p, after - p
            cut = min(.95, np.hypot(*a) / 2, np.hypot(*b) / 2)
            out += [p + a / np.hypot(*a) * cut, p + b / np.hypot(*b) * cut]
        if closed:
            out.append(out[0])
        d.line([at(p) for p in out], fill=255, width=pen, joint="curve")
        for p in (out[0], out[-1]):                         # square ends
            x, y = at(p)
            d.rectangle([x - pen / 2, y - pen / 2, x + pen / 2 - 1, y + pen / 2 - 1], fill=255)
    a = np.asarray(im, np.float32).reshape(h, k, w, k).mean((1, 3))
    return np.minimum(a * 1.15, 255).astype(np.uint8)


@functools.lru_cache(None)
def cases(unit: float, weight: float = .95) -> np.ndarray:
    """Every ASCII letter at that size, as a drawer of type: [code, row, column]."""
    size = (max(4, round(8 * unit)), max(3, round(ADVANCE * unit)))
    return np.stack([g if (g := letter(chr(c), unit, weight)) is not None else np.zeros(size, np.uint8) for c in range(128)])


def pitch(unit: float) -> int:
    return max(3, round(ADVANCE * unit))


def codes(lines: list[str], room: int) -> np.ndarray:
    """The lines as numbers, cut or filled up to `room`."""
    return np.frombuffer("".join(s[:room].ljust(room) for s in lines).encode("ascii", "replace"), np.uint8).reshape(len(lines), room) & 127


def write(page: np.ndarray, x: float, y: int, lines: str | list[str], unit: float, step: int | None = None, room: int | None = None, weight: float = .95):
    """Set lines of text on the page, the first one's top left corner at x, y. It overlays; it must fit."""
    lines = [lines] if isinstance(lines, str) else lines
    if not lines:
        return
    type_ = cases(unit, weight)
    _, h, w = type_.shape
    step = max(h, step or h)
    c = codes(lines, room or max(map(len, lines)))
    r, n = c.shape
    a = np.zeros((r, step, n, w), np.uint8)
    a[:, :h] = type_[c].transpose(0, 2, 1, 3)
    a = a.reshape(r * step, n * w)[:step * (r - 1) + h]
    x, y = int(round(x)), int(round(y))
    a = a[:page.shape[0] - y, :page.shape[1] - x]
    spot = page[y:y + a.shape[0], x:x + a.shape[1]]
    np.maximum(spot, a, out=spot)


def width(text: str, unit: float) -> int:
    return len(text) * pitch(unit)
