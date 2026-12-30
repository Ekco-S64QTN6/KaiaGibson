"""SDL3 and OpenGL through ctypes: a window or none, and only the calls this needs."""
from __future__ import annotations

import ctypes as C
import os

import numpy as np

SDL = None
VIDEO = 0x20
OPENGL, HIDDEN, BORDERLESS, RESIZABLE = 0x2, 0x8, 0x10, 0x20
QUIT, CLOSED, KEY, MOTION, BUTTON, WHEEL, FINGER = 0x100, 0x210, 0x300, 0x400, 0x401, 0x403, 0x700

# name: argument types (i int, u unsigned, f float, p pointer, z size or offset)
CALLS = {
    "glActiveTexture": "u", "glAttachShader": "uu", "glBindBuffer": "uu", "glBindBufferBase": "uuu", "glBindFramebuffer": "uu",
    "glBindRenderbuffer": "uu", "glBindTexture": "uu", "glBindVertexArray": "u", "glBlendEquation": "u", "glBlendFunc": "uu",
    "glBlitFramebuffer": "iiiiiiiiuu", "glBufferData": "uzpu", "glBufferSubData": "uzzp", "glCheckFramebufferStatus": "u", "glClear": "u",
    "glClearColor": "ffff", "glCompileShader": "u", "glCreateProgram": "", "glCreateShader": "u", "glDeleteShader": "u", "glDisable": "u",
    "glDepthMask": "u", "glDrawArrays": "uii", "glDrawArraysInstanced": "uiii", "glEnable": "u", "glFinish": "", "glFlush": "",
    "glFramebufferRenderbuffer": "uuuu", "glFramebufferTexture2D": "uuuui", "glGenBuffers": "ip", "glGenFramebuffers": "ip", "glGenQueries": "ip",
    "glGenRenderbuffers": "ip", "glGenTextures": "ip", "glGenVertexArrays": "ip", "glGenerateMipmap": "u", "glGetError": "",
    "glGetIntegerv": "up", "glGetProgramInfoLog": "uipp", "glGetProgramiv": "uup", "glGetShaderInfoLog": "uipp", "glGetShaderiv": "uup",
    "glGetString": "u", "glGetUniformLocation": "up", "glLinkProgram": "u", "glPixelStorei": "ui", "glReadPixels": "iiiiuup",
    "glRenderbufferStorageMultisample": "uiuii", "glShaderSource": "uipp", "glTexImage2D": "uiiiiiuup", "glTexParameterf": "uuf",
    "glTexParameteri": "uui", "glTexStorage3D": "uiuiii", "glTexSubImage3D": "uiiiiiiiuup", "glUniform1f": "if", "glUniform1i": "ii",
    "glUniform2f": "iff", "glUniform3f": "ifff", "glUniform4f": "iffff", "glUniformMatrix3fv": "iiup", "glUniformMatrix4fv": "iiup", "glUseProgram": "u",
    "glViewport": "iiii", "glBeginQuery": "uu", "glEndQuery": "u", "glGetQueryObjectui64v": "uup",
}
RETURNS = {"glCheckFramebufferStatus": C.c_uint, "glCreateProgram": C.c_uint, "glCreateShader": C.c_uint, "glGetError": C.c_uint,
           "glGetString": C.c_char_p, "glGetUniformLocation": C.c_int}
KINDS = {"i": C.c_int, "u": C.c_uint, "f": C.c_float, "p": C.c_void_p, "z": C.c_ssize_t}


class GL:
    """The calls in CALLS, without their "gl"."""

    def __init__(self):
        for name, args in CALLS.items():
            at = SDL.SDL_GL_GetProcAddress(name.encode())
            if not at:
                raise RuntimeError(f"this OpenGL has no {name}")
            setattr(self, name[2:], C.CFUNCTYPE(RETURNS.get(name), *(KINDS[a] for a in args))(at))

    def one(self, make) -> int:
        got = C.c_uint()
        make(1, C.byref(got))
        return got.value

    def check(self, where: str):
        err = self.GetError()
        if err:
            raise RuntimeError(f"OpenGL error 0x{err:04x} in {where}")


class Rect(C.Structure):
    _fields_ = [(n, C.c_int) for n in "xywh"]


def load(offscreen: bool, app_id: str, title: str):
    """Start SDL. Without a screen it draws on the graphics card all the same."""
    global SDL
    SDL = C.CDLL("libSDL3.so.0")
    for name, back, args in (
            ("SDL_Init", C.c_bool, [C.c_uint32]), ("SDL_Quit", None, []), ("SDL_GetError", C.c_char_p, []),
            ("SDL_SetHint", C.c_bool, [C.c_char_p, C.c_char_p]),
            ("SDL_CreateWindow", C.c_void_p, [C.c_char_p, C.c_int, C.c_int, C.c_uint64]), ("SDL_DestroyWindow", None, [C.c_void_p]),
            ("SDL_GL_SetAttribute", C.c_bool, [C.c_int, C.c_int]), ("SDL_GL_CreateContext", C.c_void_p, [C.c_void_p]),
            ("SDL_GL_GetProcAddress", C.c_void_p, [C.c_char_p]), ("SDL_GL_SwapWindow", C.c_bool, [C.c_void_p]),
            ("SDL_GL_SetSwapInterval", C.c_bool, [C.c_int]), ("SDL_PollEvent", C.c_bool, [C.c_void_p]), ("SDL_HideCursor", C.c_bool, []),
            ("SDL_GetDisplays", C.POINTER(C.c_uint32), [C.POINTER(C.c_int)]), ("SDL_GetDisplayBounds", C.c_bool, [C.c_uint32, C.POINTER(Rect)]),
            ("SDL_GetWindowSizeInPixels", C.c_bool, [C.c_void_p, C.POINTER(C.c_int), C.POINTER(C.c_int)])):
        f = getattr(SDL, name)
        f.restype, f.argtypes = back, args
    # A screensaver must not hold the desktop awake: SDL does that unless told.
    for k, v in (("SDL_VIDEO_ALLOW_SCREENSAVER", "1"), ("SDL_NO_SIGNAL_HANDLERS", "1"), ("SDL_APP_ID", app_id), ("SDL_APP_NAME", title)):
        SDL.SDL_SetHint(k.encode(), v.encode())
    if offscreen:
        SDL.SDL_SetHint(b"SDL_VIDEO_DRIVER", b"offscreen")
    elif os.environ.get("WAYLAND_DISPLAY"):
        SDL.SDL_SetHint(b"SDL_VIDEO_DRIVER", b"wayland,x11")
    if not SDL.SDL_Init(VIDEO):
        raise RuntimeError(f"SDL: {SDL.SDL_GetError().decode()}")


def displays() -> list[tuple[int, int, int, int]]:
    """Where the monitors are, left to right."""
    n, r, out = C.c_int(), Rect(), []
    ids = SDL.SDL_GetDisplays(C.byref(n))
    for i in range(n.value):
        if SDL.SDL_GetDisplayBounds(ids[i], C.byref(r)):
            out.append((r.x, r.y, r.w, r.h))
    return sorted(out)


class Window:
    def __init__(self, title: str, w: int, h: int, flags: int):
        for k, v in ((17, 4), (18, 5), (20, 1), (5, 1), (6, 0)):     # OpenGL 4.5 core, two buffers, no depth
            SDL.SDL_GL_SetAttribute(k, v)
        self.at = SDL.SDL_CreateWindow(title.encode(), w, h, OPENGL | flags)
        self.context = self.at and SDL.SDL_GL_CreateContext(self.at)
        if not self.context:
            raise RuntimeError(f"no OpenGL 4.5 window: {SDL.SDL_GetError().decode()}")
        SDL.SDL_GL_SetSwapInterval(0)
        self.event = (C.c_uint32 * 64)()
        self.gl = GL()

    def size(self) -> tuple[int, int]:
        w, h = C.c_int(), C.c_int()
        SDL.SDL_GetWindowSizeInPixels(self.at, C.byref(w), C.byref(h))
        return w.value, h.value

    def show(self):
        SDL.SDL_GL_SwapWindow(self.at)

    def events(self):
        while SDL.SDL_PollEvent(C.byref(self.event)):
            yield self.event[0]


def data(a: np.ndarray):
    return a.ctypes.data_as(C.c_void_p)


def program(gl: GL, name: str, vertex: str, fragment: str) -> int:
    prog = gl.CreateProgram()
    for kind, text in ((0x8B31, vertex), (0x8B30, fragment)):
        sh = gl.CreateShader(kind)
        src = C.c_char_p(text.encode())
        gl.ShaderSource(sh, 1, C.byref(src), None)
        gl.CompileShader(sh)
        ok = C.c_int()
        gl.GetShaderiv(sh, 0x8B81, C.byref(ok))
        if not ok.value:
            log = C.create_string_buffer(4000)
            gl.GetShaderInfoLog(sh, 4000, None, log)
            raise RuntimeError(f"{name}: {log.value.decode()}")
        gl.AttachShader(prog, sh)
        gl.DeleteShader(sh)
    gl.LinkProgram(prog)
    ok = C.c_int()
    gl.GetProgramiv(prog, 0x8B82, C.byref(ok))
    if not ok.value:
        log = C.create_string_buffer(4000)
        gl.GetProgramInfoLog(prog, 4000, None, log)
        raise RuntimeError(f"{name}: {log.value.decode()}")
    return prog
