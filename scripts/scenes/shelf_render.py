"""Photographs the shelf (shelf.py) from the front:

    node scripts/scenes/labels.mjs
    uv run --no-project --python 3.13 --with bpy==5.3.1 --with fonttools --with brotli --with skia-pathops python scripts/scenes/shelf_render.py <out dir> <width> <samples> [view...]

`width` is that of the frame; the picture is as much larger as there is wall
around it. Writes <view>.png, <view>-<project>.png for each letter with it in its
color, as far round it as that color shines, and <view>.json with the places the
page lays its words and those letters on.
"""

import json
import sys

import bpy  # isort: skip -- brings the other one with it
import desk
import scans
import shelf
import shoot

LENS, AWAY, EYES = 85, 42, 2.6


def eye(frame, middle):
    """Level, and as high as a person sees a shelf; `frame` units of its front
    fill the picture."""
    aim = (0, shelf.DEEP, middle + EYES - 1.6)
    shoot.camera(aim, 0, 0, AWAY, (0, (1.6 - EYES) / frame[0]), blur=8, lens=LENS)
    lens = bpy.context.scene.camera.data
    lens.sensor_fit = "HORIZONTAL"
    lens.sensor_width = frame[0] * LENS / AWAY


def on_pixels(spot, size):
    """The place moved to the whole pixels a crop of it is made of."""
    for middle, side, count in zip(("x", "y"), ("wide", "high"), size):
        low = max(0, round((spot[middle] - spot[side] / 2) * count))
        high = min(count, round((spot[middle] + spot[side] / 2) * count))
        spot[middle], spot[side] = (low + high) / 2 / count, (high - low) / count


def develop(path, size):
    render = bpy.context.scene.render
    render.resolution_x, render.resolution_y = size
    render.filepath = path
    bpy.ops.render.render(write_still=True)


def crop(spot):
    render = bpy.context.scene.render
    render.use_border = render.use_crop_to_border = True
    render.border_min_x = spot["x"] - spot["wide"] / 2
    render.border_max_x = spot["x"] + spot["wide"] / 2
    render.border_min_y = 1 - spot["y"] - spot["high"] / 2
    render.border_max_y = 1 - spot["y"] + spot["high"] / 2


def photograph(out, view, width, samples):
    lay, frame, middle, around = shelf.VIEWS[view]
    shoot.empty()
    desk.places.clear()
    heading = lay()
    eye(frame, middle)
    places = shoot.written(desk.places, frame)
    size = width, round(width * frame[1] / frame[0])
    turned = {name: places[f"{name}-turned"] for name in heading.spots}
    for spot in turned.values():
        on_pixels(spot, size)
    with open(f"{out}/{view}.json", "w", encoding="utf-8") as file:
        json.dump({"frame": frame, "places": places}, file)

    shoot.engine(samples)
    lens = bpy.context.scene.camera.data
    # The shift is counted in widths of the picture.
    lens.sensor_width *= around[0]
    lens.shift_y /= around[0]
    develop(
        f"{out}/{view}.png",
        [round(side * more) for side, more in zip(size, around)],
    )
    lens.sensor_width /= around[0]
    lens.shift_y *= around[0]
    for name, spot in turned.items():
        heading.turn(name)
        crop(spot)
        develop(f"{out}/{view}-{name}.png", size)


def main(out, width, samples, *views):
    scans.gather()
    for view in views or shelf.VIEWS:
        photograph(out, view, int(width), int(samples))


main(*sys.argv[1:])
