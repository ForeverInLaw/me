"""Turns the photographs of the shelf (shelf_render.py) into the pictures of the
site, and writes where its things stand to css/shelf-places.css:

    uv run --no-project --with pillow python scripts/scenes/shelf_pack.py <dir of renders>
"""

import sys
from pathlib import Path

from packing import photo, read, spot, stylesheet

SITE = Path(__file__).resolve().parents[2]
SHELF = SITE / "assets/shelf"

HEAVIEST = 420_000
HEAVIEST_PAINT = 120_000

HEAD = """/* Written by scripts/scenes/shelf_pack.py out of the scene itself, not by hand:
   where each thing of the shelf stands in the frame of its photograph. */
"""


def rules(frame, places):
    lines = [f".shelf {{ --frame: {frame[0] / frame[1]:.4f}; }}"]
    lines += [
        f'.shelf [data-at="{name}"] {{ {spot(at)}; }}' for name, at in places.items()
    ]
    return "\n".join("    " + line for line in lines)


def pack(renders, view):
    photo(renders / f"{view}.png", SHELF / f"{view}.webp", HEAVIEST)
    photo(renders / f"{view}-paint.png", SHELF / f"{view}-paint.webp", HEAVIEST_PAINT)
    return rules(**read(renders, view))


def main(renders):
    SHELF.mkdir(exist_ok=True)
    stylesheet(
        SITE / "css/shelf-places.css",
        HEAD,
        [pack(renders, "shelf")],
        [pack(renders, "shelf-tall")],
    )


main(Path(sys.argv[1]))
