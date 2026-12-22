"""The still lifes of the works that had no photograph: an object to a project,
by a window. Rendered with Blender, which the site itself does not need:

    uv run --no-project --python 3.13 --with bpy==5.3.1 python scripts/stills.py <out dir> <width> <samples> [name...]

Prints <name>.png, and for the main works <name>-alone.png, the object cut out.
"""

import math
import random
import sys

import bpy  # isort: skip -- brings the other two with it
import bmesh
from mathutils import Quaternion, Vector

FRONT = math.radians(90)


# ── materials ──


class Material:
    """A principled material with the few nodes these objects are made of."""

    def __init__(self, name, roughness=0.6, **inputs):
        self.block = bpy.data.materials.new(name)
        self.block.use_nodes = True
        self.tree = self.block.node_tree
        self.shader = self.tree.nodes["Principled BSDF"]
        self.coords = self.tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
        self.bumped = None
        self.set(Roughness=roughness, **inputs)

    def set(self, **inputs):
        for key, value in inputs.items():
            self.shader.inputs[key.replace("_", " ")].default_value = value
        return self

    def noise(self, scale, detail=8, roughness=0.6, distortion=0, stretch=(1, 1, 1)):
        node = self.tree.nodes.new("ShaderNodeTexNoise")
        for key, value in {"Scale": scale, "Detail": detail, "Roughness": roughness, "Distortion": distortion}.items():
            node.inputs[key].default_value = value
        mapping = self.tree.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = stretch
        self.tree.links.new(self.coords, mapping.inputs["Vector"])
        self.tree.links.new(mapping.outputs[0], node.inputs["Vector"])
        return node.outputs[0]

    def paint(self, source, stops, target="Base Color"):
        ramp = self.tree.nodes.new("ShaderNodeValToRGB")
        marks = ramp.color_ramp.elements
        while len(marks) < len(stops):
            marks.new(0.5)
        for mark, (position, color) in zip(marks, stops):
            mark.position = position
            mark.color = (*color, 1)
        self.tree.links.new(source, ramp.inputs[0])
        self.tree.links.new(ramp.outputs[0], self.shader.inputs[target])
        return self

    def bump(self, source, strength, distance):
        node = self.tree.nodes.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = strength
        node.inputs["Distance"].default_value = distance
        self.tree.links.new(source, node.inputs["Height"])
        if self.bumped:
            self.tree.links.new(self.bumped, node.inputs["Normal"])
        self.bumped = node.outputs[0]
        self.tree.links.new(self.bumped, self.shader.inputs["Normal"])
        return self


def shades(color, low, high):
    return [(0.3, tuple(c * low for c in color)), (0.7, tuple(min(1, c * high) for c in color))]


def plaster(color):
    m = Material("plaster", 0.9)
    m.paint(m.noise(0.8, 12, 0.65), shades(color, 0.65, 1.3))
    return m.bump(m.noise(1.7, 12, 0.5), 0.6, 0.09).bump(m.noise(26, 8, 0.65), 0.3, 0.02)


def rock(color, scale=3):
    m = Material("rock", 0.82)
    m.paint(m.noise(scale, 14, 0.7), shades(color, 0.3, 1.9))
    return m.bump(m.noise(9, 12, 0.7), 0.6, 0.05).bump(m.noise(45, 10, 0.7), 0.6, 0.02)


def wood(color, along="z", tone=1.0):
    stretch = {"x": (0.12, 1, 1), "y": (1, 0.12, 1), "z": (1, 1, 0.12)}[along]
    m = Material("wood", 0.55)
    m.paint(m.noise(9, 10, 0.65, 1.2, stretch), shades(color, 0.45 * tone, 1.35 * tone))
    return m.bump(m.noise(60, 6, 0.6, 0.4, stretch), 0.35, 0.01)


def ceramic(color, roughness=0.5):
    m = Material("ceramic", roughness)
    m.paint(m.noise(14, 8, 0.7), shades(color, 0.85, 1.1))
    return m.bump(m.noise(70, 6, 0.7), 0.2, 0.008)


def metal(color, roughness=0.3):
    m = Material("metal", roughness, Metallic=1, Base_Color=(*color, 1))
    m.paint(m.noise(7, 10, 0.7), [(0.3, (roughness * 0.7,) * 3), (0.7, (roughness * 1.6,) * 3)], "Roughness")
    return m.bump(m.noise(40, 8, 0.7), 0.12, 0.01)


def paper(color):
    m = Material("paper", 0.95, Base_Color=(*color, 1), Subsurface_Weight=0.1)
    return m.bump(m.noise(120, 6, 0.7), 0.15, 0.005)


# ── shapes ──


def link(mesh_name, vertices, faces, material):
    mesh = bpy.data.meshes.new(mesh_name)
    mesh.from_pydata([tuple(v) for v in vertices], [], faces)
    work = bmesh.new()
    work.from_mesh(mesh)
    bmesh.ops.triangulate(work, faces=[f for f in work.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(work, faces=work.faces)
    work.to_mesh(mesh)
    work.free()
    thing = bpy.data.objects.new(mesh_name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    mesh.materials.append(material.block)
    return thing


def dress(thing, material, bevel=0.0, smooth=False):
    thing.data.materials.append(material.block)
    if bevel:
        soften(thing, bevel)
    if smooth:
        thing.data.polygons.foreach_set("use_smooth", [True] * len(thing.data.polygons))
    return thing


def soften(thing, width, segments=3):
    bevel = thing.modifiers.new("bevel", "BEVEL")
    bevel.width = width
    bevel.segments = segments
    bevel.limit_method = "ANGLE"


def box(size, at, material, turn=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=turn)
    thing = bpy.context.object
    thing.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return dress(thing, material, bevel)


def rod(radius, start, end, material):
    start, end = Vector(start), Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=(end - start).length, location=(start + end) / 2, vertices=20)
    thing = bpy.context.object
    thing.rotation_mode = "QUATERNION"
    thing.rotation_quaternion = (end - start).to_track_quat("Z", "Y")
    return dress(thing, material, smooth=True)


def ball(radius, at, material, squash=(1, 1, 1), turn=(0, 0, 0), rough=0.0, fine=5):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=radius, subdivisions=fine, location=at, rotation=turn)
    thing = bpy.context.object
    thing.scale = squash
    if rough:
        rumple(thing, [(radius * 1.6, radius * rough)])
    return dress(thing, material, smooth=True)


def slab(outline, depth, material, bevel=0.015):
    """A flat shape, `outline` in x and z, standing `depth` thick towards the camera."""
    count = len(outline)
    vertices = [(x, side * depth / 2, z) for side in (-1, 1) for x, z in outline]
    sides = [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count)]
    thing = link("slab", vertices, [tuple(range(count)), tuple(range(count, 2 * count)), *sides], material)
    if bevel:
        soften(thing, bevel, 2)
    return thing


def lathe(profile, at, material, steps=96):
    count = len(profile)
    turns = [2 * math.pi * i / steps for i in range(steps)]
    vertices = [(at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + z) for a in turns for r, z in profile]
    faces = [
        (i * count + j, (i + 1) % steps * count + j, (i + 1) % steps * count + j + 1, i * count + j + 1)
        for i in range(steps)
        for j in range(count - 1)
    ]
    thing = link("lathe", vertices, faces, material)
    thing.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    return thing


def tube(points, radius, material, closed=False, smooth=False):
    curve = bpy.data.curves.new("tube", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 6
    line = curve.splines.new("NURBS" if smooth else "POLY")
    line.points.add(len(points) - 1)
    for point, place in zip(line.points, points):
        point.co = (*place, 1)
    line.use_cyclic_u = closed
    line.use_endpoint_u = True
    thing = bpy.data.objects.new("tube", curve)
    bpy.context.scene.collection.objects.link(thing)
    curve.materials.append(material.block)
    return thing


def rumple(thing, waves, kind="CLOUDS"):
    for size, strength in waves:
        texture = bpy.data.textures.new("wave", kind)
        texture.noise_scale = size
        if kind == "CLOUDS":
            texture.noise_depth = 5
        push = thing.modifiers.new("push", "DISPLACE")
        push.texture = texture
        push.strength = strength
        push.texture_coords = "GLOBAL"


def drop(things, still, frames):
    """Lets `things` fall onto the `still` ones and leaves them where they lie."""
    scene = bpy.context.scene
    bpy.ops.rigidbody.world_add()
    scene.rigidbody_world.point_cache.frame_end = frames
    for thing in (*things, *still):
        bpy.context.view_layer.objects.active = thing
        bpy.ops.rigidbody.object_add(type="ACTIVE" if thing in things else "PASSIVE")
        body = thing.rigid_body
        body.collision_shape = "CONVEX_HULL" if thing in things else "BOX"
        body.friction = 0.9
        body.restitution = 0.05
        body.linear_damping = 0.2
        body.angular_damping = 0.5
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
    places = [thing.matrix_world.copy() for thing in things]
    bpy.ops.rigidbody.world_remove()
    for thing, place in zip(things, places):
        thing.matrix_world = place


# ── the studio ──


def lamp(kind, energy, color, **settings):
    light = bpy.data.lights.new("lamp", kind)
    light.energy = energy
    light.color = color
    for key, value in settings.items():
        setattr(light, key, value)
    thing = bpy.data.objects.new("lamp", light)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def aim(thing, at, target):
    thing.location = at
    thing.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


SUN = Vector((0.80, 0.74, -0.60)).normalized()


def window(hub, bars, energy=7.5, color=(1, 0.84, 0.64)):
    """Low sun from the left through a window: `bars` are `(x, y, width, height)` across its beam."""
    sun = lamp("SUN", energy, color, angle=0.018)
    turn = SUN.to_track_quat("-Z", "Y")
    sun.rotation_euler = turn.to_euler()
    dark = Material("dark")
    for x, y, width, height in bars:
        bar = box((width, height, 0.05), Vector(hub) - SUN * 9 + turn @ Vector((x, y, 0)), dark, bevel=0)
        bar.rotation_mode = "QUATERNION"
        bar.rotation_quaternion = turn
        unseen(bar)


def unseen(thing):
    """In the way of the light only."""
    thing.visible_camera = thing.visible_glossy = thing.visible_diffuse = thing.visible_transmission = False


def studio(wall, table, hub=(0, 0, 1.3), bars=None, rocky=False, sun=7.5, camera=((0, -10.2, 2.05), (0, 0, 1.22))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 3.6, 5), rotation=(FRONT, 0, 0))
    dress(bpy.context.object, plaster(wall)).name = "wall"
    if rocky:
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=1900, y_subdivisions=880, size=1, location=(-1.5, 0.9, 0))
        size = (15, 7, 1)
    else:
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2, 0))
        size = (24, 14, 1)
    ground = bpy.context.object
    ground.name = "ground"
    ground.scale = size
    bpy.ops.object.transform_apply(location=False, scale=True)
    dress(ground, rock(table) if rocky else plaster(table))
    if rocky:
        rumple(ground, [(1.6, 0.34)])
        rumple(ground, [(0.5, 0.16)], "VORONOI")
        rumple(ground, [(0.22, 0.10), (0.05, 0.035)])
    frame = bars or [(-13.2, 0, 20, 40), (12.6, 0, 20, 40), (0, -12.2, 40, 20), (0, 12.5, 40, 20), (-1.5, 0, 0.13, 8), (0, 1.35, 8, 0.11)]
    window(hub, frame, sun)
    aim(lamp("AREA", 130, (0.62, 0.74, 1), size=4), (-6, -4, 5), (0, 0, 1.4))
    aim(lamp("AREA", 60, (1, 0.62, 0.38), size=1.6), (5, 1.5, 3.4), (0.6, 0, 1.5))
    world = scene.world = bpy.data.worlds.new("world")
    world.use_nodes = True
    sky = world.node_tree.nodes["Background"].inputs
    sky[0].default_value = (0.35, 0.45, 0.7, 1)
    sky[1].default_value = 0.05
    lens = bpy.data.cameras.new("camera")
    lens.lens = 62
    lens.dof.use_dof = True
    lens.dof.focus_distance = 9.8
    lens.dof.aperture_fstop = 1.0
    scene.camera = bpy.data.objects.new("camera", lens)
    scene.collection.objects.link(scene.camera)
    aim(scene.camera, *camera)
    return ground


def render(path, width, samples, alone=False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "OPTIX"
    devices.get_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = not alone
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 2 // 3
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.35
    scene.render.film_transparent = alone
    scene.render.image_settings.color_mode = "RGBA" if alone else "RGB"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ── the objects ──


def redstone():
    """The three shards of the redstone.md mark as jasper, standing in rock."""

    def at(x, y, depth):  # in the units of the mark, depth towards the camera
        return Vector(((x - 674) / 300, -depth / 300, (1052 - y) / 300))

    body = [(503, 271, -20), (818, 150, 30), (676, 458, 235), (282, 660, -30), (678, 548, 265)]
    body += [(566, 828, 185), (871, 410, 90), (765, 694, 150), (918, 285, -70), (632, 1052, 40)]
    foot = [(291, 707, -20), (527, 848, 135), (432, 965, 20), (566, 828, 95), (632, 1052, 10)]
    wing = [(935, 340, -20), (988, 594, 90), (842, 588, 70), (1065, 688, -20), (926, 742, 190), (668, 1052, 20), (968, 912, 30)]
    # corners, the faces of the mark, the outline, and a point behind that closes it
    shards = [
        (body, [(3, 2, 1, 0), (3, 5, 4, 2), (1, 2, 4), (1, 4, 7, 6), (1, 6, 8), (4, 5, 9, 7)], [0, 1, 8, 6, 7, 9, 5, 3], (640, 560, -300)),
        (foot, [(0, 2, 1), (1, 2, 4), (1, 4, 3)], [0, 1, 3, 4, 2], (470, 880, -190)),
        (wing, [(0, 2, 1), (2, 4, 3, 1), (2, 5, 4), (4, 5, 6), (4, 6, 3)], [0, 1, 3, 6, 5, 2], (905, 740, -230)),
    ]
    frame = [(-12.9, 0, 20, 40), (12.0, 0, 20, 40), (0, -11.9, 40, 20), (0, 12.6, 40, 20), (-1.55, 0, 0.13, 8), (0, 1.45, 8, 0.11)]
    studio((0.085, 0.08, 0.078), (0.05, 0.048, 0.047), (0.15, 0, 1.45), frame, True, camera=((-1.25, -10.2, 2.05), (-1.25, 0, 1.52)))
    jasper = Material("jasper", Subsurface_Weight=0.06, Subsurface_Radius=(0.35, 0.08, 0.03), Subsurface_Scale=0.5)
    veins = [(0.30, (0.045, 0.004, 0.002)), (0.44, (0.26, 0.014, 0.003)), (0.56, (0.50, 0.040, 0.003)), (0.72, (0.72, 0.115, 0.006))]
    jasper.paint(jasper.noise(1.9, 15, 0.72, 0.35), veins)
    jasper.paint(jasper.noise(9, 6), [(0.3, (0.26,) * 3), (0.7, (0.58,) * 3)], "Roughness")
    jasper.bump(jasper.noise(11, 14, 0.72), 0.75, 0.045).bump(jasper.noise(95, 8, 0.75), 0.55, 0.012)
    for corners, faces, rim, back in shards:
        closing = [(rim[i], rim[(i + 1) % len(rim)], len(corners)) for i in range(len(rim))]
        shard = link("shard", [at(*c) for c in (*corners, back)], [*faces, *closing], jasper)
        soften(shard, 0.014, 2)
        fine = shard.modifiers.new("fine", "SUBSURF")
        fine.subdivision_type = "SIMPLE"
        fine.levels = fine.render_levels = 7
        rumple(shard, [(0.5, 0.05), (0.12, 0.022), (0.03, 0.006)])
        shard.rotation_euler = (0, 0, math.radians(-10))
        shard.location = (0, 0, -0.30)


def axiome_chat():
    """Two slabs of blue glass holding each other up, in the shape of the Axiome A."""
    studio((0.035, 0.06, 0.15), (0.05, 0.065, 0.11), (0.1, 0, 1.35), camera=((2.6, -9.9, 2.5), (0, 0, 1.22)))
    glass = Material("glass", 0.03, Transmission_Weight=1, IOR=1.45, Base_Color=(0.20, 0.45, 1, 1))
    glass.bump(glass.noise(3, 6), 0.12, 0.03)
    lean = math.radians(24)
    height, thick = 2.75, 0.30
    for side in (-1, 1):
        x = side * (math.sin(lean) * height / 2 + math.cos(lean) * thick / 2 - 0.035)
        z = math.cos(lean) * height / 2 + math.sin(lean) * thick / 2
        box((thick, 1.5, height), (x, 0.1, z), glass, (0, -side * lean, 0), 0.03)
    brass = metal((0.95, 0.62, 0.22), 0.26)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.36, depth=0.085, vertices=96, location=(0.02, -0.25, 0.355), rotation=(FRONT - 0.16, 0, 0.35))
    dress(bpy.context.object, brass, 0.018, True)


def cosymc():
    """The CosyMC wombat out of wooden cubes, in a teal scarf."""
    studio((0.03, 0.115, 0.115), (0.10, 0.075, 0.05), (-0.1, 0, 1.0), camera=((0, -10.2, 2.5), (0, 0, 0.98)))
    fur = [wood((0.23, 0.13, 0.075), "xyz"[i % 3], 0.75 + 0.13 * i) for i in range(4)]
    light = [wood((0.50, 0.34, 0.21), "x", t) for t in (0.9, 1.1)]
    black = [wood((0.018, 0.013, 0.011), "x")]
    teal = [wood((0.02, 0.42, 0.40), "x", t) for t in (0.85, 1.05)]
    cubes = {}

    def fill(xs, ys, zs, materials, round_off=0):
        """Cubes from one corner to the other, less those that `round_off` its long edges."""
        for x in range(*xs):
            for y in range(*ys):
                for z in range(*zs):
                    corner = min(x - xs[0], xs[1] - 1 - x) + min(z - zs[0], zs[1] - 1 - z)
                    if corner >= round_off:
                        cubes[(x, y, z)] = materials

    # x to its left, y from the nose to the tail, z up: a barrel on stubby legs
    for x in (-4, 2):
        for y in (4, 11):
            fill((x, x + 3), (y, y + 3), (0, 3), fur)
            fill((x, x + 3), (y - 1, y), (0, 1), light)
    fill((-5, 6), (4, 14), (2, 11), fur, 3)
    fill((-4, 5), (3, 15), (3, 10), fur, 2)
    fill((-4, 5), (-2, 3), (3, 10), fur, 1)  # head
    fill((-2, 3), (-4, -2), (3, 7), light, 1)  # muzzle
    fill((-1, 2), (-5, -4), (5, 7), black)  # a broad nose
    for side in (-1, 1):
        cubes[(3 * side, -2, 7)] = black
        for z in (10, 11):
            fill((min(3 * side, 4 * side), max(3 * side, 4 * side) + 1), (0, 2), (z, z + 1), fur)
        cubes[(3 * side, 0, 10)] = light
    fill((-5, 6), (3, 5), (2, 11), teal, 2)  # scarf
    fill((-5, -3), (2, 3), (1, 6), teal)
    size = 0.158
    dice = random.Random(4)
    around = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    heading = math.radians(-42)
    turn = Quaternion((0, 0, 1), heading)
    for (x, y, z), materials in cubes.items():
        if all((x + a, y + b, z + c) in cubes for a, b, c in around):
            continue
        place = turn @ Vector((x * size, (y - 5.5) * size, 0))
        tilt = (dice.uniform(-0.012, 0.012), dice.uniform(-0.012, 0.012), heading + dice.uniform(-0.02, 0.02))
        box((size * dice.uniform(0.955, 0.985),) * 3, (place.x, place.y, (z + 0.5) * size), dice.choice(materials), tilt, 0.011)


def eugen_hergert():
    """An open book with a paper wood and a moon standing up out of it."""
    studio((0.06, 0.095, 0.055), (0.13, 0.085, 0.05), (0, 0, 1.2), sun=6)
    white, edges, cover = paper((0.86, 0.80, 0.68)), paper((0.42, 0.35, 0.25)), ceramic((0.35, 0.05, 0.03), 0.6)
    width, deep, steps = 1.95, 2.3, 40
    for side in (-1, 1):
        # a block of pages, thickest near the spine and rounding down into it
        curve = [(side * width * t, 0.09 + 0.26 * math.sin(math.pi * min(1, t * 1.9 + 0.04) / 2) * (1 - 0.55 * t)) for t in (i / steps for i in range(steps + 1))]
        outline = [*curve, (side * width, 0.05), (0, 0.05)]
        pages = slab(outline, deep, white, 0)
        pages.location = (0, -0.25, 0)
        for layer in range(1, 9):
            # the edges of the pages, following their curve
            for a, b in zip(curve[1::3], curve[4::3]):
                rod(0.0025, *((x, -0.25 - deep / 2, 0.05 + (z - 0.05) * layer / 9) for x, z in (a, b)), edges)
        box((width + 0.09, deep + 0.16, 0.05), (side * (width + 0.05) / 2, -0.25, 0.028), cover, bevel=0.012)
    greens = [paper(c) for c in ((0.045, 0.13, 0.06), (0.09, 0.22, 0.08), (0.20, 0.34, 0.11), (0.34, 0.42, 0.16))]

    def tree(x, y, height, material):
        outline = [(-0.035, 0), (0.035, 0), (0.035, 0.16 * height)]
        for i in range(4):
            reach, low = 0.30 * height * (1 - i * 0.22), height * (0.16 + i * 0.19)
            outline += [(reach, low), (reach * 0.42, low + 0.19 * height)]
        outline[-1] = (0, height)
        mirrored = [(-a, b) for a, b in reversed(outline[2:-1])]
        slab([*outline, *mirrored], 0.022, material, 0).location = (x, y, 0.26)

    def hill(x, y, radius, height, material):
        arc = [(radius * math.cos(math.pi * i / 40), height * math.sin(math.pi * i / 40)) for i in range(41)]
        slab(arc, 0.022, material, 0).location = (x, y, 0.24)

    for x, y, radius, height, i in ((-0.75, 0.5, 1.05, 0.75, 1), (0.8, 0.42, 1.0, 0.55, 2), (0.05, 0.1, 0.95, 0.34, 3)):
        hill(x, y, radius, height, greens[i])
    for x, y, height, i in ((-1.15, 0.62, 1.55, 0), (-0.6, 0.3, 1.25, 1), (0.95, 0.56, 1.4, 0), (1.35, 0.22, 0.95, 2), (0.5, 0.2, 0.8, 1), (-1.45, 0.12, 0.8, 2)):
        tree(x, y, height, greens[i])
    glow = Material("moon", 0.9, Base_Color=(1, 0.80, 0.42, 1), Emission_Color=(1, 0.66, 0.25, 1), Emission_Strength=0.7)
    outer = [(0.44 * math.cos(a), 0.44 * math.sin(a)) for a in (math.radians(50 + 260 * i / 40) for i in range(41))]
    inner = [(0.17 + 0.36 * math.cos(a), 0.36 * math.sin(a)) for a in (math.radians(290 - 220 * i / 40) for i in range(41))]
    crescent = [(x, y, z) for y in (-0.015, 0.015) for x, z in (*outer, *reversed(inner))]
    faces = [(k + i, k + i + 1, k + i + 42, k + i + 41) for k in (0, 82) for i in range(40)]
    faces += [(k + i, k + i + 1, k + i + 83, k + i + 82) for k in (0, 41) for i in range(40)]
    link("moon", crescent, faces, glow).location = (0.22, 0.75, 2.05)
    rod(0.006, (0.0, 0.76, 0.3), (0.0, 0.76, 1.72), metal((0.8, 0.6, 0.3)))
    ember = lamp("POINT", 26, (1, 0.62, 0.28), shadow_soft_size=0.12)
    ember.location = (0.05, 0.3, 0.75)


def naturalis():
    """Smooth stones, a bowl of oil and a sprig, in the shade of leaves."""
    studio((0.42, 0.33, 0.25), (0.48, 0.39, 0.31), (0, 0, 1.3), sun=5, camera=((0, -9.6, 4.1), (0, 0, 0.95)))
    stones = [ceramic(c, 0.42) for c in ((0.30, 0.25, 0.21), (0.62, 0.52, 0.43), (0.78, 0.70, 0.61))]
    height = 0
    for radius, flat, x, material in ((0.82, 0.40, -0.95, stones[0]), (0.62, 0.42, -0.90, stones[1]), (0.42, 0.50, -0.98, stones[2])):
        height += radius * flat
        ball(radius, (x, 0.1, height), material, (1, 0.86, flat), (0, 0, x * 9), 0.12)
        height += radius * flat * 0.95
    clay = ceramic((0.70, 0.60, 0.50), 0.55)
    lathe([(0, 0), (0.34, 0), (0.38, 0.06), (0.62, 0.22), (0.80, 0.52), (0.83, 0.60), (0.79, 0.60), (0.74, 0.50), (0.55, 0.24), (0, 0.16)], (0.95, -0.25, 0), clay)
    oil = Material("oil", 0.03, Base_Color=(0.85, 0.36, 0.04, 1), Transmission_Weight=0.55, IOR=1.47, Coat_Weight=1)
    lathe([(0, 0.42), (0.695, 0.42), (0.55, 0.26), (0, 0.18)], (0.95, -0.25, 0), oil)
    leaf_green = Material("leaf", 0.45, Subsurface_Weight=0.15)
    leaf_green.paint(leaf_green.noise(5, 8), shades((0.11, 0.19, 0.06), 0.6, 1.5))

    def leaf(at, length, heading, lift, material):
        steps = 14
        spine = [(length * i / steps, 0.17 * length * math.sin(math.pi * (i / steps) ** 0.8)) for i in range(steps + 1)]
        points = [(x, side * w, 0.10 * length * math.sin(math.pi * x / length) + abs(side) * w * 0.35) for x, w in spine for side in (-1, 0, 1)]
        faces = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(steps) for j in (0, 1)]
        thing = link("leaf", points, faces, material)
        thing.data.polygons.foreach_set("use_smooth", [True] * len(faces))
        thing.location = at
        thing.rotation_euler = (0.25 * math.sin(heading * 3), -lift, heading)
        return thing

    def sprig(start, end, count, length, material, rise=0.0, hidden=False):
        start, end = Vector(start), Vector(end)
        heading = math.atan2(end.y - start.y, end.x - start.x)
        parts = [rod(0.014, start, end, material)]
        for i in range(count):
            at = start.lerp(end, (i + 1) / count)
            side = 1 if i % 2 else -1
            parts.append(leaf(at, length * (1 - 0.35 * i / count), heading + side * 0.75 * (i < count - 1), rise, material))
        for part in parts if hidden else []:
            unseen(part)

    sprig((-0.75, -1.05, 0.05), (0.95, -1.35, 0.14), 13, 0.52, leaf_green, 0.22)
    # and one out of sight by the window, for its shadow on the wall
    for height, drop in ((3.7, 0.0), (3.0, 0.9)):
        near = Vector((-0.5, 2.6, height)) - SUN * 3.2
        sprig(near, near + Vector((1.9, 0.5, -0.9 - drop)), 11, 0.85, leaf_green, 0.4, True)


def shield():
    """A shield of steel mesh: the dark pebbles stay before it, one ball is through."""
    studio((0.12, 0.05, 0.03), (0.07, 0.062, 0.058), (0.1, 0, 1.3))
    steel, frame = metal((0.42, 0.40, 0.39), 0.34), metal((0.20, 0.19, 0.19), 0.42)
    side = [(0, 2.62), (0.5, 2.50), (1.16, 2.46), (1.17, 1.75), (1.08, 1.22), (0.84, 0.72), (0.46, 0.30), (0, 0.02)]
    outline = [*side, *[(-x, z) for x, z in reversed(side[1:-1])]]
    turn = Quaternion((0, 0, 1), math.radians(-24))
    base = Vector((0.15, 0.25, 0.0))

    def on_shield(x, z, off=0.0):
        # bowed towards the pebbles, as shields are
        return base + turn @ Vector((x, -0.32 * (1 - (x / 1.17) ** 2) + off, z))

    def reach(value, axis):
        """Where a wire across the outline ends."""
        ends = []
        for a, b in zip(outline, outline[1:] + outline[:1]):
            low, high = sorted((a[axis], b[axis]))
            if low <= value < high:
                share = (value - a[axis]) / (b[axis] - a[axis])
                ends.append(a[1 - axis] + share * (b[1 - axis] - a[1 - axis]))
        return (min(ends), max(ends)) if len(ends) > 1 else None

    rim = [Vector(a).lerp(Vector(b), i / 10) for a, b in zip(outline, outline[1:] + outline[:1]) for i in range(10)]
    tube([on_shield(x, z) for x, z in rim], 0.085, frame, True)
    tube([on_shield(0, 0.05 + 2.55 * i / 20, -0.03) for i in range(21)], 0.05, frame)
    tube([on_shield(-1.12 + 2.24 * i / 30, 1.62, -0.03) for i in range(31)], 0.05, frame)
    gap = 0.105
    for i in range(-11, 12):
        ends = reach(i * gap + 0.001, 0)
        if ends:
            tube([on_shield(i * gap, ends[0] + (ends[1] - ends[0]) * k / 30, 0.008 * (-1) ** k) for k in range(31)], 0.011, steel)
    for i in range(1, 25):
        ends = reach(i * gap + 0.03, 1)
        if ends:
            tube([on_shield(ends[0] + (ends[1] - ends[0]) * k / 30, i * gap + 0.03, -0.008 * (-1) ** k) for k in range(31)], 0.011, steel)
    dark = [rock(c, 6) for c in ((0.022, 0.021, 0.022), (0.05, 0.045, 0.042), (0.032, 0.025, 0.022))]
    dice = random.Random(5)
    pebbles = []
    for i in range(120):
        at = base + turn @ Vector((dice.uniform(-1.05, 0.75), -dice.uniform(0.65, 1.5), 0.3 + i * 0.03))
        pebbles.append(ball(dice.uniform(0.08, 0.17), at, dice.choice(dark), (1, dice.uniform(0.7, 1), dice.uniform(0.6, 0.85)), [dice.uniform(0, 3) for _ in range(3)], 0.5, 3))
    # they are poured before the shield, between walls that are gone afterwards
    walls = [box((3.4, 0.1, 8), base + turn @ Vector((0, -0.42, 4)), dark[0], (0, 0, math.radians(-24)), 0)]
    walls += [box((0.1, 3, 8), base + turn @ Vector((x, -1.5, 4)), dark[0], (0, 0, math.radians(-24)), 0) for x in (-1.5, 1.1)]
    drop(pebbles, [*walls, bpy.data.objects["ground"]], 210)
    for wall in walls:
        bpy.data.objects.remove(wall)
    ball(0.25, (1.75, 0.75, 0.25), ceramic((0.95, 0.42, 0.16), 0.3))


def foreverlaw_escrow():
    """An arch of two halves that stands only while the coin between them does."""
    studio((0.30, 0.17, 0.035), (0.13, 0.095, 0.05), (0, 0, 1.4))
    stone = rock((0.10, 0.092, 0.085), 2.2)
    inner, outer, spring, open_by = 0.88, 1.52, 0.72, math.radians(19.5)
    for side in (-1, 1):
        arc = [math.radians(0) + (math.pi / 2 - open_by) * i / 24 for i in range(25)]
        outside = [(side * outer * math.cos(a), spring + outer * math.sin(a)) for a in arc]
        inside = [(side * inner * math.cos(a), spring + inner * math.sin(a)) for a in reversed(arc)]
        half = slab([(side * outer, 0), *outside, *inside, (side * inner, 0)], 0.85, stone, 0.03)
        fine = half.modifiers.new("fine", "REMESH")
        fine.mode = "VOXEL"
        fine.voxel_size = 0.018
        rumple(half, [(0.5, 0.05), (0.14, 0.03), (0.04, 0.01)])
        half.location = (0, 0.1, 0)
    gold = metal((1.0, 0.66, 0.20), 0.24)
    middle = Vector((0, -0.05, spring + 1.26))
    turn = (FRONT, 0, 0)
    aim(lamp("AREA", 40, (1, 0.86, 0.62), size=0.9), (-1.6, -4.2, 3.6), middle)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.47, depth=0.20, vertices=128, location=middle, rotation=turn)
    dress(bpy.context.object, gold, 0.02)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.415, minor_radius=0.028, major_segments=128, location=middle + Vector((0, -0.10, 0)), rotation=turn)
    dress(bpy.context.object, gold, smooth=True)
    points = [(r * math.sin(math.pi * i / 5), r * math.cos(math.pi * i / 5)) for i in range(10) for r in ((0.27 if i % 2 == 0 else 0.115),)]
    star = slab(points, 0.07, gold, 0.014)
    star.location = middle + Vector((0, -0.11, 0))


def whispertocode():
    """A voice in wooden slats, running into the type of a piece of code."""
    studio((0.11, 0.065, 0.05), (0.085, 0.06, 0.045), (0, 0, 1.3))
    count = 25
    for i in range(count):
        share = i / (count - 1)
        swell = math.sin(math.pi * min(1, share * 1.02)) ** 0.7
        height = 0.16 + 1.95 * swell * (0.35 + 0.65 * abs(math.sin(i * 1.13 + 0.4) * math.cos(i * 0.37)))
        tint = (0.13 + 0.50 * share**1.5, 0.055 + 0.11 * share, 0.028)
        box((0.082, 0.62, height), (-2.35 + i * 0.128, 0.05, height / 2), wood(tint), bevel=0.012)
    block = wood((0.20, 0.10, 0.05), "x", 0.7)
    raised = ceramic((0.95, 0.40, 0.14), 0.4)
    for letter, x, lift, turn in (("{", 1.18, 0, 0.05), ("}", 1.86, 0, -0.06), (";", 1.50, 0.62, 0.10)):
        box((0.60, 0.60, 0.60), (x, -0.02, 0.30 + lift), block, (0, 0, turn), 0.02)
        text = bpy.data.curves.new("letter", "FONT")
        text.body = letter
        text.size = 0.56
        text.extrude = 0.03
        text.bevel_depth = 0.006
        text.offset = 0.012
        text.align_x = text.align_y = "CENTER"
        text.materials.append(raised.block)
        thing = bpy.data.objects.new("letter", text)
        thing.rotation_euler = (FRONT, 0, turn)
        thing.location = Vector((x, -0.02, 0.30 + lift)) + Quaternion((0, 0, 1), turn) @ Vector((0, -0.325, 0))
        bpy.context.scene.collection.objects.link(thing)


# The main works stand to the right, where the page leaves them room beside the name.
ASIDE = ((-1.25, -10.2, 2.05), (-1.25, 0, 1.52))


def customerai():
    """A telephone switchboard: conversations plugged through by hand."""
    studio((0.66, 0.49, 0.32), (0.20, 0.13, 0.08), (0.1, 0, 1.4), sun=6, camera=ASIDE)
    oak, dark = wood((0.27, 0.12, 0.05), "x"), wood((0.10, 0.045, 0.022), "x")
    brass, black = metal((0.95, 0.66, 0.30), 0.28), ceramic((0.02, 0.018, 0.017), 0.35)
    turn = Quaternion((0, 0, 1), math.radians(-14))
    yaw = (0, 0, math.radians(-14))

    def at(x, y, z):
        return turn @ Vector((x, y, z))

    box((2.9, 0.55, 2.2), at(0, 0.35, 1.42), oak, yaw, 0.03)
    box((2.62, 0.05, 1.92), at(0, 0.06, 1.42), dark, yaw, 0.01)
    box((3.0, 1.35, 0.32), at(0, -0.02, 0.16), oak, yaw, 0.03)
    columns, rows = 8, 5
    holes = {(i, j): (-1.12 + i * 0.32, 0.70 + j * 0.36) for i in range(columns) for j in range(rows)}
    for x, z in holes.values():
        ring = tube([at(x + 0.066 * math.cos(a), 0.022, z + 0.066 * math.sin(a)) for a in (math.pi * k / 12 for k in range(24))], 0.017, brass, True)
        ring.name = "jack"
        rod(0.055, at(x, 0.034, z), at(x, 0.026, z), black)
    cords = [((0, 3), (3, 1), (0.62, 0.05, 0.02)), ((2, 4), (6, 2), (0.80, 0.50, 0.12)), ((5, 4), (7, 0), (0.05, 0.22, 0.38)), ((1, 1), (4, 3), (0.05, 0.27, 0.20)), ((3, 3), (7, 3), (0.72, 0.62, 0.50))]
    for n, (one, two, color) in enumerate(cords):
        cloth = ceramic(color, 0.75)
        ends = []
        for hole in (one, two):
            x, z = holes[hole]
            rod(0.036, at(x, 0.05, z), at(x, -0.16, z), brass)
            rod(0.052, at(x, -0.12, z), at(x, -0.34, z), cloth)
            ends.append((x, z))
        (x1, z1), (x2, z2) = ends
        sag = 0.45 + 0.12 * n
        path = [at(x1, -0.30, z1), at(x1, -0.46, z1 - 0.03)]
        for k in range(1, 12):
            t = k / 12
            path.append(at(x1 + (x2 - x1) * t, -0.50 - 0.10 * math.sin(math.pi * t) - 0.02 * n, z1 + (z2 - z1) * t - sag * 4 * t * (1 - t)))
        path += [at(x2, -0.46, z2 - 0.03), at(x2, -0.30, z2)]
        tube(path, 0.030, cloth, smooth=True)


def g3():
    """One big bucket that four accounts' worth of small ones go into."""
    studio((0.10, 0.155, 0.19), (0.17, 0.155, 0.13), (0.1, 0, 1.4), camera=((-1.25, -9.9, 3.0), (-1.25, 0, 1.38)))
    zinc = metal((0.52, 0.55, 0.57), 0.36)
    dice = random.Random(3)

    def bucket(radius, height, place, material, wire, up=(0, 0, 1), swing=0.0):
        wall = 0.035 * radius + 0.006
        low = radius * 0.72
        profile = [(0, 0.05 * height), (low * 0.97, 0.05 * height), (low, 0), (low + 0.01, 0.02 * height)]
        for share in (0.3, 0.34, 0.66, 0.70):
            bulge = 0.018 * radius if share in (0.34, 0.66) else 0
            profile.append((low + (radius - low) * share + bulge, share * height))
        lip = 0.03 * radius + 0.006
        profile += [(radius, 0.97 * height), (radius + lip, 0.985 * height), (radius + lip, height), (radius - wall, height), (low - wall, 0.08 * height), (0, 0.08 * height)]
        body = lathe(profile, (0, 0, 0), material)
        soften(body, 0.004, 2)
        tilt = Vector(up).normalized().to_track_quat("Z", "Y")
        body.rotation_mode = "QUATERNION"
        body.rotation_quaternion = tilt
        body.location = place
        bow = [(math.cos(a) * radius * 1.03, 0, math.sin(a) * radius * 1.08) for a in (math.pi * k / 24 for k in range(25))]
        lean = Quaternion((1, 0, 0), swing)
        tube([Vector(place) + tilt @ (Vector((0, 0, 0.93 * height)) + lean @ Vector(b)) for b in bow], 0.014 + 0.008 * radius, wire)
        for side in (-1, 1):
            ear = Vector(place) + tilt @ Vector((side * radius * 1.03, 0, 0.93 * height))
            ball(0.045 * radius + 0.012, ear, wire, fine=3)

    bucket(1.12, 1.62, (0.05, 0.25, 0), zinc, zinc, swing=math.radians(-168))
    colors = [(0.03, 0.16, 0.62), (0.62, 0.035, 0.02), (0.80, 0.42, 0.02), (0.03, 0.30, 0.09)]
    places = [((-0.42, 0.08, 1.18), (-0.30, -0.16, 1)), ((0.50, 0.02, 1.16), (0.34, -0.22, 1)), ((0.06, 0.62, 1.46), (-0.08, -0.12, 1))]
    for color, (place, up) in zip(colors, places):
        enamel = ceramic(color, 0.22)
        bucket(0.40, 0.68, place, enamel, zinc, up, dice.uniform(-1.2, -0.7))
    # the last one is still on its way in
    bucket(0.44, 0.72, (-1.32, -0.85, 0), ceramic(colors[3], 0.22), zinc, swing=math.radians(-80))


def mosh():
    """Two stones, a dark and a pale one, that fit nothing but each other."""
    studio((0.075, 0.10, 0.045), (0.05, 0.05, 0.04), (0.1, 0, 1.4), None, True, camera=ASIDE)
    radius = 1.22

    def half(turned):
        """Half of the round, its thin tail cut short."""
        far = [(radius * math.sin(a), radius * math.cos(a)) for a in (math.pi * k / 48 for k in range(5, 49))]
        near = [(-radius / 2 * math.sin(a) * -1, -radius / 2 + radius / 2 * -math.cos(a)) for a in (math.pi * k / 24 for k in range(1, 25))]
        back = [(-radius / 2 * math.sin(a), radius / 2 - radius / 2 * math.cos(a)) for a in (math.pi * k / 24 for k in range(1, 20))]
        shape = far + [(-x, z) for x, z in near] + [(-x, z) for x, z in back]
        return [(-x, -z) for x, z in shape] if turned else shape

    pale, dark = rock((0.40, 0.36, 0.29), 2.4), rock((0.035, 0.034, 0.036), 2.4)
    for turned, material, off in ((False, pale, (0.10, 0.02)), (True, dark, (-0.10, -0.02))):
        stone = slab(half(turned), 0.95, material, 0)
        smaller = stone.modifiers.new("fine", "REMESH")
        smaller.mode = "VOXEL"
        smaller.voxel_size = 0.022
        smaller.use_remove_disconnected = True
        rounder = stone.modifiers.new("round", "SMOOTH")
        rounder.iterations = 26
        rounder.factor = 0.8
        rumple(stone, [(0.7, 0.05), (0.16, 0.022), (0.04, 0.007)])
        stone.location = (off[0], 0.1, 1.24 + off[1])
        stone.rotation_euler = (0, math.radians(24), math.radians(-16))
        for face in stone.data.polygons:
            face.use_smooth = True
    moss = Material("moss", 0.95, Subsurface_Weight=0.1)
    moss.paint(moss.noise(16, 10, 0.7), shades((0.065, 0.10, 0.02), 0.45, 1.6))
    for x, y, size, flat in ((-1.25, -0.62, 0.46, 0.5), (-1.75, -0.35, 0.34, 0.5), (1.25, -0.42, 0.55, 0.5), (1.85, 0.0, 0.5, 0.6), (0.15, -0.95, 0.30, 0.4), (-2.6, 0.5, 0.5, 0.5), (0.72, -0.85, 0.24, 0.5)):
        cushion = ball(size, (x, y, 0.06), moss, (1.35, 1, flat), (0, 0, x), fine=7)
        rumple(cushion, [(0.32, 0.16), (0.07, 0.07), (0.022, 0.045)])


def trellis():
    """A day's visits as blocks on the rails of a wooden board, vine and all."""
    studio((0.42, 0.20, 0.12), (0.26, 0.15, 0.09), (0.1, 0, 1.4), sun=6, camera=ASIDE)
    birch, edge = wood((0.60, 0.40, 0.22), "x"), wood((0.42, 0.25, 0.12), "x")
    turn = Quaternion((0, 0, 1), math.radians(-16)) @ Quaternion((1, 0, 0), math.radians(-7))

    def put(size, place, material, bevel=0.012):
        thing = box(size, turn @ Vector(place), material, bevel=bevel)
        thing.rotation_mode = "QUATERNION"
        thing.rotation_quaternion = turn

    put((2.75, 0.10, 2.65), (0, 0.35, 1.40), birch)
    rails = 7
    paints = [ceramic(c, 0.6) for c in ((0.50, 0.075, 0.035), (0.09, 0.17, 0.12), (0.62, 0.36, 0.09), (0.045, 0.085, 0.17), (0.66, 0.55, 0.42))]
    visits = [[(0.05, 0.55, 0), (0.72, 1.0, 1)], [(0.0, 1.25, 4), (1.5, 0.75, 0)], [(0.35, 0.5, 2), (1.0, 0.9, 3)], [(0.0, 0.7, 1), (0.95, 1.4, 0)], [(0.6, 0.95, 4), (1.75, 0.55, 2)], [(0.1, 1.05, 3), (1.35, 0.6, 1)], [(0.3, 0.6, 0), (1.2, 1.1, 2)]]
    for row in range(rails):
        z = 0.20 + row * 0.36
        put((2.66, 0.20, 0.035), (0, 0.22, z), edge, 0.006)
        for start, length, paint in visits[row]:
            put((length, 0.13, 0.21), (-1.22 + start + length / 2, 0.215, z + 0.125), paints[paint], 0.014)
    for x in (-1.0, 1.0):
        put((0.10, 1.0, 0.10), (x, 0.75, 0.05), edge)


def balansear():
    """A beam in balance: one great stone against three small ones."""
    studio((0.03, 0.055, 0.13), (0.055, 0.07, 0.11), (0.1, 0, 1.3), camera=ASIDE)
    cobalt = ceramic((0.015, 0.07, 0.62), 0.25)
    ball(0.52, (-0.2, 0, 0.52), cobalt)
    ash = wood((0.42, 0.24, 0.11), "x")
    box((3.0, 0.62, 0.11), (-0.12, 0, 1.085), ash, bevel=0.02)
    slate = rock((0.075, 0.075, 0.08), 2.6)
    pale = [rock(c, 3) for c in ((0.36, 0.33, 0.29), (0.20, 0.19, 0.19), (0.46, 0.42, 0.36))]
    ball(0.60, (-0.92, 0, 1.56), slate, (1.05, 0.9, 0.78), (0.1, 0.05, 0.4), 0.4)
    top = 1.14
    for radius, x, material, flat in ((0.36, 0.95, pale[0], 0.62), (0.27, 0.99, pale[1], 0.66), (0.18, 0.94, pale[2], 0.75)):
        top += radius * flat
        ball(radius, (x, 0, top), material, (1, 0.9, flat), (0, 0, radius * 9), 0.22)
        top += radius * flat * 0.93


def reed():
    """The bell of a front desk, and a queue of paper planes waiting at it."""
    studio((0.50, 0.33, 0.045), (0.22, 0.13, 0.07), (0.1, 0, 1.4), sun=6, camera=((-1.25, -9.9, 3.1), (-1.25, 0, 1.32)))
    brass, dark = metal((0.98, 0.70, 0.30), 0.2), wood((0.09, 0.04, 0.02), "x")
    place = (0.62, 0.35, 0)
    lathe([(0, 0), (1.04, 0), (1.08, 0.04), (1.08, 0.20), (1.02, 0.27), (0, 0.27)], place, dark)
    dome = [(0.93 * math.cos(a), 0.40 + 0.80 * math.sin(a)) for a in (math.pi / 2 * k / 30 for k in range(30))]
    lathe([(0.90, 0.36), (0.97, 0.36), (0.98, 0.39), *dome, (0, 1.20)], place, brass)
    lathe([(0, 1.18), (0.13, 1.19), (0.13, 1.23), (0.055, 1.25), (0.05, 1.42), (0.15, 1.44), (0.17, 1.49), (0.14, 1.54), (0, 1.56)], place, brass)
    sheet = paper((0.86, 0.84, 0.80))

    def plane(x, y, heading, scale, lift=0.0):
        nose, tail = 0.62, -0.55
        points = [(nose, 0, 0.10), (tail, 0, 0.10), (tail, 0.47, 0.20), (tail, -0.47, 0.20), (tail, 0.055, 0.205), (tail, -0.055, 0.205), (tail + 0.06, 0, -0.10)]
        thing = link("plane", [Vector(p) * scale for p in points], [(0, 2, 4), (0, 5, 3), (0, 4, 6), (0, 6, 5)], sheet)
        thick = thing.modifiers.new("thick", "SOLIDIFY")
        thick.thickness = 0.008
        thing.rotation_euler = (0, math.radians(-4) + lift, heading)
        thing.location = (x, y, 0.13 * scale + lift)

    for i, (x, y, heading) in enumerate(((-0.62, -0.52, 0.44), (-1.26, -0.84, 0.36), (-1.92, -1.08, 0.26))):
        plane(x, y, heading, 0.58 - 0.01 * i)


STILLS = {
    "redstone": redstone,
    "customerai": customerai,
    "g3": g3,
    "mosh": mosh,
    "trellis": trellis,
    "balansear": balansear,
    "reed": reed,
    "axiome-chat": axiome_chat,
    "cosymc": cosymc,
    "eugen-hergert": eugen_hergert,
    "naturalis": naturalis,
    "shield": shield,
    "foreverlaw-escrow": foreverlaw_escrow,
    "whispertocode": whispertocode,
}

# The name of the main works goes between the wall and the object.
BEHIND_NAMES = ("redstone", "customerai", "g3", "mosh", "trellis", "balansear", "reed")


def main(out, width, samples, *names):
    for name in names or STILLS:
        STILLS[name]()
        render(f"{out}/{name}.png", int(width), int(samples))
        if name in BEHIND_NAMES:
            bpy.data.objects["ground"].is_holdout = True
            bpy.data.objects["wall"].hide_render = True
            render(f"{out}/{name}-alone.png", int(width), 48, alone=True)


main(*sys.argv[1:])
