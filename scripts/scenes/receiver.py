"""The telephone of CustomerAI for a letter: its handset bent round and stood on
end reads as a "c", the cups being the ends of it."""

import math

import bpy  # isort: skip -- brings the other one with it
import customerai
from desk import at
from materials import Material, metal, plastic
from mathutils import Matrix, Vector
from shapes import bezier
from shoot import outline

# How tightly it is bent, and how far out of the wall it stands.
RADIUS, OUT = 1.3, 1.75


def heavier(spot, grip):
    """As heavy as the letters beside it: the grip, and less so the cups."""
    wide, thick = (1.6, 2.2) if grip else (1.35, 1.12)
    along = spot.x if grip else math.copysign(0.83, spot.x)
    middle = 0.30 - 0.26 * min(1.02, abs(spot.x)) ** 2.4 if grip else 0.1
    return Vector(
        (
            along + (spot.x - along) * 1.3,
            0.52 + (spot.y - 0.52) * wide,
            middle + (spot.z - middle) * thick,
        )
    )


def bent(spot):
    """What ran along the handset goes round, and what was its top is its left."""
    turn, far = -spot.x / RADIUS, RADIUS + spot.z
    return Vector((far * math.cos(turn) - RADIUS, spot.y, far * math.sin(turn)))


def cord(end, over, falls, bakelite, steel):
    """From the handset `over` the edge of the shelf, to the plug it ends in."""
    clear = over + Vector((0, 0.32, 0))
    loose, _ = customerai.plug(clear + at(0, -falls), bakelite, steel, -30)
    turn = over + Vector((0, 0.02, 0.1))
    lies = bezier(
        end, end + at(-0.1, -0.12, 0.5), turn + Vector((0, -0.7, 0.06)), turn, 40
    )
    hangs = bezier(
        turn, clear + at(0, -0.1), loose + at(0, 0.35), loose - at(0, 0.05), 40
    )
    customerai.coil([*lies, *hangs[1:]], bakelite, turns=40)


def handset(right, up, tall):
    """Stands on the shelf `tall` units high; returns where its cord leaves, and
    what it is made of."""
    steel = metal("steel", low=0.25, high=0.5)
    bakelite = plastic("receiver", customerai.SIGNAL, gloss=0.14)
    dark = Material("dark", Base_Color=(0.008, 0.008, 0.010), Roughness=0.5)
    before = set(bpy.data.objects)
    end = customerai.handset(0, 0, 0, bakelite, dark, steel)
    bpy.context.view_layer.update()
    things = []
    for thing in set(bpy.data.objects) - before:
        if thing.name.startswith("hook"):
            bpy.data.objects.remove(thing)
            continue
        things.append(thing)
        grip = thing.dimensions.x > 1.5
        thing.data.transform(thing.matrix_world)
        thing.matrix_world = Matrix()
        for vertex in thing.data.vertices:
            vertex.co = bent(heavier(vertex.co, grip))
    bpy.context.view_layer.update()
    low, high = outline(things)
    scale = tall / (high.z - low.z)
    middle = (low + high) / 2 * scale
    move = at(right, up, OUT) - Vector((middle.x, middle.y, low.z * scale))
    for thing in things:
        thing.matrix_world = Matrix.Translation(move) @ Matrix.Scale(scale, 4)
    return bent(end) * scale + move, bakelite, steel
