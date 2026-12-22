"""Redstone: the three shards of the redstone.md mark, in rock that was scanned."""

import math

import bpy  # isort: skip -- brings the other one with it
from files import scanned
from materials import Material
from mathutils import Vector
from shapes import box, mesh, painted_wall, soften
from shoot import camera, lamp, room

BEHIND = ("wall", "ground")

# The corners of each shard in the units of the mark, with their depth towards
# the camera; the faces of the mark; the outline; a point behind that closes it.
BODY = (
    [
        (503, 271, -20),
        (818, 150, 30),
        (676, 458, 235),
        (282, 660, -30),
        (678, 548, 265),
        (566, 828, 185),
        (871, 410, 90),
        (765, 694, 150),
        (918, 285, -70),
        (632, 1052, 40),
    ],
    [(3, 2, 1, 0), (3, 5, 4, 2), (1, 2, 4), (1, 4, 7, 6), (1, 6, 8), (4, 5, 9, 7)],
    [0, 1, 8, 6, 7, 9, 5, 3],
    (640, 560, -300),
)
FOOT = (
    [
        (291, 707, -20),
        (527, 848, 135),
        (432, 965, 20),
        (566, 828, 95),
        (632, 1052, 10),
    ],
    [(0, 2, 1), (1, 2, 4), (1, 4, 3)],
    [0, 1, 3, 4, 2],
    (470, 880, -190),
)
WING = (
    [
        (935, 340, -20),
        (988, 594, 90),
        (842, 588, 70),
        (1065, 688, -20),
        (926, 742, 190),
        (668, 1052, 20),
        (968, 912, 30),
    ],
    [(0, 2, 1), (2, 4, 3, 1), (2, 5, 4), (4, 5, 6), (4, 6, 3)],
    [0, 1, 3, 6, 5, 2],
    (905, 740, -230),
)
# How deep the shards sit in the ground, and how far from the wall.
SUNK, AWAY = 0.32, 2.6


def rock(name, scan, scale, depth, dark, light, turn=0.0):
    """Scanned rock in two colors of our own, in the scan's light and shade."""
    material = Material(name)
    tone = material.scan(scanned(scan, "Color"), scale, turn)
    material.color(material.blend(material.span(tone, 0, 1, 0.2, 0.56), dark, light))
    material.rough(
        material.span(material.scan(scanned(scan, "Roughness"), scale, turn), 0.55, 1.0)
    )
    return material.displace(
        material.scan(scanned(scan, "Displacement"), scale, turn), depth
    )


def finer(thing, grain):
    """The same shape in faces of one size, small enough to be displaced."""
    fine = thing.modifiers.new("fine", "REMESH")
    fine.mode = "VOXEL"
    fine.voxel_size = grain
    fine.use_smooth_shade = True


def shards():
    stone = rock(
        "stone",
        "Rock029",
        0.52,
        0.075,
        (0.045, 0.004, 0.003),
        (0.60, 0.046, 0.009),
        0.5,
    )
    for corners, faces, rim, back in (BODY, FOOT, WING):
        closing = [
            (rim[i], rim[(i + 1) % len(rim)], len(corners)) for i in range(len(rim))
        ]
        points = [
            Vector(((674 - x) / 300, depth / 300, (1052 - y) / 300))
            for x, y, depth in (*corners, back)
        ]
        shard = soften(mesh("shard", points, [*faces, *closing], stone), 0.02, 2)
        finer(shard, 0.008)
        shard.rotation_euler = (0, 0, math.radians(-10))
        shard.location = (0, AWAY, -SUNK)


def ground():
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=900, y_subdivisions=600, size=1)
    field = bpy.context.object
    field.name = "ground"
    for point in field.data.vertices:
        x, y = point.co.x * 18, (point.co.y + 0.5) * 12 - 0.2
        swell = 0.16 * math.sin(0.9 * x + 0.7 * y) + 0.1 * math.sin(1.7 * x - 1.3 * y)
        point.co = (x, y, swell - 0.05 * max(0, y - AWAY))
    field.data.materials.append(
        rock(
            "ground", "Rock031", 0.2, 0.3, (0.012, 0.011, 0.011), (0.15, 0.13, 0.115)
        ).block
    )
    field.data.shade_smooth()


def window(at, to, wide, high):
    """Low sun through a window with one bar, falling from `at` on `to`."""
    lamp(at, to, (0.3, 0.3), 5600, (1.0, 0.86, 0.68))
    shade = Material("shade", Base_Color=(0, 0, 0), Roughness=1.0)
    middle = Vector(at).lerp(Vector(to), 0.45)
    far = 20
    tilt = (Vector(to) - Vector(at)).to_track_quat("Y", "Z").to_euler()
    tilt.rotate_axis("Y", math.radians(-14))
    for low, high_ in (
        ((-far, -far), (-wide, far)),
        ((wide, -far), (far, far)),
        ((-wide, -far), (wide, -high)),
        ((-wide, high), (wide, far)),
        ((-0.05, -high), (0.05, high)),
    ):
        board = box(
            "shade", (low[0], -0.02, low[1]), (high_[0], 0.02, high_[1]), shade, 0
        )
        board.location = middle
        board.rotation_euler = tilt
        board.visible_camera = False


def build():
    painted_wall((0.05, 0.046, 0.044), (0.13, 0.118, 0.108))
    ground()
    shards()
    window((10.5, 12.5, 7.0), (-0.75, 1.6, 1.35), 1.05, 1.2)
    lamp((-7, 6, 5), (0, AWAY, 1.2), (2.5, 5), 90, (0.62, 0.76, 1.0))
    lamp((-5, 0.8, 4.5), (0, AWAY, 1.4), (1, 4), 160, (1.0, 0.62, 0.4))
    lamp((2.5, 5.5, 5.5), (3.5, 0, 1.2), (4, 2), 110, (0.72, 0.80, 1.0))
    room(0.07)
    camera((-0.1, AWAY, 1.25), 7, 5, 13.6, shift=(-0.2, 0.03), focus=0.4, blur=0.3)
