"""The command line, and the ways to show it: over the desktop, in a window, as a picture or a clip."""
from __future__ import annotations

import argparse
import math
import os
import random
import signal
import subprocess
import sys
import time

import numpy as np

from . import eggs, gl
from .city import City
from .flight import Flight
from .moods import CHANGE, MOODS, Weather, ring
from .render import Canvas, Renderer

TITLE, APP = "KAIA // GIBSON", "kaia-gibson"
DARK = 2.2                              # seconds to fade in, and out again before a new flight
RIPPLE = 83.0                           # seconds between two rings of light over the ground


class Camera:
    """One flight after another."""

    def __init__(self, seed: int, number: int):
        self.seed, self.number, self.t0, self.city = seed, number, 0.0, City()
        self.new(0)

    def new(self, now: float):
        first = ("low", "glide", "glass")[self.number % 3] if now == 0 else "street"
        rng = random.Random(self.seed * 7 + self.number)
        self.flight = Flight(self.seed * 10 + self.number, first=first, start=(rng.randrange(-400, 400), rng.randrange(-400, 400)))
        self.t0 = now

    def at(self, now: float, change: float = 1e9):
        """(camera, fade, ring of light). `change`: how many seconds ago the light began to change."""
        t = now - self.t0
        if t > self.flight.length - .1:
            self.seed += 1
            self.new(now)
            t = 0.0
        fade = min(1.0, max(0.0, t) / DARK, max(0.0, (self.flight.length - .1 - t) / DARK))
        n = math.floor((t + 40) / RIPPLE)
        age = change if change < CHANGE else t + 40 - n * RIPPLE if n > 0 else 1e9
        wave = (0.0, 0.0, -9.0, 0.0)
        if age < CHANGE:
            eye, _, _, look = self.flight.at(max(0.0, t - age))
            wave = (eye[0] + look[0] * 9, eye[2] + look[2] * 9, *ring(age))
        return (*self.flight.at(t), self.flight.lens(t)), fade * fade * (3 - 2 * fade), wave


class Show:
    """The cameras, and where each one's picture goes: (x, y from the bottom, w, h)."""

    def __init__(self, g, panes, seed: int, mood: str | None, samples: int = 4):
        self.g, self.panes, self.weather = g, panes, Weather(seed, mood)
        self.cameras = [Camera(seed, i) for i in range(len(panes))]
        self.renderers = {}
        for _, _, w, h in panes:
            if (w, h) not in self.renderers:
                self.renderers[w, h] = Renderer(g, w, h, samples)

    def draw(self, now: float, to: int = 0):
        *mood, change = self.weather.at(now)
        for cam, (x, y, w, h) in zip(self.cameras, self.panes):
            view, fade, wave = cam.at(now, change)
            self.renderers[w, h].draw(cam.city, view, now, mood, to, x, y, wave, fade)


def layout(monitors) -> tuple[int, int, list]:
    """A window over all of them, and a pane for each."""
    x0, y0 = min(m[0] for m in monitors), min(m[1] for m in monitors)
    w, h = max(m[0] + m[2] for m in monitors) - x0, max(m[1] + m[3] for m in monitors) - y0
    return w, h, [(x - x0, h - (y - y0) - mh, mw, mh) for x, y, mw, mh in monitors]


def play(a) -> int:
    gl.load(False, APP if a.play else APP + "-window", TITLE)
    if a.play:
        monitors = gl.displays() or [(0, 0, 1920, 1080)]
        if a.cameras:
            monitors = monitors[:a.cameras]
        w, h, panes = layout(monitors)
        win = gl.Window(TITLE, w, h, gl.BORDERLESS)
        gl.SDL.SDL_HideCursor()
    else:
        n = a.cameras or 1
        w, h, panes = 960 * n, 540, [(960 * i, 0, 960, 540) for i in range(n)]
        win = gl.Window(TITLE, w, h, 0)
    show = Show(win.gl, panes, a.seed, a.mood, a.samples)
    going = [True]
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: going.clear())
    start = due = time.monotonic()
    while going:
        now = time.monotonic()
        for kind in win.events():
            if kind in (gl.QUIT, gl.CLOSED) or kind in (gl.KEY, gl.BUTTON, gl.WHEEL, gl.FINGER) and now - start > .5:
                going.clear()
        win.gl.BindFramebuffer(0x8D40, 0)
        win.gl.ClearColor(0, 0, 0, 1)
        win.gl.Viewport(0, 0, *win.size())
        win.gl.Clear(0x4000)
        show.draw(a.at + now - start)
        win.show()
        due += 1 / a.fps
        wait = due - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        elif wait < -.25:                               # the machine was busy: go on from now
            due = time.monotonic()
    gl.SDL.SDL_Quit()
    return 0


def offscreen(a, n: int, w: int = 1920, h: int = 1080):
    gl.load(True, APP, TITLE)
    win = gl.Window(TITLE, 64, 64, gl.HIDDEN)
    show = Show(win.gl, [(w * i, 0, w, h) for i in range(n)], a.seed, a.mood, a.samples)
    return win, show, Canvas(win.gl, w * n, h)


def still(a) -> int:
    from PIL import Image
    win, show, canvas = offscreen(a, a.cameras or 2)
    show.draw(a.at, canvas.id)
    win.gl.check("drawing")
    Image.fromarray(canvas.read()).save(a.still)
    print(a.still)
    return 0


def clip(a) -> int:
    win, show, canvas = offscreen(a, a.cameras or 2)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{canvas.w}x{canvas.h}", "-r", str(a.fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.clip], stdin=subprocess.PIPE)
    for i in range(int(a.seconds * a.fps)):
        show.draw(a.at + i / a.fps, canvas.id)
        ff.stdin.write(np.ascontiguousarray(canvas.read()).data)
    ff.stdin.close()
    code = ff.wait()
    print(a.clip if code == 0 else "ffmpeg failed")
    return code


def bench(a) -> int:
    """How long a frame takes: this program's own time, and the graphics card's."""
    import ctypes as C
    win, show, canvas = offscreen(a, a.cameras or 2)
    g, q = win.gl, win.gl.one(win.gl.GenQueries)
    cpu, card, got = [], [], C.c_uint64()
    for i in range(a.bench):
        t = time.perf_counter()
        g.BeginQuery(0x88BF, q)
        show.draw(a.at + i * 1.7, canvas.id)
        g.EndQuery(0x88BF)
        cpu.append(time.perf_counter() - t)
        g.GetQueryObjectui64v(q, 0x8866, C.byref(got))
        card.append(got.value / 1e9)
    cpu, card = np.array(cpu[5:]) * 1e3, np.array(card[5:]) * 1e3
    print(f"{canvas.w}x{canvas.h}, {len(cpu)} frames: program {np.median(cpu):.1f} ms (worst {cpu.max():.1f}), graphics card {np.median(card):.1f} ms (worst {card.max():.1f})")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog=APP, description="A flight through the City of Text, on Kaia's desktop.")
    ap.add_argument("--play", action="store_true", help="over the whole desktop, as the screensaver: any key ends it")
    ap.add_argument("--mood", choices=MOODS, default=os.environ.get("KAIA_GIBSON_MOOD") or None, help="keep to one light (they change by themselves)")
    ap.add_argument("--cameras", type=int, choices=(1, 2, 3), help="how many flights side by side (one a monitor)")
    ap.add_argument("--fps", type=float, default=float(os.environ.get("KAIA_GIBSON_FPS", 60)))
    ap.add_argument("--samples", type=int, choices=(1, 2, 4, 8), default=4, help="smoothing of edges (4)")
    ap.add_argument("--seed", type=int, help="the same flight again")
    ap.add_argument("--spoilers", action="store_true", help="what is hidden in the city")
    ap.add_argument("--still", metavar="PNG", help="save a picture instead")
    ap.add_argument("--clip", metavar="MP4", help="save a clip instead")
    ap.add_argument("--at", type=float, default=0, help="seconds in")
    ap.add_argument("--seconds", type=float, default=30, help="how long, for --clip")
    ap.add_argument("--bench", type=int, metavar="FRAMES", help="time that many frames")
    a = ap.parse_args(argv)
    if a.seed is None:
        a.seed = random.SystemRandom().randrange(1, 10 ** 6)
    if a.spoilers:
        for what, why in eggs.LINES + eggs.OTHERS:
            print(f"  {what:32} {why}")
        return 0
    return still(a) if a.still else clip(a) if a.clip else bench(a) if a.bench else play(a)
