"""Turns rendered scenes into the pictures of the site, and prints the box of
each object for SETS in js/modules/scenes.js:

    uv run --no-project --with pillow python scripts/scenes/pack.py <dir of renders> <name...>
"""

import sys
from pathlib import Path

from packing import photo
from PIL import Image

WORKS = Path(__file__).resolve().parents[2] / "assets/works"

HEAVIEST = 320_000


def pack(renders, name):
    photo(renders / f"{name}.png", WORKS / f"{name}.webp", HEAVIEST)
    cut = Image.open(renders / f"{name}-alone.png").getchannel("A")
    mask = Image.new("RGBA", cut.size)
    mask.putalpha(cut)
    mask.save(WORKS / f"{name}-mask.webp", quality=90, method=6)
    left, top, right, bottom = cut.point(lambda alpha: 255 * (alpha > 40)).getbbox()
    width, height = cut.size
    print(
        name,
        [
            round(n, 3)
            for n in (left / width, top / height, right / width, bottom / height)
        ],
    )


for scene in sys.argv[2:]:
    pack(Path(sys.argv[1]), scene)
