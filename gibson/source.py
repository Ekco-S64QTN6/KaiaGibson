"""Where the writing on the towers comes from: real code, its real history and its real shape.

It is Kaia's own where it is here: what is on GitHub of ~/github/Kaiacord/utils (`git archive
origin/main`, so nothing that isn't public already), with its commit log. Elsewhere it is this
program's. KAIA_GIBSON_CODE names another git folder to use.
"""
from __future__ import annotations

import io
import os
import random
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERS = Path.home() / "github" / "Kaiacord"
KINDS = (".py", ".glsl", ".vert", ".frag", ".c", ".h", ".cpp", ".rs", ".go", ".js", ".ts", ".sh", ".java", ".rb", ".lua")
KEYWORDS = "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda " \
           "nonlocal not or pass raise return try while with yield fn func function let const var struct uniform void float vec2 vec3 vec4 int static"
TOKEN = re.compile(r"(?P<comment>#.*|//.*)|(?P<string>[rbfRBF]{0,2}(?:\"(?:[^\"\\]|\\.)*\"?|'(?:[^'\\]|\\.)*'?))|(?P<name>(?<=def )\w+|(?<=class )\w+)"
                   r"|(?P<key>\b(?:" + "|".join(KEYWORDS.split()) + r")\b)|(?P<at>^\s*@[\w.]+)|(?P<number>\b\d[\w.]*)|(?P<call>\b\w+(?=\())")
# How bright each kind of word is, of 255.
PLAIN = str.maketrans({**dict.fromkeys("\u2014\u2013\u2500\u2501\u2212\u2550", "-"), "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2192": ">", "\u00d7": "x", "\u2502": "|", "\u2022": "*",
                       "\u00b7": ".", "\u2026": "~"})
LIGHT = {"comment": 105, "string": 150, "name": 255, "key": 225, "at": 190, "number": 205, "call": 200, "plain": 168, "gutter": 70, "head": 255, "quiet": 120}


class File:
    def __init__(self, path: str, raw: bytes):
        self.path, self.raw = path, raw
        text = raw.decode("utf-8", "replace").replace("\t", "    ").translate(PLAIN)
        self.lines = (text if text.isascii() else re.sub(r"[^\x00-\x7f]", " ", text)).splitlines()
        self._quoted = None

    @property
    def quoted(self) -> list[bool]:
        """For each line: does it begin inside a triple-quoted string?"""
        if self._quoted is None:
            self._quoted, inside = [], ""
            for s in self.lines:
                self._quoted.append(bool(inside))
                for m in re.finditer(r'"""|\'\'\'', s):
                    inside = "" if inside == m[0] else inside or m[0]
        return self._quoted

    def starts(self) -> list[int]:
        """Good places to begin an excerpt: the top, and every function and class."""
        return [0] + [i for i, s in enumerate(self.lines) if re.match(r"\s*(async def|def|class|@|void |struct )", s)]

    def classes(self) -> list[tuple[str, list[str]]]:
        """(class, its methods), as written."""
        out: list[tuple[str, list[str]]] = []
        for s in self.lines:
            if m := re.match(r"class (\w+)", s):
                out.append((m[1], []))
            elif (m := re.match(r"    (?:async )?def (\w+)", s)) and out:
                out[-1][1].append(m[1])
            elif re.match(r"\S", s) and out and not s.startswith(("class", ")", "#", "@")):
                out.append(("", []))
        return [c for c in out if c[0] and len(c[1]) > 2]

    def functions(self) -> list[tuple[int, str]]:
        return [(i + 1, m[1]) for i, s in enumerate(self.lines) if (m := re.match(r"\s*(?:async )?(?:def|class|void|float|vec\d) (\w+)", s))]


def lights(text: str, quoted: bool = False) -> bytearray:
    """How bright each letter of a line of code is."""
    out = bytearray([LIGHT["plain"]]) * len(text)
    start = 0
    if quoted:
        start = min((i + 3 for q in ('"""', "'''") if (i := text.find(q)) >= 0), default=len(text))
        out[:start] = bytes([LIGHT["string"] - 25]) * start
    for m in TOKEN.finditer(text, start):
        out[m.start():m.end()] = bytes([LIGHT[m.lastgroup]]) * (m.end() - m.start())
    return out


class Source:
    def __init__(self):
        self.folder, self.files = self.read()
        self.log = self.history()
        self.with_classes = [f for f in self.files if f.classes()]
        self.folders: dict[str, list[str]] = {}
        for f in self.files:
            where, _, name = f.path.rpartition("/")
            stem = name.rsplit(".", 1)[0]
            if not stem.startswith("_"):
                self.folders.setdefault(where, []).append(stem.removeprefix("kaia_").replace("_", ".").upper())
        self.folders = {k: v for k, v in self.folders.items() if len(v) > 4} or {"": ["GARBAGE"] * 5}

    @staticmethod
    def git(folder: Path, *args: str) -> bytes:
        try:
            return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, timeout=10).stdout
        except (OSError, subprocess.TimeoutExpired):
            return b""

    def read(self) -> tuple[Path, list[File]]:
        named = os.environ.get("KAIA_GIBSON_CODE")
        for folder in ([Path(named).expanduser()] if named else []) + ([HERS] if not named else []) + [ROOT]:
            for at in ("origin/main", "HEAD"):
                tar = self.git(folder, "archive", "--format=tar", at, *(["utils", "Kaiacord.py"] if folder == HERS else []))
                if tar:
                    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
                        files = [File(m.name, t.extractfile(m).read()) for m in t if m.isfile() and m.name.endswith(KINDS) and not m.name.endswith("eggs.py")]
                    files = [f for f in files if len(f.lines) > 30]
                    if files:
                        return folder, files
        return ROOT, [File(str(p.relative_to(ROOT)), p.read_bytes()) for p in sorted((ROOT / "gibson").rglob("*")) if p.suffix in KINDS and p.name != "eggs.py"]

    def history(self) -> list[tuple[str, str, str]]:
        """(hash, day, what) of every commit, the newest first."""
        for at in ("origin/main", "HEAD"):
            out = self.git(self.folder, "log", "-n", "4000", "--no-merges", "--date=format:%Y-%m-%d", "--format=%h%x09%ad%x09%s", at).decode("utf-8", "replace")
            log = [tuple(s.split("\t", 2)) for s in out.splitlines() if s.isascii() and s.count("\t") >= 2]
            if len(log) > 20:
                return log
        return []

    def excerpt(self, rng: random.Random, most: int) -> tuple[File, int, int]:
        """A file, and the lines from a to b: from where something begins, as it stands."""
        f = rng.choice(self.files)
        a = rng.choice(f.starts())
        return f, a, min(len(f.lines), a + most)
