"""The shapes the scenes are built from. One unit is 10 cm."""

import math

import bpy  # isort: skip -- brings the other two with it
import bmesh
import numpy as np
from files import surface
from materials import Material
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt


def mesh(name, points, faces, material, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(p) for p in points], [], faces)
    data.materials.append(material.block)
    shape = bmesh.new()
    shape.from_mesh(data)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(data)
    shape.free()
    if smooth:
        data.shade_smooth()
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def soften(thing, width, segments=5):
    bevel = thing.modifiers.new("edges", "BEVEL")
    bevel.width = width
    bevel.segments = segments
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(30)
    bevel.harden_normals = True
    return thing


# Which way an outline faces: its two axes, and the one it is as thick along.
FACING = {"x": (1, 2, 0), "y": (0, 2, 1), "z": (0, 1, 2)}


def prism(name, outline, near, far, material, facing="x", edge=0.0, segments=5):
    """An outline drawn square to an axis, reaching from `near` to `far` along it."""
    across, up, along = FACING[facing]
    count = len(outline)
    points = []
    for depth in (near, far):
        for a, b in outline:
            point = [0.0, 0.0, 0.0]
            point[across], point[up], point[along] = a, b, depth
            points.append(point)
    faces = [tuple(range(count)), tuple(reversed(range(count, 2 * count)))]
    faces += [
        (i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count)
    ]
    thing = mesh(name, points, faces, material)
    return soften(thing, edge, segments) if edge else thing


def rounded(width, height, radius, center=(0, 0), steps=8):
    """The outline of a rectangle with round corners."""
    corners = ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
    return [
        (
            center[0]
            + side * (width / 2 - radius)
            + radius * math.cos(math.radians(start + 90 * k / steps)),
            center[1]
            + top * (height / 2 - radius)
            + radius * math.sin(math.radians(start + 90 * k / steps)),
        )
        for side, top, start in corners
        for k in range(steps + 1)
    ]


def box(name, low, high, material, edge=0.02, segments=4):
    outline = [
        (low[0], low[2]),
        (high[0], low[2]),
        (high[0], high[2]),
        (low[0], high[2]),
    ]
    return prism(name, outline, low[1], high[1], material, "y", edge, segments)


def within(spot, loop):
    """Whether a point is inside a closed outline."""
    x, y = spot
    hit = False
    for (ax, ay), (bx, by) in zip(loop, loop[1:] + loop[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def sheet(name, outline, holes, height, material, fine=0.045, thick=0.004):
    """Paper on the table: an outline with holes, as high at every point as
    `height(right, up)` says."""
    points, edges = [], []
    for loop in (outline, *holes):
        first, count = len(points), len(loop)
        points += [Vector(p) for p in loop]
        edges += [(first + k, first + (k + 1) % count) for k in range(count)]
    low, high = ([pick(p[k] for p in outline) for k in (0, 1)] for pick in (min, max))
    counts = [int((high[k] - low[k]) / fine) for k in (0, 1)]
    grid = (
        (low[0] + (i + 0.5) * fine, low[1] + (j + 0.5) * fine)
        for i in range(counts[0])
        for j in range(counts[1])
    )
    points += [Vector(spot) for spot in grid if within(spot, outline)]
    flat, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-5)

    def is_paper(face):
        middle = sum((flat[k] for k in face), Vector((0, 0))) / len(face)
        return within(middle, outline) and not any(within(middle, h) for h in holes)

    thing = mesh(
        name,
        [(-p.x, height(p.x, p.y), p.y) for p in flat],
        [tuple(face) for face in faces if is_paper(face)],
        material,
    )
    thing.modifiers.new("shell", "SOLIDIFY").thickness = thick
    thing.modifiers.new("rim", "EDGE_SPLIT").split_angle = math.radians(40)
    return thing


def lathe(name, profile, at, towards, material, segments=96):
    """A profile of (radius, height) turned about a line from `at` `towards`."""
    points = [
        (radius * math.cos(turn), radius * math.sin(turn), height)
        for radius, height in profile
        for turn in (2 * math.pi * k / segments for k in range(segments))
    ]
    faces = [
        (
            row * segments + k,
            row * segments + (k + 1) % segments,
            (row + 1) * segments + (k + 1) % segments,
            (row + 1) * segments + k,
        )
        for row in range(len(profile) - 1)
        for k in range(segments)
    ]
    thing = mesh(name, points, faces, material)
    thing.location = at
    thing.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
    return thing


def sweep(name, path, profile, material, up=Vector((0, 0, 1))):
    """A closed profile of (aside, up) drawn along a path."""
    points, count, last = [], len(profile), len(path) - 1
    for i, place in enumerate(path):
        along = (path[min(i + 1, last)] - path[max(i - 1, 0)]).normalized()
        side = along.cross(up).normalized()
        points += [place + side * a + up * b for a, b in profile]
    faces = [tuple(range(count)), tuple(range(last * count, (last + 1) * count))]
    faces += [
        (
            i * count + k,
            i * count + (k + 1) % count,
            (i + 1) * count + (k + 1) % count,
            (i + 1) * count + k,
        )
        for i in range(last)
        for k in range(count)
    ]
    return soften(mesh(name, points, faces, material), 0.006, 2)


def scatter(name, shapes, places, turns, sizes, material, smooth=True):
    """Thousands of small things as one mesh: `shapes` of (points, faces) in
    turn, each at its place, with its 3x3 turn and its size."""
    points, loops, totals, first = [], [], [], 0
    for kind, (shape, faces) in enumerate(shapes):
        own = slice(kind, None, len(shapes))
        copies = (
            np.einsum("nij,vj->nvi", turns[own], shape) * sizes[own][:, None, None]
            + places[own][:, None, :]
        )
        starts = first + np.arange(len(copies)) * len(shape)
        flat = np.concatenate([np.asarray(f) for f in faces])
        points.append(copies.reshape(-1, 3))
        loops.append((starts[:, None] + flat[None, :]).ravel())
        totals.append(np.tile([len(f) for f in faces], len(copies)))
        first += copies.shape[0] * copies.shape[1]
    points, loops, totals = (
        np.concatenate(points),
        np.concatenate(loops),
        np.concatenate(totals),
    )
    data = bpy.data.meshes.new(name)
    data.vertices.add(len(points))
    data.vertices.foreach_set("co", points.ravel().astype(np.float32))
    data.loops.add(len(loops))
    data.loops.foreach_set("vertex_index", loops.astype(np.int32))
    data.polygons.add(len(totals))
    data.polygons.foreach_set(
        "loop_start", np.concatenate([[0], np.cumsum(totals)[:-1]]).astype(np.int32)
    )
    data.update(calc_edges=True)
    data.materials.append(material.block)
    if smooth:
        data.shade_smooth()
    thing = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def turned(rng, count, normals=None, lean=0.0):
    """Turns that spin at random about `normals`, or about anything at all."""
    if normals is None:
        normals = rng.normal(size=(count, 3))
    up = normals + rng.normal(size=(count, 3)) * lean
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    side = np.cross(up, rng.normal(size=(count, 3)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    return np.stack([side, np.cross(up, side), up], axis=2)


def tube(name, path, radius, material, smooth=True):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 6
    curve.use_fill_caps = True
    curve.materials.append(material.block)
    line = curve.splines.new("NURBS" if smooth else "POLY")
    line.points.add(len(path) - 1)
    for point, place in zip(line.points, path):
        point.co = (*place, 1)
    if smooth:
        line.order_u = 4
        line.use_endpoint_u = True
        line.resolution_u = 6
    thing = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def face(name, corners, material):
    """A label on a flat rectangle; corners from its bottom left, anticlockwise."""
    thing = mesh(name, corners, [(0, 1, 2, 3)], material, False)
    places = [Vector(c) for c in corners]
    layer = thing.data.uv_layers.new()
    for loop in thing.data.loops:
        at = thing.data.vertices[loop.vertex_index].co
        nearest = min(range(4), key=lambda i: (places[i] - at).length)
        layer.data[loop.index].uv = ((0, 0), (1, 0), (1, 1), (0, 1))[nearest]
    return thing


def bezier(one, two, three, four, steps=24):
    ends = [Vector(p) for p in (one, two, three, four)]
    shares = (
        ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3)
        for t in (i / steps for i in range(steps + 1))
    )
    return [
        sum((p * s for p, s in zip(ends, share)), Vector([0] * len(one)))
        for share in shares
    ]


def screw(at, towards, material, dark, size=0.075, turn=0.0):
    lathe(
        "screw",
        [
            (size, 0),
            (size * 0.97, size * 0.24),
            (size * 0.66, size * 0.45),
            (0, size * 0.53),
        ],
        at,
        towards,
        material,
        32,
    )
    slot = box(
        "slot",
        (-size * 0.75, -size * 0.09, 0),
        (size * 0.75, size * 0.09, size * 0.56),
        dark,
        0.0,
    )
    slot.location = at
    slot.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
    slot.rotation_euler.rotate_axis("Z", turn)


def painted_wall(dark, light):
    """Painted concrete, by the colors of its stains."""
    wall = Material("wall")
    stain = wall.scan(surface("painted_concrete_02", "rough"), 0.055)
    wall.color(wall.blend(wall.span(stain, 0, 1, 0.3, 0.8), dark, light))
    wall.rough(wall.span(stain, 0.4, 0.8)).bump(
        wall.scan(surface("painted_concrete_02", "disp"), 0.055), 0.12
    )
    mesh(
        "wall",
        [(-40, 0, -5), (40, 0, -5), (40, 0, 30), (-40, 0, 30)],
        [(0, 1, 2, 3)],
        wall,
        False,
    )
