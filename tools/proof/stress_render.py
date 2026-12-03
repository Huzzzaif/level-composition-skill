"""Render the stress-test proof views (headless Blender 4.x, Cycles).

    blender -b build/stress/before.blend --python stress_render.py -- \\
        --label BEFORE --scene build/stress/before.json \\
        --report docs/proof/stress/audit_before/report.json --mode before --out build/stress/before

Writes <out>_eye.png (player eye at the entrance), <out>_mezz.png (standing
on the mezzanine, looking down into the pit) and <out>_top.png (orthographic
top view, world-aligned, so the 30 deg turn of the building shows). The top
view draws the focal axis, the wing sub-axes, the rings and a 2 m grid in the
building's frame. Objects with findings get a red ring (--mode before, at the
position in this file) or a green ring (--mode after, where the fix put
them); a group moved as one unit gets one outline instead of a ring per
member. Objects tagged as intentionally asymmetric get a blue ring in both.
"""

import argparse
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import render_views as rv  # noqa: E402
import stress_scene as ss  # noqa: E402

EYE_RES = (1280, 720)
TOP_RES = (1280, 1180)
Z = 10.0  # overlay height, above every wall


def seg(name, p0, p1, z, width, mat):
    (x0, y0), (x1, y1) = p0, p1
    ob = rv.flat_rect(name, 0.5 * (x0 + x1), 0.5 * (y0 + y1), z, width,
                      math.hypot(x1 - x0, y1 - y0), mat)
    ob.rotation_euler = (0, 0, math.atan2(-(x1 - x0), y1 - y0))
    return ob


def dashed(name, p0, p1, z, width, mat, dash=0.45, gap=0.3):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    t, i = 0.0, 0
    while t < L:
        t1 = min(L, t + dash)
        seg("%s_%d" % (name, i), (x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L),
            (x0 + (x1 - x0) * t1 / L, y0 + (y1 - y0) * t1 / L), z, width, mat)
        t, i = t1 + gap, i + 1


def dashed_circle(name, c, r, z, width, mat, n=72):
    for i in range(0, n, 2):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        seg("%s_%d" % (name, i), (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0)),
            (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1)), z, width, mat)


def W(u, v, h=0.0):
    return ss.to_world(u, v, h)


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(name, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def label(cam, body, mats):
    white, backing = mats
    # along the bottom edge, out of the way of the walls and the sky
    a = rv.flat_rect(cam.name + "_LabelBack", -0.47, -0.452, -1.0, 0.84, 0.07, backing)
    a.parent = cam
    t = rv.text(cam.name + "_Label", body, 0.034, white, (-0.875, -0.464, -0.999), (0, 0, 0),
                cam)
    return [a, t]


def drop(obs):
    for ob in obs:
        bpy.data.objects.remove(ob, do_unlink=True)


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--label", required=True)
    p.add_argument("--scene", required=True, help="exported JSON of this .blend")
    p.add_argument("--report", required=True, help="report.json of the BEFORE audit")
    p.add_argument("--mode", choices=["before", "after"], required=True)
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)

    sc = bpy.context.scene
    rv.setup_render(sc)
    with open(args.scene) as fh:
        objs = dict((o["id"], o) for o in json.load(fh)["objects"])
    with open(args.report) as fh:
        report = json.load(fh)
    white = rv.emission("LabelWhite", (1, 1, 1), 3.0)
    backing = rv.emission("LabelBack", (0, 0, 0), 1.0, alpha=0.75)

    # 1. player eye at the entrance, looking down the focal axis
    eye = camera("EyeCam", 16.0)
    eye.location = W(*ss.ARRIVAL)
    eye.rotation_euler = (math.radians(86.0), 0, math.radians(ss.HEADING))
    tmp = label(eye, "%s   player eye at the entrance, 1.6 m" % args.label, (white, backing))
    rv.render(sc, eye, EYE_RES, args.out + "_eye.png")
    drop(tmp)

    # 2. standing on the mezzanine, looking down into the pit
    mz = camera("MezzCam", 17.0)
    a = math.radians(212.0)
    mz.location = W(9.75 * math.sin(a), ss.CENTRE_V + 9.75 * math.cos(a), 4.0 + 1.7)
    look_at(mz, W(1.2, ss.CENTRE_V + 1.0, -1.2))
    tmp = label(mz, "%s   from the mezzanine, 4 m up, looking into the pit" % args.label,
                (white, backing))
    rv.render(sc, mz, EYE_RES, args.out + "_mezz.png")
    drop(tmp)

    # 3. orthographic top view, world-aligned
    pts = [W(u, v) for u, v in ((-7.5, -1), (7.5, -1))]
    pts += [W(13 * math.sin(t), ss.CENTRE_V + 13 * math.cos(t))
            for t in [i * math.pi / 18 for i in range(36)]]
    for s in (-1, 1):
        wu, wv = ss.WING_ORIGIN
        fu, fv = math.sin(math.radians(ss.WING_YAW)) * s, math.cos(math.radians(ss.WING_YAW))
        ru, rv_ = fv, -fu
        for su, sv in ((-4.6, 0), (4.6, 0), (-4.6, 15.2), (4.6, 15.2)):
            pts.append(W(wu * s + su * ru + sv * fu, wv + su * rv_ + sv * fv))
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    aspect = TOP_RES[1] / TOP_RES[0]
    span = max(max(xs) - min(xs), (max(ys) - min(ys)) / aspect) + 2.5
    head = 3.6  # caption strip, metres at this scale
    td = bpy.data.cameras.new("TopCam")
    td.type = "ORTHO"
    td.ortho_scale = span
    td.clip_start, td.clip_end = 1.0, 100.0
    top = bpy.data.objects.new("TopCam", td)
    sc.collection.objects.link(top)
    top.location = (cx, cy + head * 0.5, 40.0)
    k = span / 50.0

    red = rv.emission("OvRed", (0.95, 0.04, 0.03), 1.6)
    green = rv.emission("OvGreen", (0.05, 0.85, 0.15), 1.6)
    blue = rv.emission("OvBlue", (0.1, 0.45, 1.0), 1.8)
    orange = rv.emission("OvOrange", (1.0, 0.5, 0.0), 1.6)
    ringc = rv.emission("OvRing", (0.45, 0.75, 1.0), 1.2)
    grid = rv.emission("OvGrid", (1, 1, 1), 1.0, alpha=0.22)

    # 2 m grid in the building's frame, over the hall and the rotunda
    for g in range(-8, 9, 2):
        seg("GridU%d" % g, W(g, -1)[:2], W(g, 40)[:2], Z - 0.05, 0.03 * k, grid)
    for g in range(0, 41, 2):
        seg("GridV%d" % g, W(-8, g)[:2], W(8, g)[:2], Z - 0.05, 0.03 * k, grid)
    # focal axis
    dashed("Axis", W(0, -1.5)[:2], W(0, 39.5)[:2], Z, 0.12 * k, red, 0.9, 0.5)
    # rings at their declared centres and radii
    c = W(0, ss.CENTRE_V)[:2]
    for name, r in (("Outer", ss.OUTER_R), ("Inner", ss.INNER_R), ("Scopes", ss.SCOPE_R)):
        dashed_circle("Ring" + name, c, r, Z, 0.07 * k, ringc)
    # wing sub-axes and their 1 m case grid, at each wing marker's pose in this file
    for side in ("L", "R"):
        m = objs["Wing_" + side]
        mx, my = m["position"][:2]
        yaw = math.radians(m["rotation"][2])
        f = (-math.sin(yaw), math.cos(yaw))
        r_ = (f[1], -f[0])

        def P(su, sv):
            return (mx + su * r_[0] + sv * f[0], my + su * r_[1] + sv * f[1])
        dashed("SubAxis" + side, P(0, 0), P(0, 14.2), Z, 0.1 * k, orange, 0.7, 0.4)
        for su in (-2.0, 2.0):
            seg("SubGridU%s%+.0f" % (side, su), P(su, 1.5), P(su, 12.0), Z - 0.05,
                0.025 * k, orange)
        for sv in ss.CASE_V:
            seg("SubGridV%s%.1f" % (side, sv), P(-3, sv), P(3, sv), Z - 0.05, 0.025 * k, orange)
        group = [f_ for f_ in report["findings"]
                 if f_["object"] == "Wing_" + side and f_.get("carried")]
        if group:
            mat = red if args.mode == "before" else green
            corners = [P(-4.4, 0.3), P(4.4, 0.3), P(4.4, 14.4), P(-4.4, 14.4)]
            for i in range(4):
                seg("Group%s%d" % (side, i), corners[i], corners[(i + 1) % 4], Z + 0.02,
                    0.16 * k, mat)

    # a host that carries several objects is a group: it gets the outline above
    groups = set(f_["object"] for f_ in report["findings"] if len(f_.get("carried", [])) > 1)
    flagged = []
    for f_ in report["findings"]:
        if f_["object"] not in flagged and f_["object"] not in groups:
            flagged.append(f_["object"])

    def mark(oid, mat, extra=0.0):
        o = objs[oid]
        b = o["bounds"]
        r = 0.5 * max(b["max"][0] - b["min"][0], b["max"][1] - b["min"][1])
        if o["tags"].get("top") is not None:
            r = 0.55  # a case or pedestal: its bounds include what it carries
        r = min(1.8, max(0.55, r + 0.3)) + extra
        rv.ring("Mark_" + oid, o["position"][0], o["position"][1], Z + 0.03, r * k ** 0.5,
                0.11 * k, mat)

    for oid in flagged:
        mark(oid, red if args.mode == "before" else green)
    for oid in ss.INTENTIONAL:
        mark(oid, blue, 0.25)

    n_obj = len(flagged) + len(groups)
    if args.mode == "before":
        cap2 = ("red = the %d objects or groups with findings (%d findings), "
                "blue = intentional, left alone" % (n_obj, report["finding_count"]))
    else:
        cap2 = "green = what the fix moved (the wing as one unit), blue = intentional, untouched"
    cap1 = ("%s   top view, building turned %g deg off world axes. red dashes = focal axis, "
            "orange = wing sub-axes and case grid, blue dashes = rings, grid 2 m"
            % (args.label, ss.HEADING))
    half_w, half_h = 0.5 * span, 0.5 * span * aspect
    ty = top.location[1] + half_h
    rv.flat_rect("CapBack", top.location[0], ty - 1.75 * k, Z + 0.5, span, 3.5 * k, backing)
    rv.text("Cap1", cap1, 0.78 * k, white, (top.location[0] - half_w + 0.6 * k, ty - 1.4 * k,
                                              Z + 0.6), (0, 0, 0))
    rv.text("Cap2", cap2, 0.78 * k, white, (top.location[0] - half_w + 0.6 * k, ty - 2.8 * k,
                                              Z + 0.6), (0, 0, 0))
    rv.render(sc, top, TOP_RES, args.out + "_top.png")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
