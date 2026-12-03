"""Build the stress-test proof scene in headless Blender 4.x.

    blender -b --factory-startup --python stress_build.py -- --variant before --out build/stress/before.blend

The layout (names, hosts, positions, tags and the planted errors) lives in
stress_scene.py; this file turns it into geometry, materials and light. The
hierarchy follows the tags: everything hangs under a "Building" empty that is
turned 30 deg, each wing's cases, lamps and meteorite are children of the
wing's sub-axis empty, and each item is a child of the case or pedestal it
rests on. So a planted group error is made the way an artist would make it:
by moving the parent.
"""

import argparse
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402

import build_demo as bd  # noqa: E402
import build_scene as bs  # noqa: E402
import stress_scene as ss  # noqa: E402

box, cyl, tag, mat_plain, mat_textured = bd.box, bd.cyl, bd.tag, bd.mat_plain, bd.mat_textured


def materials():
    return {
        "floor": mat_textured("HallFloor", "stone_tiles_02", 2.0, (0.55, 0.52, 0.48),
                              tint=(0.95, 0.92, 0.88)),
        "pit": mat_textured("PitFloor", "stone_tiles_02", 1.5, (0.3, 0.3, 0.32),
                            tint=(0.45, 0.47, 0.52)),
        "wingfloor": mat_plain("Parquet", (0.33, 0.2, 0.11), rough=0.45),
        "ground": mat_plain("Ground", (0.16, 0.17, 0.16), rough=0.95),
        "plaster": mat_plain("Plaster", (0.62, 0.57, 0.5), rough=0.9),
        "outer": mat_textured("OuterWall", "rock_face_03", 3.0, (0.55, 0.5, 0.45),
                              tint=(0.85, 0.8, 0.74)),
        "marble": mat_plain("Marble", (0.72, 0.71, 0.68), rough=0.3),
        "stone": mat_plain("Sandstone", (0.55, 0.45, 0.33), rough=0.7),
        "dark": mat_plain("DarkStone", (0.1, 0.1, 0.11), rough=0.45),
        "slab": mat_plain("Slab", (0.5, 0.48, 0.45), rough=0.8),
        "brass": mat_plain("Brass", (0.8, 0.6, 0.28), rough=0.28, metal=1.0),
        "bronze": mat_plain("Bronze", (0.35, 0.22, 0.12), rough=0.35, metal=1.0),
        "black": mat_plain("Black", (0.025, 0.025, 0.03), rough=0.35),
        "wood": mat_plain("Wood", (0.22, 0.11, 0.05), rough=0.5),
        "runner": mat_plain("Runner", (0.32, 0.03, 0.04), rough=0.9),
        "bulb": mat_plain("Bulb", (1.0, 0.85, 0.6), emit=(1.0, 0.8, 0.5), emit_strength=12.0),
        "sun": mat_plain("OrrerySun", (1.0, 0.7, 0.2), emit=(1.0, 0.62, 0.18),
                         emit_strength=10.0),
        "rune": mat_plain("Rune", (0.2, 0.7, 1.0), emit=(0.25, 0.75, 1.0), emit_strength=8.0),
        "portal": mat_plain("Portal", (0.9, 0.75, 0.5), emit=(1.0, 0.75, 0.45),
                            emit_strength=3.0),
        "rock": mat_textured("Meteorite", "rocks_ground_02", 0.6, (0.12, 0.1, 0.09),
                             tint=(0.35, 0.3, 0.28)),
        "items": [mat_plain("Item%d" % i, c, rough=0.3, metal=m, emit=e, emit_strength=s)
                  for i, (c, m, e, s) in enumerate((
                      ((0.1, 0.6, 0.9), 0.0, (0.1, 0.6, 1.0), 4.0),
                      ((0.8, 0.6, 0.25), 1.0, None, 0.0),
                      ((0.7, 0.12, 0.1), 0.0, None, 0.0),
                      ((0.2, 0.75, 0.35), 0.0, (0.2, 0.9, 0.4), 3.0)))],
    }


def uv_sphere(name, r, mat, parent, loc):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    ob = bd._obj(name, bm, mat, parent, loc)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def torus(name, major, minor, mat, parent, loc, rot):
    bm = bmesh.new()
    seg, ring = 96, 12
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(ring):
            b = 2 * math.pi * j / ring
            r = major + minor * math.cos(b)
            row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), minor * math.sin(b))))
        verts.append(row)
    for i in range(seg):
        for j in range(ring):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j],
                          verts[(i + 1) % seg][(j + 1) % ring], verts[i][(j + 1) % ring]))
    ob = bd._obj(name, bm, mat, parent, loc)
    ob.rotation_euler = rot
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def rock(name, r, mat, parent, loc, seed):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    rnd = random.Random(seed)
    for v in bm.verts:
        v.co *= 1.0 + rnd.uniform(-0.18, 0.18)
        v.co.z *= 0.8
    ob = bd._obj(name, bm, mat, parent, loc)
    return ob


def steps(name, n, width, run, rise_total, mat, parent=None, descending=False):
    """A flight of n steps along local +y. Ascending: the last step is the
    highest; descending: the first step is the highest. Origin at the bottom."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    if parent is not None:
        root.parent = parent
    d = run / n
    for i in range(n):
        k = (n - i) if descending else (i + 1)
        box("%s_Step%02d" % (name, i), width, d + 0.01, rise_total * k / n, mat,
            parent=root, loc=(0, (i + 0.5) * d, 0))
    return root


# --------------------------------------------------------------------------
# tagged objects
# --------------------------------------------------------------------------

def make(o, M):
    n, k = o["name"], o["kind"]
    if k == "marker":
        return bs.empty(n)
    if k == "gate":
        root = box(n, 5.0, 0.8, 0.3, M["stone"])
        for x in (-2.05, 2.05):
            box(n + "_Pylon%+.0f" % x, 0.9, 0.9, 4.4, M["stone"], parent=root, loc=(x, 0, 0.3))
        box(n + "_Lintel", 5.2, 1.0, 0.6, M["stone"], parent=root, loc=(0, 0, 4.7))
        box(n + "_Sign", 2.4, 0.06, 0.35, M["brass"], parent=root, loc=(0, -0.5, 4.82))
        return root
    if k in ("exit_gate", "arch"):
        w = 3.6 if k == "exit_gate" else 4.0
        root = box(n, w, 0.6, 0.15, M["stone"])
        for x in (-(w / 2 - 0.25), w / 2 - 0.25):
            box(n + "_Post%+.2f" % x, 0.5, 0.6, 3.1, M["stone"], parent=root, loc=(x, 0, 0.15))
        box(n + "_Lintel", w, 0.6, 0.35, M["stone"], parent=root, loc=(0, 0, 3.25))
        if k == "exit_gate":
            box(n + "_Glow", w - 1.0, 0.08, 3.1, M["portal"], parent=root, loc=(0, 0.15, 0.15))
        else:
            box(n + "_Trim", w, 0.62, 0.06, M["brass"], parent=root, loc=(0, 0, 3.1))
        return root
    if k == "column":
        root = box(n, 1.0, 1.0, 0.3, M["marble"])
        cyl(n + "_Shaft", 0.34, 0.3, 5.2, M["marble"], parent=root, loc=(0, 0, 0.3), seg=32)
        box(n + "_Capital", 0.9, 0.9, 0.4, M["marble"], parent=root, loc=(0, 0, 5.5))
        return root
    if k == "statue":
        root = box(n, 0.9, 0.9, 1.0, M["stone"])
        cyl(n + "_Legs", 0.2, 0.24, 0.7, M["marble"], parent=root, loc=(0, 0, 1.0), seg=24)
        cyl(n + "_Torso", 0.26, 0.2, 0.62, M["marble"], parent=root, loc=(0, 0, 1.7), seg=24)
        uv_sphere(n + "_Head", 0.14, M["marble"], root, (0, 0.02, 2.46))
        box(n + "_Tablet", 0.34, 0.06, 0.26, M["marble"], parent=root, loc=(0, 0.26, 1.85))
        box(n + "_Plaque", 0.5, 0.02, 0.2, M["brass"], parent=root, loc=(0, 0.46, 0.55))
        return root
    if k == "desk":
        root = box(n, 2.4, 0.8, 1.02, M["wood"])
        box(n + "_Top", 2.5, 0.9, 0.06, M["marble"], parent=root, loc=(0, 0, 1.02))
        box(n + "_Front", 2.2, 0.02, 0.5, M["brass"], parent=root, loc=(0, 0.41, 0.3))
        box(n + "_Screen", 0.5, 0.04, 0.32, M["black"], parent=root, loc=(-0.6, -0.2, 1.08))
        return root
    if k == "lamp":
        root = box(n, 0.22, 0.04, 0.42, M["bronze"])
        box(n + "_Arm", 0.04, 0.22, 0.04, M["bronze"], parent=root, loc=(0, 0.13, 0.2))
        uv_sphere(n + "_Globe", 0.11, M["bulb"], root, (0, 0.26, 0.3))
        return root
    if k == "orrery":
        root = cyl(n, 1.6, 1.6, 0.35, M["dark"], seg=64)
        cyl(n + "_Trim", 1.65, 1.65, 0.05, M["brass"], parent=root, loc=(0, 0, 0.3), seg=64)
        cyl(n + "_Column", 0.22, 0.16, 1.7, M["brass"], parent=root, loc=(0, 0, 0.35), seg=24)
        uv_sphere(n + "_Sun", 0.42, M["sun"], root, (0, 0, 2.6))
        for i, (r, tilt) in enumerate(((0.8, 12), (1.15, -8), (1.5, 20), (1.85, -15))):
            torus(n + "_Orbit%d" % i, r, 0.025, M["brass"], root, (0, 0, 2.6),
                  (math.radians(tilt), 0, math.radians(30 * i)))
            a = math.radians(70 * i + 20)
            uv_sphere(n + "_Planet%d" % i, 0.09 + 0.04 * (i % 2), M["items"][i % 4], root,
                      (r * math.cos(a), r * math.sin(a), 2.6 + r * math.sin(a) *
                       math.sin(math.radians(tilt))))
        torus(n + "_Meridian", 2.0, 0.035, M["brass"], root, (0, 0, 2.6),
              (math.radians(90), 0, 0))
        box(n + "_Dial", 0.9, 0.05, 0.5, M["brass"], parent=root, loc=(0, -1.45, 0.4))
        return root
    if k == "pedestal":
        root = box(n, 0.7, 0.7, 0.1, M["dark"])
        box(n + "_Column", 0.5, 0.5, 0.85, M["stone"], parent=root, loc=(0, 0, 0.1))
        box(n + "_Top", 0.7, 0.7, 0.15, M["stone"], parent=root, loc=(0, 0, 0.95))
        box(n + "_Plaque", 0.36, 0.02, 0.22, M["brass"], parent=root, loc=(0, 0.26, 0.45))
        return root
    if k == "pedestal_small":
        root = box(n, 0.5, 0.5, 0.08, M["dark"])
        box(n + "_Column", 0.34, 0.34, 0.6, M["stone"], parent=root, loc=(0, 0, 0.08))
        box(n + "_Top", 0.5, 0.5, 0.12, M["stone"], parent=root, loc=(0, 0, 0.68))
        box(n + "_Rune", 0.3, 0.3, 0.02, M["rune"], parent=root, loc=(0, 0, 0.8))
        return root
    if k in ("artifact", "item"):
        i = sum(int(ch) for ch in n if ch.isdigit())  # vary the shape across the grid
        root = box(n, 0.26, 0.16, 0.02, M["brass"])  # oblong base plate shows the yaw
        mat = M["items"][i % 4]
        shape = i % 4
        if shape == 0:
            cyl(n + "_Crystal", 0.08, 0.0, 0.36, mat, parent=root, loc=(0, 0, 0.02), seg=6)
        elif shape == 1:
            cyl(n + "_Stand", 0.02, 0.02, 0.14, M["black"], parent=root, loc=(0, 0, 0.02),
                seg=12)
            uv_sphere(n + "_Globe", 0.11, mat, root, (0, 0, 0.27))
        elif shape == 2:
            cyl(n + "_Vase", 0.07, 0.11, 0.3, mat, parent=root, loc=(0, 0, 0.02), seg=24)
        else:
            box(n + "_Book", 0.22, 0.14, 0.06, mat, parent=root, loc=(0, 0, 0.02))
            box(n + "_Mark", 0.03, 0.14, 0.09, M["marble"], parent=root, loc=(0.08, 0, 0.02))
        return root
    if k == "bench":
        root = bs.empty(n)
        box(n + "_Seat", 1.8, 0.45, 0.06, M["wood"], parent=root, loc=(0, 0, 0.42))
        box(n + "_Back", 1.8, 0.06, 0.4, M["wood"], parent=root, loc=(0, -0.21, 0.48))
        for x in (-0.75, 0.75):
            box(n + "_Leg%+.2f" % x, 0.1, 0.45, 0.42, M["bronze"], parent=root, loc=(x, 0, 0))
        return root
    if k == "pit_stairs":
        root = steps(n, 6, 2.0, 1.6, 1.2, M["slab"], descending=True)
        return root
    if k == "mezz_stairs":
        root = steps(n, 16, 1.4, 6.0, 4.0, M["slab"])
        for x in (-0.72, 0.72):
            rail = box(n + "_Rail%+.2f" % x, 0.05, 6.6, 0.05, M["brass"], parent=root,
                       loc=(x, 3.0, 2.9))
            rail.rotation_euler = (math.atan2(4.0, 6.0), 0, 0)
        return root
    if k == "telescope":
        root = cyl(n, 0.3, 0.3, 0.08, M["black"], seg=24)
        cyl(n + "_Pier", 0.1, 0.08, 1.05, M["black"], parent=root, loc=(0, 0, 0.08), seg=16)
        box(n + "_Mount", 0.2, 0.25, 0.2, M["brass"], parent=root, loc=(0, 0, 1.1))
        tube = cyl(n + "_Tube", 0.13, 0.11, 1.4, M["brass"], parent=root, loc=(0, -0.45, 1.0),
                   seg=24)
        tube.rotation_euler = (math.radians(-55), 0, 0)  # points out (+y) and up
        return root
    if k == "case":
        root = box(n, 1.0, 0.7, 0.85, M["wood"])
        box(n + "_Top", 1.04, 0.74, 0.05, M["marble"], parent=root, loc=(0, 0, 0.85))
        box(n + "_Label", 0.4, 0.02, 0.12, M["brass"], parent=root, loc=(0, -0.36, 0.6))
        return root
    if k == "meteorite":
        root = box(n, 1.2, 1.2, 0.6, M["dark"])
        rock(n + "_Rock", 0.55, M["rock"], root, (0, 0, 1.05), seed=hash(n) % 1000)
        return root
    raise ValueError(k)


# --------------------------------------------------------------------------
# architecture (not tagged; it stays where the design puts it)
# --------------------------------------------------------------------------

def wedge_ring(name, r_in, r_out, z0, z1, a0, a1, mat, parent, seg_deg=3.0):
    """Part of a thick ring between angles a0..a1 (degrees from +v toward +u)."""
    n = max(1, int(math.ceil((a1 - a0) / seg_deg)))
    bm = bmesh.new()
    cols = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        s, c = math.sin(a), math.cos(a)
        cols.append([bm.verts.new((r * s, ss.CENTRE_V + r * c, z))
                     for r, z in ((r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1))])
    for i in range(n):
        a, b = cols[i], cols[i + 1]
        for j in range(4):
            bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
    bm.faces.new(list(reversed(cols[0])))
    bm.faces.new(cols[-1])
    return bd._obj(name, bm, mat, parent)


def spans(cuts):
    """Angle ranges left between openings, each opening (centre, half width) in
    degrees. Openings must not overlap."""
    iv = sorted(((a - w) % 360.0, (a - w) % 360.0 + 2 * w) for a, w in cuts)
    out = []
    for i, (_s, e) in enumerate(iv):
        nxt = iv[(i + 1) % len(iv)][0] + (360.0 if i == len(iv) - 1 else 0.0)
        if nxt > e:
            out.append((e, nxt))
    return out


def architecture(M, root):
    def b(name, sx, sy, sz, mat, loc):
        return box(name, sx, sy, sz, mat, parent=root, loc=loc)

    cv = ss.CENTRE_V
    # ground and hall
    b("Ground", 220, 220, 0.1, M["ground"], (0, 20, -1.6))  # below the pit floor
    b("Hall_Floor", 14.0, 16.6, 0.2, M["floor"], (0, 8.2, -0.2))
    b("Runner", 2.4, 15.4, 0.012, M["runner"], (0, 8.4, 0))
    for x in (-1.25, 1.25):
        b("Runner_Edge%+.2f" % x, 0.1, 15.4, 0.014, M["brass"], (x, 8.4, 0))
    for s in (-1, 1):
        b("Hall_Wall%+d" % s, 0.3, 16.4, 6.0, M["plaster"], (6.9 * s, 8.2, 0))
        b("Hall_Wall_Out%+d" % s, 0.04, 16.4, 6.0, M["outer"], (7.06 * s, 8.2, 0))
        b("Hall_Front%+d" % s, 4.4, 0.4, 6.0, M["outer"], (4.85 * s, -0.2, 0))
        b("Hall_Cornice%+d" % s, 0.5, 16.4, 0.3, M["stone"], (6.8 * s, 8.2, 5.7))
    # rotunda: walkway, pit, rail, outer wall, mezzanine
    wedge_ring("Walkway", ss.PIT_R, 12.6, -0.2, 0.0, 0.0, 360.0, M["floor"], root)
    for i, (a0, a1) in enumerate(spans([(180.0, 9.5)])):
        wedge_ring("Pit_Wall_%d" % i, ss.PIT_R - 0.05, ss.PIT_R + 0.05, -1.2, 0.0, a0, a1,
                   M["marble"], root)
        wedge_ring("Pit_Rail_%d" % i, ss.PIT_R + 0.02, ss.PIT_R + 0.09, 0.9, 0.96, a0, a1,
                   M["brass"], root)
    cyl("Pit_Floor", ss.PIT_R, ss.PIT_R, 0.2, M["pit"], parent=root, loc=(0, cv, -1.4), seg=128)
    for r, w in ((ss.OUTER_R, 0.05), (ss.INNER_R, 0.04), (1.95, 0.04)):
        wedge_ring("Inlay_%.1f" % r, r - w, r + w, -1.2, -1.192, 0.0, 360.0, M["brass"], root)
    wall_cuts = [(0.0, 9.0), (60.3, 19.0), (-60.3, 19.0), (180.0, 34.6)]
    for i, (a0, a1) in enumerate(spans(wall_cuts)):
        wedge_ring("Rotunda_Wall_%d" % i, 12.15, 12.45, 0.0, 8.0, a0, a1, M["plaster"], root)
        wedge_ring("Rotunda_Out_%d" % i, 12.45, 12.5, 0.0, 8.0, a0, a1, M["outer"], root)
    for i, (a0, a1) in enumerate(spans([(97.0, 18.0), (-97.0, 18.0)])):
        wedge_ring("Mezzanine_%d" % i, ss.MEZZ_R[0], 12.15, 3.8, 4.0, a0, a1, M["slab"], root)
        wedge_ring("Mezz_Edge_%d" % i, ss.MEZZ_R[0] - 0.02, ss.MEZZ_R[0] + 0.04, 3.75, 3.85,
                   a0, a1, M["brass"], root)
        wedge_ring("Mezz_Rail_%d" % i, ss.MEZZ_R[0] + 0.02, ss.MEZZ_R[0] + 0.08, 4.95, 5.0,
                   a0, a1, M["brass"], root)
    # sockets under the ring pedestals, at the design positions
    for k in range(ss.OUTER_N):
        a = k * 360.0 / ss.OUTER_N
        u, v = ss.ring_uv(a, ss.OUTER_R)
        s = box("Socket_O%d" % k, 0.9, 0.9, 0.012, M["brass"], parent=root, loc=(u, v, -1.2))
        s.rotation_euler = (0, 0, math.radians(ss.facing_in(a)))
    for k in range(ss.INNER_N):
        a = k * 360.0 / ss.INNER_N
        u, v = ss.ring_uv(a, ss.INNER_R)
        s = box("Socket_I%d" % k, 0.66, 0.66, 0.012, M["brass"], parent=root, loc=(u, v, -1.2))
        s.rotation_euler = (0, 0, math.radians(ss.facing_in(a)))
    # wings: gallery shell and floor sockets for the 3 x 4 case grid, at the design pose
    wu, wv = ss.WING_ORIGIN
    for side, s in (("L", -1), ("R", 1)):
        w = bpy.data.objects.new("Gallery_" + side, None)
        bpy.context.scene.collection.objects.link(w)
        w.parent = root
        w.location = (wu * s, wv, 0)
        w.rotation_euler = (0, 0, math.radians(-ss.WING_YAW * s))
        box("Gallery_Floor_" + side, 8.6, 15.0, 0.2, M["wingfloor"], parent=w, loc=(0, 7.3, -0.19))
        for x in (-4.15, 4.15):
            box("Gallery_Wall_%s%+.0f" % (side, x), 0.3, 14.2, 5.0, M["plaster"], parent=w,
                loc=(x, 7.6, 0))
        box("Gallery_End_" + side, 8.6, 0.3, 5.0, M["plaster"], parent=w, loc=(0, 14.85, 0))
        for cu in ss.CASE_U:
            for cvv in ss.CASE_V:
                box("Gallery_Socket_%s_%+.0f_%.1f" % (side, cu, cvv), 1.2, 0.9, 0.012,
                    M["dark"], parent=w, loc=(cu, cvv, 0))
        box("Gallery_Plinth_" + side, 1.5, 1.5, 0.012, M["dark"], parent=w, loc=(0, 12.75, 0))


def build(variant):
    bs.clear()
    M = materials()
    root = bpy.data.objects.new("Building", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = ss.ORIGIN
    root.rotation_euler = (0, 0, math.radians(ss.HEADING))
    architecture(M, root)
    lay = bs.empty("LC_Layout", parent=root)
    tag(lay, role="layout", grid=ss.GRID, rotation_step=ss.ROTATION_STEP)
    arr = bs.empty("LC_Arrival", parent=root, loc=ss.ARRIVAL)
    tag(arr, role="arrival")
    made, tops = {}, {}
    for o in ss.layout_objects(variant):
        ob = make(o, M)
        ob.parent = made[o["host"]] if o["host"] else root
        u, v, h = o["pos"]
        if o["rel"] == "on":
            h += tops[o["host"]]  # local origin of a child: the support's top surface
        tops[o["name"]] = o["tags"].get("top", 0.0)
        ob.location = (u, v, h)
        ob.rotation_euler = (math.radians(o["tilt"]), 0, math.radians(o["yaw"]))
        tag(ob, **o["tags"])
        made[o["name"]] = ob
    bpy.context.view_layer.update()
    bd.setup_world()
    sun = bpy.data.objects["Sun"]
    sun.rotation_euler = (math.radians(30), 0, math.radians(150))
    sun.data.energy = 2.3
    sc = bpy.context.scene
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.22


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--variant", choices=["design", "before", "tolerated"], required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)
    build(args.variant)
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("saved %s (stress %s)" % (out, args.variant))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
