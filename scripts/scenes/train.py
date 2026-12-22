"""The rolling stock of the Balansear railway: container wagons, and the track
they are built for."""

import math

from files import printed, scanned
from materials import Material
from mathutils import Matrix
from shapes import (
    box,
    lathe,
    prism,
    tube,
)

GAUGE, RAIL = 0.56, 0.115
# The middle of a container over the sleepers.
LOAD = RAIL + 0.36 + 0.07 + 0.475


def corrugated(name, print_, color):
    """The paint of a container, with its print and its rust."""
    material = Material(name, IOR=1.5)
    grease = material.scan(scanned("SurfaceImperfections003", "Opacity"), 0.3)
    rust = material.span(
        material.scan(scanned("SurfaceImperfections013", "Opacity"), 0.33),
        0,
        1,
        0.35,
        0.6,
    )
    ink, where = material.stencil(printed(print_), 2.4, 0.95, LOAD)
    paint = material.blend(
        material.span(grease, 0, 0.35),
        material.blend(material.math("MULTIPLY", where, 0.92), color, ink),
        tuple(0.45 * c + 0.02 for c in color),
    )
    material.color(material.blend(rust, paint, (0.12, 0.045, 0.02)))
    return material.rough(material.span(grease, 0.32, 0.62))


def container(paint, dark):
    """Stands about its own middle, its long side to +y."""
    long, high, deep, wave, pitch = 2.4, 0.95, 0.86, 0.026, 0.15
    parts, folds = [], int((long - 0.24) / pitch)
    first = -folds * pitch / 2
    front = []
    for k in range(folds):
        x = first + k * pitch
        front += [(x, 0), (x + 0.045, -wave), (x + 0.075, -wave), (x + 0.12, 0)]
    front = [(-long / 2 + 0.05, 0), *front, (long / 2 - 0.05, 0)]
    outline = [(x, deep / 2 - 0.02 + w) for x, w in front] + [
        (x, -deep / 2 + 0.02 - w) for x, w in reversed(front)
    ]
    parts.append(
        prism("box", outline, -high / 2 + 0.05, high / 2 - 0.04, paint, "z", 0.004, 1)
    )
    for x in (-1, 1):
        for y in (-1, 1):
            a, b = x * (long / 2 - 0.04), y * (deep / 2 - 0.04)
            parts.append(
                box(
                    "post",
                    (a - 0.04, b - 0.04, -high / 2),
                    (a + 0.04, b + 0.04, high / 2),
                    paint,
                    0.008,
                    2,
                )
            )
            for z in (-1, 1):
                c = z * (high / 2 - 0.035)
                parts.append(
                    box(
                        "corner",
                        (a - 0.05, b - 0.05, c - 0.04),
                        (a + 0.05, b + 0.05, c + 0.04),
                        paint,
                        0.006,
                        2,
                    )
                )
                parts.append(
                    box(
                        "hole",
                        (a - 0.02, b * 1.0 + y * 0.03, c - 0.018),
                        (a + 0.02, b + y * 0.0515, c + 0.018),
                        dark,
                        0.0,
                    )
                )
    for z in (-high / 2, high / 2 - 0.06):
        for y in (-deep / 2, deep / 2 - 0.05):
            parts.append(
                box(
                    "sill",
                    (-long / 2 + 0.05, y, z),
                    (long / 2 - 0.05, y + 0.05, z + 0.06),
                    paint,
                    0.006,
                    2,
                )
            )
        for x in (-long / 2, long / 2 - 0.05):
            parts.append(
                box(
                    "sill",
                    (x, -deep / 2 + 0.05, z),
                    (x + 0.05, deep / 2 - 0.05, z + 0.06),
                    paint,
                    0.006,
                    2,
                )
            )
    parts.append(
        box(
            "roof",
            (-long / 2 + 0.03, -deep / 2 + 0.03, high / 2 - 0.03),
            (long / 2 - 0.03, deep / 2 - 0.03, high / 2 - 0.012),
            paint,
            0.004,
            1,
        )
    )
    # the doors are at the end we see
    end = long / 2
    for y in (-0.19, 0.19):
        parts.append(
            box(
                "door",
                (end - 0.05, y - 0.185, -high / 2 + 0.06),
                (end - 0.018, y + 0.185, high / 2 - 0.06),
                paint,
                0.008,
                2,
            )
        )
        for off in (-0.09, 0.09):
            parts.append(
                tube(
                    "rod",
                    [
                        (end + 0.004, y + off, -high / 2 + 0.05),
                        (end + 0.004, y + off, high / 2 - 0.05),
                    ],
                    0.012,
                    dark,
                    False,
                )
            )
            parts.append(
                box(
                    "grip",
                    (end, y + off - 0.06, -0.12),
                    (end + 0.02, y + off + 0.02, -0.095),
                    dark,
                    0.004,
                    1,
                )
            )
    return parts


def wagon(paint, iron, dark, tread):
    """A flat wagon and its load, standing on z = 0, its long side to +y."""
    parts, floor = [], RAIL + 0.36
    for part in container(paint, dark):
        part.data.transform(Matrix.Translation((0, 0, LOAD)))
        parts.append(part)
    parts.append(
        box("deck", (-1.3, -0.38, floor), (1.3, 0.38, floor + 0.05), iron, 0.008, 2)
    )
    for y in (-0.40, 0.36):
        parts.append(
            box(
                "beam",
                (-1.32, y, floor - 0.12),
                (1.32, y + 0.04, floor + 0.06),
                iron,
                0.008,
                2,
            )
        )
    for k in range(9):
        parts.append(
            box(
                "rung",
                (-1.12 + k * 0.28 - 0.012, 0.40, floor - 0.1),
                (-1.12 + k * 0.28 + 0.012, 0.425, floor + 0.04),
                iron,
                0.003,
                1,
            )
        )
    for end in (-1, 1):
        for y in (-0.24, 0.24):
            stem = lathe(
                "buffer",
                [
                    (0.028, 0),
                    (0.028, 0.09),
                    (0.07, 0.095),
                    (0.074, 0.115),
                    (0.05, 0.128),
                    (0, 0.13),
                ],
                (0, 0, 0),
                (end, 0, 0),
                iron,
                32,
            )
            stem.data.transform(stem.rotation_euler.to_matrix().to_4x4())
            stem.rotation_euler = (0, 0, 0)
            stem.data.transform(Matrix.Translation((end * 1.32, y, floor - 0.03)))
            parts.append(stem)
        for axle in (-0.24, 0.24):
            x = end * 0.86 + axle
            for y in (-1, 1):
                wheel = [
                    (0.03, 0.07),
                    (0.05, 0.05),
                    (0.13, 0.035),
                    (0.15, 0.055),
                    (0.17, 0.055),
                    (0.172, 0.0),
                    (0.195, -0.012),
                    (0.195, -0.03),
                    (0.15, -0.035),
                    (0, -0.035),
                ]
                disc = lathe("wheel", wheel, (0, 0, 0), (0, y, 0), tread, 48)
                disc.data.transform(disc.rotation_euler.to_matrix().to_4x4())
                disc.rotation_euler = (0, 0, 0)
                disc.data.transform(
                    Matrix.Translation((x, y * GAUGE / 2, RAIL + 0.172))
                )
                parts.append(disc)
                hub = box(
                    "journal",
                    (x - 0.05, y * 0.36 - 0.03, RAIL + 0.12),
                    (x + 0.05, y * 0.36 + 0.03, RAIL + 0.23),
                    iron,
                    0.01,
                    2,
                )
                parts.append(hub)
        side = [
            (-0.36, 0.19),
            (-0.30, 0.25),
            (-0.12, 0.25),
            (-0.08, 0.32),
            (0.08, 0.32),
            (0.12, 0.25),
            (0.30, 0.25),
            (0.36, 0.19),
            (0.30, 0.13),
            (0.17, 0.13),
            (0.10, 0.06),
            (-0.10, 0.06),
            (-0.17, 0.13),
            (-0.30, 0.13),
        ]
        for y in (-0.38, 0.34):
            parts.append(
                prism(
                    "bogie",
                    [(end * 0.86 + a, RAIL + b) for a, b in side],
                    y,
                    y + 0.045,
                    iron,
                    "y",
                    0.01,
                    2,
                )
            )
    return parts


def couple(parts, path, start):
    """Puts a wagon on the track, a bogie on each side of its middle."""
    run, places = 0.0, {}
    for one, two in zip(path, path[1:]):
        step = (two - one).length
        for name, want in (("rear", start), ("fore", start + 1.72)):
            if run <= want < run + step:
                places[name] = one.lerp(two, (want - run) / step)
        run += step
    along = places["fore"] - places["rear"]
    turn = math.atan2(-along.y, -along.x)
    for part in parts:
        part.location, part.rotation_euler = (
            (places["fore"] + places["rear"]) / 2,
            (0, 0, turn),
        )
