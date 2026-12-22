"""Words to stand on a shelf: letters of the site's own typeface, cut out of
thick board and painted."""

import tempfile
from pathlib import Path

import bpy  # isort: skip -- brings the other one with it
from desk import at
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import instancer
from mathutils import Matrix

TYPE = Path(__file__).resolve().parents[2] / "fonts/archivo-latin-wdth.woff2"
CUT = {"wght": 800, "wdth": 62}
TRACKING = -0.015
ROUND = 0.035


class Lettering:
    """The headings' cut of the typeface, `em` units large, its letters reaching
    from `back` to `face` out of the wall."""

    def __init__(self, em, back, face):
        self.em, self.back, self.face = em, back, face
        font = instancer.instantiateVariableFont(TTFont(TYPE), CUT)
        removeOverlaps(font)
        font.flavor = None
        path = Path(tempfile.mkdtemp()) / "cut.ttf"
        font.save(path)
        self.share = em / font["head"].unitsPerEm
        self.names, self.widths = font.getBestCmap(), font["hmtx"]
        self.glyphs = font["glyf"]
        self.block = bpy.data.fonts.load(str(path))
        self.size = self._size()

    def _size(self):
        """What Blender has to be told for an em to come out `em` units large."""
        probe = self._cut("k", 1)
        bpy.context.view_layer.update()
        high = probe.dimensions.y
        bpy.data.objects.remove(probe)
        return self.box("k")[2] / high

    def _cut(self, sign, size):
        curve = bpy.data.curves.new("letter", "FONT")
        curve.body, curve.font, curve.size = sign, self.block, size
        curve.extrude, curve.resolution_u = (self.face - self.back) / 2, 24
        curve.bevel_depth, curve.bevel_resolution = ROUND, 4
        # the round edge stays inside the outline
        curve.offset = -ROUND * 0.9
        thing = bpy.data.objects.new("letter", curve)
        bpy.context.scene.collection.objects.link(thing)
        return thing

    def box(self, sign):
        """Where the letter begins, ends and how tall it is, from where it is set."""
        glyph = self.glyphs[self.names[ord(sign)]]
        return tuple(v * self.share for v in (glyph.xMin, glyph.xMax, glyph.yMax))

    def step(self, sign):
        """From one letter to the next."""
        return self.widths[self.names[ord(sign)]][0] * self.share + TRACKING * self.em

    def put(self, sign, right, up, paint):
        thing = self._cut(sign, self.size)
        thing.data.materials.append(paint.block)
        to_viewer = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
        middle = (self.back + self.face) / 2
        thing.matrix_world = Matrix.Translation(at(right, up, middle)) @ to_viewer
        return thing
