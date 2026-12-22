"""Photographs the desk (desk.py) from right above:

    node scripts/scenes/labels.mjs
    uv run --no-project --python 3.13 --with bpy==5.3.1 python scripts/scenes/desk_render.py <out dir> <width> <samples> [view...]

`width` is that of the frame; the picture is as much larger as there is table
around it. Writes <view>.png, <view>-things.png with all that stands on the
table cut out, <view>-over.png with what lies over the prints, and <view>.json
with the places the page lays its words and pictures on.
"""

import json
import sys

import bpy  # isort: skip -- brings the other one with it
import desk
import scans
import shoot

LENS, AWAY = 85, 22.7


def eye(frame):
    """Straight above, with `frame` units of the table filling the picture."""
    shoot.camera((0, 0.2, 0), 0, 0, AWAY, blur=8, lens=LENS)
    lens = bpy.context.scene.camera.data
    lens.sensor_fit = "HORIZONTAL"
    lens.sensor_width = frame[0] * LENS / (AWAY + 0.2)


def photograph(out, view, width, samples):
    lay, frame, around = desk.VIEWS[view]
    shoot.empty()
    desk.places.clear()
    desk.table()
    lay()
    eye(frame)
    with open(f"{out}/{view}.json", "w", encoding="utf-8") as file:
        json.dump(shoot.written(desk.places, frame), file)

    scene = bpy.context.scene
    render = scene.render
    scene.camera.data.sensor_width *= around[0]
    size = (
        round(width * around[0]),
        round(width * frame[1] / frame[0] * around[1]),
    )
    shoot.engine(samples)
    render.resolution_x, render.resolution_y = size
    render.filepath = f"{out}/{view}.png"
    bpy.ops.render.render(write_still=True)

    # The cut-outs are of the frame alone, and need no light.
    scene.camera.data.sensor_width /= around[0]
    render.resolution_x = round(width * 0.75)
    render.resolution_y = round(width * 0.75 * frame[1] / frame[0])
    shoot.cut_out(16)
    for thing in scene.objects:
        kind = thing.name.split(".")[0]
        thing.hide_render = kind in desk.TABLE or thing.type == "LIGHT"
    render.filepath = f"{out}/{view}-things.png"
    bpy.ops.render.render(write_still=True)
    for thing in scene.objects:
        thing.is_holdout = thing.name.split(".")[0] in desk.CARDS
    render.filepath = f"{out}/{view}-over.png"
    bpy.ops.render.render(write_still=True)


def main(out, width, samples, *views):
    scans.gather()
    for view in views or desk.VIEWS:
        photograph(out, view, int(width), int(samples))


main(*sys.argv[1:])
