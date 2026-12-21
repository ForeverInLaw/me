"""The red stone of the Redstone scene: the three shards of the redstone.md mark
as jasper, standing in rock by a window. Prints redstone.png and, for the
outline of the stone, redstone-alone.png:

    uv run --no-project --python 3.13 --with bpy==5.3.1 python scripts/redstone.py <out dir> <width> <samples>
"""

import math
import sys

import bmesh
import bpy
from mathutils import Vector

S, W, SPP = sys.argv[-3], int(sys.argv[-2]), int(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def P(x, y, d):
    return Vector(((x - 674) / 300, -d / 300, (1052 - y) / 300))  # logo units, d towards the camera


A, B, C, D, E, F, G, H, I, J = (
    P(503, 271, -20),
    P(818, 150, 30),
    P(676, 458, 235),
    P(282, 660, -30),
    P(678, 548, 265),
    P(566, 828, 185),
    P(871, 410, 90),
    P(765, 694, 150),
    P(918, 285, -70),
    P(632, 1052, 40),
)
K, L, M, N, J2 = P(291, 707, -20), P(527, 848, 135), P(432, 965, 20), P(566, 828, 95), P(632, 1052, 10)
O, Q, R, T, U, V, X = (
    P(935, 340, -20),
    P(988, 594, 90),
    P(842, 588, 70),
    P(1065, 688, -20),
    P(926, 742, 190),
    P(668, 1052, 20),
    P(968, 912, 30),
)
shards = [
    (
        [A, B, C, D, E, F, G, H, I, J],
        [(3, 2, 1, 0), (3, 5, 4, 2), (1, 2, 4), (1, 4, 7, 6), (1, 6, 8), (4, 5, 9, 7)],
        [0, 1, 8, 6, 7, 9, 5, 3],
        P(640, 560, -300),
    ),
    ([K, L, M, N, J2], [(0, 2, 1), (1, 2, 4), (1, 4, 3)], [0, 1, 3, 4, 2], P(470, 880, -190)),
    ([O, Q, R, T, U, V, X], [(0, 2, 1), (2, 4, 3, 1), (2, 5, 4), (4, 5, 6), (4, 6, 3)], [0, 1, 3, 6, 5, 2], P(905, 740, -230)),
]


def nodes(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    return m, t, t.nodes["Principled BSDF"]


def noise(t, scale, detail=8, rough=0.6, dist=0):
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    n.inputs["Distortion"].default_value = dist
    c = t.nodes.get("co") or t.nodes.new("ShaderNodeTexCoord")
    c.name = "co"
    t.links.new(c.outputs["Object"], n.inputs["Vector"])
    return n


def ramp(t, src, stops):
    r = t.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for q, (p, c) in zip(e, stops):
        q.position = p
        q.color = (*c, 1)
    t.links.new(src, r.inputs[0])
    return r


def bump(t, src, strength, dist, prev=None):
    b = t.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    t.links.new(src, b.inputs["Height"])
    if prev:
        t.links.new(prev.outputs[0], b.inputs["Normal"])
    return b


# the stone: red jasper, matt, veined
ms, t, bs = nodes("stone")
r = ramp(
    t,
    noise(t, 1.9, 15, 0.72, 0.35).outputs[0],
    [(0.30, (0.045, 0.004, 0.002)), (0.44, (0.26, 0.014, 0.003)), (0.56, (0.50, 0.040, 0.003)), (0.72, (0.72, 0.115, 0.006))],
)
t.links.new(r.outputs[0], bs.inputs["Base Color"])
rr = ramp(t, noise(t, 9, 6).outputs[0], [(0.3, (0.26,) * 3), (0.7, (0.58,) * 3)])
t.links.new(rr.outputs[0], bs.inputs["Roughness"])
bs.inputs["Subsurface Weight"].default_value = 0.06
bs.inputs["Subsurface Radius"].default_value = (0.35, 0.08, 0.03)
bs.inputs["Subsurface Scale"].default_value = 0.5
b2 = bump(t, noise(t, 95, 8, 0.75).outputs[0], 0.55, 0.012, bump(t, noise(t, 11, 14, 0.72).outputs[0], 0.75, 0.045))
t.links.new(b2.outputs[0], bs.inputs["Normal"])
for vs, faces, rim, back in shards:
    me = bpy.data.meshes.new("s")
    n = len(vs)
    fs = [tuple(f) for f in faces] + [(rim[i], rim[(i + 1) % len(rim)], n) for i in range(len(rim))]
    me.from_pydata([tuple(v) for v in vs] + [tuple(back)], [], fs)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("stone", me)
    col.objects.link(o)
    me.materials.append(ms)
    bv = o.modifiers.new("b", "BEVEL")
    bv.width = 0.014
    bv.segments = 2
    bv.limit_method = "ANGLE"
    bv.angle_limit = 0.12
    sb = o.modifiers.new("s", "SUBSURF")
    sb.subdivision_type = "SIMPLE"
    sb.levels = sb.render_levels = 7
    for sz, st in ((0.5, 0.05), (0.12, 0.022), (0.03, 0.006)):
        tx = bpy.data.textures.new("c", "CLOUDS")
        tx.noise_scale = sz
        tx.noise_depth = 5
        dm = o.modifiers.new("d", "DISPLACE")
        dm.texture = tx
        dm.strength = st
        dm.texture_coords = "GLOBAL"
    o.rotation_euler = (0, 0, math.radians(-10))
    o.location = (0, 0, -0.30)
# the slab it stands in
mb, t, bs = nodes("slab")
r = ramp(
    t, noise(t, 3, 14, 0.7).outputs[0], [(0.3, (0.012, 0.012, 0.013)), (0.62, (0.05, 0.048, 0.047)), (0.8, (0.13, 0.12, 0.115))]
)
t.links.new(r.outputs[0], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.82
t.links.new(bump(t, noise(t, 38, 10, 0.7).outputs[0], 0.7, 0.03).outputs[0], bs.inputs["Normal"])
bpy.ops.mesh.primitive_grid_add(x_subdivisions=1900, y_subdivisions=880, size=1)
slab = bpy.context.object
slab.scale = (15, 7, 1)
slab.location = (-1.5, 0.9, 0)
bpy.ops.object.transform_apply(scale=True)
slab.data.materials.append(mb)
for ty, sz, st in (("CLOUDS", 1.6, 0.34), ("VORONOI", 0.5, 0.16), ("CLOUDS", 0.22, 0.10), ("CLOUDS", 0.05, 0.035)):
    tx = bpy.data.textures.new("c", ty)
    tx.noise_scale = sz
    if ty == "CLOUDS":
        tx.noise_depth = 6
    if True:
        dm = slab.modifiers.new("d", "DISPLACE")
        dm.texture = tx
        dm.strength = st
        dm.texture_coords = "GLOBAL"
# a dark plastered wall
mw, t, bs = nodes("wall")
r = ramp(t, noise(t, 0.8, 12, 0.65, 0).outputs[0], [(0.3, (0.055, 0.052, 0.055)), (0.7, (0.115, 0.105, 0.10))])
t.links.new(r.outputs[0], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.9
t.links.new(
    bump(t, noise(t, 26, 8, 0.65).outputs[0], 0.3, 0.02, bump(t, noise(t, 1.7, 12, 0.5).outputs[0], 0.6, 0.09)).outputs[0],
    bs.inputs["Normal"],
)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 3.6, 5), rotation=(math.radians(90), 0, 0))
wall = bpy.context.object
wall.data.materials.append(mw)
# low sun through a window on the left
sun_dir = Vector((0.80, 0.74, -0.60)).normalized()
l = bpy.data.lights.new("sun", "SUN")
l.energy = 7.5
l.angle = 0.018
l.color = (1, 0.84, 0.64)
so = bpy.data.objects.new("sun", l)
so.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
col.objects.link(so)
mk = bpy.data.materials.new("black")
hub = Vector((0.15, 0, 1.45)) - sun_dir * 9
q = sun_dir.to_track_quat("-Z", "Y")


def bar(x, y, w, h):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = (w, h, 0.05)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q
    o.location = hub + q @ Vector((x, y, 0))
    o.data.materials.append(mk)
    o.visible_camera = False
    o.visible_glossy = False
    o.visible_diffuse = False


for x, y, w, h in (
    (-12.9, 0, 20, 40),
    (12.0, 0, 20, 40),
    (0, -11.9, 40, 20),
    (0, 12.6, 40, 20),
    (-1.55, 0, 0.13, 8),
    (0, 1.45, 8, 0.11),
):
    bar(x, y, w, h)


def area(loc, target, size, energy, color):
    l = bpy.data.lights.new("a", "AREA")
    l.size = size
    l.energy = energy
    l.color = color
    o = bpy.data.objects.new("a", l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(o)


area((-6, -4, 5), (0, 0, 1.4), 4, 130, (0.62, 0.74, 1))
area((5, 1.5, 3.4), (0.6, 0, 1.5), 1.6, 60, (1, 0.62, 0.38))
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.45, 0.7, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.05
cam = bpy.data.cameras.new("c")
cam.lens = 62
co = bpy.data.objects.new("c", cam)
col.objects.link(co)
co.location = (-1.25, -10.2, 2.05)
co.rotation_euler = (Vector((-1.25, 0, 1.52)) - co.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = co
cam.dof.use_dof = True
cam.dof.focus_distance = 9.8
cam.dof.aperture_fstop = 1.0
sc.render.engine = "CYCLES"
cy = sc.cycles
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "OPTIX"
pr.get_devices()
for d in pr.devices:
    d.use = d.type == "OPTIX"
print("DEVICES", [d.name for d in pr.devices if d.use])
cy.device = "GPU"
cy.samples = SPP
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
sc.render.resolution_x = W
sc.render.resolution_y = W * 2 // 3
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.35
sc.render.filepath = S + "/redstone.png"
bpy.ops.render.render(write_still=True)
# the stone alone, for the layer over the name
slab.is_holdout = True
wall.hide_render = True
sc.render.film_transparent = True
cy.samples = 48
cy.use_denoising = False
sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = S + "/redstone-alone.png"
bpy.ops.render.render(write_still=True)
