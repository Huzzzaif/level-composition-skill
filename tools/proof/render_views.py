"""Render the proof views of a demo hall .blend (headless Blender 4.x, Cycles).

    blender -b build/before.blend --python render_views.py -- \
        --label "BEFORE" --scene build/before.json --flagged build/audit_before/report.json \
        --ring red --out docs/proof/before

Writes <out>_eye.png (player eye at the arrival point, 1.6 m) and <out>_top.png
(orthographic top view with the focal axis, a 1 m grid and rings around the
objects the audit flagged). Rings are drawn at each object's position in this
file: red on BEFORE (where the error is), green on AFTER (what was moved).
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

EYE_RES = (1280, 720)
TOP_RES = (1280, 880)

# Camera and overlay settings. The demo hall uses these defaults; the lab and
# ring builders store their own in the scene property "lc_view".
HALL_VIEW = {
    "eye": [0.0, 1.0, 1.6], "eye_pitch": 84.0, "lens": 20.0,
    "eye_label": "player eye at the door, 1.6 m",
    "top_center": [0.0, 7.9], "ortho_scale": 19.0, "top_clip": 0.1,
    "grid": [-5, 5, 0, 16], "overlay_z": 6.6,
}


def emission(name, colour, strength=1.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*colour, 1.0)
    em.inputs["Strength"].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def overlay_object(ob):
    ob.visible_shadow = False
    ob.visible_diffuse = False
    ob.visible_glossy = False
    ob.visible_transmission = False
    ob.visible_volume_scatter = False


def flat_rect(name, cx, cy, z, sx, sy, mat):
    bm = bmesh.new()
    for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
        bm.verts.new((x * sx, y * sy, 0))
    bm.faces.new(bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (cx, cy, z)
    overlay_object(ob)
    return ob


def ring(name, cx, cy, z, radius, width, mat, seg=72):
    bm = bmesh.new()
    outer, inner = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        outer.append(bm.verts.new((math.cos(a) * radius, math.sin(a) * radius, 0)))
        inner.append(bm.verts.new((math.cos(a) * (radius - width),
                                   math.sin(a) * (radius - width), 0)))
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((outer[i], outer[j], inner[j], inner[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (cx, cy, z)
    overlay_object(ob)
    return ob


def text(name, body, size, mat, loc, rot, parent=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    overlay_object(ob)
    return ob


def setup_render(sc):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:  # CPU fallback
        sc.cycles.device = "CPU"
    sc.cycles.samples = int(os.environ.get("LC_SAMPLES", "160"))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    # keep file paths and machine details out of the PNG metadata
    for attr in dir(sc.render):
        if attr.startswith("use_stamp"):
            try:
                setattr(sc.render, attr, False)
            except (AttributeError, TypeError):
                pass
    sc.render.metadata_input = "SCENE"


def render(sc, cam, res, path):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = int(os.environ.get("LC_RES_PCT", "100"))
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered %s" % path)


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--label", required=True)
    p.add_argument("--scene", required=True, help="exported JSON of this .blend")
    p.add_argument("--flagged", required=True, help="report.json listing flagged objects")
    p.add_argument("--ring", choices=["red", "green"], default="red")
    p.add_argument("--out", required=True)
    args = p.parse_args(argv)

    sc = bpy.context.scene
    setup_render(sc)
    view = dict(HALL_VIEW)
    if "lc_view" in sc.keys():
        view.update(json.loads(sc["lc_view"]))
    with open(args.scene) as fh:
        scene = json.load(fh)
    with open(args.flagged) as fh:
        report = json.load(fh)
    objs = dict((o["id"], o) for o in scene["objects"])
    flagged = []
    for f in report["findings"]:
        if f["object"] not in flagged:
            flagged.append(f["object"])

    white = emission("LabelWhite", (1, 1, 1), 3.0)
    backing = emission("LabelBack", (0, 0, 0), 1.0, alpha=0.75)

    # player-eye camera at the arrival point
    cd = bpy.data.cameras.new("EyeCam")
    cd.lens = view["lens"]
    eye = bpy.data.objects.new("EyeCam", cd)
    sc.collection.objects.link(eye)
    eye.location = view["eye"]
    eye.rotation_euler = (math.radians(view["eye_pitch"]), 0, 0)
    label_eye = "%s   %s" % (args.label, view["eye_label"])
    flat_rect("EyeLabelBack", -0.52, 0.452, -1.0, 0.74, 0.07, backing).parent = eye
    text("EyeLabel", label_eye, 0.034, white, (-0.875, 0.44, -0.999), (0, 0, 0), eye)
    render(sc, eye, EYE_RES, args.out + "_eye.png")
    for name in ("EyeLabel", "EyeLabelBack"):
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)

    # orthographic top view: forward axis points right, door on the left
    td = bpy.data.cameras.new("TopCam")
    td.type = "ORTHO"
    td.ortho_scale = s = view["ortho_scale"]
    td.clip_start = view["top_clip"]
    td.clip_end = 100.0
    top = bpy.data.objects.new("TopCam", td)
    sc.collection.objects.link(top)
    cx, cy = view["top_center"]
    top.location = (cx, cy, 30.0)
    top.rotation_euler = (0, 0, math.radians(90))
    z = view["overlay_z"]
    x0, x1, y0, y1 = view["grid"]
    k = s / 19.0  # line widths and caption scale with the view
    axis_mat = emission("AxisRed", (0.9, 0.03, 0.02), 1.3)
    grid_mat = emission("GridWhite", (1, 1, 1), 1.2, alpha=0.3)
    ring_mat = emission("Ring", (0.9, 0.03, 0.02) if args.ring == "red" else (0.05, 0.75, 0.15),
                        1.4)
    for g in range(x0, x1 + 1):
        flat_rect("GridX%d" % g, float(g), 0.5 * (y0 + y1), z - 0.02, 0.018 * k,
                  y1 - y0 + 0.8, grid_mat)
    for g in range(y0, y1 + 1):
        flat_rect("GridY%d" % g, 0.5 * (x0 + x1), float(g), z - 0.02, x1 - x0 + 0.8,
                  0.018 * k, grid_mat)
    y = y0 - 0.4
    while y < y1 + 0.4:
        flat_rect("Axis%.1f" % y, 0.0, y + 0.2, z, 0.06 * k, 0.4, axis_mat)
        y += 0.65
    for oid in flagged:
        o = objs.get(oid)
        if not o:
            continue
        b = o["bounds"]
        r = min(1.4, 0.5 * max(b["max"][0] - b["min"][0], b["max"][1] - b["min"][1]) + 0.3)
        ring("Ring_" + oid, o["position"][0], o["position"][1], z + 0.02, r, 0.09 * k, ring_mat)
    n = report["finding_count"]
    caption = "%s   top view, red dashes = focal axis, grid 1 m" % args.label
    if args.ring == "red":
        caption += ", red rings = %d objects flagged" % len(flagged)
    else:
        caption += ", green rings = objects the fix moved"
    # caption strip along the top edge of the picture (world -x with this camera)
    half_h = 0.5 * s * TOP_RES[1] / TOP_RES[0]
    flat_rect("TopLabelBack", cx - half_h + 0.53 * k, cy, z + 0.01, 0.6 * k, s, backing)
    text("TopLabel", caption, 0.3 * k, white,
         (cx - half_h + 0.66 * k, cy - 0.5 * s + 0.3 * k, z + 0.03), (0, 0, math.radians(90)))
    render(sc, top, TOP_RES, args.out + "_top.png")
    print("findings in report: %d, rings: %d" % (n, len(flagged)))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
