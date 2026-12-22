"""What the scenes are made with: scanned surfaces, a few shapes, lamps and a
camera. One unit is 10 cm; walls stand at y = 0 and the camera looks from +y."""

import math
from pathlib import Path

import bpy  # isort: skip -- brings the other two with it
import bmesh
import numpy as np
from mathutils import Matrix, Vector

CACHE = Path(__file__).resolve().parents[2] / "node_modules/.cache/scenes"


def scanned(name, kind):
    """A picture of an ambientCG surface fetched by scans.py."""
    return CACHE / "scans" / name / f"{name}_2K-JPG_{kind}.jpg"


def surface(name, kind):
    """A picture of a Poly Haven surface fetched by scans.py."""
    return CACHE / "scans" / name / f"{kind}.jpg"


def printed(name):
    """A label drawn by labels.mjs."""
    return CACHE / "labels" / f"{name}.png"


# ── materials ──


class Material:
    """A principled material, and the few nodes that wear it down."""

    def __init__(self, name, **inputs):
        self.block = bpy.data.materials.new(name)
        self.block.use_nodes = True
        self.tree = self.block.node_tree
        self.shader = self.tree.nodes["Principled BSDF"]
        self.bumped = None
        for key, value in inputs.items():
            self.shader.inputs[key.replace("_", " ")].default_value = (*value, 1) if key == "Base_Color" else value

    def node(self, kind, **settings):
        node = self.tree.nodes.new(kind)
        for key, value in settings.items():
            setattr(node, key, value)
        return node

    def feed(self, value, socket):
        """A socket takes another's output, a color or a number."""
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = (*value, 1) if isinstance(value, tuple) and len(socket.default_value) == 4 else value

    def math(self, operation, one, two):
        node = self.node("ShaderNodeMath", operation=operation)
        self.feed(one, node.inputs[0])
        self.feed(two, node.inputs[1])
        return node.outputs[0]

    def place(self, scale=1.0, turn=0.0, shift=None):
        mapping = self.node("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale,) * 3
        mapping.inputs["Rotation"].default_value = (turn,) * 3
        self.feed(self.node("ShaderNodeTexCoord").outputs["Object"], mapping.inputs["Vector"])
        if shift:
            self.feed(shift, mapping.inputs["Location"])
        return mapping.outputs[0]

    def scan(self, path, scale=1.0, turn=0.0, shift=None, color=False):
        """A scanned picture laid on from all sides, by the size of the thing."""
        node = self.node("ShaderNodeTexImage", projection="BOX", projection_blend=0.25)
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if color else "Non-Color"
        self.feed(self.place(scale, turn, shift), node.inputs[0])
        return node.outputs[0]

    def picture(self, path):
        """A label, laid on by the mesh's own UVs."""
        node = self.node("ShaderNodeTexImage", extension="EXTEND")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        self.feed(self.node("ShaderNodeTexCoord").outputs["UV"], node.inputs[0])
        return node.outputs[0]

    def stencil(self, path, width, height, middle=0.0):
        """A print on whatever faces the camera, `width` by `height` about a
        point as high as `middle` over the origin of the thing; returns its color, and where there is any."""
        node = self.node("ShaderNodeTexImage", extension="CLIP")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        apart = self.node("ShaderNodeSeparateXYZ")
        self.feed(self.node("ShaderNodeTexCoord").outputs["Object"], apart.inputs[0])
        flat = self.node("ShaderNodeCombineXYZ")
        self.feed(self.math("SUBTRACT", 0.5, self.math("DIVIDE", apart.outputs["X"], width)), flat.inputs["X"])
        self.feed(self.math("ADD", 0.5, self.math("DIVIDE", self.math("SUBTRACT", apart.outputs["Z"], middle), height)), flat.inputs["Y"])
        self.feed(flat.outputs[0], node.inputs[0])
        facing = self.node("ShaderNodeSeparateXYZ")
        self.feed(self.node("ShaderNodeTexCoord").outputs["Normal"], facing.inputs[0])
        return node.outputs["Color"], self.math("MULTIPLY", node.outputs["Alpha"], self.math("GREATER_THAN", facing.outputs["Y"], 0.4))

    def noise(self, scale, detail=3, shift=None, stretch=None):
        node = self.node("ShaderNodeTexNoise")
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        self.feed(self.place(stretch or 1.0, 0.0, shift), node.inputs["Vector"])
        return node.outputs[0]

    def each(self):
        """A number of its own for every copy, and a shift made of it."""
        number = self.node("ShaderNodeObjectInfo").outputs["Random"]
        shift = self.node("ShaderNodeCombineXYZ")
        for socket, size in zip(shift.inputs, (37.0, 53.0, 71.0)):
            self.feed(self.math("MULTIPLY", number, size), socket)
        return number, shift.outputs[0]

    def piece(self):
        """A number of its own for every loose piece of a mesh."""
        return self.node("ShaderNodeNewGeometry").outputs["Random Per Island"]

    def span(self, value, low, high, start=0.0, end=1.0):
        node = self.node("ShaderNodeMapRange")
        for key, number in {"From Min": start, "From Max": end, "To Min": low, "To Max": high}.items():
            node.inputs[key].default_value = number
        self.feed(value, node.inputs["Value"])
        return node.outputs[0]

    def blend(self, share, one, two):
        node = self.node("ShaderNodeMix", data_type="RGBA")
        self.feed(share, node.inputs[0])
        self.feed(one, node.inputs[6])
        self.feed(two, node.inputs[7])
        return node.outputs[2]

    def color(self, value):
        self.feed(value, self.shader.inputs["Base Color"])
        return self

    def rough(self, value):
        self.feed(value, self.shader.inputs["Roughness"])
        return self

    def bump(self, height, distance, strength=1.0):
        node = self.node("ShaderNodeBump")
        node.inputs["Distance"].default_value = distance
        node.inputs["Strength"].default_value = strength
        self.feed(height, node.inputs["Height"])
        if self.bumped:
            self.feed(self.bumped, node.inputs["Normal"])
        self.bumped = node.outputs[0]
        self.feed(self.bumped, self.shader.inputs["Normal"])
        return self


def painted_wall(dark, light):
    """Painted concrete, by the colors of its stains."""
    wall = Material("wall")
    stain = wall.scan(surface("painted_concrete_02", "rough"), 0.055)
    wall.color(wall.blend(wall.span(stain, 0, 1, 0.3, 0.8), dark, light))
    wall.rough(wall.span(stain, 0.4, 0.8)).bump(wall.scan(surface("painted_concrete_02", "disp"), 0.055), 0.12)
    mesh("wall", [(-40, 0, -5), (40, 0, -5), (40, 0, 30), (-40, 0, 30)], [(0, 1, 2, 3)], wall, False)


def plastic(name, color, dusty=None, gloss=0.22):
    """Moulded plastic that has been handled: greasy, scratched, a little dusty."""
    material = Material(name, Subsurface_Weight=0.05, Subsurface_Scale=0.12, IOR=1.5)
    grease = material.scan(scanned("SurfaceImperfections003", "Opacity"), 0.33)
    dust = material.scan(scanned("SurfaceImperfections015", "Opacity"), 0.45, 0.4)
    material.rough(material.math("ADD", material.span(grease, gloss, gloss + 0.4), material.span(dust, -0.03, 0.1)))
    material.color(material.blend(material.span(dust, 0.0, 0.1, 0.35, 1), color, dusty or tuple(0.5 * c + 0.12 for c in color)))
    material.bump(material.noise(70, 1), 0.00025)
    return material.bump(material.scan(scanned("Scratches003", "Opacity"), 0.36, 0.7), -0.0006, 0.5)


def metal(name, color=(0.62, 0.60, 0.57), low=0.2, high=0.5):
    material = Material(name, Base_Color=color, Metallic=1.0)
    material.rough(material.span(material.scan(scanned("Metal009", "Roughness"), 0.6), low, high))
    return material.bump(material.scan(scanned("Scratches005", "Opacity"), 0.6), -0.001)


def label(name, picture, gloss=0.25, worn=0.12, dirt=(0.35, 0.27, 0.13)):
    """A printed sticker."""
    material = Material(name, IOR=1.45)
    marks = material.scan(scanned("SurfaceImperfections013", "Opacity"), 0.5)
    material.color(material.blend(material.span(marks, 0, worn * 3, 0.1, 1), material.picture(printed(picture)), dirt))
    return material.rough(material.span(material.scan(scanned("SurfaceImperfections015", "Opacity"), 0.5), gloss, gloss + 0.3))


# ── shapes ──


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
    faces += [(i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count)]
    thing = mesh(name, points, faces, material)
    return soften(thing, edge, segments) if edge else thing


def rounded(width, height, radius, center=(0, 0), steps=8):
    """The outline of a rectangle with round corners."""
    corners = ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
    return [
        (
            center[0] + side * (width / 2 - radius) + radius * math.cos(math.radians(start + 90 * k / steps)),
            center[1] + top * (height / 2 - radius) + radius * math.sin(math.radians(start + 90 * k / steps)),
        )
        for side, top, start in corners
        for k in range(steps + 1)
    ]


def box(name, low, high, material, edge=0.02, segments=4):
    outline = [(low[0], low[2]), (high[0], low[2]), (high[0], high[2]), (low[0], high[2])]
    return prism(name, outline, low[1], high[1], material, "y", edge, segments)


def lathe(name, profile, at, towards, material, segments=96):
    """A profile of (radius, height) turned about a line from `at` `towards`."""
    points = [
        (radius * math.cos(turn), radius * math.sin(turn), height)
        for radius, height in profile
        for turn in (2 * math.pi * k / segments for k in range(segments))
    ]
    faces = [
        (row * segments + k, row * segments + (k + 1) % segments, (row + 1) * segments + (k + 1) % segments, (row + 1) * segments + k)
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
    faces += [(i * count + k, i * count + (k + 1) % count, (i + 1) * count + (k + 1) % count, (i + 1) * count + k) for i in range(last) for k in range(count)]
    return soften(mesh(name, points, faces, material), 0.006, 2)


def scatter(name, shapes, places, turns, sizes, material, smooth=True):
    """Thousands of small things as one mesh: `shapes` of (points, faces) in
    turn, each at its place, with its 3x3 turn and its size."""
    points, loops, totals, first = [], [], [], 0
    for kind, (shape, faces) in enumerate(shapes):
        own = slice(kind, None, len(shapes))
        copies = np.einsum("nij,vj->nvi", turns[own], shape) * sizes[own][:, None, None] + places[own][:, None, :]
        starts = first + np.arange(len(copies)) * len(shape)
        flat = np.concatenate([np.asarray(f) for f in faces])
        points.append(copies.reshape(-1, 3))
        loops.append((starts[:, None] + flat[None, :]).ravel())
        totals.append(np.tile([len(f) for f in faces], len(copies)))
        first += copies.shape[0] * copies.shape[1]
    points, loops, totals = np.concatenate(points), np.concatenate(loops), np.concatenate(totals)
    data = bpy.data.meshes.new(name)
    data.vertices.add(len(points))
    data.vertices.foreach_set("co", points.ravel().astype(np.float32))
    data.loops.add(len(loops))
    data.loops.foreach_set("vertex_index", loops.astype(np.int32))
    data.polygons.add(len(totals))
    data.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(totals)[:-1]]).astype(np.int32))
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
    shares = (((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3) for t in (i / steps for i in range(steps + 1)))
    return [sum((p * s for p, s in zip(ends, share)), Vector([0] * len(one))) for share in shares]


def screw(at, towards, material, dark, size=0.075, turn=0.0):
    lathe("screw", [(size, 0), (size * 0.97, size * 0.24), (size * 0.66, size * 0.45), (0, size * 0.53)], at, towards, material, 32)
    slot = box("slot", (-size * 0.75, -size * 0.09, 0), (size * 0.75, size * 0.09, size * 0.56), dark, 0.0)
    slot.location = at
    slot.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
    slot.rotation_euler.rotate_axis("Z", turn)


# ── the shoot ──


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def look(thing, at, to):
    thing.location = at
    thing.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def lamp(at, to, size, power, color):
    light = bpy.data.lights.new("lamp", "AREA")
    light.shape = "RECTANGLE"
    light.size, light.size_y = size
    light.energy = power
    light.color = color
    thing = bpy.data.objects.new("lamp", light)
    bpy.context.scene.collection.objects.link(thing)
    look(thing, at, to)


def room(strength):
    """A photo studio all round, for what shines to have something to show."""
    world = bpy.data.worlds.new("room")
    bpy.context.scene.world = world
    world.use_nodes = True
    around = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
    around.image = bpy.data.images.load(str(CACHE / "scans/studio_small_09.hdr"))
    background = world.node_tree.nodes["Background"]
    background.inputs["Strength"].default_value = strength
    world.node_tree.links.new(around.outputs[0], background.inputs[0])


def camera(aim, aside, above, distance, shift=(0, 0), focus=0.0, blur=0.26, lens=85):
    """Stands `aside` and `above` in degrees; `focus` is how much nearer than the
    aim it is sharp, and `shift` moves the picture without turning the camera."""
    eye = bpy.data.cameras.new("camera")
    thing = bpy.data.objects.new("camera", eye)
    bpy.context.scene.collection.objects.link(thing)
    bpy.context.scene.camera = thing
    turn, rise = math.radians(aside), math.radians(above)
    aim = Vector(aim)
    look(thing, aim + Vector((math.sin(turn) * math.cos(rise), math.cos(turn) * math.cos(rise), math.sin(rise))) * distance, aim)
    eye.lens = lens
    eye.shift_x, eye.shift_y = shift
    eye.dof.use_dof = True
    eye.dof.focus_distance = distance - focus
    eye.dof.aperture_fstop = blur


def develop(path, width, samples, behind=()):
    """Renders the picture, and `-alone` with the things `behind` taken away."""
    scene = bpy.context.scene
    render = scene.render
    render.engine = "CYCLES"
    if "cycles" not in bpy.context.preferences.addons:
        bpy.ops.preferences.addon_enable(module="cycles")
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "OPTIX"
    devices.get_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    render.resolution_x, render.resolution_y = width, width * 2 // 3
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)
    for thing in scene.objects:
        thing.hide_render = thing.name.split(".")[0] in behind
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    render.film_transparent = True
    render.image_settings.color_mode = "RGBA"
    render.filepath = f"{path}-alone.png"
    bpy.ops.render.render(write_still=True)
