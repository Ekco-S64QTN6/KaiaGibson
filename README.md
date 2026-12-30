# KAIA // GIBSON

A flight through the City of Text, after the scene in *Hackers* (1995): glass towers written
over with code, standing on a circuit board, with the data running between them. A
screensaver for Kaia's desktop. Kaia is the persona of
[Kaiacord](https://github.com/Ekco-S64QTN6/Kaiacord).

![The city](docs/city.jpg)

What is written on the towers is real. The listings are Kaia's own source as it stands on
GitHub, with its paths and line numbers; the dumps are the bytes of those files at the
addresses they have; the logs are her commits, the diagrams her classes and what they can do.

![Her code on the glass](docs/glass.jpg)

## Run it

```bash
./kaia-gibson.py                   # in a window; any key ends it
./kaia-gibson.py --play            # over every monitor, as the screensaver: a camera for each
./kaia-gibson.py --mood alert      # in one light: kaia, blue or alert
./kaia-gibson.py --cameras 1       # how many flights side by side
./kaia-gibson.py --still city.png --at 90
./kaia-gibson.py --spoilers        # what is hidden in the city
./kaia-gibson.py --help            # the rest
```

It needs Python 3.12 or newer, numpy, Pillow, SDL3 and a graphics card with OpenGL 4.5;
`--clip` needs ffmpeg. Two monitors of 1920x1080 at 60 frames a second take an RTX 3060
about 6 ms a frame and 220 MB.

Kaia's code is looked for in `~/github/Kaiacord`. Where it isn't, the towers show this
program's own. `KAIA_GIBSON_CODE=~/some/project` puts any git project of yours on them.

## What to look for

The camera is flown like a film's, one long take made of moves: along the avenues, low over
the board, through the slits between two rows of towers, sideways along the glass, up past
the roofs, over them on a long lens, and down again. It banks into its turns and looks where
it is going before it gets there. A flight takes 40 minutes; then another begins.

The city has three lights: phosphor, blue, and now and then red. A new one comes as a wave.

![The light changes](docs/wave.jpg)

There are a few things in the city that nobody put in the code. They are small.

![Red](docs/alert.jpg)

## How it is made

| File | |
|:--|:--|
| `gibson/source.py` | the real code, its history and its shape, and how bright each word of it is |
| `gibson/sheets.py`, `glyphs.py` | the 24 pages of text, in an alphabet drawn as strokes |
| `gibson/board.py` | the circuit board: four squares that fit each other every way round |
| `gibson/city.py` | what stands where, and the traffic. The city has no end; everything follows from its place |
| `gibson/flight.py` | the camera: the moves, and how one runs into the next |
| `gibson/moods.py` | the three lights and when they change |
| `gibson/render.py`, `shaders/` | the drawing: glass sorted from far to near, reflections in the floor, glow |
| `gibson/gl.py` | the window and OpenGL, straight through ctypes |
| `tools/trailer.py` | the trailer: shots cut to the bars of a song, with a shutter and a lens |

```bash
python3 -m unittest -q tests.test_city     # the city, the board, the flight, the writing
python3 -m unittest -q tests.test_draw     # draws without a window; skipped where there is no graphics card
```

The tests fly an hour of it against the towers that are really there: the camera never comes
nearer to the glass than a sixth of a tower's width.
