"""The shelf the works open with: a thing of every main project in one row, in
the last sun through the same window as on the desk (desk.py). The wall is at
y = 0 and the top of the shelf at z = 0. The page lays the names of the projects
on the white tags, and its heading on the wall, as if painted there.
"""

import math

import bpy  # isort: skip -- brings the other one with it
import customerai
import g3
import mosh
import numpy as np
import redstone
import reed
import trellis
from balansear import GREEN, signal
from desk import at, card, note, oak_board, sun
from materials import Material, metal, plastic
from mathutils import Matrix, Vector
from shapes import bezier, box, painted_wall
from shoot import lamp, room
from train import corrugated, wagon

DEEP, THICK = 3.3, 0.5
TAG = (1.9, 0.56)

BRICK = (0.075, 0.03, 0.02), (0.16, 0.07, 0.045)
CREAM = (0.6, 0.55, 0.47), (0.8, 0.75, 0.66)


def kind(thing):
    return thing.name.split(".")[0]


def outline(things):
    """The two corners of the box around `things`, as they are rendered."""
    graph = bpy.context.evaluated_depsgraph_get()
    spots = []
    for thing in things:
        made = thing.evaluated_get(graph)
        flat = np.empty(len(made.to_mesh().vertices) * 3)
        made.to_mesh().vertices.foreach_get("co", flat)
        place = np.array(thing.matrix_world)
        spots.append(flat.reshape(-1, 3) @ place[:3, :3].T + place[:3, 3])
        made.to_mesh_clear()
    spots = np.concatenate(spots)
    return Vector(spots.min(axis=0)), Vector(spots.max(axis=0))


def stand(make, right, out, up=0.0, scale=1.0, turn=0.0, lean=0.0, roll=0.0):
    """Puts what `make` builds on a shelf: its middle at `right`, its back `out`
    from the wall. It is rolled in the picture, turned about the vertical and
    leant back; a cord or a strip of paper is not what it stands on."""
    before = set(bpy.data.objects)
    make()
    things = set(bpy.data.objects) - before
    hold = bpy.data.objects.new("hold", None)
    bpy.context.scene.collection.objects.link(hold)
    for thing in things:
        thing.parent = hold
    hold.matrix_world = (
        Matrix.Rotation(math.radians(lean), 4, "X")
        @ Matrix.Rotation(math.radians(turn), 4, "Z")
        @ Matrix.Rotation(math.radians(roll), 4, "Y")
        @ Matrix.Scale(scale, 4)
    )
    bpy.context.view_layer.update()
    low, high = outline(
        thing
        for thing in things
        if thing.type in ("MESH", "CURVE")
        and not thing.hide_render
        and kind(thing) not in ("cord", "tip", "sleeve", "tickets")
    )
    hold.location = Vector((-right - (low.x + high.x) / 2, out - low.y, up - low.z))


def black():
    return Material("dark", Base_Color=(0.008, 0.008, 0.010), Roughness=0.5)


def receiver():
    """The handset of CustomerAI off its hooks, its cord over the edge."""
    steel = metal("steel", low=0.25, high=0.5)
    bakelite = plastic("receiver", customerai.SIGNAL, gloss=0.14)
    end = customerai.handset(0, 0, 0, bakelite, black(), steel)
    for thing in [t for t in bpy.data.objects if kind(t) == "hook"]:
        bpy.data.objects.remove(thing)
    # it ends in the plug that goes into the board
    loose, _ = customerai.plug(at(-1.3, -1.25, 2.75), bakelite, steel, -30)
    edge = at(-1.42, -0.26, 2.3)
    lies = bezier(end, end + at(-0.5, 0, 0.2), at(-1.6, -0.3, 1.3), edge, 40)
    hangs = bezier(
        edge, at(-1.36, -0.24, 2.85), loose + at(0, 0.3), loose - at(0, 0.05), 40
    )
    customerai.coil([*lies, *hangs[1:]], bakelite, turns=46)


def drives():
    dark = Material("dark", Base_Color=(0.004, 0.004, 0.005), Roughness=0.85)
    g3.drives(metal("steel", low=0.25, high=0.5), dark)


def container():
    iron = metal("iron", (0.07, 0.065, 0.065), 0.45, 0.75)
    tread = metal("tread", (0.22, 0.15, 0.11), 0.4, 0.7)
    paint = corrugated("blue", "balansear-one", (0.012, 0.075, 0.44))
    wagon(paint, iron, black(), tread)


def green_light():
    coat = plastic("coat", (0.35, 0.36, 0.38), gloss=0.35)
    signal((0, 0, 2.95), GREEN, "balansear-alive", coat, black())


def dispenser():
    """Stands far enough `out` for its tickets to hang clear of the shelf."""
    reed.dispenser()
    reed.tickets()


def board(up=0.0):
    box("shelf", (-20, 0, up - THICK), (20, DEEP, up), oak_board(), 0.02)


def tag(name, right, up=0.0):
    card(name, *TAG, right, up - THICK / 2, 0, DEEP, 0.02)


def glow(right, up, power, size=1.0):
    """A little warm light on what stands in the shade of something else."""
    lamp(
        at(right, up, DEEP + 3.5),
        at(right, up, DEEP),
        (size, size),
        power,
        (1, 0.8, 0.6),
    )


def evening(panes):
    painted_wall(*BRICK)
    bpy.data.objects["wall"].location.z = -12
    sun(panes, 34, 38, 8, (1.0, 0.5, 0.2), 9)
    lamp((-4, 14, 8), (0, 0, 2), (9, 9), 2600, (0.8, 0.6, 0.62))
    room(0.14)


def paint():
    """The same wall under the paint of the heading."""
    bpy.data.objects.remove(bpy.data.objects["wall"])
    painted_wall(*CREAM)
    bpy.data.objects["wall"].location.z = -12


def wide():
    board()
    stand(redstone.shards, -7.95, 0.6, scale=0.82)
    stand(receiver, -5.0, 0.9, turn=8)
    stand(drives, -2.15, 0.3, turn=32, scale=0.95)
    stand(mosh.tally, 0.45, 0.35, scale=0.6, lean=-7, roll=40)
    stand(trellis.planner, 2.95, 0.45, scale=0.72, lean=-8)
    stand(green_light, 5.35, 0.3, scale=0.95)
    stand(container, 6.35, 0.6, turn=10, scale=0.82)
    stand(dispenser, 8.45, 2.1, turn=-52, scale=0.76)
    for name, right in (
        ("redstone", -7.95),
        ("customerai", -4.85),
        ("g3", -2.15),
        ("mosh", 0.4),
        ("trellis", 2.95),
        ("balansear", 6.0),
        ("reed", 8.6),
    ):
        tag(name, right)
    glow(8.9, -0.3, 45)
    note("paint", 19.0, 3.6, 0, 3.45)
    evening(
        (
            ((-7, -2.2), (-1.7, 2.4), (2.9, 7.4)),
            ((-11, -5.7), (-5.2, 0.1), (0.6, 5.9), (6.4, 12)),
        )
    )


def tall():
    top, middle = 8.8, 4.4
    for up in (top, middle, 0):
        board(up)
    stand(redstone.shards, -1.75, 0.6, top, 0.88)
    stand(receiver, 1.55, 0.9, top, turn=8)
    stand(drives, -1.65, 0.3, middle, turn=32, scale=0.92)
    stand(mosh.tally, 0.65, 0.35, middle, 0.56, lean=-7, roll=40)
    stand(dispenser, 2.1, 2.1, middle, turn=-52, scale=0.76)
    stand(trellis.planner, -1.65, 0.45, 0, 0.7, lean=-8)
    stand(green_light, 0.85, 0.3, scale=0.95)
    stand(container, 1.8, 1.0, turn=12, scale=0.76)
    for name, right, up in (
        ("redstone", -1.75, top),
        ("customerai", 1.55, top),
        ("g3", -2.0, middle),
        ("mosh", 0.15, middle),
        ("reed", 2.2, middle),
        ("trellis", -1.65, 0),
        ("balansear", 1.65, 0),
    ):
        tag(name, right, up)
    glow(2.3, middle - 0.3, 35)
    glow(0.6, middle + 1.8, 110, 2)
    note("paint", 6.4, 5.4, 0, top + 4.4)
    evening(
        (
            ((-6, -1.6), (-1.1, 3.4), (3.9, 8.4), (8.9, 13.4), (13.9, 18)),
            ((-3.4, 0.6), (1.05, 6.4)),
        )
    )


# Each view: what stands there, how wide and high its frame is in units, how high
# up the middle of it is, and how much of the wall there is around it.
VIEWS = {
    "shelf": (wide, (19.6, 9.4), 1.6, (1.3, 1.9)),
    "shelf-tall": (tall, (6.6, 20.0), 6.6, (1, 1)),
}
