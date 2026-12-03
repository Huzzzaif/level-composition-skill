"""Build the demo hall used for the before/after proof (headless Blender 4.x).

    blender -b --factory-startup --python build_demo.py -- --variant design --out build/design.blend
    blender -b --factory-startup --python build_demo.py -- --variant before --out build/before.blend

"design" is the intended layout. "before" applies the PERTURBATIONS below,
which imitate a layout typed in by an agent without the skill: plausible, but
slightly off. Everything is built from primitives. Floor, wall and metal
textures are optional CC0 Poly Haven maps; point LC_TEXTURES at a folder
holding stone_tiles_02/, rock_face_03/ and metal_plate/ (1k PNG sets). Without
it, plain colours are used.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

# Exact changes applied for the BEFORE scene. Units: metres and degrees.
PERTURBATIONS = [
    ("Puzzle_Pedestal", "x", +0.18, "hero 18 cm right of the axis"),
    ("Puzzle_Pedestal", "yaw", +7.0, "hero turned 7 deg"),
    ("Pillar_L3", "y", +0.12, "third left pillar 12 cm forward (gaps 3.12 / 2.88 m, 4 % uneven)"),
    ("Brazier_Hero_R", "z", +0.04, "right brazier by the pedestal 4 cm higher"),
    ("Bench_L2", "yaw", +3.0, "second left bench turned 3 deg"),
    ("Back_Arch", "x", -0.06, "back arch 6 cm left of the axis"),
    ("Bench_R1", "y", +0.07, "first right bench 7 cm forward of its partner"),
]

TEX_DIR = os.environ.get("LC_TEXTURES", "")


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------

def _principled(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    return mat, bsdf


def mat_plain(name, colour, rough=0.6, metal=0.0, emit=None, emit_strength=0.0):
    mat, bsdf = _principled(name)
    bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def mat_textured(name, folder, tile_m, fallback, tint=(1, 1, 1), metal=0.0):
    base = os.path.join(TEX_DIR, folder)
    diff = os.path.join(base, "%s_Diffuse_1k.png" % folder)
    if not (TEX_DIR and os.path.exists(diff)):
        return mat_plain(name, fallback, rough=0.7, metal=metal)
    mat, bsdf = _principled(name)
    nt = mat.node_tree
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    s = 1.0 / tile_m
    mapping.inputs["Scale"].default_value = (s, s, s)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    def img(path, non_color):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(path, check_existing=True)
        node.projection = "BOX"
        node.projection_blend = 0.25
        if non_color:
            node.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    d = img(diff, False)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(d.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    rough = os.path.join(base, "%s_Rough_1k.png" % folder)
    if os.path.exists(rough):
        nt.links.new(img(rough, True).outputs["Color"], bsdf.inputs["Roughness"])
    nor = os.path.join(base, "%s_nor_gl_1k.png" % folder)
    if os.path.exists(nor):
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.8
        nt.links.new(img(nor, True).outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metal
    return mat


# --------------------------------------------------------------------------
# geometry helpers (origins at the bottom centre so z = 0 means "on the floor")
# --------------------------------------------------------------------------

def _obj(name, bm, mat, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


def box(name, sx, sy, sz, mat, parent=None, loc=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * sz))
    return _obj(name, bm, mat, parent, loc)


def cyl(name, r1, r2, depth, mat, parent=None, loc=(0, 0, 0), seg=40):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r1, radius2=r2, depth=depth)
    for v in bm.verts:
        v.co.z += depth / 2.0
    ob = _obj(name, bm, mat, parent, loc)
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def tag(ob, **tags):
    for k, v in tags.items():
        ob["lc_" + k] = v


# --------------------------------------------------------------------------
# the hall
# --------------------------------------------------------------------------

def build():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)

    M = {
        "floor": mat_textured("Floor", "stone_tiles_02", 2.0, (0.45, 0.42, 0.38)),
        "wall": mat_textured("Wall", "rock_face_03", 3.0, (0.55, 0.5, 0.45),
                             tint=(1.0, 0.93, 0.85)),
        "stone": mat_plain("Sandstone", (0.42, 0.35, 0.27), rough=0.75),
        "dark": mat_plain("DarkStone", (0.16, 0.15, 0.15), rough=0.55),
        "brass": mat_plain("Brass", (0.78, 0.6, 0.3), rough=0.3, metal=1.0),
        "metal": mat_textured("Iron", "metal_plate", 1.0, (0.2, 0.2, 0.22), metal=1.0,
                              tint=(0.35, 0.33, 0.32)),
        "wood": mat_plain("Wood", (0.2, 0.1, 0.05), rough=0.55),
        "cloth": mat_plain("Runner", (0.2, 0.025, 0.03), rough=0.9),
        "fire": mat_plain("Fire", (1.0, 0.5, 0.15), emit=(1.0, 0.45, 0.12),
                          emit_strength=8.0),
        "glyph_on": mat_plain("GlyphOn", (0.2, 0.7, 1.0), emit=(0.25, 0.75, 1.0),
                              emit_strength=12.0),
        "glyph_off": mat_plain("GlyphOff", (0.08, 0.1, 0.12), rough=0.3, metal=0.6),
        "glass": mat_plain("Window", (0.9, 0.75, 0.5), emit=(1.0, 0.75, 0.45),
                           emit_strength=2.5),
    }

    # room: interior x -5..5, y 0..16, open roof
    box("Floor", 10.8, 16.8, 0.2, M["floor"], loc=(0, 8, -0.2))
    box("Wall_L", 0.4, 16.8, 6.0, M["wall"], loc=(-5.2, 8, 0))
    box("Wall_R", 0.4, 16.8, 6.0, M["wall"], loc=(5.2, 8, 0))
    box("Wall_Back", 10.8, 0.4, 6.0, M["wall"], loc=(0, 16.2, 0))
    box("Wall_Front_L", 4.0, 0.4, 6.0, M["wall"], loc=(-3.0, -0.2, 0))
    box("Wall_Front_R", 4.0, 0.4, 6.0, M["wall"], loc=(3.0, -0.2, 0))
    box("Wall_Front_Top", 2.0, 0.4, 2.8, M["wall"], loc=(0, -0.2, 3.2))

    # floor inlays that make the axis readable: a runner and a ring under the hero
    box("Runner_Border", 1.36, 8.26, 0.008, M["brass"], loc=(0, 4.45, 0))
    box("Runner", 1.2, 8.1, 0.012, M["cloth"], loc=(0, 4.45, 0))
    cyl("Ring_Brass", 1.45, 1.45, 0.008, M["brass"], loc=(0, 10, 0), seg=96)
    cyl("Ring_Inner", 1.33, 1.33, 0.012, M["floor"], loc=(0, 10, 0), seg=96)

    # layout markers read by the exporter
    lay = bpy.data.objects.new("LC_Layout", None)
    bpy.context.scene.collection.objects.link(lay)
    tag(lay, role="layout", grid=0.25, rotation_step=15.0)
    arr = bpy.data.objects.new("LC_Arrival", None)
    bpy.context.scene.collection.objects.link(arr)
    arr.location = (0, 1.0, 1.6)
    tag(arr, role="arrival")

    # hero: the puzzle pedestal, a 3x3 glyph board readable from the door
    ped = box("Puzzle_Pedestal", 1.6, 1.6, 0.25, M["dark"], loc=(0, 10, 0))
    tag(ped, role="hero", interact=True)
    box("Pedestal_Column", 0.9, 0.9, 0.7, M["stone"], parent=ped, loc=(0, 0, 0.25))
    box("Pedestal_Top", 1.3, 1.3, 0.1, M["brass"], parent=ped, loc=(0, 0, 0.95))
    lit = {(0, 0), (1, 1), (2, 2), (0, 2)}
    for i in range(3):
        for j in range(3):
            box("Glyph_%d%d" % (i, j), 0.32, 0.32, 0.05,
                M["glyph_on"] if (i, j) in lit else M["glyph_off"], parent=ped,
                loc=((i - 1) * 0.38, (j - 1) * 0.38, 1.05))

    # back arch with a lit window, on the axis
    arch = box("Back_Arch", 3.2, 0.5, 0.3, M["stone"], loc=(0, 15.75, 0))
    tag(arch, role="axis")
    box("Arch_Post_L", 0.5, 0.5, 4.2, M["stone"], parent=arch, loc=(-1.35, 0, 0.3))
    box("Arch_Post_R", 0.5, 0.5, 4.2, M["stone"], parent=arch, loc=(1.35, 0, 0.3))
    box("Arch_Lintel", 3.2, 0.5, 0.5, M["stone"], parent=arch, loc=(0, 0, 4.5))
    box("Arch_Window", 2.2, 0.1, 4.2, M["glass"], parent=arch, loc=(0, 0.15, 0.3))

    # two rows of pillars, 3 m apart
    for side, x in (("L", -3.5), ("R", 3.5)):
        for i, y in enumerate((3.0, 6.0, 9.0, 12.0)):
            p = box("Pillar_%s%d" % (side, i + 1), 0.8, 0.8, 0.3, M["stone"], loc=(x, y, 0))
            tag(p, row="pillars_" + side, pair="pillars_%d" % (i + 1))
            box("Shaft_%s%d" % (side, i + 1), 0.56, 0.56, 4.9, M["stone"], parent=p,
                loc=(0, 0, 0.3))
            box("Capital_%s%d" % (side, i + 1), 0.8, 0.8, 0.3, M["stone"], parent=p,
                loc=(0, 0, 5.2))

    # braziers: one pair at the door, one pair flanking the pedestal
    for name, y in (("Door", 2.0), ("Hero", 10.0)):
        for side, x in (("L", -1.75), ("R", 1.75)):
            b = cyl("Brazier_%s_%s" % (name, side), 0.22, 0.22, 0.06, M["metal"],
                    loc=(x, y, 0))
            tag(b, pair="braziers_" + name.lower(), level="braziers")
            cyl("Post_%s_%s" % (name, side), 0.05, 0.05, 0.95, M["metal"], parent=b,
                loc=(0, 0, 0.06))
            cyl("Bowl_%s_%s" % (name, side), 0.12, 0.3, 0.18, M["metal"], parent=b,
                loc=(0, 0, 1.0))
            cyl("Flame_%s_%s" % (name, side), 0.22, 0.04, 0.22, M["fire"], parent=b,
                loc=(0, 0, 1.12))
            ld = bpy.data.lights.new("Light_%s_%s" % (name, side), "POINT")
            ld.energy = 180.0
            ld.color = (1.0, 0.62, 0.3)
            ld.shadow_soft_size = 0.15
            lo = bpy.data.objects.new("Light_%s_%s" % (name, side), ld)
            bpy.context.scene.collection.objects.link(lo)
            lo.parent = b
            lo.location = (0, 0, 1.55)

    # benches facing the aisle
    for i, y in enumerate((4.5, 7.5)):
        for side, x in (("L", -2.0), ("R", 2.0)):
            seat = box("Bench_%s%d" % (side, i + 1), 0.5, 1.8, 0.08, M["wood"], loc=(x, y, 0.4))
            tag(seat, pair="bench_%d" % (i + 1))
            for ly in (-0.7, 0.7):
                box("Leg_%s%d_%d" % (side, i + 1, ly > 0), 0.42, 0.1, 0.4, M["wood"],
                    parent=seat, loc=(0, ly, -0.4))
    return M


def perturb():
    for name, what, amount, _note in PERTURBATIONS:
        ob = bpy.data.objects[name]
        if what == "yaw":
            ob.rotation_euler.z += math.radians(amount)
        else:
            idx = "xyz".index(what)
            ob.location[idx] += amount


def setup_world():
    sc = bpy.context.scene
    world = bpy.data.worlds.new("Sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(205)
    sky.sun_intensity = 0.6
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.14
    sun_d = bpy.data.lights.new("Sun", "SUN")
    sun_d.energy = 2.2
    sun_d.angle = math.radians(1.5)
    sun_d.color = (1.0, 0.88, 0.72)
    sun = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), 0, math.radians(205))
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--variant", choices=["design", "before"], required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    build()
    if args.variant == "before":
        perturb()
    setup_world()
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("saved %s (%s)" % (out, args.variant))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
