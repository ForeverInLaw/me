"""Mosh, where two people compare the fingerprint of their chat before they
trust it: a tally split between them, with the four emoji of the fingerprint
cut in half. It lies on moss, as Mosh runs on Moss."""

import math
import random

import numpy as np
from files import printed, scanned, surface
from materials import Material
from mathutils import Vector
from shapes import mesh, prism, scatter, turned
from shoot import camera, lamp, room

BEHIND = ("moss", "soil")
LONG, WIDE, THICK = 6.2, 1.7, 0.42
RISE = math.radians(43)
# How far each half has swung open about the end where they still touch.
OPEN = math.radians(1.9)


def wood():
    """Split oak, its outer edges with the bark still on, and the burnt print."""
    material = Material("wood", IOR=1.45)
    grain = material.scan(surface("oak_veneer_01", "diff"), 0.21, color=True)
    pale = material.blend(0.42, grain, (0.70, 0.50, 0.28))
    apart = material.node("ShaderNodeSeparateXYZ")
    material.feed(
        material.node("ShaderNodeTexCoord").outputs["Object"], apart.inputs[0]
    )
    edge = material.math("ABSOLUTE", apart.outputs["Z"], 0)
    ragged = material.math(
        "ADD",
        edge,
        material.span(material.noise(5, 5, stretch=(0.35, 1, 1)), -0.06, 0.06),
    )
    bark = material.span(ragged, 0, 1, WIDE / 2 - 0.05, WIDE / 2 - 0.02)
    skin = material.blend(
        material.noise(9, 6), (0.035, 0.02, 0.012), (0.17, 0.105, 0.06)
    )
    bare = material.blend(bark, pale, skin)
    ink, where = material.stencil(printed("mosh-tally"), LONG, WIDE)
    dirt = material.scan(scanned("SurfaceImperfections013", "Opacity"), 0.35)
    material.color(
        material.blend(
            material.span(dirt, 0, 0.3, 0.1, 1),
            material.blend(where, bare, ink),
            (0.16, 0.10, 0.05),
        )
    )
    material.rough(
        material.span(material.scan(surface("oak_veneer_01", "rough"), 0.21), 0.45, 0.8)
    )
    material.bump(material.noise(34, 6, stretch=(0.05, 1, 1)), 0.012).bump(
        material.noise(11, 4, stretch=(0.08, 1, 1)), 0.03
    )
    material.bump(material.math("MULTIPLY", bark, material.noise(12, 6)), 0.08)
    return material.bump(where, -0.02)


def tally():
    """One stick, split along its grain; the split is the same on both sides."""
    hand = random.Random(11)
    steps, drift, split = 230, 0.0, []
    for i in range(steps + 1):
        drift = 0.93 * drift + hand.gauss(0, 0.012)
        catch = 0.035 * math.sin(i * 0.11) + (0.03 if (i // 9) % 5 == 2 else 0)
        split.append((LONG / 2 - LONG * i / steps, drift + catch))
    outer = [
        (LONG / 2 - LONG * i / 40, 0.018 * math.sin(i * 0.7) + hand.gauss(0, 0.006))
        for i in range(41)
    ]
    material = wood()
    for side in (1, -1):
        rim = [(x, side * (WIDE / 2 + wave)) for x, wave in outer]
        half = prism("tally", split + rim[::-1], 0, THICK, material, "y")
        # what they owe each other, sawn across both before the split
        for x in (-1.90, -1.79, -1.68):
            saw = prism(
                "saw",
                [(x - 0.04, THICK + 0.01), (x + 0.04, THICK + 0.01), (x, THICK - 0.15)],
                -WIDE,
                WIDE,
                material,
                "z",
            )
            cut = half.modifiers.new("notch", "BOOLEAN")
            cut.operation, cut.object, cut.solver = "DIFFERENCE", saw, "EXACT"
            saw.hide_render = saw.hide_viewport = True
            saw.name = "cutter"
        cast = half.modifiers.new("cast", "REMESH")
        cast.mode, cast.voxel_size, cast.use_smooth_shade = "VOXEL", 0.016, True
        worn = half.modifiers.new("worn", "SMOOTH")
        worn.factor, worn.iterations = 0.5, 4
        for thing in (half, *[m.object for m in half.modifiers if m.type == "BOOLEAN"]):
            pivot = Vector((LONG / 2, 0, 0))
            swing = side * OPEN
            tilt = RISE + swing
            # turns about the end they touch at, then rises with it
            root = Vector((pivot.x * math.cos(RISE), 0, -pivot.x * math.sin(RISE)))
            arm = Vector((pivot.x * math.cos(tilt), 0, -pivot.x * math.sin(tilt)))
            thing.rotation_euler = (0, tilt, 0)
            thing.location = root - arm + Vector((0, 0, side * 0.015))


def moss():
    """Forty thousand little stars, pressed down where the tally lies."""
    rng = np.random.default_rng(5)
    count = 46000
    x, z = rng.uniform(-7.5, 7.5, count), rng.uniform(-5.2, 5.2, count)

    def height(x, z):
        waves, fixed = np.zeros_like(x), np.random.default_rng(8)
        for size, tall in ((1.9, 0.17), (0.8, 0.10), (0.36, 0.045)):
            for turn, start in fixed.uniform(0, math.tau, (9, 2)):
                waves += (
                    tall
                    / 3
                    * np.sin(
                        (x * math.cos(turn) + z * math.sin(turn)) * math.tau / size
                        + start
                    )
                )
        return waves

    along = -x * math.cos(RISE) + z * math.sin(RISE)
    across = x * math.sin(RISE) + z * math.cos(RISE)
    outside = np.maximum(np.abs(along) - LONG / 2, np.abs(across) - WIDE / 2 - 0.05)
    lift = np.clip(outside / 0.22, 0, 1)
    top = (
        (height(x, z) + 0.10) * lift
        - 0.16 * (1 - lift)
        + rng.uniform(-0.09, 0.05, count)
    )
    step = 0.02
    normals = np.stack(
        [
            -(height(x + step, z) - height(x, z)) / step,
            np.ones(count),
            -(height(x, z + step) - height(x, z)) / step,
        ],
        axis=1,
    )
    shapes = [star(random.Random(seed)) for seed in range(6)]
    material = Material(
        "moss", Roughness=0.62, Subsurface_Weight=0.25, Subsurface_Scale=0.05, IOR=1.4
    )
    patch = material.blend(
        material.span(material.noise(0.7, 4), 0, 1, 0.35, 0.65),
        (0.030, 0.062, 0.008),
        (0.085, 0.120, 0.012),
    )
    material.color(
        material.blend(
            material.math("MULTIPLY", material.piece(), 0.55),
            patch,
            (0.135, 0.150, 0.022),
        )
    )
    scatter(
        "moss",
        shapes,
        np.stack([x, top, z], axis=1),
        turned(rng, count, normals, 0.38),
        rng.uniform(0.10, 0.19, count),
        material,
    )
    soil = Material("soil", Base_Color=(0.012, 0.012, 0.006), Roughness=1.0)
    mesh(
        "soil",
        [(-30, -0.34, -20), (30, -0.34, -20), (30, -0.34, 20), (-30, -0.34, 20)],
        [(0, 1, 2, 3)],
        soil,
        False,
    )


def star(hand):
    """The tip of a stem: leaves in two rings, the inner ones upright."""
    points, faces = [], []
    for ring, (leaves, reach, rise) in enumerate(((7, 1.0, 0.28), (5, 0.55, 0.62))):
        for leaf in range(leaves):
            turn = math.tau * (leaf + 0.5 * ring) / leaves + hand.uniform(-0.2, 0.2)
            far, up = reach * hand.uniform(0.8, 1.15), rise * hand.uniform(0.8, 1.2)
            out, side = (
                np.array((math.cos(turn), math.sin(turn), 0)),
                np.array((-math.sin(turn), math.cos(turn), 0)),
            )
            first = len(points)
            for share, wide, tall in (
                (0.05, 0.06, -0.1),
                (0.45, 0.13, 0.75),
                (0.8, 0.075, 1.0),
            ):
                middle = out * far * share + np.array((0, 0, up * tall))
                points += [middle - side * wide, middle + side * wide]
            points.append(out * far + np.array((0, 0, up * 0.86)))
            faces += [
                (first, first + 1, first + 3, first + 2),
                (first + 2, first + 3, first + 5, first + 4),
                (first + 4, first + 5, first + 6),
            ]
    return np.array(points), faces


def build():
    moss()
    tally()
    lamp((7.5, 5.0, 6.5), (-0.4, 0, 0), (0.9, 0.9), 2300, (1.0, 0.86, 0.66))
    lamp((-7.5, 7.0, -3.0), (0, 0, 0), (4.0, 4.0), 210, (0.66, 0.82, 1.0))
    room(0.1)
    camera((0, 0.2, 0), 5, -24, 22.5, shift=(-0.175, 0), focus=0.3, blur=0.22)
