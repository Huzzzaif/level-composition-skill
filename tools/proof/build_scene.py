"""Build the lab or ring proof scene in headless Blender 4.x.

    blender -b --factory-startup --python build_scene.py -- --scene lab --variant design --out build/lab/design.blend
    blender -b --factory-startup --python build_scene.py -- --scene ring --variant before --out build/ring/before.blend

The layout (names, positions, tags and the BEFORE perturbations) lives in
lab_scene.py and ring_scene.py; this file only turns it into geometry,
materials and lights. Everything is built from primitives. Floor, wall and
metal textures for the ring chamber are optional CC0 Poly Haven maps, found
through LC_TEXTURES as in build_demo.py.
"""

import argparse
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

import build_demo as bd  # noqa: E402  (material and primitive helpers)
import lab_scene  # noqa: E402
import ring_scene  # noqa: E402

box, cyl, tag, mat_plain, mat_textured = bd.box, bd.cyl, bd.tag, bd.mat_plain, bd.mat_textured


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def empty(name, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(ob)
    ob.empty_display_size = 0.2
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


def annulus(name, r_in, r_out, h, mat, seg=160):
    """Flat ring on the floor, from r_in to r_out, h thick."""
    bm = bmesh.new()
    rings = []
    for z in (0.0, h):
        for r in (r_in, r_out):
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg),
                                        r * math.sin(2 * math.pi * i / seg), z))
                          for i in range(seg)])
    bi, bo, ti, to = rings
    for i in range(seg):
        j = (i + 1) % seg
        for a, b in ((bi, bo), (to, ti), (bo, to), (ti, bi)):
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return bd._obj(name, bm, mat)


def markers(arrival, grid, step):
    lay = empty("LC_Layout")
    tag(lay, role="layout", grid=grid, rotation_step=step)
    arr = empty("LC_Arrival", loc=arrival)
    tag(arr, role="arrival")


def point_light(name, parent, loc, energy, colour, size=0.15):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = colour
    ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    if parent is not None:
        lo.parent = parent
    lo.location = loc
    return lo


def place(root, o):
    root.location = Vector(o["pos"])
    root.rotation_euler = Euler((0.0, 0.0, math.radians(o["yaw"])))
    tag(root, **o["tags"])
    return root


def set_view(**view):
    bpy.context.scene["lc_view"] = json.dumps(view)


# --------------------------------------------------------------------------
# science lab
# --------------------------------------------------------------------------

def lab_materials():
    def checker(name, c1, c2, scale):
        mat, bsdf = bd._principled(name)
        nt = mat.node_tree
        coord = nt.nodes.new("ShaderNodeTexCoord")
        ch = nt.nodes.new("ShaderNodeTexChecker")
        ch.inputs["Color1"].default_value = (*c1, 1)
        ch.inputs["Color2"].default_value = (*c2, 1)
        ch.inputs["Scale"].default_value = scale
        nt.links.new(coord.outputs["Object"], ch.inputs["Vector"])
        nt.links.new(ch.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.45
        return mat

    return {
        "floor": checker("Vinyl", (0.3, 0.31, 0.31), (0.25, 0.26, 0.27), 1.0),
        "aisle": mat_plain("AisleBand", (0.08, 0.2, 0.42), rough=0.5),
        "line": mat_plain("AisleLine", (0.9, 0.75, 0.1), rough=0.5),
        "wall": mat_plain("Paint", (0.55, 0.53, 0.48), rough=0.85),
        "dado": mat_plain("Dado", (0.32, 0.42, 0.45), rough=0.7),
        "ceiling": mat_plain("Ceiling", (0.6, 0.6, 0.58), rough=0.9),
        "epoxy": mat_plain("Epoxy", (0.05, 0.05, 0.055), rough=0.25),
        "carcass": mat_plain("Carcass", (0.42, 0.26, 0.13), rough=0.55),
        "steel": mat_plain("Steel", (0.6, 0.6, 0.62), rough=0.3, metal=1.0),
        "black": mat_plain("BlackPlastic", (0.03, 0.03, 0.035), rough=0.4),
        "white": mat_plain("WhitePlastic", (0.85, 0.86, 0.86), rough=0.35),
        "seat": mat_plain("Seat", (0.85, 0.3, 0.06), rough=0.5),
        "shade": mat_plain("Shade", (0.1, 0.32, 0.6), rough=0.4),
        "bulb": mat_plain("Bulb", (1, 0.9, 0.7), emit=(1.0, 0.85, 0.6), emit_strength=4.0),
        "board": mat_plain("Board", (0.93, 0.94, 0.95), rough=0.2),
        "frame": mat_plain("Frame", (0.35, 0.36, 0.38), rough=0.4, metal=1.0),
        "glass": mat_plain("WindowGlass", (0.7, 0.85, 1.0), emit=(0.75, 0.88, 1.0),
                           emit_strength=3.0),
        "rug": mat_plain("Rug", (0.12, 0.3, 0.16), rough=0.95),
        "poster": [mat_plain("Poster%d" % i, c, rough=0.6) for i, c in enumerate(
            ((0.75, 0.2, 0.12), (0.1, 0.45, 0.7), (0.9, 0.65, 0.1), (0.2, 0.55, 0.3)))],
        "paper": mat_plain("Paper", (0.95, 0.95, 0.92), rough=0.7),
        "liquid": mat_plain("Liquid", (0.1, 0.6, 0.9), emit=(0.1, 0.55, 0.9),
                            emit_strength=1.5),
    }


def lab_room(M):
    W, D, H = 6.0, 14.0, 3.4
    box("Floor", 2 * W + 0.8, D + 0.8, 0.2, M["floor"], loc=(0, D / 2, -0.2))
    box("Ceiling", 2 * W + 0.8, D + 0.8, 0.2, M["ceiling"], loc=(0, D / 2, H))
    box("Wall_L", 0.4, D + 0.8, H, M["wall"], loc=(-W - 0.2, D / 2, 0))
    box("Wall_R", 0.4, D + 0.8, H, M["wall"], loc=(W + 0.2, D / 2, 0))
    box("Wall_Front", 2 * W + 0.8, 0.4, H, M["wall"], loc=(0, D + 0.2, 0))
    box("Wall_Back", 2 * W + 0.8, 0.4, H, M["wall"], loc=(0, -0.2, 0))
    for name, sx, sy, loc in (("Dado_L", 0.02, D, (-W + 0.01, D / 2, 0)),
                              ("Dado_R", 0.02, D, (W - 0.01, D / 2, 0)),
                              ("Dado_F", 2 * W, 0.02, (0, D - 0.01, 0))):
        box(name, sx, sy, 0.15, M["dado"], loc=loc)
    # centre aisle band, a fixed floor marking from the door to the rug
    # as wide as the gap between the inner benches
    box("Aisle_Band", 1.4, 9.1, 0.004, M["aisle"], loc=(0, 4.55, 0))
    for x in (-0.7, 0.7):
        box("Aisle_Line_%+.1f" % x, 0.05, 9.1, 0.006, M["line"], loc=(x, 4.55, 0))
    box("Rug", 3.2, 1.8, 0.008, M["rug"], loc=(0, 10.5, 0))
    # ceiling light panels
    for i, y in enumerate((2.5, 6.0, 9.5, 12.5)):
        for j, x in enumerate((-3.0, 0.0, 3.0)):
            ld = bpy.data.lights.new("Panel_%d%d" % (i, j), "AREA")
            ld.shape = "RECTANGLE"
            ld.size, ld.size_y = 1.2, 0.6
            ld.energy = 110.0
            ld.color = (1.0, 0.96, 0.9)
            lo = bpy.data.objects.new("Panel_%d%d" % (i, j), ld)
            bpy.context.scene.collection.objects.link(lo)
            lo.location = (x, y, H - 0.02)
            box("PanelFrame_%d%d" % (i, j), 1.25, 0.65, 0.02, M["bulb"], loc=(x, y, H - 0.02))


def lab_kind(o, M):
    n, k = o["name"], o["kind"]
    if k == "demo_table":
        root = empty(n)
        box(n + "_Top", 2.4, 0.9, 0.05, M["epoxy"], parent=root, loc=(0, 0, 0.9))
        box(n + "_Base", 2.3, 0.8, 0.9, M["carcass"], parent=root)
        box(n + "_Kick", 2.2, 0.7, 0.1, M["black"], parent=root, loc=(0, 0.02, 0))
        box(n + "_Sign", 1.2, 0.02, 0.3, M["dado"], parent=root, loc=(0, -0.41, 0.45))
        # apparatus: a retort stand at each end, a flask in the middle
        for x in (-0.8, 0.8):
            box(n + "_StandBase%+.1f" % x, 0.2, 0.14, 0.02, M["black"], parent=root,
                loc=(x, 0.1, 0.95))
            cyl(n + "_Rod%+.1f" % x, 0.012, 0.012, 0.4, M["steel"], parent=root,
                loc=(x, 0.15, 0.95), seg=12)
        cyl(n + "_Flask", 0.14, 0.04, 0.26, M["liquid"], parent=root, loc=(0, 0.05, 0.95))
        cyl(n + "_Neck", 0.035, 0.035, 0.12, M["white"], parent=root, loc=(0, 0.05, 1.21),
            seg=16)
        return root
    if k == "whiteboard":
        root = box(n, 4.0, 0.03, 1.3, M["board"])
        for name, sx, sz, loc in (("Top", 4.1, 0.05, (0, -0.02, 1.3)),
                                  ("Bot", 4.1, 0.05, (0, -0.02, -0.05)),
                                  ("L", 0.05, 1.4, (-2.03, -0.02, -0.05)),
                                  ("R", 0.05, 1.4, (2.03, -0.02, -0.05))):
            box(n + "_Frame" + name, sx, 0.05, sz, M["frame"], parent=root, loc=loc)
        box(n + "_Tray", 1.6, 0.1, 0.03, M["frame"], parent=root, loc=(0, -0.06, -0.05))
        return root
    if k == "bench":
        holder = empty(n)
        box(n + "_Top", 1.6, 0.7, 0.04, M["epoxy"], parent=holder, loc=(0, 0, 0.86))
        for x in (-0.6, 0.6):
            box(n + "_Leg%+.1f" % x, 0.36, 0.6, 0.86, M["carcass"], parent=holder, loc=(x, 0, 0))
        box(n + "_Rail", 0.9, 0.04, 0.12, M["carcass"], parent=holder, loc=(0, 0.26, 0.7))
        return holder
    if k == "stool":
        root = cyl(n, 0.2, 0.2, 0.03, M["black"])
        cyl(n + "_Post", 0.03, 0.03, 0.55, M["steel"], parent=root, loc=(0, 0, 0.03), seg=16)
        cyl(n + "_Ring", 0.15, 0.15, 0.02, M["steel"], parent=root, loc=(0, 0, 0.25))
        cyl(n + "_Seat", 0.18, 0.18, 0.06, M["seat"], parent=root, loc=(0, 0, 0.56))
        return root
    if k == "scope":
        # front (eyepieces) points to local -y, toward the student
        root = box(n, 0.2, 0.26, 0.04, M["white"])
        box(n + "_Arm", 0.07, 0.07, 0.34, M["white"], parent=root, loc=(0, 0.09, 0.04))
        box(n + "_Stage", 0.16, 0.14, 0.02, M["black"], parent=root, loc=(0, -0.02, 0.14))
        box(n + "_Head", 0.1, 0.2, 0.08, M["white"], parent=root, loc=(0, 0.02, 0.32))
        tube = cyl(n + "_Eyepiece", 0.025, 0.025, 0.14, M["black"], parent=root,
                   loc=(0, -0.06, 0.37), seg=16)
        tube.rotation_euler = (math.radians(-55), 0, 0)
        cyl(n + "_Objective", 0.02, 0.015, 0.07, M["black"], parent=root,
            loc=(0, -0.02, 0.25), seg=16)
        return root
    if k == "lamp":
        root = cyl(n, 0.09, 0.09, 0.03, M["black"])
        cyl(n + "_Post", 0.012, 0.012, 0.42, M["steel"], parent=root, loc=(0, 0.06, 0.03),
            seg=12)
        arm = box(n + "_Arm", 0.025, 0.3, 0.025, M["steel"], parent=root, loc=(0, -0.08, 0.43))
        cyl(n + "_Shade", 0.1, 0.035, 0.13, M["shade"], parent=root,
            loc=(0, -0.22, 0.36), seg=24)
        cyl(n + "_Bulb", 0.05, 0.05, 0.01, M["bulb"], parent=root, loc=(0, -0.22, 0.355),
            seg=16)
        del arm
        return root
    if k == "window":
        # mounted on the left wall, glass facing +x into the room
        root = box(n, 0.06, 1.6, 0.06, M["frame"])
        box(n + "_Glass", 0.03, 1.5, 1.6, M["glass"], parent=root, loc=(-0.02, 0, 0.05))
        box(n + "_Head", 0.06, 1.6, 0.06, M["frame"], parent=root, loc=(0, 0, 1.64))
        for y in (-0.78, 0.0, 0.78):
            box(n + "_Mullion%+.2f" % y, 0.06, 0.05, 1.6, M["frame"], parent=root,
                loc=(0, y, 0.05))
        box(n + "_Transom", 0.06, 1.6, 0.04, M["frame"], parent=root, loc=(0, 0, 1.2))
        box(n + "_Sill", 0.16, 1.7, 0.04, M["carcass"], parent=root, loc=(0.05, 0, -0.03))
        return root
    if k == "cabinet":
        root = box(n, 0.5, 1.6, 0.86, M["carcass"])
        box(n + "_Top", 0.52, 1.62, 0.04, M["epoxy"], parent=root, loc=(0, 0, 0.86))
        for y in (-0.4, 0.4):
            box(n + "_Door%+.1f" % y, 0.01, 0.76, 0.7, M["white"], parent=root,
                loc=(-0.255, y, 0.1))
            box(n + "_Handle%+.1f" % y, 0.02, 0.02, 0.14, M["steel"], parent=root,
                loc=(-0.265, y + (0.3 if y < 0 else -0.3), 0.55))
        # a row of bottles on top
        for i in range(4):
            cyl(n + "_Bottle%d" % i, 0.045, 0.045, 0.2, M["liquid"] if i % 2 else M["white"],
                parent=root, loc=(-0.05, -0.45 + 0.3 * i, 0.9), seg=16)
        return root
    if k == "poster":
        i = int(n[-1]) - 1
        root = box(n, 0.02, 0.9, 1.2, M["paper"])
        box(n + "_Print", 0.01, 0.8, 0.85, M["poster"][i % 4], parent=root,
            loc=(-0.012, 0, 0.28))
        for j in range(3):
            box(n + "_Line%d" % j, 0.01, 0.6, 0.04, M["black"], parent=root,
                loc=(-0.012, 0, 0.08 + 0.07 * j))
        return root
    raise ValueError(k)


def build_lab(variant):
    clear()
    M = lab_materials()
    lab_room(M)
    markers(lab_scene.ARRIVAL, lab_scene.GRID, lab_scene.ROTATION_STEP)
    for o in lab_scene.layout_objects(variant):
        place(lab_kind(o, M), o)
    # soft daylight from outside; the windows themselves are emissive panels
    world = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.7, 0.85, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3
    sc = bpy.context.scene
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    set_view(eye=[0.0, 0.5, 1.6], eye_pitch=84.0, lens=16.0,
             top_center=[0.0, 7.0], ortho_scale=23.0, top_clip=26.7,
             grid=[-6, 6, 0, 14], overlay_z=3.0, eye_label="player eye at the door, 1.6 m")


# --------------------------------------------------------------------------
# ring chamber
# --------------------------------------------------------------------------

def ring_materials():
    return {
        "floor": mat_textured("Floor", "stone_tiles_02", 2.0, (0.45, 0.42, 0.38),
                              tint=(0.62, 0.6, 0.58)),
        "wall": mat_textured("Wall", "rock_face_03", 3.0, (0.55, 0.5, 0.45),
                             tint=(0.8, 0.76, 0.72)),
        "stone": mat_plain("Sandstone", (0.32, 0.26, 0.2), rough=0.75),
        "dark": mat_plain("DarkStone", (0.12, 0.12, 0.13), rough=0.5),
        "socket": mat_plain("Socket", (0.07, 0.07, 0.08), rough=0.6),
        "brass": mat_plain("Brass", (0.8, 0.6, 0.28), rough=0.3, metal=1.0),
        "metal": mat_textured("Iron", "metal_plate", 1.0, (0.2, 0.2, 0.22), metal=1.0,
                              tint=(0.35, 0.33, 0.32)),
        "fire": mat_plain("Fire", (1.0, 0.5, 0.15), emit=(1.0, 0.45, 0.12),
                          emit_strength=8.0),
        "rune": mat_plain("Rune", (0.2, 0.7, 1.0), emit=(0.25, 0.75, 1.0),
                          emit_strength=10.0),
        "portal": mat_plain("Portal", (0.9, 0.75, 0.5), emit=(1.0, 0.75, 0.45),
                            emit_strength=2.5),
        "path": mat_plain("Path", (0.2, 0.17, 0.15), rough=0.8),
    }


def ring_room(M):
    R = ring_scene.ROOM_RADIUS
    cyl("Floor", R + 0.6, R + 0.6, 0.2, M["floor"], loc=(0, 0, -0.2), seg=96)
    seg = 60
    width = 2 * math.pi * (R + 0.25) / seg + 0.05
    for i in range(seg):
        a = (i + 0.5) * 360.0 / seg
        if a < 12.0 or a > 348.0 or 168.0 < a < 192.0:
            continue  # openings: exit gate (north) and entrance (south)
        x, y, _ = ring_scene.ring_pos(a, R + 0.25)
        w = box("Wall_%02d" % i, width, 0.5, 5.0, M["wall"], loc=(x, y, 0))
        w.rotation_euler = (0, 0, math.radians(-a))
    for side in (-1, 1):
        # thick jambs make the gate opening read as a doorway
        x, y, _ = ring_scene.ring_pos(side * 15.0, R + 0.25)
        j = box("Jamb_N%+d" % side, 0.5, 0.9, 5.0, M["wall"], loc=(x, y, 0))
        j.rotation_euler = (0, 0, math.radians(-side * 15.0))
    box("Lintel_N", 5.0, 0.7, 0.6, M["wall"], loc=(0, R + 0.2, 4.4))
    # floor inlays: the brass ring, the sockets and the entrance path
    annulus("Ring_Inlay", ring_scene.RING_RADIUS - 0.06, ring_scene.RING_RADIUS + 0.06,
            0.01, M["brass"])
    annulus("Centre_Inlay", 1.55, 1.65, 0.01, M["brass"], seg=96)
    cyl("Centre_Inlay_In", 1.55, 1.55, 0.006, M["dark"], seg=96)
    for k in range(ring_scene.RING_COUNT):
        ang = ring_scene.ring_angle(k)
        x, y, _ = ring_scene.ring_pos(ang)
        s = box("Socket_%d" % (k + 1), 0.95, 0.95, 0.016, M["socket"], loc=(x, y, 0))
        s.rotation_euler = (0, 0, math.radians(ring_scene.facing_yaw(ang)))
        b = box("Socket_Rim_%d" % (k + 1), 1.05, 1.05, 0.01, M["brass"], loc=(x, y, 0))
        b.rotation_euler = s.rotation_euler
    box("Path", 1.4, R - 1.6, 0.01, M["path"], loc=(0, -(R + 1.6) / 2 - 0.05, 0))
    for x in (-0.72, 0.72):
        box("Path_Edge_%+.2f" % x, 0.05, R - 1.6, 0.012, M["brass"],
            loc=(x, -(R + 1.6) / 2 - 0.05, 0))


def ring_kind(o, M):
    n, k = o["name"], o["kind"]
    if k == "marker":
        return empty(n)
    if k == "device":
        # a long dais under a narrow dial slab; the dial faces the entrance (-y)
        root = box(n, 2.4, 1.4, 0.2, M["dark"])
        box(n + "_DaisTrim", 2.5, 1.5, 0.04, M["brass"], parent=root, loc=(0, 0, 0))
        box(n + "_Plinth", 1.3, 0.7, 0.45, M["stone"], parent=root, loc=(0, 0.1, 0.2))
        box(n + "_Slab", 0.9, 0.3, 1.2, M["stone"], parent=root, loc=(0, 0.15, 0.65))
        box(n + "_Cap", 1.1, 0.4, 0.1, M["brass"], parent=root, loc=(0, 0.15, 1.85))
        disc = cyl(n + "_Dial", 0.4, 0.4, 0.04, M["brass"], parent=root,
                   loc=(0, -0.02, 1.3), seg=64)
        disc.rotation_euler = (math.radians(90), 0, 0)
        core = cyl(n + "_Core", 0.32, 0.32, 0.05, M["rune"], parent=root,
                   loc=(0, -0.04, 1.3), seg=64)
        core.rotation_euler = (math.radians(90), 0, 0)
        for i, x in enumerate((-0.4, 0.0, 0.4)):
            box(n + "_Key%d" % i, 0.26, 0.26, 0.05, M["rune"] if i != 1 else M["brass"],
                parent=root, loc=(x, -0.05, 0.65))
        return root
    if k == "pedestal":
        root = box(n, 0.7, 0.7, 0.12, M["dark"])
        box(n + "_Column", 0.46, 0.46, 0.8, M["stone"], parent=root, loc=(0, 0, 0.12))
        top = box(n + "_Top", 0.66, 0.6, 0.1, M["stone"], parent=root, loc=(0, 0, 0.92))
        top.rotation_euler = (math.radians(-24), 0, 0)  # slopes down toward the centre
        plate = box(n + "_Rune", 0.42, 0.36, 0.02, M["rune"], parent=top, loc=(0, 0, 0.1))
        del plate
        box(n + "_Back", 0.66, 0.08, 0.3, M["brass"], parent=root, loc=(0, -0.3, 0.92))
        return root
    if k == "brazier":
        # a low fire bowl, so the player sees over it
        root = cyl(n, 0.26, 0.26, 0.06, M["metal"])
        cyl(n + "_Post", 0.07, 0.07, 0.5, M["metal"], parent=root, loc=(0, 0, 0.06))
        cyl(n + "_Bowl", 0.14, 0.36, 0.2, M["metal"], parent=root, loc=(0, 0, 0.56))
        cyl(n + "_Flame", 0.27, 0.05, 0.26, M["fire"], parent=root, loc=(0, 0, 0.7))
        point_light(n + "_Light", root, (0, 0, 1.2), 160.0, (1.0, 0.62, 0.3))
        return root
    if k == "gate":
        root = box(n, 3.4, 0.6, 0.25, M["stone"])
        for x in (-1.45, 1.45):
            box(n + "_Post%+.2f" % x, 0.5, 0.6, 3.9, M["stone"], parent=root, loc=(x, 0, 0.25))
        box(n + "_Lintel", 3.4, 0.6, 0.45, M["stone"], parent=root, loc=(0, 0, 4.0))
        box(n + "_Glow", 2.4, 0.08, 3.75, M["portal"], parent=root, loc=(0, 0.2, 0.25))
        return root
    raise ValueError(k)


def build_ring(variant):
    clear()
    M = ring_materials()
    ring_room(M)
    markers(ring_scene.ARRIVAL, ring_scene.GRID, ring_scene.ROTATION_STEP)
    for o in ring_scene.layout_objects(variant):
        place(ring_kind(o, M), o)
    bd.setup_world()
    sun = bpy.data.objects["Sun"]
    sun.rotation_euler = (math.radians(22), 0, math.radians(150))
    sun.data.energy = 1.5
    set_view(eye=list(ring_scene.ARRIVAL), eye_pitch=82.0, lens=16.0,
             top_center=[0.0, 0.0], ortho_scale=29.0, top_clip=0.1,
             grid=[-9, 9, -9, 9], overlay_z=5.6, eye_label="player eye at the entrance, 1.6 m")


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--scene", choices=["lab", "ring"], required=True)
    p.add_argument("--variant", choices=["design", "before"], required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    (build_lab if args.scene == "lab" else build_ring)(args.variant)
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("saved %s (%s %s)" % (out, args.scene, args.variant))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
