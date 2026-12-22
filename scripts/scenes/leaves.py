"""Draws the shadow of a tree outside the window, for the desk to have it sway in
the light: two layers of branches, the nearer one sharper.

    uv run --no-project --with pillow python scripts/scenes/leaves.py
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

DESK = Path(__file__).resolve().parents[2] / "assets/desk"
WIDE, HIGH, FINE = 1200, 800, 2


def leaf(draw, x, y, turn, size):
    side = [(t / 8, 0.23 * math.sin(math.pi * (t / 8) ** 0.8)) for t in range(9)]
    shape = side + [(a, -b) for a, b in reversed(side)]
    c, s = math.cos(turn), math.sin(turn)
    draw.polygon(
        [(x + size * (a * c - b * s), y + size * (a * s + b * c)) for a, b in shape],
        fill=255,
    )


def branch(draw, dice, start, length, size, bough=True):
    """A bough: twigs to either side in turn, and leaves along the twigs only.
    `start` is a point and the way it grows from there."""
    x, y, turn = start
    thick = 13 if bough else 5.2
    steps = max(5, int(length / (size * 0.62)))
    side = dice.choice((-1, 1))
    for k in range(steps):
        turn += dice.uniform(-0.1, 0.1)
        nx = x + length / steps * math.cos(turn)
        ny = y + length / steps * math.sin(turn)
        width = max(2, round(thick * (1 - 0.8 * k / steps)))
        draw.line((x, y, nx, ny), fill=255, width=width)
        x, y, side = nx, ny, -side
        if bough and k and k % 3 == 0:
            aside = turn + side * dice.uniform(0.5, 0.85)
            twig = size * dice.uniform(2.2, 3.6)
            branch(draw, dice, (x, y, aside), twig, size, False)
        elif not bough or k > steps * 0.6:
            aside = turn + side * dice.uniform(0.5, 0.95)
            leaf(draw, x, y, aside, size * dice.uniform(0.75, 1.1))
    leaf(draw, x, y, turn, size)


def layer(seed, starts, size, blur, strength):
    dice = random.Random(seed)
    ink = Image.new("L", (WIDE * FINE, HIGH * FINE), 0)
    draw = ImageDraw.Draw(ink)
    for x, y, turn, length in starts:
        start = (x * WIDE * FINE, y * HIGH * FINE, math.radians(turn))
        branch(draw, dice, start, length * WIDE * FINE, size)
    ink = ink.resize((WIDE, HIGH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
    shade = Image.new("RGBA", (WIDE, HIGH), (9, 3, 1, 0))
    shade.putalpha(ink.point(lambda v: round(v * strength)))
    return shade


NEAR = ((-0.03, 0.02, 24, 0.44), (0.43, -0.05, 76, 0.5))
FAR = (
    (0.2, -0.05, 52, 0.4),
    (0.97, -0.05, 118, 0.34),
    (-0.03, 0.62, -14, 0.24),
)
layer(4, NEAR, 84, 3.5, 0.6).save(DESK / "leaves-near.webp", quality=60)
layer(23, FAR, 112, 5.5, 0.42).save(DESK / "leaves-far.webp", quality=60)
