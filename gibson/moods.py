"""The three lights the city is seen in. Colours are how much light, not what a screen shows."""
from __future__ import annotations

import random

import numpy as np

NAMES = ("glass", "text", "edge", "trace", "pin", "base", "haze", "near", "away", "dart")
MOODS = {
    # Kaia's desktop: phosphor and amber.
    "kaia": ((.003, .40, .47), (.11, .92, 1.0), (.20, .95, 1.0), (.40, .31, 1.0), (.10, .52, .92), (.62, .95, .30), (.008, .080, .100),
             (.62, 1.0, .90), (1.0, .42, .13), (.25, 1.0, .95)),
    # The Gibson on a good day.
    "blue": ((.006, .19, .62), (.24, .72, 1.0), (.32, .78, 1.0), (.52, .25, 1.0), (.14, .46, 1.0), (.42, .78, 1.0), (.012, .045, .13),
             (.70, .92, 1.0), (.90, .28, 1.0), (.35, .85, 1.0)),
    # And when it has noticed you.
    "alert": ((.36, .070, .035), (1.0, .33, .13), (1.0, .42, .26), (.09, .27, 1.0), (.10, .52, 1.0), (1.0, .50, .14), (.085, .016, .012),
              (.30, .90, 1.0), (.30, .90, 1.0), (.30, .95, 1.0)),
}
CHANGE = 14.0                           # seconds from one to the next


class Weather:
    """Which light when: long spells of the first two, now and then a short one of the third."""

    def __init__(self, seed: int, fixed: str | None = None):
        rng = random.Random(seed * 31 + 5)
        self.spells, t, last = [], 0.0, "blue"
        for i in range(400):
            name = fixed or ("kaia" if last != "kaia" else "blue")
            if not fixed and i > 2 and i % 5 == 4:
                name = "alert"
            self.spells.append((t, name))
            t += rng.uniform(42, 60) if name == "alert" else rng.uniform(110, 190)
            last = name
        self.fixed = fixed

    def at(self, t: float) -> np.ndarray:
        i = max(0, int(np.searchsorted([s[0] for s in self.spells], t, "right")) - 1)
        now = np.array(MOODS[self.spells[i][1]])
        if not i:
            return now
        u = min(1.0, (t - self.spells[i][0]) / CHANGE)
        u = u * u * (3 - 2 * u)
        return np.array(MOODS[self.spells[i - 1][1]]) * (1 - u) + now * u
