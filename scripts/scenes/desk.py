"""The desk the site opens and ends on, from right above: one thing for every
side of its owner. The table is the kit's wall at y = 0. Whatever carries words
or pictures is a white card or a dark glass here; the page lays them on, at the
places note() writes down.

Four views of it: in the evening and in the morning, for a wide screen and for
a phone held upright.
"""

import math
import random

import bpy  # isort: skip -- brings the other one with it
from files import printed, surface
from materials import Material, metal, plastic
from mathutils import Matrix, Vector
from redstone import shards
from shapes import box, lathe, mesh, prism, rounded, sheet, sweep, tube
from shoot import lamp, room

# What stands on the table for good, and what lies over the cards' prints.
TABLE = ("table", "shade")
CARDS = ("card", "printout")

# The page's name for a place -> its middle, width and height in units, its turn.
places = {}

ROWS = (
    [1] * 13 + [2],
    [1.5] + [1] * 12 + [1.5],
    [1.75] + [1] * 11 + [2.25],
    [2.25] + [1] * 10 + [1.75, 1],
    [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25],
)
LABEL = 0.27


def at(right, up, out=0.0):
    return Vector((-right, out, up))


def spin(turn):
    return Matrix.Rotation(math.radians(turn), 4, "Y")


def note(name, wide, high, x, z, turn=0.0, out=0.0):
    places[name] = (at(x, z, out), wide, high, turn)


def put(make, x, z, turn=0.0, out=0.0, scale=1.0):
    """Whatever `make` adds about the origin, laid in its place."""
    before = set(bpy.data.objects)
    make()
    bpy.context.view_layer.update()
    for thing in set(bpy.data.objects) - before:
        thing.matrix_world = (
            Matrix.Translation(at(x, z, out))
            @ spin(turn)
            @ Matrix.Scale(scale, 4)
            @ thing.matrix_world
        )


def paper():
    known = bpy.data.materials.get("paper")
    if known:
        return type("Known", (), {"block": known})
    white = Material("paper", Base_Color=(0.86, 0.86, 0.86), IOR=1.45)
    white.rough(white.span(white.noise(6), 0.45, 0.6))
    return white


def card(name, wide, high, x, z, turn, out=0.0, thick=0.02):
    white = paper()
    edge = min(0.006, thick / 3)
    low, top = (-wide / 2, 0, -high / 2), (wide / 2, thick, high / 2)
    put(lambda: box("card", low, top, white, edge, 2), x, z, turn, out)
    note(name, wide, high, x, z, turn, out + thick)


def rise(start, end, value):
    """From 0 at `start` to 1 at `end`, gently."""
    share = min(1, max(0, (value - start) / (end - start)))
    return share * share * (3 - 2 * share)


def printout(x, z, turn, scale=1.0):
    """What a line printer has printed: a stack of paper folded over and over,
    with the holes it is pulled by, its top edge curling up where it was torn."""
    wide, high = 2.2, 2.62
    stock = Material("stock", IOR=1.45)
    fibre = stock.span(stock.noise(26, 6), 0, 1, 0.35, 0.65)
    stock.color(stock.blend(fibre, (0.78, 0.79, 0.76), (0.84, 0.85, 0.82)))
    stock.rough(stock.span(stock.noise(6), 0.5, 0.65))
    stock.bump(stock.noise(60, 4), 0.0011)

    outline = [(-wide / 2, -high / 2), (wide / 2, -high / 2)]
    outline += [(wide / 2, high / 2), (-wide / 2, high / 2)]
    holes = [
        rounded(0.048, 0.048, 0.024, (side * (wide / 2 - 0.062), up), steps=3)
        for side in (-1, 1)
        for up in (0.065 - high / 2 + k * 0.1245 for k in range(21))
    ]
    dice = random.Random(3)

    def top(right, up):
        curl = 0.2 * rise(0.75, 1.5, up) ** 1.4
        corner = 0.12 * rise(1.9, 2.6, -right - up * 0.9)
        return 0.066 + curl + corner + 0.006 * math.sin(3 * right + 2 * up)

    def stack():
        for k in range(5):
            # Puffed up along the folds.
            page = sheet(
                "printout",
                outline,
                holes,
                lambda _, up, k=k: 0.004 + k * 0.011 + 0.03 * rise(1.05, 1.31, abs(up)),
                stock,
                fine=0.12,
            )
            page.location = at(dice.uniform(-0.007, 0.01), dice.uniform(-0.01, 0.007))
            page.rotation_euler.y = math.radians(dice.uniform(-0.25, 0.25))
        sheet("printout", outline, holes, top, stock)

    put(stack, x, z, turn, scale=scale)
    note("sheet", wide * scale, high * scale, x, z, turn, 0.08 * scale)


def oak_board():
    """Oak stained almost black, its grain along the picture."""
    oak = Material("oak", IOR=1.45)
    along = {"scale": 0.2, "turn": math.pi / 2}
    grain = oak.scan(surface("oak_veneer_01", "diff"), color=True, **along)
    oak.color(oak.blend(0.68, grain, (0.035, 0.012, 0.007)))
    worn = oak.scan(surface("oak_veneer_01", "rough"), **along)
    oak.rough(oak.span(worn, 0.3, 0.65))
    return oak.bump(oak.scan(surface("oak_veneer_01", "disp"), **along), 0.012)


def table():
    corners = [(-14, 0, -10), (14, 0, -10), (14, 0, 10), (-14, 0, 10)]
    mesh("table", corners, [(0, 1, 2, 3)], oak_board(), False)


def keyboard():
    body = plastic("body", (0.03, 0.028, 0.027), gloss=0.35)
    pale = plastic("pale", (0.56, 0.52, 0.45), gloss=0.42)
    grey = plastic("grey", (0.16, 0.15, 0.145), gloss=0.42)
    warm = plastic("warm", (0.62, 0.13, 0.02), gloss=0.42)
    unit = 0.247
    wide = 15 * unit
    case = rounded(wide + 0.16, 5 * unit + 0.16, 0.06)
    prism("case", case, 0, 0.16, body, "y", 0.03)
    for r, row in enumerate(ROWS):
        left = wide / 2
        top = (2.5 - r) * unit
        for k, size in enumerate(row):
            edge = k in (0, len(row) - 1) or (r == 4 and size < 6)
            accent = (r, k) in ((0, 0), (2, len(row) - 1))
            low = left - size * unit
            box(
                "key",
                (low + 0.012, 0.14, top - unit + 0.012),
                (left - 0.012, 0.3, top - 0.012),
                warm if accent else grey if edge else pale,
                0.03,
                3,
            )
            left = low


def phone():
    shell = plastic("shell", (0.02, 0.02, 0.022), gloss=0.25)
    prism("phone", rounded(1.06, 2.2, 0.16), 0, 0.09, shell, "y", 0.025)
    glass = Material("glass", Base_Color=(0.003, 0.003, 0.004), Roughness=0.08)
    prism("screen", rounded(0.98, 2.12, 0.13), 0.088, 0.094, glass, "y")


def headphones():
    """Lying flat, cups up: the mark of redstone on one, of Mosh on the other."""
    pale = plastic("shell2", (0.52, 0.47, 0.4), gloss=0.4)
    soft = plastic("soft", (0.022, 0.018, 0.016), gloss=0.62)
    steel = metal("steel", (0.62, 0.6, 0.57), 0.2, 0.4)
    foot, high, up = 0.02, 1.12, Vector((0, 1, 0))

    def arc(wide, tall, low, top):
        turns = (math.radians(low + (top - low) * k / 48) for k in range(49))
        return [
            Vector((wide * math.cos(a), 0.2, foot + tall * math.sin(a))) for a in turns
        ]

    def strip(thick, deep):
        return [(-thick, -deep), (thick, -deep), (thick, deep), (-thick, deep)]

    sweep("band", arc(0.8, high, 0, 180), strip(0.032, 0.13), pale, up)
    sweep("pad", arc(0.725, high - 0.075, 28, 152), strip(0.05, 0.11), soft, up)
    for side, mark in ((1, "redstone"), (-1, "mosh")):
        cap = plastic("cap", (0.03, 0.026, 0.024), gloss=0.35)
        ink, where = cap.stencil(printed(f"mark-{mark}"), 0.39, 0.39)
        cap.color(cap.blend(where, (0.03, 0.026, 0.024), ink))
        for name, wide, tall, near, far, material, edge in (
            ("cushion", 0.8, 1.0, 0, 0.15, soft, 0.06),
            ("cup", 0.74, 0.94, 0.13, 0.31, pale, 0.07),
            ("rim", 0.53, 0.72, 0.3, 0.325, steel, 0.01),
            ("cap", 0.49, 0.68, 0.3, 0.33, cap, 0.008),
        ):
            outline = rounded(wide, tall, wide / 2 - 0.02, steps=14)
            part = prism(name, outline, near, far, material, "y", edge)
            part.location = (side * 0.78, 0, -0.42)
        slider = [
            Vector((side * 0.8, 0.2, foot + 0.12)),
            Vector((side * 0.795, 0.2, -0.02)),
        ]
        tube("fork", slider, 0.045, steel, False)


def mug(full):
    glaze = plastic("glaze", (0.5, 0.46, 0.4), gloss=0.14)
    wall = [(0, 0), (0.4, 0), (0.44, 0.05), (0.45, 0.86), (0.43, 0.88)]
    wall += [(0.405, 0.86), (0.395, 0.1), (0, 0.08)]
    lathe("mug", wall, (0, 0, 0), (0, 1, 0), glaze)
    turns = (math.pi * k / 14 for k in range(15))
    ring = [
        Vector((-0.42 - 0.24 * math.sin(a), 0.46 + 0.27 * math.cos(a), 0))
        for a in turns
    ]
    tube("handle", ring, 0.055, glaze)
    if full:
        coffee = Material("coffee", Base_Color=(0.012, 0.005, 0.002), Roughness=0.05)
        lathe("coffee", [(0.4, 0.7), (0, 0.7)], (0, 0, 0), (0, 1, 0), coffee)
        return
    # By the morning only the ring that dried at the bottom is left.
    dregs = Material("dregs", Base_Color=(0.09, 0.035, 0.012), Roughness=0.35)
    lathe("dregs", [(0.33, 0.106), (0.29, 0.106)], (0, 0, 0), (0, 1, 0), dregs)


def record():
    """Grooves steep enough to catch the sun, gaps between the tracks, and a
    label for the page to print."""
    vinyl = Material("vinyl", Base_Color=(0.022, 0.019, 0.018), Roughness=0.3, IOR=1.55)
    profile = [(0.76, 0), (0.76, 0.02), (0.745, 0.024)]
    r, k = 0.735, 0
    while r > LABEL + 0.05:
        between = k % 17 == 16
        profile += [(r, 0.024), (r - 0.0045, 0.024 if between else 0.0216)]
        r, k = r - 0.009, k + 1
    profile += [(LABEL + 0.04, 0.022), (0, 0.022)]
    disc = lathe("vinyl", profile, (0, 0, 0), (0, 1, 0), vinyl, 256)
    for face in disc.data.polygons:
        face.use_smooth = False
    ring = [(LABEL, 0.022), (LABEL, 0.026), (0.02, 0.026)]
    lathe("label", ring, (0, 0, 0), (0, 1, 0), paper(), 96)


def stone():
    shards()
    for thing in bpy.data.objects:
        if thing.name.startswith("shard"):
            thing.rotation_euler, thing.location = (0, 0, 0), (0, 0.32, -0.42)
            thing.scale = (0.3, 0.3, 0.3)


def sun(panes, rise, turn, tilt, color, energy):
    """Low, through a window whose frame falls on the table: `panes` are the
    rows and columns of light as they lie there, up and right."""
    light = bpy.data.lights.new("sun", "SUN")
    light.energy, light.color, light.angle = energy, color, math.radians(0.9)
    thing = bpy.data.objects.new("sun", light)
    bpy.context.scene.collection.objects.link(thing)
    turn, rise = math.radians(turn), math.radians(rise)
    flat = Vector((math.cos(turn), 0, math.sin(turn))) * math.cos(rise)
    to_sun = (flat + Vector((0, math.sin(rise), 0))).normalized()
    thing.rotation_euler = to_sun.to_track_quat("Z", "Y").to_euler()

    shade = Material("shade", Base_Color=(0, 0, 0))
    shift = to_sun * (7.0 / to_sun.y)
    lean = Matrix.Rotation(math.radians(tilt), 3, "Y")
    ups, rights = (
        [-30, *(edge for pane in side for edge in pane), 30] for side in panes
    )
    for j in range(len(ups) - 1):
        for i in range(len(rights) - 1):
            if j % 2 and i % 2:
                continue
            corners = [
                lean @ at(rights[i + a], ups[j + b]) + shift
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))
            ]
            bar = mesh("shade", corners, [(0, 1, 2, 3)], shade, False)
            bar.visible_camera = bar.visible_glossy = bar.visible_diffuse = False


def evening(panes, tilt=-10):
    sun(panes, 33, 24, tilt, (1.0, 0.5, 0.2), 8.5)
    lamp((3, 9, 6), (0, 0, 0), (7, 7), 360, (0.8, 0.6, 0.62))
    room(0.06)


def morning(panes, tilt=8):
    sun(panes, 38, 152, tilt, (1.0, 0.8, 0.58), 8.5)
    lamp((-3, 9, 6), (0, 0, 0), (8, 8), 1500, (0.78, 0.88, 1.0))
    room(0.45)


def music(x, z, turn):
    """The sleeve, and the record out of it as far as its label."""
    put(record, x + 0.74, z - 0.04, 0, 0.03)
    note("label", 2 * LABEL, 2 * LABEL, x + 0.74, z - 0.04, 0, 0.056)
    card("sleeve", 1.55, 1.55, x, z, turn, 0.06, 0.03)


def tapes(x, z, scale=1.0):
    """The cassettes slide, so the page draws them itself, from the picture of
    one, and only has to know where they lie."""
    slots = ((0, 0.5), (0.04, -0.4), (-0.02, 0.3), (0.02, -0.6), (0.01, 0.4))
    for i, (aside, turn) in enumerate(slots):
        up = z - i * 0.32 * scale
        size = (2.1 * scale, 0.29 * scale)
        note(f"tape-{i + 1}", *size, x + aside * scale, up, turn, 0.16)


def cassette():
    """One of them, alone in the sun: the page has the rest from it."""
    smoke = plastic("smoke", (0.035, 0.03, 0.028), gloss=0.22)
    low, top = (-1.05, 0, -0.145), (1.05, 0.16, 0.145)
    put(lambda: box("case", low, top, smoke, 0.012, 3), 0, 0)
    card("label", 1.98, 0.23, 0, 0, 0, 0.156, 0.008)
    note("case", 2.1, 0.29, 0, 0, 0, 0.16)
    evening((((-3, 3),), ((-5, 5),)), 0)


def calling(x, z, turn, scale=1.0):
    put(phone, x, z, turn, scale=scale)
    note("phone", 0.98 * scale, 2.12 * scale, x, z, turn, 0.095)


def evening_wide():
    tapes(-3.42, 0.56)
    music(-1.1, -0.02, -4)
    card("angel", 1.5, 1.5, 0.86, 0.42, 7)
    printout(2.2, 0.32, -4)
    put(stone, 2.62, -0.62, -8, 0.05)
    put(headphones, 3.88, 0.62, -9, scale=0.8)
    put(keyboard, 1.15, -1.85, 3)
    calling(3.85, -1.72, -9)
    put(lambda: mug(True), -1.45, -1.75, 130)
    evening((((-1.5, 0.35), (0.62, 2.5)), ((-4.6, -1.85), (-1.58, 1.17), (1.44, 4.2))))


def evening_tall():
    card("angel", 1.4, 1.4, 1.0, 2.98, 7)
    music(-0.76, 2.76, -4)
    tapes(-0.2, 1.62, 1.3)
    printout(-0.72, -3.82, 3, 0.88)
    put(stone, -0.3, -4.92, -8, 0.03, 0.85)
    put(headphones, -0.7, -5.68, 12, scale=0.82)
    calling(0.93, -4.35, -6, 1.25)
    evening(
        (
            ((-6.4, -4.6), (-4.4, -2.5), (0, 2.1), (2.3, 4.3), (4.5, 6.6)),
            ((-1.9, 0.1), (0.3, 1.9)),
        ),
        -6,
    )


def morning_wide():
    card("sleeve", 1.55, 1.55, -3.4, -0.12, 5, 0, 0.05)
    card("angel", 1.5, 1.5, -1.3, 0.2, -6)
    printout(1.0, 0.22, 3)
    put(stone, 1.62, -0.72, 20, 0.05)
    put(headphones, 3.3, 0.35, -14, scale=0.8)
    put(keyboard, 0.6, -2.05, -1.5)
    calling(3.85, -1.72, -9)
    put(lambda: mug(False), -2.0, -1.75, 200)
    morning(
        (
            ((-3.1, -0.95), (-0.68, 1.45), (1.72, 3.9)),
            ((-5.4, -2.2), (-1.9, 1.3), (1.6, 4.8)),
        )
    )


def morning_tall():
    printout(-0.45, -0.5, 3, 1.02)
    put(stone, 0.3, -1.5, 20, 0.05)
    put(lambda: mug(False), 1.22, 0.42, 200)
    put(headphones, 0.86, -2.6, -14, scale=0.8)
    card("sleeve", 1.35, 1.35, -0.96, -2.62, 6, 0, 0.05)
    morning((((-4.2, -1.5), (-1.25, 1.4), (1.65, 4.2)), ((-1.9, 0.2), (0.45, 2.2))))


# Each view: what lies there, how wide and high its frame is in units, and how
# much of the table there is around it: a desktop window may be of any shape.
VIEWS = {
    "evening": (evening_wide, (9.7, 6.466), (1.9, 1.4)),
    "evening-tall": (evening_tall, (3.55, 13.4), (1, 1)),
    "morning": (morning_wide, (9.7, 6.466), (1.9, 1.4)),
    "morning-tall": (morning_tall, (3.55, 7.6), (1, 1)),
    "cassette": (cassette, (2.4, 0.6), (1, 1)),
}
