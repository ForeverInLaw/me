"""Turns rendered scenes into the pictures of the site, and prints the box of
each object for SETS in js/modules/scenes.js:

    uv run --no-project --with pillow python scripts/scenes/pack.py <dir of renders> <name...>
"""

import sys
from pathlib import Path

from PIL import Image

WORKS = Path(__file__).resolve().parents[2] / "assets/works"


# What a picture may weigh, and how far its quality may drop for it.
HEAVIEST = 320_000
QUALITIES = range(86, 60, -4)


def pack(renders, name):
    photo, picture = (
        WORKS / f"{name}.webp",
        Image.open(renders / f"{name}.png").convert("RGB"),
    )
    for quality in QUALITIES:
        picture.save(photo, quality=quality, method=6)
        if photo.stat().st_size <= HEAVIEST:
            break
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
