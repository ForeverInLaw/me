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
HEAVIEST_LETTER = 40_000
TURNED, FACE = "-turned", "-face"

HEAD = """/* Written by scripts/scenes/shelf_pack.py out of the scene itself, not by hand:
   where each letter of the heading stands in the frame of its photograph, and
   the frame of it in its color, fetched once the page is near. */
"""


def edges(at):
    return at["x"] - at["wide"] / 2, at["x"] + at["wide"] / 2


def alone(name, places):
    """How much of the frame of a letter in its color to leave out on the left and
    on the right, so that none of the letters beside it is in it. What is seen of
    a letter's side is on the side of the middle of the picture."""
    own = places[f"{name}{FACE}"]
    left, right = edges(own)
    start, end = edges(places[f"{name}{TURNED}"])
    row = [
        edges(at)
        for key, at in places.items()
        if key.endswith(FACE)
        and at is not own
        and abs(at["y"] + at["high"] / 2 - own["y"] - own["high"] / 2) < 0.01
    ]
    before = max((far for _, far in row if far < own["x"]), default=start)
    after = min((near for near, _ in row if near > own["x"]), default=end)
    if left < 0.5:
        before = left
    if right > 0.5:
        after = right
    wide = end - start
    return (before - start) / wide, (end - after) / wide


def rules(view, frame, places):
    lines = [f".shelf {{ --frame: {frame[0] / frame[1]:.4f}; }}"]
    for name, at in places.items():
        if name.endswith(FACE):
            continue
        rule = spot(at)
        letter = name.removesuffix(TURNED)
        # a thing in the place of a letter has no color to take
        if name.endswith(TURNED) and f"{letter}{FACE}" in places:
            before, after = alone(letter, places)
            rule += f"; --alone: inset(0 {after:.1%} 0 {before:.1%})"
        lines.append(f'.shelf [data-at="{name}"] {{ {rule}; }}')
        if name.endswith(TURNED):
            picture = f"../assets/shelf/{view}-{name.removesuffix(TURNED)}.webp"
            lines.append(
                f'.shelf.is-near [data-at="{name}"] {{ background-image: url({picture}); }}'
            )
    return "\n".join("    " + line for line in lines)


def pack(renders, view):
    photo(renders / f"{view}.png", SHELF / f"{view}.webp", HEAVIEST)
    known = read(renders, view)
    for name in known["places"]:
        if name.endswith(TURNED):
            letter = f"{view}-{name.removesuffix(TURNED)}"
            photo(renders / f"{letter}.png", SHELF / f"{letter}.webp", HEAVIEST_LETTER)
    return rules(view, **known)


def main(renders):
    SHELF.mkdir(exist_ok=True)
    stylesheet(
        SITE / "css/shelf-places.css",
        HEAD,
        [pack(renders, "shelf")],
        [pack(renders, "shelf-tall")],
    )


main(Path(sys.argv[1]))
