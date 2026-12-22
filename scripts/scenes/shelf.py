"""What the works open with: the heading in thick letters on two shelves, or four
on a phone, in the last sun through the same window as on the desk (desk.py).
It has as many letters as there are projects, so each letter is one of them:
some are its thing instead, by others it stands. The wall is at y = 0. The page
lays the names of the projects on the white tags.
"""

import math
from collections import namedtuple

import bpy  # isort: skip -- brings the other one with it
import g3
import mosh
import receiver
import redstone
import reed
import trellis
from balansear import GREEN, signal
from desk import at, card, note, oak_board, sun
from lettering import Lettering
from materials import Material, metal, plastic
from mathutils import Matrix, Vector
from shapes import box, painted_wall
from shoot import lamp, look, outline, room
from train import corrugated, wagon

DEEP, THICK = 3.3, 0.5
EM, BACK, FACE = 4.4, 1.0, 2.35
TAG = 0.36

BRICK = (0.075, 0.03, 0.02), (0.16, 0.07, 0.045)
CREAM = (0.72, 0.64, 0.53)

# The letters, whose each is, and the color it takes under the hand: a thing in
# the place of a letter gets a lamp of its own instead.
SPELL = (
    ("S", "redstone", "#d8281c"),
    ("e", "moss", "#7fe08f"),
    ("l", "mosh", None),
    ("e", "shield", "#7d9dff"),
    ("c", "customerai", None),
    ("t", "whispertocode", "#8fb4d8"),
    ("e", "cosymc", "#35c9c0"),
    ("d", "trellis", "#f0862e"),
    ("w", "balansear", "#1f5fd8"),
    ("o", "reed", None),
    ("r", "eugen-hergert", "#8fb868"),
    ("k", "naturalis-by-anastasiia", "#f2a584"),
    ("s", "g3", "#f2b91d"),
)

# A letter in its place: its middle, its width and height, the shelf it is on.
Spot = namedtuple("Spot", "middle wide tall up")


def kind(thing):
    return thing.name.split(".")[0]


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


def drives():
    dark = Material("dark", Base_Color=(0.004, 0.004, 0.005), Roughness=0.85)
    g3.drives(metal("steel", low=0.25, high=0.5), dark)


def container():
    iron = metal("iron", (0.07, 0.065, 0.065), 0.45, 0.75)
    tread = metal("tread", (0.22, 0.15, 0.11), 0.4, 0.7)
    paint = corrugated("blue", "balansear-one", (0.012, 0.075, 0.44))
    dark = Material("dark", Base_Color=(0.008, 0.008, 0.010), Roughness=0.5)
    wagon(paint, iron, dark, tread)


def green_light():
    coat = plastic("coat", (0.35, 0.36, 0.38), gloss=0.35)
    dark = Material("dark", Base_Color=(0.008, 0.008, 0.010), Roughness=0.5)
    signal((0, 0, 2.95), GREEN, "balansear-alive", coat, dark)


def linear(code):
    """A color of the stylesheets as Blender counts it."""
    parts = (int(code[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(p / 12.92 if p < 0.04 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)


def own_lamp(spot):
    light = bpy.data.lights.new("lamp", "SPOT")
    light.energy, light.color = 1900, (1.0, 0.74, 0.5)
    light.spot_size, light.spot_blend, light.shadow_soft_size = 0.62, 0.9, 0.3
    thing = bpy.data.objects.new("lamp", light)
    bpy.context.scene.collection.objects.link(thing)
    up = spot.up + spot.tall / 2
    look(thing, at(spot.middle - 1.2, up + 1.4, 6.4), at(spot.middle, up, 1.6))
    thing.hide_render = True
    return thing


class Heading:
    """The heading over several shelves. `rows` are the letters of each and how
    high it is; they begin at `left`. A cord hangs `falls` low."""

    def __init__(self, rows, left, falls):
        self.falls = falls
        self.type = Lettering(EM, BACK, FACE)
        self.cream = plastic("cream", CREAM, gloss=0.42)
        self.letters, self.lamps, self.spots = {}, {}, {}
        for up, letters in rows:
            box("shelf", (-20, 0, up - THICK), (20, DEEP, up), oak_board(), 0.02)
            right = left
            for sign, name, color in letters:
                self._letter(sign, name, color, right, up)
                right += self.type.step(sign)

    def _letter(self, sign, name, color, right, up):
        low, high, tall = self.type.box(sign)
        spot = Spot(right + (low + high) / 2, high - low, tall, up)
        self.spots[name] = spot
        if color:
            self.letters[name] = self.type.put(sign, right, up, self.cream), color
            note(f"{name}-face", spot.wide, tall, spot.middle, up + tall / 2, 0, FACE)
        else:
            self.lamps[name] = own_lamp(spot)
        thing = getattr(self, f"_{name}", None)
        if thing:
            thing(spot)
        # the cord comes down beside its tag
        aside = 0.34 if name == "customerai" else 0
        wide = max(spot.wide, 0.86) - aside
        card(name, wide, TAG, spot.middle - aside / 2, up - THICK / 2, 0, DEEP, 0.02)
        self.reach(name)
        # as far round it as its color and its light go
        middle = up + tall / 2 - 0.2
        note(
            f"{name}-turned", spot.wide + 1.6, tall + 1.3, spot.middle, middle, 0, FACE
        )

    def reach(self, name, left=0.0, right=0.0, over=0.0):
        """What of the picture leads to the project: the letter with its tag, and
        so much more around it for the thing that is there."""
        spot = self.spots[name]
        wide = spot.wide + 0.06 + left + right
        low, high = spot.up - THICK / 2 - TAG / 2, spot.up + spot.tall + over
        note(
            f"{name}-hit",
            wide,
            high - low,
            spot.middle + (right - left) / 2,
            (low + high) / 2,
            0,
            FACE,
        )

    def _redstone(self, spot):
        stand(redstone.shards, spot.middle + 0.3, FACE, spot.up, 0.42)

    def _mosh(self, spot):
        stand(mosh.tally, spot.middle, 1.4, spot.up, 0.53, lean=-4, roll=40)

    def _customerai(self, spot):
        end, *stuff = receiver.handset(spot.middle - 0.03, spot.up, 2.5)
        receiver.cord(end, at(spot.middle + 0.66, spot.up, DEEP), self.falls, *stuff)

    def _balansear(self, spot):
        up = spot.up + spot.tall - 0.05
        stand(container, spot.middle, 1.15, up, 0.84, turn=6)

    def _reed(self, spot):
        stand(reed.dispenser, spot.middle - 0.02, 1.7, spot.up, 0.86, turn=-82)

    def turn(self, name):
        """This one letter takes its color, this one thing its light."""
        for other, (letter, color) in self.letters.items():
            mine = other == name
            paint = plastic(other, linear(color), gloss=0.42) if mine else self.cream
            letter.data.materials[0] = paint.block
        for other, light in self.lamps.items():
            light.hide_render = other != name


def evening(panes, wall=-12):
    painted_wall(*BRICK)
    bpy.data.objects["wall"].location.z = wall
    sun(panes, 34, 38, 8, (1.0, 0.5, 0.2), 9)
    lamp((-4, 14, 8), (0, 0, 2), (9, 9), 2600, (0.8, 0.6, 0.62))
    room(0.14)


def shade_light(right, up, power):
    """The lower shelves are in the shade of the upper ones."""
    lamp(
        at(right - 2.5, up + 2.6, 13),
        at(right, up + 1, 1.5),
        (5, 2),
        power,
        (1, 0.62, 0.36),
    )


def wide():
    top = 4.3
    heading = Heading(((top, SPELL[:8]), (0, SPELL[8:])), -9.05, 1.3)
    spots = heading.spots
    beside = spots["trellis"].middle + spots["trellis"].wide / 2
    stand(trellis.planner, beside + 2.1, 0.6, top, 0.86, lean=-8)
    heading.reach("trellis", right=4.1)
    beside = spots["g3"].middle + spots["g3"].wide / 2
    stand(drives, beside + 1.85, 0.5, 0, 1.05, turn=30)
    heading.reach("g3", right=3.75)
    stand(green_light, -9.35, 1.3, 0, 0.98)
    heading.reach("balansear", left=0.7, over=1.2)
    shade_light(-3.5, 0, 900)
    evening(
        (
            ((-6.2, -1.3), (-0.8, 3.5), (4.0, 8.4), (8.9, 13)),
            ((-13, -7.7), (-7.2, -1.9), (-1.4, 3.9), (4.4, 12)),
        )
    )
    return heading


def tall():
    pitch = 4.5
    parts = SPELL[:4], SPELL[4:8], SPELL[8:11], SPELL[11:]
    rows = [(pitch * (3 - k), part) for k, part in enumerate(parts)]
    heading = Heading(rows, -3.1, 0.75)
    heading.reach("balansear", over=1.2)
    beside = heading.spots["g3"].middle + heading.spots["g3"].wide / 2
    stand(drives, beside + 1.45, 0.5, 0, 0.86, turn=30)
    heading.reach("g3", right=2.9)
    for up, _ in rows[1:]:
        shade_light(0, up, 650)
    evening(
        (
            ((-6, -1.6), (-1.1, 3.4), (3.9, 8.4), (8.9, 13.4), (13.9, 18)),
            ((-3.4, 0.6), (1.05, 6.4)),
        ),
        wall=-7,
    )
    return heading


# Each view: what stands there, how wide and high its frame is in units, how high
# up the middle of it is, and how much of the wall there is around it.
VIEWS = {
    "shelf": (wide, (19.6, 9.4), 3.65, (1.3, 1.9)),
    "shelf-tall": (tall, (6.7, 21.2), 7.4, (1, 1)),
}
