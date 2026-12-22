"""Turns the photographs of the desk (desk_render.py) into the pictures of the
site, and writes where its things lie to css/desk-places.css:

    uv run --no-project --with pillow python scripts/scenes/desk_pack.py <dir of renders>
"""

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SITE = Path(__file__).resolve().parents[2]
DESK = SITE / "assets/desk"
PLACES = SITE / "css/desk-places.css"

# What a picture may weigh, and how far its quality may drop for it.
HEAVIEST = 260_000
QUALITIES = range(88, 60, -4)

# What lies partly under a card: under which one, and on which side it looks out.
COVERED = {
    "evening": {"label": ("sleeve", "right"), "angel": ("sheet", "left")},
    "evening-tall": {"label": ("sleeve", "right")},
}

HEAD = """/* Written by scripts/scenes/desk_pack.py out of the scene itself, not by hand:
   where each thing of the desk lies in the frame of its photograph. */
"""


def photo(renders, view):
    picture = Image.open(renders / f"{view}.png").convert("RGB")
    for quality in QUALITIES:
        picture.save(DESK / f"{view}.webp", quality=quality, method=6)
        if (DESK / f"{view}.webp").stat().st_size <= HEAVIEST:
            break


def save_mask(alpha, name):
    mask = Image.new("RGBA", alpha.size)
    mask.putalpha(alpha)
    mask.save(DESK / f"{name}.webp", quality=80, method=6)


def corners(place, size):
    """The corners of a place in the pixels of a picture of the frame."""
    turn = math.radians(place["turn"])
    x, y = place["x"] * size[0], place["y"] * size[1]
    wide, high = place["wide"] * size[0] / 2, place["high"] * size[1] / 2
    return [
        (
            x + a * wide * math.cos(turn) - b * high * math.sin(turn),
            y + a * wide * math.sin(turn) + b * high * math.cos(turn),
        )
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def shaded(things, places):
    """All that the shadow of the tree falls on: the cassettes are the page's."""
    alpha = things.copy()
    draw = ImageDraw.Draw(alpha)
    for name, place in places.items():
        if name.startswith("tape"):
            draw.polygon(corners(place, alpha.size), fill=255)
    return alpha


def beside(under, over, frame, side):
    """What a card leaves in sight of the thing `under` it, on the `side` of the
    card's edge that is given: a polygon in shares of that thing."""
    size = (1000, 1000 / frame)
    first, second = (1, 2) if side == "right" else (0, 3)
    edge = [corners(over, size)[k] for k in (first, second)]
    turn = math.radians(under["turn"])
    wide, high = under["wide"] * size[0], under["high"] * size[1]

    def within(point):
        x, y = point[0] - under["x"] * size[0], point[1] - under["y"] * size[1]
        return (
            (x * math.cos(turn) + y * math.sin(turn)) / wide + 0.5,
            (y * math.cos(turn) - x * math.sin(turn)) / high + 0.5,
        )

    (ax, ay), (bx, by) = map(within, edge)
    top, bottom = ((ax + (bx - ax) * (y - ay) / (by - ay)) * 100 for y in (0, 1))
    far = 100 if side == "right" else 0
    return f"{top:.1f}% 0, {far}% 0, {far}% 100%, {bottom:.1f}% 100%"


def rules(scope, places, frame, covered):
    lines = [f"{scope} .tabletop {{ --frame: {frame:.4f}; }}"]
    for name, at in places.items():
        spot = "; ".join(
            f"--{key}: {at[side] * 100:.2f}%"
            for key, side in (("x", "x"), ("y", "y"), ("w", "wide"), ("h", "high"))
        )
        if name in covered:
            over, side = covered[name]
            spot += f"; --in-sight: {beside(at, places[over], frame, side)}"
        turn = f"{at['turn']:g}deg"
        lines.append(f'{scope} [data-at="{name}"] {{ {spot}; --turn: {turn}; }}')
    return "\n".join("    " + line for line in lines)


def cassette(renders):
    picture = Image.open(renders / "cassette.png").convert("RGB")
    case = corners(
        json.loads((renders / "cassette.json").read_text())["case"], picture.size
    )
    picture.crop((*map(round, case[0]), *map(round, case[2]))).save(
        DESK / "cassette.webp", quality=86, method=6
    )


def main(renders):
    DESK.mkdir(exist_ok=True)
    cassette(renders)
    wide, tall = [], []
    for scope, view in ((".desk", "evening"), (".dawn", "morning")):
        for name, sheet in ((view, wide), (f"{view}-tall", tall)):
            photo(renders, name)
            things, over = (
                Image.open(renders / f"{name}-{cut}.png").getchannel("A")
                for cut in ("things", "over")
            )
            save_mask(things, f"{name}-things")
            save_mask(over, f"{name}-over")
            places = json.loads((renders / f"{name}.json").read_text())
            if view == "evening":
                save_mask(shaded(things, places), f"{name}-shaded")
            frame = things.width / things.height
            sheet.append(rules(scope, places, frame, COVERED.get(name, {})))
    PLACES.write_text(
        HEAD
        + "\n@media (min-width: 768px) {\n"
        + "\n\n".join(wide)
        + "\n}\n\n@media (max-width: 767px) {\n"
        + "\n\n".join(tall)
        + "\n}\n",
        encoding="utf-8",
        newline="\n",
    )


main(Path(sys.argv[1]))
