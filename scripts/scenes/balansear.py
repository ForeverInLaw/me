"""Balansear answers with a server that is alive: a set of points on a railway,
the way to a dead one closed, and the train on its way to a healthy one."""

import math
import random

import bmesh
import numpy as np
from files import printed
from materials import Material, metal, plastic
from mathutils import Vector
from shapes import (
    bezier,
    box,
    face,
    lathe,
    painted_wall,
    prism,
    scatter,
    sweep,
    tube,
    turned,
)
from shoot import camera, lamp, room
from train import GAUGE, RAIL, corrugated, couple, wagon

# The track lies too low to meet the name, so it stays with the ground.
BEHIND = ("wall", "ballast", "rail", "sleeper", "chair", "base", "arm", "weight")
# The top of the sleepers: everything on the track stands on it.
BED = 0.02
POINTS = Vector((1.35, 4.75, BED))
RED, GREEN = (1.0, 0.035, 0.015), (0.03, 1.0, 0.28)


def at(right, out, up=BED):
    return Vector((-right, out, up))


def ways():
    """The middle of the track in, of the closed one and of the open one."""
    heading = (at(0.62, -0.42, 0)).normalized()
    into = [POINTS - heading * 8 * (1 - i / 40) for i in range(41)]
    shut = bezier(POINTS, POINTS + heading * 1.5, at(-0.25, 2.5), at(-0.2, 0.75), 60)
    clear = bezier(POINTS, POINTS + heading * 1.6, at(1.9, 3.15), at(6.5, 3.05), 90)
    return into, shut, clear


def aside(path, by, blade=0.0):
    """A path beside a path; a `blade` starts that much further in."""
    last, places, run = len(path) - 1, [], 0.0
    for i, place in enumerate(path):
        run += (place - path[max(i - 1, 0)]).length
        along = (path[min(i + 1, last)] - path[max(i - 1, 0)]).normalized()
        side = along.cross(Vector((0, 0, 1)))
        places.append(place + side * (by + blade * max(0, 1 - run / 1.3)))
    return places


def rail(path, rust, bright):
    foot, web, head = 0.072, 0.012, 0.034
    body = [
        (-foot, 0),
        (foot, 0),
        (foot, 0.012),
        (web, 0.03),
        (web, 0.078),
        (head, 0.088),
        (head, RAIL - 0.01),
        (-head, RAIL - 0.01),
        (-head, 0.088),
        (-web, 0.078),
        (-web, 0.03),
        (-foot, 0.012),
    ]
    sweep("rail", path, body, rust)
    sweep(
        "rail",
        path,
        [
            (-head, RAIL - 0.012),
            (head, RAIL - 0.012),
            (head * 0.94, RAIL),
            (-head * 0.94, RAIL),
        ],
        bright,
    )


def sleepers(paths):
    """Timbers under the track; long ones where two tracks share them."""
    timber = Material("timber")
    timber.color(
        timber.blend(
            timber.noise(4, 8, timber.each()[1], (0.3, 3, 3)),
            (0.022, 0.017, 0.015),
            (0.10, 0.075, 0.058),
        )
    )
    timber.rough(0.85).bump(timber.noise(9, 6, stretch=(0.15, 2, 2)), 0.03)
    iron = metal("chair", (0.16, 0.10, 0.07), 0.5, 0.8)
    hand = random.Random(2)
    into, shut, clear = paths

    def lay(place, along, long):
        turn = math.atan2(along.x, -along.y)
        plank = box(
            "sleeper",
            (-long / 2, -0.085, -0.11),
            (long / 2, 0.085, 0),
            timber,
            0.012,
            2,
        )
        plank.location, plank.rotation_euler = (
            place,
            (0, hand.gauss(0, 0.006), turn + hand.gauss(0, 0.012)),
        )

    def steps(path, gap=0.29):
        left = 0.0
        for one, two in zip(path, path[1:]):
            left -= (two - one).length
            if left <= 0:
                left += gap
                yield one, (two - one).normalized()

    for place, along in steps(into):
        lay(place, along, 1.05)
    for place, along in steps(shut):
        near = min(clear, key=lambda p: (p - place).length)
        space = (near - place).length
        if space < 0.75:
            lay((place + near) / 2, along, 1.05 + space)
        else:
            lay(place, along, 1.05)
    for place, along in steps(clear):
        if min((p - place).length for p in shut) >= 0.75:
            lay(place, along, 1.05)
    for path in paths:
        for place, along in steps(path):
            for side in (-1, 1):
                spot = place + along.cross(Vector((0, 0, 1))) * side * GAUGE / 2
                chair = box(
                    "chair", (-0.12, -0.05, 0), (0.12, 0.05, 0.016), iron, 0.004, 2
                )
                chair.location, chair.rotation_euler = (
                    spot,
                    (0, 0, math.atan2(along.x, -along.y)),
                )


def ballast(paths):
    """Broken stone, heaped along the tracks and thin between them."""
    rng = np.random.default_rng(3)
    count = 60000
    x, y = rng.uniform(-6.5, 6.5, count), rng.uniform(0.0, 9.0, count)
    track = np.array([(p.x, p.y) for path in paths for p in path])
    near = np.full(count, 9.0)
    for px, py in track:
        near = np.minimum(near, np.hypot(x - px, y - py))
    heap = np.clip((1.05 - near) / 0.5, 0, 1)
    keep = rng.uniform(size=count) < 0.75 + 0.25 * heap
    x, y, heap = x[keep], y[keep], heap[keep]
    size = rng.uniform(0.035, 0.075, len(x)) * (0.75 + 0.35 * heap)
    z = -0.16 + 0.10 * heap + rng.uniform(-0.05, 0.035, len(x))
    stone = Material("ballast", Roughness=0.9)
    shade = stone.blend(stone.piece(), (0.055, 0.062, 0.078), (0.25, 0.25, 0.26))
    stone.color(
        stone.blend(
            stone.span(stone.noise(1.1, 4), 0, 0.6, 0.4, 0.75),
            shade,
            (0.12, 0.075, 0.05),
        )
    ).bump(stone.noise(38, 4), 0.012)
    shapes = [pebble(rng) for _ in range(9)]
    scatter(
        "ballast",
        shapes,
        np.stack([x, y, z], axis=1),
        turned(rng, len(x)),
        size,
        stone,
        False,
    )
    box("ballast", (-30, -1, -0.4), (30, 16, -0.17), stone, 0.0)


def pebble(rng):
    """A chip with flat faces: a ball cut by a few planes."""
    shape = bmesh.new()
    bmesh.ops.create_icosphere(shape, subdivisions=2, radius=1)
    points = np.array([v.co for v in shape.verts])
    faces = [tuple(v.index for v in f.verts) for f in shape.faces]
    shape.free()
    for _ in range(14):
        way = rng.normal(size=3)
        way /= np.linalg.norm(way)
        over = points @ way - rng.uniform(0.4, 0.75)
        points = points - np.outer(np.maximum(over, 0), way)
    return points * rng.uniform(0.7, 1.25, 3), faces


# ── the signals ──


def signal(place, lit, print_, coat, dark):
    """Stands at (right, out) and is so tall."""
    right, out, tall = place
    foot = at(right, out, -0.12)
    lathe(
        "post",
        [
            (0.13, 0),
            (0.13, 0.05),
            (0.06, 0.08),
            (0.042, 0.12),
            (0.042, tall),
            (0.055, tall + 0.01),
            (0, tall + 0.05),
        ],
        foot,
        (0, 0, 1),
        coat,
        32,
    )
    top = foot + Vector((0, 0.09, tall - 0.34))
    head = [(a, b) for a, b in capsule(0.36, 0.74)]
    prism(
        "head",
        [(top.x + a, top.z + b) for a, b in head],
        top.y - 0.03,
        top.y + 0.02,
        dark,
        "y",
        0.008,
        2,
    )
    prism(
        "case",
        [(top.x + a * 0.72, top.z + b * 0.8) for a, b in head],
        top.y - 0.16,
        top.y - 0.02,
        dark,
        "y",
        0.02,
        2,
    )
    for up, color in ((0.17, RED), (-0.17, GREEN)):
        on = color == lit
        glass = Material(
            "lens",
            Base_Color=tuple(c * (0.9 if on else 0.05) for c in color),
            Roughness=0.12,
            Coat_Weight=1.0,
            Emission_Strength=3.0 if on else 0.0,
        )
        glass.feed(color, glass.shader.inputs["Emission Color"])
        spot = (top.x, top.y + 0.02, top.z + up)
        lathe(
            "lens",
            [(0.088, 0), (0.085, 0.012), (0.06, 0.03), (0.03, 0.038), (0, 0.04)],
            spot,
            (0, 1, 0),
            glass,
            48,
        )
        lathe(
            "ring",
            [(0.088, 0), (0.088, 0.03), (0.105, 0.03), (0.105, 0)],
            spot,
            (0, 1, 0),
            dark,
            48,
        )
        hood = [
            (0.105 * math.cos(t), 0.105 * math.sin(t))
            for t in (math.radians(200 - 220 * k / 24) for k in range(25))
        ]
        hood += [
            (0.097 * math.cos(t), 0.097 * math.sin(t))
            for t in (math.radians(-20 + 220 * k / 24) for k in range(25))
        ]
        prism(
            "hood",
            [(spot[0] + a, spot[2] + b) for a, b in hood],
            spot[1],
            spot[1] + 0.2,
            dark,
            "y",
        )
    lamp(
        (top.x, top.y + 0.5, top.z + (0.17 if lit == RED else -0.17)),
        (top.x, top.y + 3, top.z - 1.6),
        (0.15, 0.15),
        14,
        lit,
    )
    plate = Material("plate", Roughness=0.35)
    plate.color(plate.picture(printed(print_)))
    wide, high, z = 1.10, 0.50, top.z - 0.70
    box(
        "back",
        (top.x - wide / 2, top.y - 0.05, z - high / 2),
        (top.x + wide / 2, top.y - 0.022, z + high / 2),
        dark,
        0.01,
        2,
    )
    face(
        "plate",
        [
            (top.x + wide / 2 - 0.01, top.y - 0.02, z - high / 2 + 0.01),
            (top.x - wide / 2 + 0.01, top.y - 0.02, z - high / 2 + 0.01),
            (top.x - wide / 2 + 0.01, top.y - 0.02, z + high / 2 - 0.01),
            (top.x + wide / 2 - 0.01, top.y - 0.02, z + high / 2 - 0.01),
        ],
        plate,
    )


def capsule(wide, high):
    turns = [math.radians(a) for a in range(0, 181, 12)]
    r = wide / 2
    return [(r * math.cos(t), high / 2 - r + r * math.sin(t)) for t in turns] + [
        (-r * math.cos(t), -high / 2 + r - r * math.sin(t)) for t in turns
    ]


def stop(path, iron):
    """Where the closed track ends: a beam in red and white."""
    end, along = path[-1], (path[-1] - path[-2]).normalized()
    side = along.cross(Vector((0, 0, 1)))
    paints = [plastic("red", (0.55, 0.02, 0.012)), plastic("white", (0.75, 0.73, 0.68))]
    turn = math.atan2(side.y, side.x)
    for k in range(6):
        block = box(
            "beam", (-0.09, -0.05, -0.11), (0.09, 0.05, 0.11), paints[k % 2], 0.004, 2
        )
        block.location, block.rotation_euler = (
            end + side * (k - 2.5) * 0.18 + Vector((0, 0, 0.5)),
            (0, 0, turn),
        )
    for a in (-GAUGE / 2, GAUGE / 2):
        root = end + side * a
        tube(
            "strut",
            [
                root - along * 0.5 + Vector((0, 0, 0.1)),
                root + Vector((0, 0, 0.5)),
                root + along * 0.3 + Vector((0, 0, 0.08)),
            ],
            0.035,
            iron,
            False,
        )


def lever(place, iron, dark):
    """What the points are thrown by, its weight fallen to the open way."""
    box(
        "base",
        (place.x - 0.16, place.y - 0.12, -0.08),
        (place.x + 0.16, place.y + 0.12, 0.10),
        iron,
        0.02,
        3,
    )
    white, foot = (
        plastic("weight", (0.75, 0.73, 0.68)),
        Vector((place.x, place.y, 0.08)),
    )
    tip = foot + Vector((-0.40, 0.05, 0.30))
    tube("arm", [foot, tip], 0.022, dark, False)
    lathe(
        "weight",
        [
            (0, -0.04),
            (0.075, -0.036),
            (0.088, -0.024),
            (0.088, 0.024),
            (0.075, 0.036),
            (0, 0.04),
        ],
        foot.lerp(tip, 0.72),
        (0, 1, 0.1),
        white,
        48,
    )


def build():
    paths = into, shut, clear = ways()
    painted_wall((0.010, 0.026, 0.075), (0.022, 0.052, 0.135))
    ballast(paths)
    sleepers(paths)
    rust, bright = (
        metal("rust", (0.17, 0.085, 0.05), 0.55, 0.85),
        metal("bright", (0.66, 0.67, 0.70), 0.12, 0.32),
    )
    half = GAUGE / 2
    # the way in and the outer rails run on; the two inner ones start as blades
    rail(aside(into, half), rust, bright)
    rail(aside(into, -half), rust, bright)
    rail(aside(shut, -half), rust, bright)
    rail(aside(clear, half), rust, bright)
    rail(aside(shut, half, -0.09), rust, bright)
    rail(aside(clear, -half, 0.03), rust, bright)

    iron, dark = (
        metal("iron", (0.07, 0.065, 0.065), 0.45, 0.75),
        Material("dark", Base_Color=(0.008, 0.008, 0.010), Roughness=0.5),
    )
    tread = metal("tread", (0.22, 0.15, 0.11), 0.4, 0.7)
    couple(
        wagon(
            corrugated("blue", "balansear-one", (0.012, 0.075, 0.44)), iron, dark, tread
        ),
        clear,
        2.15,
    )
    couple(
        wagon(
            corrugated("ochre", "balansear-two", (0.50, 0.20, 0.02)), iron, dark, tread
        ),
        clear,
        5.05,
    )
    coat = plastic("coat", (0.35, 0.36, 0.38), gloss=0.35)
    signal((-0.98, 1.7, 1.78), RED, "balansear-down", coat, dark)
    signal((1.35, 1.75, 2.95), GREEN, "balansear-alive", coat, dark)
    stop(shut, iron)
    lever(at(-1.75, 3.95), iron, dark)

    lamp((7.0, 7.0, 6.0), (0, 2.8, 0.4), (1.4, 1.4), 900, (0.70, 0.83, 1.0))
    lamp((-6.5, 5.0, 2.6), (-1.0, 2.8, 0.6), (0.7, 1.6), 330, (1.0, 0.66, 0.38))
    lamp((3.5, 1.6, 6.0), (-0.5, 0, 1.2), (4.0, 0.6), 260, (0.45, 0.62, 1.0))
    room(0.05)
    camera((-0.55, 2.7, 0.95), 4, 22, 17.6, shift=(-0.13, 0), focus=0.5, blur=0.42)
