"""The scenes of the main works: an object to a project, made of what the
project really does. Rendered with Blender, which the site does not need:

    node scripts/scenes/labels.mjs
    uv run --no-project --python 3.13 --with bpy==5.3.1 python scripts/scenes/render.py <out dir> <width> <samples> [name...]

Writes <name>.png, and <name>-alone.png with the object cut out.
"""

import importlib
import sys

import scans
import shoot

SCENES = ("customerai", "g3", "mosh", "balansear", "reed", "redstone", "trellis")


def main(out, width, samples, *names):
    scans.gather()
    for name in names or SCENES:
        scene = importlib.import_module(name)
        shoot.empty()
        scene.build()
        shoot.develop(f"{out}/{name}", int(width), int(samples), scene.BEHIND)


main(*sys.argv[1:])
