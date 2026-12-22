"""Trellis, field service: the day's visits on a dispatcher's board, and the
sheet a customer has signed for one of them."""

import math

from files import printed, scanned
from materials import Material, label, metal, plastic
from mathutils import Vector
from shapes import box, face, lathe, mesh, painted_wall, prism, rounded
from shoot import camera, lamp, room

BEHIND = ("wall",)
# The board: its size, and how far its face stands out from the wall.
WIDE, HIGH, OUT = 4.0, 3.3, 0.2
# What labels.html prints on it: where the hours and the rows begin, and their size.
HOURS, HOUR = 0.8, 0.38
ROWS, ROW = 0.55, 0.6
THICK = 0.075
PLANNED, ON_SITE, DONE = (0.02, 0.13, 0.56), (0.80, 0.25, 0.012), (0.012, 0.26, 0.10)
# An order, its technician, its first hour, how many hours, and how it stands.
VISITS = (
    ("411", 0, 8, 2, DONE),
    ("440", 0, 10.5, 2.5, DONE),
    ("476", 0, 13.5, 2.5, PLANNED),
    ("441", 1, 9, 3, ON_SITE),
    ("475", 1, 12.5, 2, PLANNED),
    ("442", 2, 8, 2.5, DONE),
)


def on_board(right, down, out=0.0):
    """A place by its distance from the board's top left corner."""
    return Vector((WIDE / 2 - right, OUT + out, HIGH / 2 - down))


def board():
    steel = metal("aluminium", (0.70, 0.69, 0.67), 0.25, 0.5)
    dark = Material("dark", Base_Color=(0.02, 0.018, 0.016), Roughness=0.6)
    x, z = WIDE / 2, HIGH / 2
    box("back", (-x, 0.05, -z), (x, OUT - 0.005, z), dark, 0)
    face(
        "face",
        [on_board(0, HIGH), on_board(WIDE, HIGH), on_board(WIDE, 0), on_board(0, 0)],
        label("face", "trellis-board", 0.1, 0.03, (0.5, 0.47, 0.42)),
    )
    rim, front = 0.085, OUT + 0.035
    for side in (-1, 1):
        low, high = sorted((side * x, side * (x + rim)))
        box("rim", (low, 0.03, -z), (high, front, z), steel, 0.014)
        low, high = sorted((side * z, side * (z + rim)))
        box("rim", (-x, 0.03, low), (x, front, high), steel, 0.014)
        for top in (-1, 1):
            middle = (side * (x + rim / 2 - 0.02), top * (z + rim / 2 - 0.02))
            prism(
                "corner",
                rounded(0.17, 0.17, 0.05, middle),
                0.02,
                front + 0.012,
                dark,
                "y",
                0.014,
            )
    # the tray, and a marker left on it
    box("tray", (0.1, OUT, -z - 0.09), (1.7, OUT + 0.36, -z - 0.06), steel, 0.01)
    box("tray", (0.1, OUT + 0.33, -z - 0.09), (1.7, OUT + 0.36, -z), steel, 0.01)
    barrel, cap = (
        plastic("barrel", (0.80, 0.78, 0.74)),
        plastic("cap", (0.72, 0.13, 0.01)),
    )
    at, along = Vector((1.45, OUT + 0.17, -z + 0.005)), Vector((-1, 0.05, 0))
    lathe(
        "barrel",
        [(0, 0), (0.06, 0), (0.065, 0.01), (0.065, 0.62), (0, 0.62)],
        at,
        along,
        barrel,
        48,
    )
    lathe(
        "cap",
        [(0.07, 0), (0.07, 0.3), (0.06, 0.33), (0, 0.33)],
        at + along * 0.6,
        along,
        cap,
        48,
    )


def visit(order, middle, hours, paint, turn=0.0):
    """A magnet as long as the visit."""
    length, high = hours * HOUR - 0.025, 0.44
    skin = plastic(f"visit-{order}", paint, gloss=0.3)
    skin.printed_over(printed(f"trellis-{order}"), 0.7, 0.4)
    magnet = prism(
        f"visit-{order}", rounded(length, high, 0.05), 0, THICK, skin, "y", 0.014
    )
    magnet.location = middle
    magnet.rotation_euler.y = turn


def sheet(right, down, wide, high):
    """The job sheet under a magnet, its foot curling away from the board."""
    paper = Material("sheet", Roughness=0.7)
    paper.color(paper.picture(printed("trellis-sheet"))).bump(
        paper.scan(scanned("Paper001", "Displacement"), 0.7), 0.002
    )
    rows, columns = 60, 24
    points = []
    for r in range(rows + 1):
        fall = r / rows
        for c in range(columns + 1):
            side = c / columns
            lift = (
                0.012
                + 0.2 * fall**2.6 * (0.55 + 0.45 * side)
                + 0.03 * fall * (2 * side - 1) ** 2
            )
            points.append(
                on_board(right + side * wide, down + fall * high - 0.04 * fall**3, lift)
            )
    across = columns + 1
    faces = [
        (
            r * across + c,
            r * across + c + 1,
            (r + 1) * across + c + 1,
            (r + 1) * across + c,
        )
        for r in range(rows)
        for c in range(columns)
    ]
    leaf = mesh("sheet", points, faces, paper)
    leaf.rotation_euler.y = math.radians(-1.6)
    layer = leaf.data.uv_layers.new()
    for loop in leaf.data.loops:
        r, c = divmod(loop.vertex_index, across)
        layer.data[loop.index].uv = (c / columns, 1 - r / rows)
    leaf.modifiers.new("thick", "SOLIDIFY").thickness = 0.004
    button = [
        (0.115, 0),
        (0.115, 0.09),
        (0.104, 0.105),
        (0.075, 0.105),
        (0.066, 0.095),
        (0, 0.095),
    ]
    lathe(
        "button",
        button,
        on_board(right + wide / 2, down + 0.12, 0.014),
        (0, 1, 0),
        metal("button"),
        96,
    )


def planner():
    """The board with the day on it."""
    board()
    for order, row, start, hours, paint in VISITS:
        middle = on_board(
            HOURS + (start - 8 + hours / 2) * HOUR, ROWS + (row + 0.5) * ROW
        )
        visit(order, middle, hours, paint)
    # the one a dispatcher has just moved from Petr to Eva
    visit("443", on_board(2.3, ROWS + 3.5 * ROW), 2, PLANNED, math.radians(3.5))
    sheet(2.8, 1.7, 1.17, 1.58)


def build():
    painted_wall((0.27, 0.070, 0.016), (0.46, 0.145, 0.040))
    planner()
    lamp((5.5, 6.0, 5.5), (-0.3, 0, -0.1), (0.9, 0.9), 900, (1.0, 0.90, 0.76))
    lamp((-8, 7, 1), (0, 0, 0), (2, 5), 130, (0.80, 0.89, 1.0))
    lamp((-3, 9, 6), (0, 0, 0), (0.3, 6), 60, (1.0, 0.95, 0.88))
    room(0.07)
    camera((0, OUT, -0.05), 24, 5, 18.6, shift=(-0.205, 0), focus=0.1, blur=0.5)
