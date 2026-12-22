"""What the things in the scenes are made of: scanned surfaces, worn down."""

import bpy
from files import printed, scanned


class Material:
    """A principled material, and the few nodes that wear it down."""

    def __init__(self, name, **inputs):
        self.block = bpy.data.materials.new(name)
        self.block.use_nodes = True
        self.tree = self.block.node_tree
        self.shader = self.tree.nodes["Principled BSDF"]
        self.bumped = None
        for key, value in inputs.items():
            self.shader.inputs[key.replace("_", " ")].default_value = (
                (*value, 1) if key == "Base_Color" else value
            )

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
            socket.default_value = (
                (*value, 1)
                if isinstance(value, tuple) and len(socket.default_value) == 4
                else value
            )

    def math(self, operation, one, two):
        node = self.node("ShaderNodeMath", operation=operation)
        self.feed(one, node.inputs[0])
        self.feed(two, node.inputs[1])
        return node.outputs[0]

    def place(self, scale=1.0, turn=0.0, shift=None):
        mapping = self.node("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (
            scale if isinstance(scale, tuple) else (scale,) * 3
        )
        mapping.inputs["Rotation"].default_value = (turn,) * 3
        self.feed(
            self.node("ShaderNodeTexCoord").outputs["Object"], mapping.inputs["Vector"]
        )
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
        self.feed(
            self.math("SUBTRACT", 0.5, self.math("DIVIDE", apart.outputs["X"], width)),
            flat.inputs["X"],
        )
        self.feed(
            self.math(
                "ADD",
                0.5,
                self.math(
                    "DIVIDE", self.math("SUBTRACT", apart.outputs["Z"], middle), height
                ),
            ),
            flat.inputs["Y"],
        )
        self.feed(flat.outputs[0], node.inputs[0])
        facing = self.node("ShaderNodeSeparateXYZ")
        self.feed(self.node("ShaderNodeTexCoord").outputs["Normal"], facing.inputs[0])
        return node.outputs["Color"], self.math(
            "MULTIPLY",
            node.outputs["Alpha"],
            self.math("GREATER_THAN", facing.outputs["Y"], 0.4),
        )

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
        for key, number in {
            "From Min": start,
            "From Max": end,
            "To Min": low,
            "To Max": high,
        }.items():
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

    def displace(self, height, distance):
        """Moves the surface itself; the mesh has to be fine enough for it."""
        node = self.node("ShaderNodeDisplacement")
        node.inputs["Scale"].default_value = distance
        self.feed(height, node.inputs["Height"])
        output = self.tree.nodes["Material Output"]
        self.feed(node.outputs[0], output.inputs["Displacement"])
        self.block.displacement_method = "BOTH"
        return self

    def printed_over(self, path, width, height):
        """A print on top of the color the material already has."""
        under = self.shader.inputs["Base Color"].links[0].from_socket
        ink, where = self.stencil(path, width, height)
        return self.color(self.blend(where, under, ink))


def plastic(name, color, dusty=None, gloss=0.22):
    """Moulded plastic that has been handled: greasy, scratched, a little dusty."""
    material = Material(name, Subsurface_Weight=0.05, Subsurface_Scale=0.12, IOR=1.5)
    grease = material.scan(scanned("SurfaceImperfections003", "Opacity"), 0.33)
    dust = material.scan(scanned("SurfaceImperfections015", "Opacity"), 0.45, 0.4)
    material.rough(
        material.math(
            "ADD",
            material.span(grease, gloss, gloss + 0.4),
            material.span(dust, -0.03, 0.1),
        )
    )
    material.color(
        material.blend(
            material.span(dust, 0.0, 0.1, 0.35, 1),
            color,
            dusty or tuple(0.5 * c + 0.12 for c in color),
        )
    )
    material.bump(material.noise(70, 1), 0.00025)
    return material.bump(
        material.scan(scanned("Scratches003", "Opacity"), 0.36, 0.7), -0.0006, 0.5
    )


def metal(name, color=(0.62, 0.60, 0.57), low=0.2, high=0.5):
    material = Material(name, Base_Color=color, Metallic=1.0)
    material.rough(
        material.span(material.scan(scanned("Metal009", "Roughness"), 0.6), low, high)
    )
    return material.bump(material.scan(scanned("Scratches005", "Opacity"), 0.6), -0.001)


def label(name, picture, gloss=0.25, worn=0.12, dirt=(0.35, 0.27, 0.13)):
    """A printed sticker."""
    material = Material(name, IOR=1.45)
    marks = material.scan(scanned("SurfaceImperfections013", "Opacity"), 0.5)
    material.color(
        material.blend(
            material.span(marks, 0, worn * 3, 0.1, 1),
            material.picture(printed(picture)),
            dirt,
        )
    )
    return material.rough(
        material.span(
            material.scan(scanned("SurfaceImperfections015", "Opacity"), 0.5),
            gloss,
            gloss + 0.3,
        )
    )
