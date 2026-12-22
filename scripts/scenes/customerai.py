"""CustomerAI, a canvas where a conversation is wired up node by node: the
canvas is a pegboard, the nodes are modules patched together with cables, and
the last cable is the cord of an operator's telephone."""

import math

from files import printed, scanned
from materials import Material, metal, plastic
from mathutils import Vector
from shapes import bezier, face, lathe, mesh, prism, rounded, tube
from shoot import camera, lamp, room

BEHIND = ("board", "back")
STEP, HOLE, THICK = 0.25, 0.034, 0.05
# How far the front of a module stands off the board.
FRONT = 0.34

TEAL, BLUE, SIGNAL = (0.01, 0.22, 0.15), (0.02, 0.13, 0.42), (0.62, 0.075, 0.012)


def at(right, out, up):
    """A place on the board as it is seen: how far right, out and up."""
    return Vector((-right, out, up))


def board():
    """Painted hardboard with a hole at every step, like the dots of the canvas."""
    paint = Material("board", IOR=1.45)
    marks = paint.scan(scanned("SurfaceImperfections003", "Opacity"), 0.12)
    dust = paint.scan(scanned("SurfaceImperfections015", "Opacity"), 0.2, 0.5)
    paint.color(
        paint.blend(
            paint.span(marks, 0, 0.5, 0.2, 0.9), (0.74, 0.67, 0.55), (0.54, 0.46, 0.34)
        )
    )
    paint.rough(paint.span(dust, 0.38, 0.62)).bump(paint.noise(26, 3), 0.0016)
    points, faces, count = [], [], 16
    half = STEP / 2
    rings = ((HOLE + 0.008, 0.0), (HOLE, -0.007), (HOLE, -THICK))
    for row in range(-24, 25):
        for column in range(-36, 37):
            first = len(points)
            x, z = column * STEP, row * STEP
            for k in range(count):
                turn = 2 * math.pi * (k + 0.5) / count
                a, b = math.cos(turn), math.sin(turn)
                reach = half / max(abs(a), abs(b))
                points.append((x + a * reach, 0, z + b * reach))
            for radius, depth in rings:
                points += [
                    (x + radius * math.cos(t), depth, z + radius * math.sin(t))
                    for t in (2 * math.pi * (k + 0.5) / count for k in range(count))
                ]
            for ring in range(3):
                faces += [
                    (
                        first + ring * count + k,
                        first + ring * count + (k + 1) % count,
                        first + (ring + 1) * count + (k + 1) % count,
                        first + (ring + 1) * count + k,
                    )
                    for k in range(count)
                ]
            # the corners each square still lacks
            corners = len(points)
            points += [
                (x + a * half, 0, z + b * half)
                for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))
            ]
            for quarter in range(4):
                k = first + quarter * 4 + 1
                faces.append((k, corners + quarter, k + 1))
    mesh("board", points, faces, paint, False)
    shade = Material("back", Base_Color=(0.02, 0.017, 0.014), Roughness=0.9)
    mesh(
        "back",
        [(-30, -0.4, -20), (30, -0.4, -20), (30, -0.4, 20), (-30, -0.4, 20)],
        [(0, 1, 2, 3)],
        shade,
        False,
    )


def enamel(name, print_=None):
    """The black of the modules, with what is printed on it."""
    material = Material(name, IOR=1.5)
    grease = material.scan(scanned("SurfaceImperfections003", "Opacity"), 0.4, 0.3)
    black = (0.011, 0.011, 0.012)
    if print_:
        node = material.picture(printed(print_)).node
        material.color(
            material.blend(node.outputs["Alpha"], black, node.outputs["Color"])
        )
    else:
        material.color(black)
    material.rough(material.span(grease, 0.3, 0.62))
    return material.bump(material.noise(55, 2), 0.0007)


class Module:
    """A node: its size, and sockets by name in the units of its label."""

    def __init__(self, name, left, top, width, height, sockets, steel, dark):
        self.left, self.top, self.sockets = left, top, sockets
        middle = (-(left + width / 2), top - height / 2)
        prism(
            "module",
            rounded(width, height, 0.07, middle),
            FRONT - 0.2,
            FRONT,
            enamel(name),
            "y",
            0.018,
            4,
        )
        for side in (-1, 1):
            prism(
                "peg",
                rounded(
                    0.12,
                    0.12,
                    0.055,
                    (middle[0] + side * (width / 2 - 0.25), middle[1]),
                ),
                -0.05,
                FRONT - 0.15,
                steel,
                "y",
            )
        inset, out = 0.0, FRONT + 0.0015
        low, high = top - height + inset, top - inset
        face(
            "print",
            [
                at(left + inset, out, low),
                at(left + width - inset, out, low),
                at(left + width - inset, out, high),
                at(left + inset, out, high),
            ],
            enamel(f"{name}-print", f"customerai-{name}"),
        )
        for socket in sockets:
            place = self.socket(socket)
            lathe(
                "nut",
                [
                    (0.034, 0.012),
                    (0.036, 0.024),
                    (0.052, 0.026),
                    (0.066, 0.02),
                    (0.072, 0.006),
                    (0.073, -0.01),
                ],
                place,
                (0, 1, 0),
                steel,
                48,
            )
            lathe("bore", [(0.036, 0.014), (0, 0.013)], place, (0, 1, 0), dark, 24)

    def socket(self, name):
        right, down = self.sockets[name]
        return at(self.left + right, FRONT, self.top - down)


def plug(place, color, steel, droop=0.0):
    """A jack in its socket; returns where its cable leaves and which way."""
    way = Vector((0, 1, -droop)).normalized()
    lathe(
        "tip",
        [(0.03, 0.0), (0.03, 0.05), (0.05, 0.055), (0.05, 0.12), (0.03, 0.125)],
        place,
        way,
        steel,
        32,
    )
    sleeve = [
        (0.03, 0.12),
        (0.058, 0.122),
        (0.062, 0.13),
        (0.060, 0.32),
        (0.052, 0.36),
        (0.04, 0.37),
    ]
    for ring in range(4):
        sleeve += [
            (0.04, 0.385 + ring * 0.035),
            (0.036, 0.39 + ring * 0.035),
            (0.036, 0.405 + ring * 0.035),
            (0.039, 0.41 + ring * 0.035),
        ]
    lathe("sleeve", [*sleeve, (0.027, 0.53)], place, way, color, 32)
    return place + way * 0.5, way


def patch(one, two, color, steel, sag=0.6, lift=0.35, aside=0.0):
    """A cable between two sockets, hanging as far as it is long; it can come to
    the second one from `aside`, clear of what is printed there."""
    rubber = plastic("cable", color, gloss=0.35)
    (start, away), (end, back) = (
        plug(one, rubber, steel, 0.12),
        plug(two, rubber, steel, 0.12),
    )
    down = Vector((0, 0, -sag))
    tube(
        "cable",
        bezier(
            start - away * 0.06,
            start + away * lift + down * 0.8,
            end + back * lift + down + at(-aside, 0, 0),
            end - back * 0.06,
            30,
        ),
        0.027,
        rubber,
    )


def coil(path, color, radius=0.085, turns=44, lead=0.1):
    """A telephone cord: straight where it is held, wound in between."""
    points, count = [], turns * 14
    length = len(path) - 1
    for i in range(count + 1):
        share = i / count
        spot = min(int(share * length), length - 1)
        middle = path[spot].lerp(path[spot + 1], share * length - spot)
        along = (path[min(spot + 2, length)] - path[max(spot - 1, 0)]).normalized()
        side = along.cross(Vector((0, 1, 0.001))).normalized()
        other = along.cross(side)
        turn = 2 * math.pi * turns * share
        wide = radius * min(1, share / lead, (1 - share) / lead)
        points.append(
            middle + side * wide * math.cos(turn) + other * wide * math.sin(turn)
        )
    tube("cord", points, 0.026, color)


def handset(right, up, tilt, bakelite, dark, steel):
    """Lies on two hooks, the way it is picked up."""
    turn = math.radians(tilt)

    def put(along, out, high):
        return at(
            right + along * math.cos(turn) + high * math.sin(turn),
            out,
            up - along * math.sin(turn) + high * math.cos(turn),
        )

    out = 0.52
    points, faces, around, steps = [], [], 28, 40
    for i in range(steps + 1):
        along = -1.02 + 2.04 * i / steps
        bend = 0.30 - 0.26 * abs(along) ** 2.4
        thick = 0.105 + 0.05 * abs(along) ** 3
        wide = 0.15 + 0.07 * abs(along) ** 3
        for k in range(around):
            a = 2 * math.pi * k / around
            c, s = math.cos(a), math.sin(a)
            points.append(
                put(
                    along,
                    out + wide * math.copysign(abs(c) ** 0.8, c),
                    bend + thick * math.copysign(abs(s) ** 0.8, s),
                )
            )
    faces += [tuple(range(around)), tuple(range(steps * around, (steps + 1) * around))]
    faces += [
        (
            i * around + k,
            i * around + (k + 1) % around,
            (i + 1) * around + (k + 1) % around,
            (i + 1) * around + k,
        )
        for i in range(steps)
        for k in range(around)
    ]
    parts = [mesh("handset", points, faces, bakelite)]
    for side in (-1, 1):
        place, base = put(side * 0.86, out, 0.16), put(side * 0.80, out, -0.24)
        way = base - place
        parts.append(
            lathe(
                "handset",
                [
                    (0, -0.10),
                    (0.16, -0.09),
                    (0.25, -0.03),
                    (0.30, 0.08),
                    (0.315, 0.20),
                    (0.315, 0.25),
                    (0, 0.25),
                ],
                place,
                way,
                bakelite,
            )
        )
        lathe(
            "cap",
            [
                (0.29, 0.25),
                (0.325, 0.262),
                (0.335, 0.28),
                (0.335, 0.36),
                (0.32, 0.395),
                (0.28, 0.41),
                (0, 0.42),
            ],
            place,
            way,
            bakelite,
        )
        lathe("seam", [(0.312, 0.24), (0.312, 0.27)], place, way, dark)
    # one casting: the grip runs into the cups
    whole, *cups = parts
    for cup in cups:
        join = whole.modifiers.new("cup", "BOOLEAN")
        join.operation, join.object, join.solver = "UNION", cup, "EXACT"
        cup.hide_render = cup.hide_viewport = True
        cup.name = "cutter"
    remesh = whole.modifiers.new("cast", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.use_smooth_shade = "VOXEL", 0.016, True
    smooth = whole.modifiers.new("smooth", "SMOOTH")
    smooth.factor, smooth.iterations = 0.5, 14
    for side in (-1, 1):
        x, z = side * 0.42, 0.10
        hook = [
            put(x, -0.05, z - 0.03),
            put(x, 0.3, z - 0.03),
            put(x, 0.62, z - 0.03),
            put(x, 0.76, z),
            put(x, 0.78, z + 0.12),
        ]
        tube("hook", hook, 0.032, steel)
    return put(-0.98, out, -0.02)


def build():
    board()
    steel, dark = (
        metal("steel", low=0.15, high=0.4),
        Material("dark", Base_Color=(0.004, 0.004, 0.004), Roughness=0.9),
    )
    hello = Module(
        "hello",
        -0.5,
        2.4,
        1.75,
        0.98,
        {"in": (0.15, 0.17), "next": (1.6, 0.8)},
        steel,
        dark,
    )
    topic = Module(
        "topic",
        0.75,
        0.95,
        2.0,
        1.62,
        {
            "in": (0.15, 0.17),
            "order": (1.85, 0.94),
            "other": (1.85, 1.19),
            "silent": (1.85, 1.44),
        },
        steel,
        dark,
    )
    tool = Module(
        "tool",
        3.05,
        1.85,
        1.75,
        0.98,
        {"in": (0.15, 0.17), "done": (1.6, 0.8)},
        steel,
        dark,
    )
    person = Module(
        "person",
        3.05,
        0.05,
        1.75,
        0.98,
        {"in": (0.15, 0.17), "operator": (1.6, 0.8)},
        steel,
        dark,
    )

    patch(
        at(-9, FRONT, 3.4),
        hello.socket("in"),
        (0.035, 0.035, 0.04),
        steel,
        1.5,
        aside=1.2,
    )
    patch(hello.socket("next"), topic.socket("in"), TEAL, steel, 0.3, aside=0.35)
    patch(topic.socket("order"), tool.socket("in"), BLUE, steel, 0.5, aside=0.9)
    patch(topic.socket("other"), person.socket("in"), BLUE, steel, 0.62, aside=0.3)

    bakelite = plastic("handset", SIGNAL, gloss=0.14)
    end = handset(1.95, -1.7, -5, bakelite, dark, steel)
    start, away = plug(person.socket("operator"), bakelite, steel, 0.12)
    coil(
        bezier(
            start - away * 0.05,
            start + at(0.0, 0.5, -1.9),
            end + at(-0.9, 0.35, -1.1),
            end,
            60,
        ),
        bakelite,
    )

    lamp((5.5, 6.5, 6.5), (-2.0, 0, -0.2), (0.8, 0.8), 1500, (1.0, 0.91, 0.78))
    lamp((-8, 6.5, 1.0), (-1.5, 0, -0.5), (1.2, 5.0), 230, (0.82, 0.90, 1.0))
    room(0.2)
    camera((-0.55, 0.3, -0.05), 13, 3, 22.0, shift=(0.005, 0), focus=0.1, blur=0.2)
