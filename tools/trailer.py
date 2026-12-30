#!/usr/bin/env python3
"""The trailer: one flight cut to music, a bar at a time.

    python3 tools/trailer.py --sheet sheet.png              three frames of every shot, to choose by
    python3 tools/trailer.py --music SONG --out trailer.mp4 the film, 4K at 60 a second

Every frame is light gathered while a shutter is open: the picture at several moments, added up.
In the close shots the lens is open too, so that what isn't at its distance goes soft.
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gibson import app, gl, glyphs                  # noqa: E402
from gibson.city import City                        # noqa: E402
from gibson.flight import Flight                    # noqa: E402
from gibson.moods import MOODS, ring                # noqa: E402
from gibson.render import Canvas, Renderer          # noqa: E402

BAR = 30.24 / 16                        # of the song: 127 beats a minute, four to a bar
DROP = 151.45                           # where in the song the drums come in
BEFORE, TAIL = 16, 4.4                  # bars before that; seconds after the last bar


class Shot:
    def __init__(self, bars, moves, seed, cue, light, rate=1.0, start=(0, 0), lens=1.0, open_=0.0, focus=(4.0, 4.0), looks=8, ring=None):
        """`cue`: (move, bars into the shot, seconds): that move begins there. `light`: one, or (from, to). `ring`: bars in at which a ring of light goes out.
        `open_`, `focus`: how wide the lens is, and how far off it is sharp at the beginning and at the end."""
        self.bars, self.light, self.rate, self.lens, self.open, self.focus, self.looks, self.ring = bars, light, rate, lens, open_, focus, looks, ring
        self.flight, self.city = Flight(seed, moves=moves.split(), start=start), City()
        name, at, more = cue
        i = next(k for k, (m, _) in enumerate(self.flight.shots) if m == name)
        self.t0 = float(np.interp(self.flight.starts[i], np.arange(len(self.flight.when)) * .1, self.flight.when)) + more - at * BAR * rate
        end = self.t0 + bars * BAR * rate
        if self.t0 < 0 or end > self.flight.length:
            raise SystemExit(f"{moves} (seed {seed}): wants {self.t0:.1f} to {end:.1f} of 0 to {self.flight.length:.1f}")


#    bars  moves                                  seed  cue                  light
SHOTS = [
    Shot(6, "climb climb glide line", 5, ("glide", 4.0, 0), "kaia", .72),
    Shot(4, "street glass glass", 5, ("glass", 0, 1.2), "kaia", .60, open_=.013, focus=(3.0, 5.2), looks=24),
    Shot(3, "low tilt low", 12, ("tilt", 0, -.6), "kaia", .75),
    Shot(11, "glide line dive low low street", 5, ("dive", 3.55, 0), "kaia", 1.12, ring=3),
    Shot(4, "street slit low", 5, ("slit", 0, -.4), "kaia", 1.0),
    Shot(4, "low low street low", 8, ("low", 0, 3.4), "kaia", 1.25),
    # The second part: colder.
    Shot(5, "street climb glide", 21, ("climb", 0, -1.6), "blue", 1.05, ring=0),
    Shot(3, "low glass glass", 21, ("glass", 0, 1.4), "blue", .70, open_=.012, focus=(3.6, 5.6), looks=24),
    Shot(4, "low low low low", 46, ("low", 0, 3.0), "blue", 1.3),
    Shot(4, "line dive low", 14, ("dive", .3, 0), ("blue", "alert"), 1.2, ring=1.75),
    # The third: it has noticed.
    Shot(2, "street slit street", 8, ("slit", 0, .2), "alert", 1.2),
    Shot(2, "low low low", 82, ("low", 0, 2.0), "alert", 1.45),
    Shot(2, "line dive low", 87, ("dive", .75, 0), "alert", 1.5),
    Shot(2, "ridge ridge street", 26, ("ridge", 0, 2.5), "alert", 1.6),
    # And up and out.
    Shot(8, "low climb climb climb", 30, ("climb", .8, 0), ("alert", "kaia"), .92, ring=1.55),
]
LENGTH = sum(s.bars for s in SHOTS) * BAR + TAIL


def which(t: float) -> tuple[Shot, float, bool]:
    """(shot, seconds into it, is it the last)."""
    at = 0.0
    for s in SHOTS:
        if t < at + s.bars * BAR:
            return s, t - at, s is SHOTS[-1]
        at += s.bars * BAR
    return SHOTS[-1], t - at + SHOTS[-1].bars * BAR, True


def lens_dots(n: int, turn: float) -> np.ndarray:
    """Points spread evenly over a disc."""
    k = np.arange(n) + .5
    r, a = np.sqrt(k / n), k * 2.399963 + turn
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def moments(s: Shot, u: float, clock: float, frame: float, looks: int):
    out, dots = [], lens_dots(looks, 0.7)
    order = np.argsort(np.random.default_rng(5).random(looks))          # when, and where on the lens, must not go together
    for i in range(looks):
        du = (i + .5) / looks * frame * .55                             # the shutter: a little more than half open
        t = min(s.t0 + (u + du) * s.rate, s.flight.length - .02)
        eye, right, up, look = s.flight.at(t)
        if s.open:
            x, y = dots[order[i]] * s.open
            pull = np.clip((u / (s.bars * BAR) - .15) / .5, 0, 1)
            aim = eye + look * (s.focus[0] + (s.focus[1] - s.focus[0]) * pull * pull * (3 - 2 * pull))
            eye = eye + right * x + up * y
            look = (aim - eye) / np.linalg.norm(aim - eye)
            right = np.cross(look, up)
            right /= np.linalg.norm(right)
            up = np.cross(right, look)
        wave = (0.0, 0.0, -9.0, 0.0)
        if s.ring is not None:
            e, _, _, ahead = s.flight.at(s.t0 + s.ring * BAR * s.rate)
            wave = (e[0] + ahead[0] * 9, e[2] + ahead[2] * 9, *ring((u + du - s.ring * BAR) * 1.35))
        out.append(((eye, right, up, look, s.flight.lens(t) * s.lens), clock + du, wave))
    return out


def light(s: Shot, u: float):
    a, b = (s.light, s.light) if isinstance(s.light, str) else s.light
    return np.array(MOODS[a]), np.array(MOODS[b])


def fade(t: float) -> float:
    """Out of the dark, a flash where the drums come in, and into the dark again."""
    end = LENGTH - TAIL
    f = min(1.0, t / 2.6) ** 1.5
    if (d := t - BEFORE * BAR) >= 0:
        f *= 1 + 2.4 * math.exp(-d * 7)
    return f * (1 - min(1.0, max(0.0, (t - end + 1.9) / 3.4))) ** 1.4


def title(w: int, h: int) -> np.ndarray:
    """The name, small, in the city's own letters."""
    unit = h / 1080 * 5
    text = "KAIA // GIBSON"
    a = np.zeros((h, w), np.uint8)
    glyphs.write(a, (w - glyphs.width(text, unit)) / 2, int(h / 2 - 4 * unit), text, unit, weight=.8)
    im = Image.fromarray(a)
    glow = sum(np.asarray(im.filter(ImageFilter.GaussianBlur(h / 1080 * r)), np.float32) * k for r, k in ((6, .9), (26, 1.1)))
    ink = np.asarray(im, np.float32)
    return ink[:, :, None] * np.array([.80, 1.0, .98]) + glow[:, :, None] * np.array([.10, .82, .84])


def studio(w: int, h: int, samples: int):
    gl.load(True, app.APP, app.TITLE)
    win = gl.Window(app.TITLE, 64, 64, gl.HIDDEN)
    return win, Renderer(win.gl, w, h, samples, 4, film=True), Canvas(win.gl, w, h)


def sheet(out: str, only=None, frames=4):
    w, h = 480, 270
    win, r, c = studio(w, h, 4)
    rows, at = [], 0.0
    for i, s in enumerate(SHOTS):
        span = s.bars * BAR
        if only is None or i in only:
            row = []
            for k in range(frames):
                u = span * (k + .5) / frames
                r.expose(s.city, moments(s, u, 40 + at + u, 1 / 60, 24 if s.open else 1), light(s, u), c.id)
                row.append(c.read().copy())
            rows.append(np.concatenate(row, 1))
        at += span
    if len(rows) > 5:
        rows += [np.zeros_like(rows[0])] * (len(rows) % 2)
        rows = [np.concatenate(rows[k:k + 2], 1) for k in range(0, len(rows), 2)]
    Image.fromarray(np.concatenate(rows)).save(out)


def film(a):
    w, h = a.size
    win, r, c = studio(w, h, 4)
    first, last = int(a.start * a.fps), int(min(LENGTH, a.start + a.seconds if a.seconds else LENGTH) * a.fps)
    sound = []
    if a.music:
        at = DROP - BEFORE * BAR + a.start
        n = (last - first) / a.fps
        sound = ["-ss", f"{at:.3f}", "-t", f"{n:.3f}", "-i", a.music]
    fades = f"afade=t=in:d={1.2 if a.start == 0 else .01},afade=t=out:st={max(0, LENGTH - a.start - 6.2):.2f}:d=6"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(a.fps), "-i", "-", *sound,
                           "-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv", *(["-c:a", "aac", "-b:a", "256k", "-af", fades, "-map", "0:v", "-map", "1:a"] if sound else []),
                           "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    name = title(w, h)
    for f in range(first, last):
        t = f / a.fps
        s, u, _ = which(t)
        r.expose(s.city, moments(s, u, 40 + t, 1 / a.fps, max(1, round(s.looks * a.looks))), light(s, u), c.id, fade(t))
        im = c.read()
        k = np.clip((t - (LENGTH - TAIL + .2)) / 1.2, 0, 1) * np.clip((LENGTH - .15 - t) / 1.0, 0, 1)
        if k > 0:
            im = np.clip(im + name * k, 0, 255).astype(np.uint8)
        ff.stdin.write(np.ascontiguousarray(im).data)
        if f % 300 == 0:
            print(f"{t:.0f} of {LENGTH:.0f} s", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    print(a.out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sheet", metavar="PNG")
    ap.add_argument("--only", type=lambda s: [int(k) for k in s.split(",")])
    ap.add_argument("--out", metavar="MP4")
    ap.add_argument("--music", metavar="SONG")
    ap.add_argument("--size", type=lambda s: tuple(int(k) for k in s.split("x")), default=(3840, 2160))
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--seconds", type=float, default=0)
    ap.add_argument("--looks", type=float, default=1, help="more or fewer moments to a frame")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()
    if a.sheet:
        sheet(a.sheet, a.only)
    if a.out:
        film(a)
