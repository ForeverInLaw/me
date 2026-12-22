"""g3, one storage made of several Google accounts: four drives that have
nothing in common in one enclosure, and a single cable out of it."""

from files import printed, scanned
from materials import Material, label, metal, plastic
from mathutils import Vector
from shapes import (
    bezier,
    box,
    face,
    lathe,
    mesh,
    painted_wall,
    prism,
    rounded,
    screw,
    tube,
)
from shoot import camera, lamp, room

BEHIND = ("wall", "desk")
BAY, SHELL, DEEP = 0.46, 0.07, 1.95
WIDE, HIGH = 4 * BAY + 2 * SHELL, 1.95
# The front of the enclosure, and the strip under its bays.
FACE, SILL = 2.9, 0.42


def at(right, out, up):
    """A place as it is seen: how far right, out from the wall and up."""
    return Vector((-right, out, up))


def block(name, low, high, material, edge=0.012):
    return box(
        name, (-high[0], low[1], low[2]), (-low[0], high[1], high[2]), material, edge, 3
    )


def around():
    painted_wall((0.028, 0.062, 0.088), (0.055, 0.105, 0.14))
    top = Material("desk", IOR=1.5)
    grease = top.scan(scanned("SurfaceImperfections003", "Opacity"), 0.13, 0.2)
    top.color(
        top.blend(
            top.span(
                top.scan(scanned("SurfaceImperfections015", "Opacity"), 0.2), 0, 0.3
            ),
            (0.018, 0.026, 0.034),
            (0.10, 0.12, 0.135),
        )
    )
    top.rough(top.span(grease, 0.2, 0.55)).bump(
        top.scan(scanned("Scratches003", "Opacity"), 0.16), -0.002
    )
    mesh(
        "desk",
        [(-40, -2, 0), (40, -2, 0), (40, 16, 0), (-40, 16, 0)],
        [(0, 1, 2, 3)],
        top,
        False,
    )


def powder(name, color):
    material = Material(name, IOR=1.5)
    material.rough(
        material.span(
            material.scan(scanned("SurfaceImperfections003", "Opacity"), 0.35),
            0.38,
            0.68,
        )
    )
    dust = material.scan(scanned("SurfaceImperfections015", "Opacity"), 0.4)
    material.color(
        material.blend(material.span(dust, 0, 0.12, 0.3, 1), color, (0.4, 0.42, 0.44))
    )
    return material.bump(material.noise(90, 2), 0.0012)


def enclosure(steel, dark):
    coat = powder("coat", (0.030, 0.034, 0.038))
    back = FACE - DEEP
    block("shell", (0, back, 0.08), (SHELL, FACE, HIGH), coat, 0.02)
    block("shell", (WIDE - SHELL, back, 0.08), (WIDE, FACE, HIGH), coat, 0.02)
    block(
        "shell",
        (0.01, back, HIGH - SHELL),
        (WIDE - 0.01, FACE - 0.004, HIGH - 0.002),
        coat,
        0.02,
    )
    block("shell", (0.02, back, 0.09), (WIDE - 0.02, FACE - 0.01, SILL), coat, 0.01)
    block(
        "shell", (0.02, back, 0.1), (WIDE - 0.02, back + 0.05, HIGH - 0.02), dark, 0.0
    )
    for bay in range(1, 4):
        middle = SHELL + bay * BAY
        block(
            "rib",
            (middle - 0.012, back, SILL - 0.01),
            (middle + 0.012, FACE - 0.03, HIGH - SHELL + 0.01),
            steel,
            0.004,
        )
    for x in (0.2, WIDE - 0.2):
        for y in (back + 0.25, FACE - 0.25):
            lathe(
                "foot",
                [(0, 0), (0.12, 0), (0.13, 0.012), (0.12, 0.09), (0, 0.09)],
                at(x, y, 0),
                (0, 0, 1),
                dark,
                32,
            )
    # slots to breathe through, on the side that is seen
    for row in range(5):
        for column in range(9):
            y, z = FACE - 0.42 - column * 0.15, 0.62 + row * 0.26
            slot = prism(
                "slot", rounded(0.05, 0.19, 0.024, (y, z)), -0.004, 0.03, dark, "x"
            )
            slot.location.x = -0.026
    for y in (back + 0.12, FACE - 0.12):
        for z in (0.24, HIGH - 0.14):
            screw(at(-0.001, y, z), (1, 0, 0), steel, dark, 0.045, 0.7)
    front = FACE - 0.004
    face(
        "strip",
        [
            at(0.08, front, 0.12),
            at(WIDE - 0.08, front, 0.12),
            at(WIDE - 0.08, front, SILL - 0.03),
            at(0.08, front, SILL - 0.03),
        ],
        lit("strip", "g3-strip"),
    )


def lit(name, picture):
    """A dark glass strip whose print shines by itself."""
    material = Material(name, Roughness=0.12, IOR=1.5)
    shown = material.picture(printed(picture))
    material.color(material.blend(0.85, shown, (0.0, 0.0, 0.0)))
    material.feed(shown, material.shader.inputs["Emission Color"])
    material.shader.inputs["Emission Strength"].default_value = 3.2
    return material


def lamp_on():
    """The light of a drive that is connected."""
    material = Material("lamp", Base_Color=(0.02, 0.3, 0.1), Emission_Strength=6.0)
    material.feed((0.1, 1.0, 0.35), material.shader.inputs["Emission Color"])
    return material


def tray(bay, out, latch, steel, coat):
    """What a drive sits in; returns its left, its front and its foot."""
    left, front = SHELL + bay * BAY + 0.03, FACE + out
    block(
        "tray",
        (left + 0.33, front - 1.7, SILL + 0.05),
        (left + 0.345, front - 0.04, SILL + 0.18),
        steel,
        0.004,
    )
    block(
        "tray",
        (left, front - 1.7, SILL + 0.03),
        (left + 0.345, front - 0.04, SILL + 0.05),
        steel,
        0.004,
    )
    block(
        "front",
        (left - 0.012, front - 0.06, SILL + 0.02),
        (left + BAY - 0.05, front, HIGH - SHELL - 0.03),
        coat,
        0.018,
    )
    for hole in range(4):
        block(
            "vent",
            (left + 0.09, front - 0.03, SILL + 0.62 + hole * 0.12),
            (left + 0.31, front + 0.002, SILL + 0.68 + hole * 0.12),
            Material("dark", Base_Color=(0.003,) * 3, Roughness=0.9),
            0.0,
        )
    block(
        "latch",
        (left + 0.1, front - 0.02, SILL + 0.12),
        (left + 0.3, front + 0.055, SILL + 0.44),
        latch,
        0.025,
    )
    lathe(
        "lamp",
        [(0.022, 0), (0.018, 0.01), (0, 0.013)],
        at(left + 0.2, front, HIGH - SHELL - 0.16),
        (0, 1, 0),
        lamp_on(),
        24,
    )
    return left, front - 0.1, SILL + 0.055


def disk(place, kind, picture, steel, dark):
    """A bare drive on its edge, its lid towards us, where tray() says."""
    left, front, foot = place
    long, high, thick = {
        "big": (1.47, 1.02, 0.26),
        "small": (1.0, 0.70, 0.1),
        "flash": (1.0, 0.70, 0.075),
    }[kind]
    middle = (front - long / 2, foot + high / 2)
    side = -left - 0.02
    cast = (
        metal("cast", (0.42, 0.43, 0.44), 0.42, 0.7)
        if kind != "flash"
        else powder("flash", (0.022, 0.024, 0.03))
    )
    prism(
        "disk",
        rounded(long, high, 0.05, middle),
        side - thick,
        side,
        cast,
        "x",
        0.02,
        4,
    )
    if kind != "flash":
        prism(
            "lid",
            rounded(long - 0.07, high - 0.07, 0.06, middle),
            side - 0.01,
            side + 0.012,
            metal("lid", (0.68, 0.69, 0.70), 0.22, 0.45),
            "x",
            0.008,
            3,
        )
        for a, b in ((-1, -1), (-1, 1), (1, -1), (1, 1), (0, 1), (0, -1)):
            screw(
                (
                    side + 0.012,
                    middle[0] + a * (long / 2 - 0.085),
                    middle[1] + b * (high / 2 - 0.085),
                ),
                (1, 0, 0),
                steel,
                dark,
                0.026,
                a + b * 0.6,
            )
        ring = high * 0.34
        lathe(
            "bulge",
            [
                (ring, 0.0),
                (ring - 0.015, 0.010),
                (ring - 0.04, 0.011),
                (ring - 0.055, 0.002),
                (0, 0.002),
            ],
            (side + 0.012, middle[0] - long * 0.14, middle[1]),
            (1, 0, 0),
            metal("lid", (0.68, 0.69, 0.70), 0.22, 0.45),
        )
    wide, tall = (
        (long * 0.74, high * 0.72) if kind == "big" else (long * 0.82, high * 0.76)
    )
    x = side + (0.026 if kind != "flash" else 0.002)
    y, z = middle[0] + long * 0.04, middle[1]
    prism(
        "backing",
        rounded(wide, tall, 0.02, (y, z)),
        side,
        x - 0.0015,
        Material("paper", Base_Color=(0.7, 0.7, 0.68), Roughness=0.6),
        "x",
    )
    # read from the left: the front of the drive is on the right
    face(
        "sticker",
        [
            (x, y - wide / 2, z - tall / 2),
            (x, y + wide / 2, z - tall / 2),
            (x, y + wide / 2, z + tall / 2),
            (x, y - wide / 2, z + tall / 2),
        ],
        label(picture, picture, 0.3, 0.05),
    )


def cable(dark):
    """The one thing the outside world is plugged into."""
    blue = plastic("cord", (0.012, 0.16, 0.50), gloss=0.32)
    port = at(WIDE - 0.3, FACE, 0.27)
    block(
        "port",
        (WIDE - 0.40, FACE - 0.02, 0.175),
        (WIDE - 0.20, FACE + 0.012, 0.365),
        dark,
        0.006,
    )
    block(
        "jack",
        (WIDE - 0.375, FACE, 0.20),
        (WIDE - 0.225, FACE + 0.22, 0.34),
        Material(
            "clear",
            Base_Color=(0.8, 0.86, 0.9),
            Roughness=0.12,
            Transmission_Weight=0.8,
        ),
        0.01,
    )
    block(
        "boot",
        (WIDE - 0.385, FACE + 0.14, 0.19),
        (WIDE - 0.215, FACE + 0.42, 0.35),
        blue,
        0.035,
    )
    start = port + Vector((0, 0.36, 0))
    down = bezier(
        start,
        start + Vector((0, 0.55, 0.02)),
        at(WIDE + 0.1, FACE + 2.3, 0.055),
        at(WIDE - 1.0, FACE + 2.3, 0.05),
        20,
    )
    away = bezier(
        down[-1],
        at(-0.2, FACE + 2.3, 0.05),
        at(-1.6, FACE + 0.8, 0.05),
        at(-9.0, FACE + 0.5, 0.05),
        30,
    )
    tube("cable", down + away[1:], 0.045, blue)


def drives(steel, dark):
    """The enclosure, and a different drive in each of its bays."""
    coat = powder("front", (0.045, 0.05, 0.055))
    enclosure(steel, dark)
    kinds = (
        (0.0, "flash", "g3-four", (0.015, 0.15, 0.55)),
        (0.0, "small", "g3-three", (0.02, 0.26, 0.08)),
        (0.42, "big", "g3-two", (0.72, 0.36, 0.01)),
        (1.72, "big", "g3-one", (0.60, 0.035, 0.02)),
    )
    for bay, (out, kind, picture, color) in enumerate(kinds):
        disk(
            tray(bay, out, plastic("latch", color), steel, coat),
            kind,
            picture,
            steel,
            dark,
        )


def build():
    around()
    steel = metal("steel", low=0.25, high=0.5)
    dark = Material("dark", Base_Color=(0.004, 0.004, 0.005), Roughness=0.85)
    drives(steel, dark)
    cable(dark)
    lamp((6.5, 7.5, 6.5), (-0.6, 2.4, 0.8), (2.4, 1.0), 1250, (0.86, 0.93, 1.0))
    lamp((-5.0, 4.5, 3.0), (-1.2, 2.6, 0.9), (0.5, 3.0), 190, (1.0, 0.78, 0.55))
    lamp((9, 3.0, 2.0), (0, 2.5, 1.0), (0.5, 3.5), 160, (0.75, 0.88, 1.0))
    room(0.05)
    camera((-1.1, 3.4, 0.95), 40, 13, 15.4, shift=(-0.245, 0.02), focus=0.6, blur=0.4)
