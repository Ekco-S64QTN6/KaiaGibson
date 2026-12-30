"""The city, the board, the flight and the lettering. No graphics card needed.

    python3 -m unittest -q tests.test_city"""
import math
import random
import unittest

import numpy as np

from gibson import board, city, eggs, flight, sheets, source
from gibson.glyphs import STROKES


class TheCity(unittest.TestCase):
    def test_a_place_is_always_the_same(self):
        a, b = city.City(), city.City()
        a.around(3, 4)
        b.around(300, 4)
        b.around(-3, 5)
        self.assertTrue(np.array_equal(a.towers, b.towers))

    def test_no_tower_stands_in_an_avenue(self):
        c = city.City()
        c.around(1000, -700)
        for at in (c.towers[:, 0], c.towers[:, 1]):
            off = np.abs((at + 6) % 12 - 6)
            self.assertGreaterEqual((off - c.towers[:, 2]).min(), board.ROAD - 1e-3)

    def test_traffic_keeps_to_the_avenues(self):
        s = city.traffic(np.array([17.0, 2, -400]), 1234.5)
        self.assertGreater(len(s), 300)
        across = np.where(s[:, 6] == 0, s[:, 0], s[:, 1])
        self.assertLess(np.abs((across + 6) % 12 - 6).max(), board.ROAD)
        # one way on one side, the other way on the other
        z = s[s[:, 6] == 0]
        self.assertTrue((np.sign((z[:, 0] + 6) % 12 - 6) == np.sign(z[:, 2])).all())

    def test_traffic_moves_without_jumps(self):
        eye = np.array([0.0, 2, 0])
        a, b = city.traffic(eye, 50.0), city.traffic(eye, 50.02)
        key = lambda s: {(round(float(q[4]), 6), round(float(q[0] if q[6] == 0 else q[1]), 3), float(q[6])): float(q[1] if q[6] == 0 else q[0]) for q in s}  # noqa: E731
        a, b = key(a), key(b)
        both = a.keys() & b.keys()
        self.assertGreater(len(both), .95 * len(a))
        self.assertLess(max(abs(a[k] - b[k]) for k in both), .5)

    def test_what_is_behind_is_drawn_first(self):
        """Along any line of sight the order is right, checked by walking it."""
        c, rng = city.City(), random.Random(1)
        eye = np.array([.3, 2, .4])
        c.around(eye[0], eye[2])
        t = city.in_order(c.towers, eye)
        for _ in range(300):
            a = rng.uniform(0, 2 * math.pi)
            p = np.array([math.cos(a), math.sin(a)]) * np.arange(.5, 60, .05)[:, None] + eye[[0, 2]]
            hit = []
            near = t[np.abs((t[:, 0] - eye[0]) * math.sin(a) - (t[:, 1] - eye[2]) * math.cos(a)) < 1.2]
            for q in near:
                on = np.flatnonzero((np.abs(p - q[:2]) < q[2]).all(1))
                if len(on):
                    hit.append(on[0])
            self.assertEqual(hit, sorted(hit, reverse=True))


class TheBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.segs, cls.far = board.make()

    def test_every_version_fits_every_other(self):
        def edges(s):
            s = s[(s[:, 10] > 0) & (s[:, 13] == 0)]
            out = []
            for axis in (0, 1):
                for end in (-6, 6):
                    ends = np.concatenate([s[:, :2], s[:, 2:4]])
                    out.append(tuple(sorted(np.round(np.abs(ends[np.abs(ends[:, axis] - end) < 1e-4][:, 1 - axis]), 3))))
            return out
        all_ = [e for s in self.segs for e in edges(s)]
        self.assertGreater(len(all_[0]), 10)
        self.assertEqual(len(set(all_)), 1)

    def test_nothing_runs_under_a_tower(self):
        for s in self.segs:
            s = s[(s[:, 10] > 0) & (s[:, 13] == 0)]
            for t in np.linspace(.02, .98, 25):
                p = np.abs(s[:, :2] * (1 - t) + s[:, 2:4] * t)
                inside = np.zeros(len(s), bool)
                for x in board.LOTS:
                    for z in board.LOTS:
                        inside |= (np.abs(p[:, 0] - x) < board.HALF - .01) & (np.abs(p[:, 1] - z) < board.HALF - .01)
                self.assertFalse(inside.any())

    def test_the_two_hidden_chips_are_there(self):
        for v in (1, 2):
            amber = self.segs[v][(self.segs[v][:, 11] == board.AMBER) & (self.segs[v][:, 10] > 0)]
            self.assertEqual(len(amber), 2)


class TheFlight(unittest.TestCase):
    def test_it_never_touches_a_tower(self):
        """Every move, slits between two rows included, against the towers that are really there."""
        for seed in (1, 2, 3):
            f, c = flight.Flight(seed, minutes=20), city.City()
            for (x, z), y in zip(f.path[::4], f.high[::4]):
                c.around(x, z)
                q = c.towers[c.towers[:, 3] + .15 > y]
                if not len(q):
                    continue                            # above everything
                gap = np.hypot(np.maximum(np.abs(q[:, 0] - x) - q[:, 2], 0), np.maximum(np.abs(q[:, 1] - z) - q[:, 2], 0)).min()
                self.assertGreater(gap, .25)

    def test_it_is_flown_smoothly(self):
        for seed in (1, 2, 3):
            f = flight.Flight(seed, minutes=15)
            t = np.arange(0, f.length - 1, 1 / 30)
            at = [f.at(x) for x in t]
            eye, look = np.array([a[0] for a in at]), np.array([a[3] for a in at])
            turn = np.degrees(np.arccos(np.clip((look[1:] * look[:-1]).sum(1), -1, 1))) * 30
            speed = np.linalg.norm(np.diff(eye, axis=0), axis=1) * 30
            self.assertLess(turn.max(), 55)
            self.assertLess(np.abs(np.diff(speed)).max() * 30, 16)
            self.assertGreater(speed.min(), .4)
            lens = np.array([f.lens(x) for x in t])
            self.assertTrue(45 < lens.min() and lens.max() < 95)

    def test_it_never_stares_at_the_empty_sky(self):
        f = flight.Flight(4)
        up = np.array([f.at(t)[3][1] for t in np.arange(0, f.length, .2)])
        self.assertLess(np.degrees(np.arcsin(up.max())), 24)

    def test_every_move_is_used_and_leads_somewhere(self):
        self.assertEqual({m for a in flight.AFTER.values() for m in a} | {"street"}, set(flight.MOVES))
        self.assertEqual({m for s in range(4) for m, _ in flight.Flight(s).shots}, set(flight.MOVES))

    def test_a_shot_can_be_ordered(self):
        f = flight.Flight(5, moves=["street", "climb", "glide", "line", "dive", "low"])
        kinds = [m for i, (m, _) in enumerate(f.shots) if not i or f.shots[i - 1][0] != m]
        self.assertEqual(kinds, ["street", "climb", "glide", "line", "dive", "low"])

    def test_the_camera_is_square(self):
        eye, right, up, look = flight.Flight(5, minutes=3).at(33)
        m = np.array([right, up, -look])
        self.assertTrue(np.allclose(m @ m.T, np.eye(3), atol=1e-6))
        self.assertAlmostEqual(np.linalg.det(m), 1, places=6)


class TheWriting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.pages = source.Source(), sheets.make(3)

    def test_every_hidden_line_is_on_a_page(self):
        self.assertEqual(sorted(t for p in self.pages for t in p.eggs), sorted(t for t, _ in eggs.LINES))

    def test_there_is_a_letter_for_every_character(self):
        used = {c for t, _ in eggs.LINES for c in t} | {c for f in self.source.files[:60] for s in f.lines for c in s}
        self.assertEqual({c for c in used if c.isprintable()} - set(STROKES) - {" "}, set())

    def test_the_code_is_as_it_stands(self):
        """The line numbers beside a listing are the ones in the file."""
        f, a, b = self.source.excerpt(random.Random(1), 40)
        self.assertEqual(f.lines[a:b][0].isascii(), True)
        for line, name in f.functions():
            self.assertRegex(f.lines[line - 1], rf"\b{name}\b")

    def test_words_have_their_own_light(self):
        s = 'def wake(self):  # "early"'
        got = source.lights(s)
        self.assertEqual(len(got), len(s))
        self.assertEqual([got[0], got[4], got[17], got[-1]], [source.LIGHT[k] for k in ("key", "name", "comment", "comment")])
        self.assertLess(source.lights("still a docstring", True)[0], source.LIGHT["string"])

    def test_the_pages_are_full(self):
        for i, p in enumerate(self.pages):
            rows = np.array([(p.ink[y:y + 256] > 0).any() for y in range(0, sheets.H, 256)])
            self.assertTrue(rows[:-1].all(), i)
            self.assertGreater((p.ink > 100).mean(), .03, i)


if __name__ == "__main__":
    unittest.main()
