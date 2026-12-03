"""Blender adapter for the level-composition audit (tested on Blender 4.5).

Export tagged objects to level-composition/1 JSON, and apply a fixed JSON back.

Tags are custom properties on objects, all prefixed with ``lc_``:

    lc_role       "hero", "axis", "ring", "layout" or "arrival" (anything else is kept as text)
    lc_pair       mirror pair id (two objects, one each side of the axis)
    lc_row        row id (three or more objects in a line, evenly spaced)
    lc_level      height group id (same height)
    lc_free       true = skip grid and rotation snapping
    lc_grid       false = skip grid snapping only
    lc_asymmetric reason text; object is left out of symmetry rules
    lc_interact   true = check standing reach height
    lc_anchor     true = this member is the reference in its pair
    lc_ring       ring id: members stand on one circle, evenly spaced, facing its
                  centre. The centre is an object (usually an Empty) with
                  lc_role "ring" and the same lc_ring, optionally carrying
                  lc_ring_radius, lc_ring_count, lc_ring_facing ("in", "out", "none"),
                  lc_ring_phase (degrees) and lc_ring_align (another ring id)
    lc_floor      floor id: the object rests on that floor. A floor is an Empty
                  with lc_role "floor" and the same lc_floor at the floor height
    lc_subaxis    name of an object with lc_role "subaxis" (usually an Empty whose
                  +Y is the sub-axis); rows, pairs, grid and rotation of this
                  object are checked in that frame, and it moves with it
    lc_on         name of the object this one rests on (its support); the
                  support carries lc_top, the height of its top surface above
                  its origin. lc_align = true keeps the object square to it

One object (usually an Empty) carries ``lc_role = "layout"``: its location is
the axis origin, its local +Y is the forward direction of the focal axis, and
it may carry ``lc_grid`` (metres) and ``lc_rotation_step`` (degrees). An
optional object with ``lc_role = "arrival"`` marks where the player enters;
its +Y is the view direction.

Command line (headless):

    blender -b level.blend --python level_composition_blender.py -- export scene.json [--collection NAME] [--selected]
    blender -b level.blend --python level_composition_blender.py -- apply scene.fixed.json [--save]

Inside Blender, run the file in the Text Editor and call export_scene(path)
or apply_scene(path) from the Python console.
"""

import json
import math
import sys

import bpy
from mathutils import Euler, Matrix, Vector

FORMAT = "level-composition/1"
TAG_KEYS = ("role", "pair", "row", "level", "free", "grid", "asymmetric",
            "interact", "anchor", "free_rotation", "mirror_yaw",
            "ring", "ring_radius", "ring_count", "ring_facing", "ring_phase",
            "ring_align", "floor", "subaxis", "on", "top", "align")


def _tags(ob):
    tags = {}
    for key in TAG_KEYS:
        prop = "lc_" + key
        if prop in ob.keys():
            val = ob[prop]
            if hasattr(val, "to_list"):
                val = val.to_list()
            tags[key] = val
    return tags


def _world_bounds(ob):
    pts = []
    for o in [ob] + list(ob.children_recursive):
        if o.type in {"MESH", "CURVE", "SURFACE", "META", "FONT"}:
            mw = o.matrix_world
            pts.extend(mw @ Vector(c) for c in o.bound_box)
    if not pts:
        p = ob.matrix_world.translation
        return {"min": list(p), "max": list(p)}
    return {"min": [min(p[k] for p in pts) for k in range(3)],
            "max": [max(p[k] for p in pts) for k in range(3)]}


def _scope(collection=None, selected=False):
    if selected:
        return list(bpy.context.selected_objects)
    if collection:
        col = bpy.data.collections.get(collection)
        if col is None:
            raise ValueError("no collection named %r" % collection)
        return list(col.all_objects)
    return list(bpy.context.scene.objects)


def export_scene(path, collection=None, selected=False):
    """Write tagged objects in scope to ``path``. Returns the document."""
    objects = []
    layout = {"origin": [0.0, 0.0, 0.0], "forward": [0.0, 1.0, 0.0]}
    arrival = None
    for ob in _scope(collection, selected):
        tags = _tags(ob)
        if not tags:
            continue
        mw = ob.matrix_world
        if tags.get("role") == "layout":
            layout["origin"] = [round(c, 6) for c in mw.translation]
            layout["forward"] = [round(c, 6) for c in (mw.to_3x3() @ Vector((0, 1, 0)))]
            for key in ("grid", "rotation_step"):
                if "lc_" + key in ob.keys():
                    layout[key] = float(ob["lc_" + key])
            continue
        if tags.get("role") == "arrival":
            arrival = {"position": [round(c, 6) for c in mw.translation],
                       "forward": [round(c, 6) for c in (mw.to_3x3() @ Vector((0, 1, 0)))]}
            continue
        loc, rot, scale = mw.decompose()
        eul = rot.to_euler("XYZ")
        objects.append({
            "id": ob.name,
            "name": ob.name,
            "position": [round(c, 6) for c in loc],
            "rotation": [round(math.degrees(a), 6) for a in eul],
            "scale": [round(c, 6) for c in scale],
            "bounds": {k: [round(c, 6) for c in v]
                       for k, v in _world_bounds(ob).items()},
            "tags": tags,
        })
    doc = {"format": FORMAT, "frame": "blender", "unit": "m",
           "source": bpy.path.basename(bpy.data.filepath) or "untitled.blend",
           "layout": layout, "objects": objects}
    if arrival:
        doc["arrival"] = arrival
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2)
        fh.write("\n")
    print("level-composition: exported %d objects to %s" % (len(objects), path))
    return doc


def apply_scene(path):
    """Set world location and rotation from a fixed JSON. Scale is kept."""
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    if doc.get("frame", "blender") != "blender":
        raise ValueError("this file was exported from %r, not Blender" % doc.get("frame"))
    applied, missing, found = 0, [], []
    for entry in doc.get("objects", []):
        ob = bpy.data.objects.get(entry["id"])
        if ob is None:
            missing.append(entry["id"])
        else:
            found.append((ob, entry))

    def depth(ob):
        n = 0
        while ob.parent is not None:
            ob, n = ob.parent, n + 1
        return n

    # parents first: setting a parent moves its children, so a child set
    # before its parent would be moved a second time
    found.sort(key=lambda pair: depth(pair[0]))
    for ob, entry in found:
        bpy.context.view_layer.update()
        _loc, _rot, scale = ob.matrix_world.decompose()
        eul = Euler([math.radians(a) for a in entry["rotation"]], "XYZ")
        ob.matrix_world = Matrix.LocRotScale(Vector(entry["position"]), eul, scale)
        applied += 1
    bpy.context.view_layer.update()
    print("level-composition: applied %d objects from %s" % (applied, path))
    if missing:
        print("level-composition: not found in this file: %s" % ", ".join(missing))
    return applied, missing


def _cli(argv):
    import argparse
    p = argparse.ArgumentParser(prog="level_composition_blender.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("path")
    e.add_argument("--collection")
    e.add_argument("--selected", action="store_true")
    a = sub.add_parser("apply")
    a.add_argument("path")
    a.add_argument("--save", action="store_true", help="save the .blend after applying")
    a.add_argument("--save-as", help="save to a new .blend path")
    args = p.parse_args(argv)
    if args.cmd == "export":
        export_scene(args.path, args.collection, args.selected)
    else:
        apply_scene(args.path)
        if args.save_as:
            bpy.ops.wm.save_as_mainfile(filepath=args.save_as)
        elif args.save:
            bpy.ops.wm.save_mainfile()


if __name__ == "__main__" and "--" in sys.argv:
    _cli(sys.argv[sys.argv.index("--") + 1:])
