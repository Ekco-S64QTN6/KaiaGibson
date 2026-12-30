"""Draws on the graphics card, without a window. Skipped where there is none.

    python3 -m unittest -q tests.test_draw"""
import argparse
import unittest

import numpy as np

from gibson import app


class Drawing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.win, cls.show, cls.canvas = app.offscreen(argparse.Namespace(cameras=2, seed=3, mood=None, samples=4), 2, 480, 270)
        except (RuntimeError, OSError) as e:
            raise unittest.SkipTest(str(e))

    def picture(self, t):
        self.show.draw(t, self.canvas.id)
        self.win.gl.check("the test")
        return self.canvas.read().astype(float)

    def test_two_different_views_neither_black_nor_burnt_out(self):
        a = self.picture(30)
        left, right = a[:, :480], a[:, 480:]
        for side in (left, right):
            self.assertGreater(side.mean(), 12)
            self.assertLess(side.mean(), 110)
            self.assertLess((side.min(2) > 250).mean(), .02)
        self.assertGreater(np.abs(left - right).mean(), 10)

    def test_every_light_is_its_own(self):
        from gibson.moods import MOODS, Weather
        seen = {}
        for name in MOODS:
            self.show.weather = Weather(1, name)
            seen[name] = self.picture(20).mean((0, 1))
        (r, g, b), (r2, g2, b2), (r3, g3, b3) = (seen[k] for k in ("kaia", "blue", "alert"))
        self.assertTrue(.8 < g / b < 1.25 and r < g / 2, "phosphor")
        self.assertTrue(b2 > 1.4 * g2 > 1.4 * r2, "blue")
        self.assertTrue(r3 > 1.4 * g3 and r3 > 1.4 * b3, "red")

    def test_a_new_light_comes_as_a_wave(self):
        """Half way through a change both lights are in the picture; before and after, one."""
        from gibson.moods import CHANGE, Weather
        w = Weather(3)
        i = next(k for k, s in enumerate(w.spells) if s[1] == "alert")
        t0 = w.spells[i][0]
        self.show.weather, cam = w, self.show.cameras[0]
        cam.new(t0 - 60)
        red = lambda a: ((a[:, :480, 0] > a[:, :480, 2] * 1.3) & (a[:, :480].max(2) > 40)).mean()   # noqa: E731
        before, half, after = (red(self.picture(t0 + d)) for d in (-1, CHANGE * .38, CHANGE + 1))
        self.assertLess(before, .1)
        self.assertTrue(before + .05 < half < after, (before, half, after))
        self.assertGreater(after, .4)

    def test_a_new_flight_begins_in_the_dark(self):
        cam = app.Camera(3, 0)
        end = cam.t0 + cam.flight.length
        _, before, _ = cam.at(end - .2)
        _, after, _ = cam.at(end + .1)
        self.assertLess(before, .02)
        self.assertLess(after, .02)
        self.assertGreater(cam.at(end + 6)[1], .99)


if __name__ == "__main__":
    unittest.main()
