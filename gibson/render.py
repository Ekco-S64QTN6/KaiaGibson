"""Draws the city: the sky, the city upside down in the floor, the board, the city, then the glow."""
from __future__ import annotations

import ctypes as C
import math
from pathlib import Path

import numpy as np

from . import board, city, moods, sheets
from .gl import GL, data, program

SHADERS = Path(__file__).resolve().parent / "shaders"
LEVELS = 6
SHINE = 40.0                            # how far things are seen in the floor
MORSE = "".join({"K": "-.- ", "A": ".- ", "I": ".. "}[c] for c in "KAIA") + "   "


def beat(t: float) -> float:
    """The roof light: her name, over and over."""
    marks = []
    for m in MORSE:
        marks += [0, 0] if m == " " else [1, 0] if m == "." else [1, 1, 1, 0]
    return float(marks[int(t / .22) % len(marks)])


class Program:
    def __init__(self, gl: GL, name: str, vertex: str, fragment: str):
        read = lambda n: (SHADERS / n).read_text()          # noqa: E731
        head = read("common.glsl")
        self.gl, self.id, self.where = gl, program(gl, name, head + read(vertex), head + read(fragment)), {}

    def __getitem__(self, name: str) -> int:
        if name not in self.where:
            self.where[name] = self.gl.GetUniformLocation(self.id, C.c_char_p(name.encode()))
        return self.where[name]

    def set(self, **values):
        for k, v in values.items():
            if isinstance(v, int):
                self.gl.Uniform1i(self[k], v)
            elif isinstance(v, float):
                self.gl.Uniform1f(self[k], v)
            else:
                (self.gl.Uniform2f, self.gl.Uniform3f, self.gl.Uniform4f)[len(v) - 2](self[k], *map(float, v))


class Renderer:
    def __init__(self, gl: GL, w: int, h: int, samples: int = 4, seed: int = 1, film: bool = False):
        """`film`: more exact colours and a place to add up pictures, for expose()."""
        self.gl, self.w, self.h, self.film = gl, w, h, film
        self.colour = 0x881A if film else 0x8C3A            # half floats; or 11 bits, half the size and as good to look at
        gl.BindVertexArray(gl.one(gl.GenVertexArrays))      # everything is read from buffers; GL wants one anyway
        self.things = Program(gl, "things", "things.vert", "things.frag")
        self.traces = Program(gl, "traces", "trace.vert", "trace.frag")
        self.feet = Program(gl, "feet", "foot.vert", "foot.frag")
        self.sky = Program(gl, "sky", "full.vert", "sky.frag")
        self.down = Program(gl, "down", "full.vert", "down.frag")
        self.up = Program(gl, "up", "full.vert", "up.frag")
        self.last = Program(gl, "last", "full.vert", "last.frag")
        self.add = Program(gl, "add", "full.vert", "add.frag")
        self.buffers = [gl.one(gl.GenBuffers) for _ in range(3)]
        self.uniforms, self.common = gl.one(gl.GenBuffers), np.zeros(108, np.float32)
        segs, self.far = board.make()
        self.stride = segs.shape[1]
        self.fill(1, segs)
        self.pages(seed)
        self.targets(samples)
        gl.check("setting up")

    def fill(self, slot: int, a: np.ndarray):
        gl = self.gl
        a = np.ascontiguousarray(a, np.float32)
        gl.BindBuffer(0x90D2, self.buffers[slot])
        gl.BufferData(0x90D2, a.nbytes, data(a), 0x88E0)
        gl.BindBufferBase(0x90D2, slot, self.buffers[slot])

    def pages(self, seed: int):
        gl = self.gl
        self.sheets = pages = sheets.make(seed)
        gl.PixelStorei(0x0CF5, 1)
        # The letters; which block each belongs to; how bright each is.
        self.ink, self.block, self.light = (gl.one(gl.GenTextures) for _ in range(3))
        for tex, a, levels, small in ((self.ink, [p.ink for p in pages], 11, 0x2703), (self.block, [p.block for p in pages], 1, 0x2600), (self.light, [p.light for p in pages], 9, 0x2703)):
            a = np.stack(a)
            n, h, w = a.shape
            a = np.ascontiguousarray(a)
            gl.BindTexture(0x8C1A, tex)
            gl.TexStorage3D(0x8C1A, levels, 0x8229, w, h, n)
            gl.TexSubImage3D(0x8C1A, 0, 0, 0, 0, w, h, n, 0x1903, 0x1401, data(a))
            gl.TexParameteri(0x8C1A, 0x2801, small)
            gl.TexParameteri(0x8C1A, 0x2800, 0x2601 if levels > 1 else 0x2600)
            gl.TexParameteri(0x8C1A, 0x2802, 0x812F)
            gl.TexParameteri(0x8C1A, 0x2803, 0x2901)
            if levels > 1:
                gl.GenerateMipmap(0x8C1A)
                gl.TexParameterf(0x8C1A, 0x84FE, 8.0)       # seen at a slant, still text

    def targets(self, samples: int):
        gl = self.gl
        self.drawn = gl.one(gl.GenFramebuffers)
        rb = gl.one(gl.GenRenderbuffers)
        gl.BindRenderbuffer(0x8D41, rb)
        gl.RenderbufferStorageMultisample(0x8D41, samples, self.colour, self.w, self.h)
        gl.BindFramebuffer(0x8D40, self.drawn)
        gl.FramebufferRenderbuffer(0x8D40, 0x8CE0, 0x8D41, rb)
        self.levels = []
        w, h = self.w, self.h
        for i in range(LEVELS + 1 + self.film):
            if i == LEVELS + 1:
                w, h = self.w, self.h
            tex, fb = gl.one(gl.GenTextures), gl.one(gl.GenFramebuffers)
            gl.BindTexture(0x0DE1, tex)
            gl.TexImage2D(0x0DE1, 0, self.colour, w, h, 0, 0x1907, 0x1406, None)
            for k, v in ((0x2801, 0x2601), (0x2800, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)):
                gl.TexParameteri(0x0DE1, k, v)
            gl.BindFramebuffer(0x8D40, fb)
            gl.FramebufferTexture2D(0x8D40, 0x8CE0, 0x0DE1, tex, 0)
            if gl.CheckFramebufferStatus(0x8D40) != 0x8CD5:
                raise RuntimeError("this graphics card can't draw in floating point")
            self.levels.append((tex, fb, w, h))
            w, h = max(1, w // 2), max(1, h // 2)

    def matrix(self, eye, right, up, look) -> np.ndarray:
        view = np.eye(4)
        view[0, :3], view[1, :3], view[2, :3] = right, up, -look
        view[:3, 3] = -view[:3, :3] @ eye
        n, f = .05, 200.0
        p = np.zeros((4, 4))
        p[0, 0], p[1, 1] = 1 / self.tan[0], 1 / self.tan[1]
        p[2, 2], p[2, 3], p[3, 2] = -(f + n) / (f - n), -2 * f * n / (f - n), -1
        return (p @ view).astype(np.float32)

    def draw(self, here: city.City, camera, now: float, mood, to: int, x: int, y: int, wave=(0, 0, 0, 0), fade: float = 1.0):
        """One camera's view (eye, right, up, look, degrees across), into framebuffer `to` with its lower left corner at x, y. `here`: the city around it. `mood`: the light, and the one that comes behind the wave."""
        self.scene(here, camera, now, mood, wave)
        self.resolve(self.levels[0][1])
        self.finish(to, x, y, now, fade)

    def expose(self, here: city.City, moments, mood, to: int, fade: float = 1.0):
        """One frame of film: the light of several moments, [(camera, now, wave)], added up while the shutter is open."""
        gl, n = self.gl, len(moments)
        once, sum_ = self.levels[LEVELS + 1], self.levels[0]
        gl.BindFramebuffer(0x8D40, sum_[1])
        gl.ClearColor(0, 0, 0, 1)
        gl.Clear(0x4000)
        for camera, now, wave in moments:
            self.scene(here, camera, now, mood, wave)
            self.resolve(once[1])
            gl.Enable(0x0BE2)
            gl.BlendFunc(1, 1)
            gl.BindFramebuffer(0x8D40, sum_[1])
            gl.UseProgram(self.add.id)
            self.add.set(uGain=1.0 / n)
            gl.ActiveTexture(0x84C0)
            gl.BindTexture(0x0DE1, once[0])
            gl.DrawArrays(4, 0, 3)
        self.finish(to, 0, 0, moments[0][1], fade)

    def scene(self, here: city.City, camera, now: float, mood, wave):
        gl, (eye, right, up, look, wide) = self.gl, camera
        self.tan = (math.tan(math.radians(wide) / 2), math.tan(math.radians(wide) / 2) * self.h / self.w)
        corner = 1 / math.sqrt(1 + self.tan[0] ** 2 + self.tan[1] ** 2)
        here.around(eye[0], eye[2])
        towers = here.seen(eye, look, corner)
        things = city.in_order(np.concatenate([towers, city.traffic(eye, now)]), eye)
        squares = here.squares_seen(eye, look, corner)
        away = np.hypot(squares[:, 0] - eye[0], squares[:, 1] - eye[2])
        squares = squares[np.argsort(away)]
        close = int((away < 34).sum())
        self.fill(0, things)
        self.fill(2, squares)
        u = self.common
        u[:16] = self.matrix(eye, right, up, look).T.ravel()
        u[16:24] = *eye, now % 36000, 2 * self.tan[1] / self.h, .021, city.REACH - 1.5, beat(now)
        u[24:28] = wave
        u[28:].reshape(20, 4)[:, :3] = np.concatenate(mood)
        gl.BindBuffer(0x8A11, self.uniforms)
        gl.BufferData(0x8A11, u.nbytes, data(u), 0x88E0)
        gl.BindBufferBase(0x8A11, 0, self.uniforms)

        def use(p: Program, **more):
            gl.UseProgram(p.id)
            p.set(**more)

        gl.BindFramebuffer(0x8D40, self.drawn)
        gl.Viewport(0, 0, self.w, self.h)
        gl.Disable(0x0BE2)
        gl.UseProgram(self.sky.id)
        self.sky.set(uTan=self.tan)
        basis = np.array([right, up, look], np.float32)
        self.gl_matrix3(self.sky["uLook"], basis)
        gl.DrawArrays(4, 0, 3)
        gl.Enable(0x0BE2)
        gl.BlendFunc(1, 0x0303)
        gl.ActiveTexture(0x84C2)
        gl.BindTexture(0x8C1A, self.light)
        gl.ActiveTexture(0x84C1)
        gl.BindTexture(0x8C1A, self.block)
        gl.ActiveTexture(0x84C0)
        gl.BindTexture(0x8C1A, self.ink)
        # The floor shows what is near; it is all in order, so that is the end of the list.
        n = int((np.abs(things[:, 0] - eye[0]) + np.abs(things[:, 1] - eye[2]) > SHINE).sum())
        use(self.things, uMirror=1.0, uFirst=n)
        gl.DrawArraysInstanced(4, 0, 60, len(things) - n)
        gl.BlendFunc(1, 1)
        use(self.feet)
        gl.DrawArraysInstanced(4, 0, 6, len(things))
        # The small things on the board only where they are more than a shimmer.
        use(self.traces, uCount=self.stride, uStride=self.stride)
        gl.DrawArraysInstanced(4, 0, 6, self.stride * close)
        if len(squares) > close:
            self.fill(2, squares[close:])
            use(self.traces, uCount=self.far, uStride=self.stride)
            gl.DrawArraysInstanced(4, 0, 6, self.far * (len(squares) - close))
        gl.BlendFunc(1, 0x0303)
        use(self.things, uMirror=0.0, uFirst=0)
        gl.DrawArraysInstanced(4, 0, 60, len(things))

    def gl_matrix3(self, where: int, m: np.ndarray):
        self.gl.UniformMatrix3fv(where, 1, 0, data(m))

    def resolve(self, to: int):
        gl = self.gl
        gl.BindFramebuffer(0x8CA8, self.drawn)
        gl.BindFramebuffer(0x8CA9, to)
        gl.BlitFramebuffer(0, 0, self.w, self.h, 0, 0, self.w, self.h, 0x4000, 0x2600)

    def finish(self, to, x, y, now, fade):
        gl = self.gl
        gl.Disable(0x0BE2)
        gl.UseProgram(self.down.id)
        for i in range(1, LEVELS + 1):
            _, fb, w, h = self.levels[i]
            gl.BindFramebuffer(0x8D40, fb)
            gl.Viewport(0, 0, w, h)
            gl.BindTexture(0x0DE1, self.levels[i - 1][0])
            self.down.set(uFirst=1.0 if i == 1 else 0.0)
            gl.DrawArrays(4, 0, 3)
        gl.Enable(0x0BE2)
        gl.BlendFunc(1, 1)
        gl.UseProgram(self.up.id)
        for i in range(LEVELS, 1, -1):
            _, fb, w, h = self.levels[i - 1]
            gl.BindFramebuffer(0x8D40, fb)
            gl.Viewport(0, 0, w, h)
            gl.BindTexture(0x0DE1, self.levels[i][0])
            self.up.set(uGain=.85)
            gl.DrawArrays(4, 0, 3)
        gl.Disable(0x0BE2)
        gl.BindFramebuffer(0x8D40, to)
        gl.Viewport(x, y, self.w, self.h)
        gl.UseProgram(self.last.id)
        gl.ActiveTexture(0x84C1)
        gl.BindTexture(0x0DE1, self.levels[1][0])
        gl.ActiveTexture(0x84C0)
        gl.BindTexture(0x0DE1, self.levels[0][0])
        self.last.set(uFade=float(fade), uNow=float(int(now * 60) % 64))
        gl.DrawArrays(4, 0, 3)


class Canvas:
    """Somewhere to draw that can be read back: for pictures and clips."""

    def __init__(self, gl: GL, w: int, h: int):
        self.gl, self.w, self.h = gl, w, h
        rb, self.id = gl.one(gl.GenRenderbuffers), gl.one(gl.GenFramebuffers)
        gl.BindRenderbuffer(0x8D41, rb)
        gl.RenderbufferStorageMultisample(0x8D41, 0, 0x8058, w, h)
        gl.BindFramebuffer(0x8D40, self.id)
        gl.FramebufferRenderbuffer(0x8D40, 0x8CE0, 0x8D41, rb)

    def read(self) -> np.ndarray:
        a = np.empty((self.h, self.w, 3), np.uint8)
        self.gl.BindFramebuffer(0x8CA8, self.id)
        self.gl.PixelStorei(0x0D05, 1)
        self.gl.ReadPixels(0, 0, self.w, self.h, 0x1907, 0x1401, data(a))
        return a[::-1]
