"""Reed, a support desk with a queue: take a number."""

import math
import random

from files import printed, scanned
from materials import Material, label, metal, plastic
from mathutils import Vector
from shapes import bezier, box, lathe, mesh, prism, screw, soften
from shoot import camera, lamp, room

BEHIND = ("tile", "grout")
TILE = (2.0, 0.98)
JOINT = 0.035

# The drum: its middle in (y, z), its radius and half its width.
MIDDLE, RADIUS, HALF = (1.42, 0.0), 1.12, 0.56
MOUTH = (2.74, -1.12)


def glazed():
    material = Material("glaze", IOR=1.52, Coat_Weight=0.6, Coat_Roughness=0.03)
    number, shift = material.each()
    tone = material.blend(number, (0.30, 0.140, 0.010), (0.40, 0.200, 0.018))
    material.color(
        material.blend(
            material.span(material.noise(1.6, 6, shift), 0, 0.55, 0.35, 0.8),
            tone,
            (0.19, 0.080, 0.006),
        )
    )
    material.rough(
        material.span(
            material.scan(
                scanned("SurfaceImperfections003", "Opacity"), 0.21, 0, shift
            ),
            0.10,
            0.5,
        )
    )
    return material.bump(material.noise(1.1, 2, shift), 0.035).bump(
        material.noise(14, 2, shift), 0.0012
    )


def wall():
    """Laid by hand, so that no two tiles catch the light alike."""
    hand = random.Random(4)
    wide, high = (TILE[0] - JOINT) / 2, (TILE[1] - JOINT) / 2
    first = box("tile", (-wide, -0.08, -high), (wide, 0, high), glazed(), 0.028)
    for row in range(-10, 11):
        for column in range(-12, 14):
            tile = first.copy()
            first.users_collection[0].objects.link(tile)
            tile.location = (
                (column + 0.5 * (row % 2)) * TILE[0],
                hand.gauss(0, 0.004),
                row * TILE[1],
            )
            tile.rotation_euler = (
                hand.gauss(0, 0.005),
                hand.gauss(0, 0.0015),
                hand.gauss(0, 0.004),
            )
    first.location.x = 90
    grout = Material("grout", Roughness=0.95)
    grout.color(
        grout.blend(grout.noise(9, 8), (0.13, 0.095, 0.05), (0.26, 0.2, 0.12))
    ).bump(grout.noise(60, 4), 0.01)
    mesh(
        "grout",
        [(-40, -0.022, -20), (40, -0.022, -20), (40, -0.022, 20), (-40, -0.022, 20)],
        [(0, 1, 2, 3)],
        grout,
        False,
    )


def on_drum(degrees, radius=RADIUS):
    turn = math.radians(degrees)
    return MIDDLE[0] + radius * math.cos(turn), MIDDLE[1] + radius * math.sin(turn)


def dispenser():
    red = plastic("red", (0.46, 0.017, 0.014), (0.52, 0.16, 0.12))
    steel, dark = (
        metal("steel"),
        Material("dark", Base_Color=(0.012, 0.008, 0.007), Roughness=0.8),
    )
    # where the lid meets the base: from the mouth back through the drum
    seam = bezier(MOUTH, (2.35, -0.86), (1.5, -0.35), on_drum(188), 30)
    front = bezier(
        (MOUTH[0] + 0.05, MOUTH[1] + 0.10), (2.66, -0.75), (2.58, -0.10), on_drum(20)
    )

    def opening(y):
        return max(0, (y - 2.2) / 0.54)

    lid = (
        front[:-1]
        + [on_drum(a) for a in range(20, 189, 4)]
        + [(y, z + 0.018 + 0.05 * opening(y)) for y, z in reversed(seam[1:-1])]
    )
    base = [(y, z - 0.012 - 0.02 * opening(y)) for y, z in seam] + [
        on_drum(a) for a in range(192, 281, 4)
    ]
    base += bezier(
        on_drum(284), (2.05, -1.16), (2.3, -1.26), (MOUTH[0] - 0.05, MOUTH[1] - 0.13)
    )[1:]
    prism("lid", lid, -HALF, HALF, red, edge=0.11, segments=10)
    prism("base", base, 0.012 - HALF, HALF - 0.012, red, edge=0.05, segments=6)
    prism(
        "roll",
        [on_drum(a, RADIUS - 0.16) for a in range(0, 360, 6)],
        0.1 - HALF,
        HALF - 0.1,
        dark,
        edge=0.02,
        segments=2,
    )
    grips(front, red)

    hub = [
        (0.86, -0.02),
        (0.86, 0.03),
        (0.852, 0.05),
        (0.835, 0.058),
        (0.775, 0.058),
        (0.76, 0.052),
        (0.752, 0.036),
        (0.745, 0.012),
        (0.73, 0.004),
        (0, 0.004),
    ]
    for side in (-1, 1):
        lathe("hub", hub, (side * HALF, *MIDDLE), (side, 0, 0), red, 128)
    radius, count = 0.70, 128
    rim = [
        (
            -HALF - 0.007,
            MIDDLE[0] + radius * math.cos(a),
            MIDDLE[1] + radius * math.sin(a),
        )
        for a in (2 * math.pi * k / count for k in range(count))
    ]
    sticker = mesh(
        "sticker", rim, [tuple(range(count))], label("sticker", "reed-disc"), False
    )
    layer = sticker.data.uv_layers.new()
    for loop in sticker.data.loops:
        at = sticker.data.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = (
            0.5 - (at.y - MIDDLE[0]) / radius / 2,
            0.5 + (at.z - MIDDLE[1]) / radius / 2,
        )

    box("plate", (-0.74, 0, -1.0), (0.74, 0.07, 1.0), steel, 0.025)
    box("arm", (-0.4, 0.05, -0.42), (0.4, 0.5, 0.42), steel, 0.03)
    for i, (x, z) in enumerate(
        ((-0.62, -0.82), (-0.62, 0.82), (0.62, -0.82), (0.62, 0.82))
    ):
        screw((x, 0.068, z), (0, 1, 0), steel, dark, turn=0.6 + 1.1 * i)


def grips(front, material):
    """The ribs a thumb holds the lid down by, and the arrow over them."""

    def lying(step, half, thick):
        """A bar across the lid at a step of its outline."""
        y, z = front[step]
        along = (front[step + 1] - front[step - 1]).normalized()
        out = Vector((along.y, -along.x))
        return [
            Vector((y, z)) + along * a * thick + out * b
            for a, b in ((-1, -0.03), (1, -0.03), (1, half), (-1, half))
        ]

    for step in (3, 5, 7):
        soften(prism("rib", lying(step, 0.026, 0.022), -0.34, 0.34, material), 0.016, 4)
    y, z = front[13]
    along = (front[14] - front[12]).normalized()
    out = Vector((along.y, -along.x))
    arrow = [
        (-0.05, 0.2),
        (0.05, 0.2),
        (0.05, -0.02),
        (0.15, -0.02),
        (0, -0.2),
        (-0.15, -0.02),
        (-0.05, -0.02),
    ]
    points = [
        (x, *(Vector((y, z)) + along * up + out * lift))
        for lift in (-0.03, 0.02)
        for x, up in arrow
    ]
    count = len(arrow)
    faces = [tuple(range(count)), tuple(range(count, 2 * count))] + [
        (i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count)
    ]
    soften(mesh("arrow", points, faces, material), 0.012, 4)


def tickets():
    """Out of the mouth, over the lip and down, still curled from the roll."""
    paper = Material("ticket", Roughness=0.62)
    paper.color(paper.picture(printed("reed-tickets"))).bump(
        paper.scan(scanned("Paper001", "Displacement"), 1.1), 0.0012
    )
    each, half, rows, columns = 1.26, 0.45, 90, 12
    step = 2.62 / rows
    at, heading, points = (
        Vector((MOUTH[0] - 0.62, MOUTH[1] + 0.375)),
        math.radians(-31),
        [],
    )
    for row in range(rows + 1):
        out = row * step
        fall = max(0, row / rows - 0.45)
        for column in range(columns + 1):
            side = column / columns * 2 - 1
            bow = 0.022 * (1 - side * side) * min(1, max(0, row / rows - 0.4) * 3)
            points.append((side * half + 0.03 * fall, at.x + bow, at.y))
        curl = 0 if out < 0.66 else -2.3 if out < 1.08 else 0.10 if out < 1.75 else 0.62
        heading += curl * step
        at = at + Vector((math.cos(heading), math.sin(heading))) * step
    wide = columns + 1
    faces = [
        (r * wide + c, r * wide + c + 1, (r + 1) * wide + c + 1, (r + 1) * wide + c)
        for r in range(rows)
        for c in range(columns)
    ]
    strip = mesh("tickets", points, faces, paper)
    layer = strip.data.uv_layers.new()
    for loop in strip.data.loops:
        row, column = divmod(loop.vertex_index, wide)
        layer.data[loop.index].uv = (
            1 - column / columns,
            (rows - row) * step / (2 * each),
        )
    strip.modifiers.new("thick", "SOLIDIFY").thickness = 0.006


def build():
    wall()
    dispenser()
    tickets()
    lamp((-1.5, 4.8, 5.0), (0.3, 0.6, -0.8), (2.4, 0.4), 640, (1.0, 0.90, 0.74))
    lamp((-9, 7.5, 1.5), (0, 1, -0.3), (1.6, 4.0), 120, (0.80, 0.89, 1.0))
    lamp((5.2, 3.0, 2.2), (0.3, 1.3, -0.2), (0.7, 3.5), 80, (1.0, 0.80, 0.55))
    lamp((7.4, 10.5, 2.6), (0, 2.4, 0.3), (0.22, 5.5), 40, (1.0, 0.95, 0.88))
    room(0.05)
    camera((0.0, 1.4, -0.86), -34, 5, 18.2, shift=(-0.19, 0), focus=1.0)
