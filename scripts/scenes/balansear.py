"""Balansear answers with a server that is alive: a set of points on a railway,
the way to a dead one closed, and the train on its way to a healthy one."""

import math
import random

from kit import Material, Matrix, Vector, bezier, bmesh, box, camera, face, lamp, lathe, metal, np, painted_wall, plastic, printed, prism, room, scanned, scatter, sweep, tube, turned

# The track lies too low to meet the name, so it stays with the ground.
BEHIND = ("wall", "ballast", "rail", "sleeper", "chair", "base", "arm", "weight")
GAUGE, RAIL = 0.56, 0.115
# The top of the sleepers: everything on the track stands on it.
BED = 0.02
# The middle of a container over the sleepers.
LOAD = RAIL + 0.36 + 0.07 + 0.475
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
    body = [(-foot, 0), (foot, 0), (foot, 0.012), (web, 0.03), (web, 0.078), (head, 0.088), (head, RAIL - 0.01), (-head, RAIL - 0.01), (-head, 0.088), (-web, 0.078), (-web, 0.03), (-foot, 0.012)]
    sweep("rail", path, body, rust)
    sweep("rail", path, [(-head, RAIL - 0.012), (head, RAIL - 0.012), (head * 0.94, RAIL), (-head * 0.94, RAIL)], bright)


def sleepers(paths):
    """Timbers under the track; long ones where two tracks share them."""
    timber = Material("timber")
    timber.color(timber.blend(timber.noise(4, 8, timber.each()[1], (0.3, 3, 3)), (0.022, 0.017, 0.015), (0.10, 0.075, 0.058)))
    timber.rough(0.85).bump(timber.noise(9, 6, stretch=(0.15, 2, 2)), 0.03)
    iron = metal("chair", (0.16, 0.10, 0.07), 0.5, 0.8)
    hand = random.Random(2)
    into, shut, clear = paths

    def lay(place, along, long):
        turn = math.atan2(along.x, -along.y)
        plank = box("sleeper", (-long / 2, -0.085, -0.11), (long / 2, 0.085, 0), timber, 0.012, 2)
        plank.location, plank.rotation_euler = place, (0, hand.gauss(0, 0.006), turn + hand.gauss(0, 0.012))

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
                chair = box("chair", (-0.12, -0.05, 0), (0.12, 0.05, 0.016), iron, 0.004, 2)
                chair.location, chair.rotation_euler = spot, (0, 0, math.atan2(along.x, -along.y))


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
    stone.color(stone.blend(stone.span(stone.noise(1.1, 4), 0, 0.6, 0.4, 0.75), shade, (0.12, 0.075, 0.05))).bump(stone.noise(38, 4), 0.012)
    shapes = [pebble(rng) for _ in range(9)]
    scatter("ballast", shapes, np.stack([x, y, z], axis=1), turned(rng, len(x)), size, stone, False)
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


# ── the train ──


def corrugated(name, print_, color):
    """The paint of a container, with its print and its rust."""
    material = Material(name, IOR=1.5)
    grease = material.scan(scanned("SurfaceImperfections003", "Opacity"), 0.3)
    rust = material.span(material.scan(scanned("SurfaceImperfections013", "Opacity"), 0.33), 0, 1, 0.35, 0.6)
    ink, where = material.stencil(printed(print_), 2.4, 0.95, LOAD)
    paint = material.blend(material.span(grease, 0, 0.35), material.blend(material.math("MULTIPLY", where, 0.92), color, ink), tuple(0.45 * c + 0.02 for c in color))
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
    outline = [(x, deep / 2 - 0.02 + w) for x, w in front] + [(x, -deep / 2 + 0.02 - w) for x, w in reversed(front)]
    parts.append(prism("box", outline, -high / 2 + 0.05, high / 2 - 0.04, paint, "z", 0.004, 1))
    for x in (-1, 1):
        for y in (-1, 1):
            a, b = x * (long / 2 - 0.04), y * (deep / 2 - 0.04)
            parts.append(box("post", (a - 0.04, b - 0.04, -high / 2), (a + 0.04, b + 0.04, high / 2), paint, 0.008, 2))
            for z in (-1, 1):
                c = z * (high / 2 - 0.035)
                parts.append(box("corner", (a - 0.05, b - 0.05, c - 0.04), (a + 0.05, b + 0.05, c + 0.04), paint, 0.006, 2))
                parts.append(box("hole", (a - 0.02, b * 1.0 + y * 0.03, c - 0.018), (a + 0.02, b + y * 0.0515, c + 0.018), dark, 0.0))
    for z in (-high / 2, high / 2 - 0.06):
        for y in (-deep / 2, deep / 2 - 0.05):
            parts.append(box("sill", (-long / 2 + 0.05, y, z), (long / 2 - 0.05, y + 0.05, z + 0.06), paint, 0.006, 2))
        for x in (-long / 2, long / 2 - 0.05):
            parts.append(box("sill", (x, -deep / 2 + 0.05, z), (x + 0.05, deep / 2 - 0.05, z + 0.06), paint, 0.006, 2))
    parts.append(box("roof", (-long / 2 + 0.03, -deep / 2 + 0.03, high / 2 - 0.03), (long / 2 - 0.03, deep / 2 - 0.03, high / 2 - 0.012), paint, 0.004, 1))
    # the doors are at the end we see
    end = long / 2
    for y in (-0.19, 0.19):
        parts.append(box("door", (end - 0.05, y - 0.185, -high / 2 + 0.06), (end - 0.018, y + 0.185, high / 2 - 0.06), paint, 0.008, 2))
        for off in (-0.09, 0.09):
            parts.append(tube("rod", [(end + 0.004, y + off, -high / 2 + 0.05), (end + 0.004, y + off, high / 2 - 0.05)], 0.012, dark, False))
            parts.append(box("grip", (end, y + off - 0.06, -0.12), (end + 0.02, y + off + 0.02, -0.095), dark, 0.004, 1))
    return parts


def wagon(paint, iron, dark, tread):
    """A flat wagon and its load, standing on z = 0, its long side to +y."""
    parts, floor = [], RAIL + 0.36
    for part in container(paint, dark):
        part.data.transform(Matrix.Translation((0, 0, LOAD)))
        parts.append(part)
    parts.append(box("deck", (-1.3, -0.38, floor), (1.3, 0.38, floor + 0.05), iron, 0.008, 2))
    for y in (-0.40, 0.36):
        parts.append(box("beam", (-1.32, y, floor - 0.12), (1.32, y + 0.04, floor + 0.06), iron, 0.008, 2))
    for k in range(9):
        parts.append(box("rung", (-1.12 + k * 0.28 - 0.012, 0.40, floor - 0.1), (-1.12 + k * 0.28 + 0.012, 0.425, floor + 0.04), iron, 0.003, 1))
    for end in (-1, 1):
        for y in (-0.24, 0.24):
            stem = lathe("buffer", [(0.028, 0), (0.028, 0.09), (0.07, 0.095), (0.074, 0.115), (0.05, 0.128), (0, 0.13)], (0, 0, 0), (end, 0, 0), iron, 32)
            stem.data.transform(stem.rotation_euler.to_matrix().to_4x4())
            stem.rotation_euler = (0, 0, 0)
            stem.data.transform(Matrix.Translation((end * 1.32, y, floor - 0.03)))
            parts.append(stem)
        for axle in (-0.24, 0.24):
            x = end * 0.86 + axle
            for y in (-1, 1):
                wheel = [(0.03, 0.07), (0.05, 0.05), (0.13, 0.035), (0.15, 0.055), (0.17, 0.055), (0.172, 0.0), (0.195, -0.012), (0.195, -0.03), (0.15, -0.035), (0, -0.035)]
                disc = lathe("wheel", wheel, (0, 0, 0), (0, y, 0), tread, 48)
                disc.data.transform(disc.rotation_euler.to_matrix().to_4x4())
                disc.rotation_euler = (0, 0, 0)
                disc.data.transform(Matrix.Translation((x, y * GAUGE / 2, RAIL + 0.172)))
                parts.append(disc)
                hub = box("journal", (x - 0.05, y * 0.36 - 0.03, RAIL + 0.12), (x + 0.05, y * 0.36 + 0.03, RAIL + 0.23), iron, 0.01, 2)
                parts.append(hub)
        side = [(-0.36, 0.19), (-0.30, 0.25), (-0.12, 0.25), (-0.08, 0.32), (0.08, 0.32), (0.12, 0.25), (0.30, 0.25), (0.36, 0.19), (0.30, 0.13), (0.17, 0.13), (0.10, 0.06), (-0.10, 0.06), (-0.17, 0.13), (-0.30, 0.13)]
        for y in (-0.38, 0.34):
            parts.append(prism("bogie", [(end * 0.86 + a, RAIL + b) for a, b in side], y, y + 0.045, iron, "y", 0.01, 2))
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
        part.location, part.rotation_euler = (places["fore"] + places["rear"]) / 2, (0, 0, turn)


# ── the signals ──


def signal(right, out, tall, lit, print_, coat, dark):
    foot = at(right, out, -0.12)
    lathe("post", [(0.13, 0), (0.13, 0.05), (0.06, 0.08), (0.042, 0.12), (0.042, tall), (0.055, tall + 0.01), (0, tall + 0.05)], foot, (0, 0, 1), coat, 32)
    top = foot + Vector((0, 0.09, tall - 0.34))
    head = [(a, b) for a, b in capsule(0.36, 0.74)]
    prism("head", [(top.x + a, top.z + b) for a, b in head], top.y - 0.03, top.y + 0.02, dark, "y", 0.008, 2)
    prism("case", [(top.x + a * 0.72, top.z + b * 0.8) for a, b in head], top.y - 0.16, top.y - 0.02, dark, "y", 0.02, 2)
    for up, color in ((0.17, RED), (-0.17, GREEN)):
        on = color == lit
        glass = Material("lens", Base_Color=tuple(c * (0.9 if on else 0.05) for c in color), Roughness=0.12, Coat_Weight=1.0, Emission_Strength=3.0 if on else 0.0)
        glass.feed(color, glass.shader.inputs["Emission Color"])
        place = (top.x, top.y + 0.02, top.z + up)
        lathe("lens", [(0.088, 0), (0.085, 0.012), (0.06, 0.03), (0.03, 0.038), (0, 0.04)], place, (0, 1, 0), glass, 48)
        lathe("ring", [(0.088, 0), (0.088, 0.03), (0.105, 0.03), (0.105, 0)], place, (0, 1, 0), dark, 48)
        hood = [(0.105 * math.cos(t), 0.105 * math.sin(t)) for t in (math.radians(200 - 220 * k / 24) for k in range(25))]
        hood += [(0.097 * math.cos(t), 0.097 * math.sin(t)) for t in (math.radians(-20 + 220 * k / 24) for k in range(25))]
        prism("hood", [(place[0] + a, place[2] + b) for a, b in hood], place[1], place[1] + 0.2, dark, "y")
    lamp((top.x, top.y + 0.5, top.z + (0.17 if lit == RED else -0.17)), (top.x, top.y + 3, top.z - 1.6), (0.15, 0.15), 14, lit)
    plate = Material("plate", Roughness=0.35)
    plate.color(plate.picture(printed(print_)))
    wide, high, z = 1.10, 0.50, top.z - 0.70
    box("back", (top.x - wide / 2, top.y - 0.05, z - high / 2), (top.x + wide / 2, top.y - 0.022, z + high / 2), dark, 0.01, 2)
    face("plate", [(top.x + wide / 2 - 0.01, top.y - 0.02, z - high / 2 + 0.01), (top.x - wide / 2 + 0.01, top.y - 0.02, z - high / 2 + 0.01), (top.x - wide / 2 + 0.01, top.y - 0.02, z + high / 2 - 0.01), (top.x + wide / 2 - 0.01, top.y - 0.02, z + high / 2 - 0.01)], plate)


def capsule(wide, high):
    turns = [math.radians(a) for a in range(0, 181, 12)]
    r = wide / 2
    return [(r * math.cos(t), high / 2 - r + r * math.sin(t)) for t in turns] + [(-r * math.cos(t), -high / 2 + r - r * math.sin(t)) for t in turns]


def stop(path, iron):
    """Where the closed track ends: a beam in red and white."""
    end, along = path[-1], (path[-1] - path[-2]).normalized()
    side = along.cross(Vector((0, 0, 1)))
    paints = [plastic("red", (0.55, 0.02, 0.012)), plastic("white", (0.75, 0.73, 0.68))]
    turn = math.atan2(side.y, side.x)
    for k in range(6):
        block = box("beam", (-0.09, -0.05, -0.11), (0.09, 0.05, 0.11), paints[k % 2], 0.004, 2)
        block.location, block.rotation_euler = end + side * (k - 2.5) * 0.18 + Vector((0, 0, 0.5)), (0, 0, turn)
    for a in (-GAUGE / 2, GAUGE / 2):
        root = end + side * a
        tube("strut", [root - along * 0.5 + Vector((0, 0, 0.1)), root + Vector((0, 0, 0.5)), root + along * 0.3 + Vector((0, 0, 0.08))], 0.035, iron, False)


def lever(place, iron, dark):
    """What the points are thrown by, its weight fallen to the open way."""
    box("base", (place.x - 0.16, place.y - 0.12, -0.08), (place.x + 0.16, place.y + 0.12, 0.10), iron, 0.02, 3)
    white, foot = plastic("weight", (0.75, 0.73, 0.68)), Vector((place.x, place.y, 0.08))
    tip = foot + Vector((-0.40, 0.05, 0.30))
    tube("arm", [foot, tip], 0.022, dark, False)
    lathe("weight", [(0, -0.04), (0.075, -0.036), (0.088, -0.024), (0.088, 0.024), (0.075, 0.036), (0, 0.04)], foot.lerp(tip, 0.72), (0, 1, 0.1), white, 48)


def build():
    paths = into, shut, clear = ways()
    painted_wall((0.010, 0.026, 0.075), (0.022, 0.052, 0.135))
    ballast(paths)
    sleepers(paths)
    rust, bright = metal("rust", (0.17, 0.085, 0.05), 0.55, 0.85), metal("bright", (0.66, 0.67, 0.70), 0.12, 0.32)
    half = GAUGE / 2
    # the way in and the outer rails run on; the two inner ones start as blades
    rail(aside(into, half), rust, bright)
    rail(aside(into, -half), rust, bright)
    rail(aside(shut, -half), rust, bright)
    rail(aside(clear, half), rust, bright)
    rail(aside(shut, half, -0.09), rust, bright)
    rail(aside(clear, -half, 0.03), rust, bright)

    iron, dark = metal("iron", (0.07, 0.065, 0.065), 0.45, 0.75), Material("dark", Base_Color=(0.008, 0.008, 0.010), Roughness=0.5)
    tread = metal("tread", (0.22, 0.15, 0.11), 0.4, 0.7)
    couple(wagon(corrugated("blue", "balansear-one", (0.012, 0.075, 0.44)), iron, dark, tread), clear, 2.15)
    couple(wagon(corrugated("ochre", "balansear-two", (0.50, 0.20, 0.02)), iron, dark, tread), clear, 5.05)
    coat = plastic("coat", (0.35, 0.36, 0.38), gloss=0.35)
    signal(-0.98, 1.7, 1.78, RED, "balansear-down", coat, dark)
    signal(1.35, 1.75, 2.95, GREEN, "balansear-alive", coat, dark)
    stop(shut, iron)
    lever(at(-1.75, 3.95), iron, dark)

    lamp((7.0, 7.0, 6.0), (0, 2.8, 0.4), (1.4, 1.4), 900, (0.70, 0.83, 1.0))
    lamp((-6.5, 5.0, 2.6), (-1.0, 2.8, 0.6), (0.7, 1.6), 330, (1.0, 0.66, 0.38))
    lamp((3.5, 1.6, 6.0), (-0.5, 0, 1.2), (4.0, 0.6), 260, (0.45, 0.62, 1.0))
    room(0.05)
    camera((-0.55, 2.7, 0.95), 4, 22, 17.6, shift=(-0.13, 0), focus=0.5, blur=0.42)
