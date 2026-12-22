"""Lamps, a camera and the rendering. Walls stand at y = 0, and the camera
looks at them from +y."""

import math

import bpy  # isort: skip -- brings the other one with it
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from files import CACHE
from mathutils import Vector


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
    look(
        thing,
        aim
        + Vector(
            (
                math.sin(turn) * math.cos(rise),
                math.cos(turn) * math.cos(rise),
                math.sin(rise),
            )
        )
        * distance,
        aim,
    )
    eye.lens = lens
    eye.shift_x, eye.shift_y = shift
    eye.dof.use_dof = True
    eye.dof.focus_distance = distance - focus
    eye.dof.aperture_fstop = blur


def written(places, frame):
    """The places (middle, width, height, turn) in shares of the frame. All that
    is written on faces the camera, so each is a plain turned rectangle."""
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = (
        round(side * 1000) for side in frame
    )
    bpy.context.view_layer.update()

    def seen(spot):
        return world_to_camera_view(scene, scene.camera, spot)

    spots = {}
    for name, (middle, wide, high, turn) in places.items():
        here = seen(middle)
        spots[name] = {
            "x": here.x,
            "y": 1 - here.y,
            "wide": seen(middle - Vector((wide, 0, 0))).x - here.x,
            "high": seen(middle + Vector((0, 0, high))).y - here.y,
            "turn": -turn,
        }
    return spots


def engine(samples):
    """Cycles on the graphics card, and the look every picture here has."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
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
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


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


def cut_out(samples):
    """From here on only the shapes matter: what is not there is transparent."""
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"


def develop(path, width, samples, behind=()):
    """Renders the picture, and `-alone` with the things `behind` taken away."""
    scene = bpy.context.scene
    render = scene.render
    engine(samples)
    render.resolution_x, render.resolution_y = width, width * 2 // 3
    render.filepath = f"{path}.png"
    bpy.ops.render.render(write_still=True)
    for thing in scene.objects:
        thing.hide_render = thing.name.split(".")[0] in behind
    cut_out(48)
    render.filepath = f"{path}-alone.png"
    bpy.ops.render.render(write_still=True)
