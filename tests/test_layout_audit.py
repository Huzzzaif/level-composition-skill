import sys
sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder
"""Unit tests for layout_audit.py (stdlib unittest).

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "level-composition", "scripts")
sys.path.insert(0, SCRIPTS)

import layout_audit as la  # noqa: E402


def obj(oid, pos, yaw=0.0, tags=None, size=(0.5, 0.5, 1.0), frame="blender"):
    """Build an object in world coordinates for an axis along +forward."""
    up = la.FRAMES[frame]["up"]
    yi = la.FRAMES[frame]["yaw"]
    rot = [0.0, 0.0, 0.0]
    rot[yi] = yaw
    half = [s / 2.0 for s in size]
    # size is given as (lateral, forward, up); map to world order
    a, b = la.FRAMES[frame]["horiz"]
    ext = [0.0, 0.0, 0.0]
    ext[a], ext[b], ext[up] = half[0], half[1], half[2]
    bmin = [pos[k] - ext[k] for k in range(3)]
    bmax = [pos[k] + ext[k] for k in range(3)]
    bmin[up] = pos[up]
    bmax[up] = pos[up] + size[2]
    return {"id": oid, "name": oid, "position": list(pos), "rotation": rot,
            "scale": [1, 1, 1], "bounds": {"min": bmin, "max": bmax},
            "tags": tags or {}}


def hall(frame="blender"):
    """A clean symmetric hall in Blender coordinates (x lateral, y forward)."""
    objects = [
        obj("pedestal", (0, 10, 0), tags={"role": "hero", "interact": False}),
        obj("arch", (0, 15.5, 0), tags={"role": "axis"}),
    ]
    for side, x in (("L", -3.5), ("R", 3.5)):
        for i, y in enumerate((3, 6, 9, 12)):
            objects.append(obj("pillar_%s%d" % (side, i + 1), (x, y, 0),
                               tags={"row": "pillars_" + side,
                                     "pair": "pillars_%d" % (i + 1)}))
        objects.append(obj("lamp_hero_" + side, (x / 2.8, 10, 0),
                           tags={"pair": "lamps_hero", "level": "lamps"}))
        objects.append(obj("lamp_door_" + side, (x / 2.8, 2, 0),
                           tags={"pair": "lamps_door", "level": "lamps"}))
        objects.append(obj("bench_%s1" % side, (x * 4 / 7, 4.5, 0),
                           tags={"pair": "bench_1"}))
        objects.append(obj("bench_%s2" % side, (x * 4 / 7, 7.5, 0),
                           tags={"pair": "bench_2"}))
    return {
        "format": la.FORMAT, "frame": "blender", "unit": "m",
        "layout": {"origin": [0, 0, 0], "forward": [0, 1, 0], "grid": 0.25,
                   "rotation_step": 15},
        "arrival": {"position": [0, 1, 1.6], "forward": [0, 1, 0]},
        "objects": objects,
    }


def find(doc, oid):
    for o in doc["objects"]:
        if o["id"] == oid:
            return o
    raise KeyError(oid)


def perturbed():
    doc = hall()
    p = find(doc, "pedestal")
    p["position"][0] += 0.18
    p["rotation"][2] = 7.0
    find(doc, "pillar_L3")["position"][1] = 9.12
    find(doc, "lamp_hero_R")["position"][2] += 0.04
    find(doc, "bench_L2")["rotation"][2] = 3.0
    find(doc, "arch")["position"][0] = -0.06
    find(doc, "bench_R1")["position"][1] = 4.57
    return doc


def by_rule(findings):
    out = {}
    for f in findings:
        out.setdefault(f["rule"], []).append(f)
    return out


class CleanLayout(unittest.TestCase):
    def test_clean_hall_has_no_findings(self):
        _sc, findings, advice = la.run(hall())
        self.assertEqual(findings, [])
        self.assertEqual([a for a in advice if a["rule"] != "intentional_asymmetry"], [])


class Perturbations(unittest.TestCase):
    def setUp(self):
        self.sc, self.findings, self.advice = la.run(perturbed())
        self.rules = by_rule(self.findings)

    def test_hero_off_axis_and_rotated(self):
        off = [f for f in self.rules["off_axis"] if f["object"] == "pedestal"]
        self.assertEqual(len(off), 1)
        self.assertAlmostEqual(off[0]["delta"]["lateral_cm"], -18.0, places=4)
        rot = self.rules["not_square_to_axis"]
        self.assertEqual([f["object"] for f in rot], ["pedestal"])
        self.assertAlmostEqual(rot[0]["delta"]["yaw_deg"], -7.0, places=4)

    def test_axis_object_off_axis(self):
        off = [f for f in self.rules["off_axis"] if f["object"] == "arch"]
        self.assertAlmostEqual(off[0]["delta"]["lateral_cm"], 6.0, places=4)

    def test_uneven_spacing_moves_only_the_bad_pillar(self):
        sp = self.rules["uneven_spacing"]
        self.assertEqual([f["object"] for f in sp], ["pillar_L3"])
        self.assertAlmostEqual(sp[0]["delta"]["forward_cm"], -12.0, places=4)

    def test_lamp_height(self):
        h = self.rules["height_mismatch"]
        self.assertEqual([f["object"] for f in h], ["lamp_hero_R"])
        self.assertAlmostEqual(h[0]["delta"]["up_cm"], -4.0, places=4)

    def test_bench_pair_mismatch(self):
        mm = dict((f["object"], f) for f in self.rules["mirror_mismatch"])
        self.assertIn("bench_R1", mm)
        self.assertAlmostEqual(mm["bench_R1"]["delta"]["forward_cm"], -7.0, places=4)
        self.assertIn("bench_L2", mm)
        self.assertAlmostEqual(mm["bench_L2"]["delta"]["yaw_deg"], -3.0, places=4)

    def test_nothing_else_flagged(self):
        flagged = set(f["object"] for f in self.findings)
        self.assertEqual(flagged, {"pedestal", "arch", "pillar_L3", "lamp_hero_R",
                                   "bench_L2", "bench_R1"})

    def test_fix_restores_design(self):
        fixed = la.fixed_document(self.sc)
        clean = hall()
        for o in clean["objects"]:
            f = find(fixed, o["id"])
            for k in range(3):
                self.assertAlmostEqual(f["position"][k], o["position"][k], places=5,
                                       msg=o["id"])
                self.assertAlmostEqual(la.wrap180(f["rotation"][k] - o["rotation"][k]),
                                       0.0, places=5, msg=o["id"])


class Idempotence(unittest.TestCase):
    def test_audit_of_fix_is_clean(self):
        sc, _f, _a = la.run(perturbed())
        fixed = la.fixed_document(sc)
        _sc2, findings2, _a2 = la.run(fixed)
        self.assertEqual(findings2, [])

    def test_fix_of_fix_is_unchanged(self):
        sc, _f, _a = la.run(perturbed())
        once = la.fixed_document(sc)
        sc2, _f2, _a2 = la.run(once)
        twice = la.fixed_document(sc2)
        for a, b in zip(once["objects"], twice["objects"]):
            self.assertEqual(a["position"], b["position"])
            self.assertEqual(a["rotation"], b["rotation"])


class Rules(unittest.TestCase):
    def base(self):
        return {"format": la.FORMAT, "frame": "blender",
                "layout": {"origin": [0, 0, 0], "forward": [0, 1, 0]},
                "objects": []}

    def test_off_grid(self):
        doc = self.base()
        doc["objects"].append(obj("crate", (1.13, 2.0, 0)))
        _sc, findings, _a = la.run(doc)
        self.assertEqual([f["rule"] for f in findings], ["off_grid"])
        self.assertAlmostEqual(findings[0]["delta"]["lateral_cm"], 12.0, places=4)

    def test_rotation_snap(self):
        doc = self.base()
        doc["objects"].append(obj("crate", (1.0, 2.0, 0), yaw=47.0))
        _sc, findings, _a = la.run(doc)
        self.assertEqual([f["rule"] for f in findings], ["rotation_not_snapped"])
        self.assertAlmostEqual(findings[0]["delta"]["yaw_deg"], -2.0, places=4)

    def test_within_tolerance_is_quiet(self):
        doc = self.base()
        doc["objects"].append(obj("hero", (0.006, 2.0, 0), yaw=0.3,
                                  tags={"role": "hero"}))
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])

    def test_free_and_asymmetric_are_skipped(self):
        doc = self.base()
        doc["objects"].append(obj("rubble", (1.13, 2.07, 0), yaw=33.0,
                                  tags={"free": True}))
        doc["objects"].append(obj("statue", (0.4, 5.0, 0),
                                  tags={"role": "hero", "asymmetric": "leans toward the window",
                                        "grid": False}))
        _sc, findings, advice = la.run(doc)
        self.assertEqual(findings, [])
        self.assertIn("intentional_asymmetry", [a["rule"] for a in advice])

    def test_row_out_of_line(self):
        doc = self.base()
        for i, y in enumerate((2, 4, 6)):
            doc["objects"].append(obj("col%d" % i, (2.0 if i != 1 else 2.05, y, 0),
                                      tags={"row": "r"}))
        _sc, findings, _a = la.run(doc)
        self.assertEqual([(f["rule"], f["object"]) for f in findings],
                         [("row_misaligned", "col1")])
        self.assertAlmostEqual(findings[0]["delta"]["lateral_cm"], -5.0, places=4)

    def test_spacing_within_two_percent_is_quiet(self):
        doc = self.base()
        doc["layout"]["grid"] = 0
        for i, y in enumerate((0, 3.0, 6.05, 9.0)):  # worst gap 1.7 %
            doc["objects"].append(obj("p%d" % i, (2.0, y, 0), tags={"row": "r"}))
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])

    def test_row_gap_off_grid_is_advised(self):
        doc = self.base()
        for i, y in enumerate((0.0, 2.9, 5.8)):
            doc["objects"].append(obj("p%d" % i, (2.0, y, 0), tags={"row": "r"}))
        _sc, findings, advice = la.run(doc)
        self.assertEqual(findings, [])
        self.assertIn("row_gap_off_grid", [a["rule"] for a in advice])

    def test_grid_zero_disables_snapping(self):
        doc = self.base()
        doc["objects"].append(obj("lamp", (1.13, 2.07, 0), tags={"grid": 0}))
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])

    def test_pair_mirror_yaw(self):
        doc = self.base()
        doc["objects"].append(obj("chairL", (-1.0, 3.0, 0), yaw=-90, tags={"pair": "c"}))
        doc["objects"].append(obj("chairR", (1.0, 3.0, 0), yaw=90, tags={"pair": "c"}))
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])
        doc["objects"][1]["rotation"][2] = -90
        _sc, findings, _a = la.run(doc)
        # Equal standing: the first object in the file is the reference.
        self.assertEqual([(f["rule"], f["object"]) for f in findings],
                         [("mirror_mismatch", "chairR")])
        self.assertAlmostEqual(findings[0]["delta"]["yaw_deg"], 180.0, places=4)

    def test_hero_out_of_view(self):
        doc = self.base()
        doc["arrival"] = {"position": [0, 0, 1.6], "forward": [1, 1, 0]}
        doc["objects"].append(obj("hero", (0, 5.0, 0), tags={"role": "hero"}))
        _sc, _f, advice = la.run(doc)
        adv = [a for a in advice if a["rule"] == "hero_out_of_view"]
        self.assertEqual(len(adv), 1)
        self.assertIn("45.0 deg", adv[0]["message"])

    def test_interact_height(self):
        doc = self.base()
        doc["objects"].append(obj("console", (0, 5.0, 0), size=(1, 1, 0.5),
                                  tags={"role": "hero", "interact": True}))
        _sc, _f, advice = la.run(doc)
        self.assertIn("interact_height", [a["rule"] for a in advice])

    def test_duplicate_ids_rejected(self):
        doc = self.base()
        doc["objects"] = [obj("a", (0, 1, 0)), obj("a", (0, 2, 0))]
        with self.assertRaises(ValueError):
            la.run(doc)


class Frames(unittest.TestCase):
    def test_unity_frame_hand_computed(self):
        # Unity: Y up, floor is x/z, forward +z. Hero 18 cm to the right (+x).
        doc = {"format": la.FORMAT, "frame": "unity",
               "layout": {"origin": [0, 0, 0], "forward": [0, 0, 1]},
               "objects": [obj("hero", (0.18, 0.0, 10.0), yaw=7.0,
                               tags={"role": "hero"}, frame="unity")]}
        sc, findings, _a = la.run(doc)
        fixed = la.fixed_document(sc)["objects"][0]
        self.assertEqual(fixed["position"], [0.0, 0.0, 10.0])
        self.assertEqual(fixed["rotation"], [0.0, 0.0, 0.0])
        self.assertEqual(sorted(f["rule"] for f in findings),
                         ["not_square_to_axis", "off_axis"])

    def test_godot_frame_forward_is_minus_z(self):
        doc = {"format": la.FORMAT, "frame": "godot",
               "layout": {"origin": [0, 0, 0]},
               "objects": [obj("hero", (0.0, 0.0, -10.0), yaw=0.0,
                               tags={"role": "hero"}, frame="godot")]}
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])

    def test_rotated_axis(self):
        # Axis turned 30 deg in Blender; a pair placed in the axis frame.
        phi = math.radians(30)
        fwd = [-math.sin(phi), math.cos(phi), 0]
        right = [fwd[1], -fwd[0], 0]

        def at(u, v):
            return (u * right[0] + v * fwd[0], u * right[1] + v * fwd[1], 0)

        doc = {"format": la.FORMAT, "frame": "blender",
               "layout": {"origin": [0, 0, 0], "forward": fwd},
               "objects": [obj("L", at(-1.5, 4), yaw=30, tags={"pair": "p"}),
                           obj("R", at(1.5, 4), yaw=30, tags={"pair": "p"})]}
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])
        doc["objects"][1]["position"] = list(at(1.6, 4))
        sc, findings, _a = la.run(doc)
        self.assertEqual([f["rule"] for f in findings], ["mirror_mismatch"])
        self.assertAlmostEqual(findings[0]["delta"]["lateral_cm"], -10.0, places=4)


def ring_doc(n=8, radius=4.0, phase=22.5, marker=True, facing=None, frame="blender",
             centre=(0.0, 0.0)):
    """n objects on a ring around centre, each turned to face it."""
    cu, cv = centre
    objs = []
    if marker:
        tags = {"role": "ring", "ring": "r", "ring_radius": radius, "ring_count": n}
        if facing is not None:
            tags["ring_facing"] = facing
        objs.append(obj("centre", world(cu, cv, frame), tags=tags, size=(0, 0, 0),
                        frame=frame))
    for k in range(n):
        a = math.radians(phase + k * 360.0 / n)
        u, v = cu + radius * math.sin(a), cv + radius * math.cos(a)
        # heading from the member toward the centre, in this frame's convention
        yaw = la.FRAMES[frame]["heading"](*_world_dir(cu - u, cv - v, frame))
        objs.append(obj("p%d" % (k + 1), world(u, v, frame), yaw=yaw, tags={"ring": "r"},
                        frame=frame))
    fwd = [0, 1, 0] if frame == "blender" else [0, 0, 1]
    return {"format": la.FORMAT, "frame": frame,
            "layout": {"origin": [0, 0, 0], "forward": fwd}, "objects": objs}


def world(u, v, frame):
    """Axis-frame (u, v) to a world position for an axis along +y (Blender) or +z."""
    return (u, v, 0.0) if frame == "blender" else (u, 0.0, v)


def _world_dir(du, dv, frame):
    return (du, dv)  # both frames here have u along world x and v along the axis


def set_ring(doc, oid, angle, radius=4.0):
    o = find(doc, oid)
    a = math.radians(angle)
    pos = world(radius * math.sin(a), radius * math.cos(a), doc["frame"])
    o["position"] = list(pos)


class Rings(unittest.TestCase):
    def test_clean_ring_has_no_findings(self):
        # 22.5 deg phase: positions are off the grid and yaws off the 15 deg
        # step, and ring members are exempt from both.
        for frame in ("blender", "unity"):
            _sc, findings, advice = la.run(ring_doc(frame=frame))
            self.assertEqual(findings, [], frame)
            self.assertEqual(advice, [], frame)

    def test_uneven_angular_spacing(self):
        doc = ring_doc()
        set_ring(doc, "p2", 74.5)  # slot is 67.5: gaps 52 and 38 deg
        _sc, findings, _a = la.run(doc)
        sp = [f for f in findings if f["rule"] == "ring_uneven_spacing"]
        self.assertEqual([f["object"] for f in sp], ["p2"])
        self.assertIn("52.0, 38.0", sp[0]["message"])
        d = sp[0]["delta"]
        self.assertAlmostEqual(math.hypot(d["lateral_cm"], d["forward_cm"]),
                               2 * 400 * math.sin(math.radians(3.5)), places=3)
        # its yaw was left at the slot's value, so back in the slot it faces
        # the centre again and nothing else is reported
        self.assertEqual(len(findings), 1)

    def test_off_radius(self):
        doc = ring_doc()
        set_ring(doc, "p5", 202.5, radius=4.3)
        _sc, findings, _a = la.run(doc)
        self.assertEqual([(f["rule"], f["object"]) for f in findings],
                         [("ring_off_radius", "p5")])
        d = findings[0]["delta"]
        self.assertAlmostEqual(math.hypot(d["lateral_cm"], d["forward_cm"]), 30.0, places=4)
        self.assertGreater(d["forward_cm"], 0)  # p5 is south of the centre; moves in

    def test_not_facing_centre(self):
        for frame in ("blender", "unity"):
            doc = ring_doc(frame=frame)
            yi = la.FRAMES[frame]["yaw"]
            find(doc, "p7")["rotation"][yi] += 20.0
            _sc, findings, _a = la.run(doc)
            self.assertEqual([(f["rule"], f["object"]) for f in findings],
                             [("ring_not_facing_centre", "p7")], frame)
            self.assertAlmostEqual(findings[0]["delta"]["yaw_deg"], -20.0, places=4)

    def test_height(self):
        doc = ring_doc()
        find(doc, "p4")["position"][2] = 0.1
        _sc, findings, _a = la.run(doc)
        self.assertEqual([(f["rule"], f["object"]) for f in findings],
                         [("height_mismatch", "p4")])
        self.assertAlmostEqual(findings[0]["delta"]["up_cm"], -10.0, places=4)

    def test_member_across_the_wrap(self):
        # phase 0: p1 sits at 0 deg; move it to 357 deg (just left of the axis)
        doc = ring_doc(n=6, phase=0.0)
        set_ring(doc, "p1", -3.0)
        sc, findings, _a = la.run(doc)
        self.assertEqual(sorted(set(f["object"] for f in findings)), ["p1"])
        fixed = la.fixed_document(sc)
        self.assertAlmostEqual(find(fixed, "p1")["position"][0], 0.0, places=5)
        self.assertAlmostEqual(find(fixed, "p1")["position"][1], 4.0, places=5)

    def test_facing_out_and_none(self):
        doc = ring_doc(facing="out")
        _sc, findings, _a = la.run(doc)
        self.assertEqual(len([f for f in findings if f["rule"] == "ring_not_facing_centre"]), 8)
        doc = ring_doc(facing="none")
        find(doc, "p3")["rotation"][2] += 33.0
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])

    def test_centre_without_marker_is_the_mean(self):
        doc = ring_doc(marker=False, centre=(1.0, 6.0))
        _sc, findings, _a = la.run(doc)
        self.assertEqual(findings, [])
        set_ring(doc, "p3", 0)  # breaks the ring; the audit must still run
        la.run(doc)

    def test_count_advice(self):
        doc = ring_doc()
        doc["objects"] = [o for o in doc["objects"] if o["id"] != "p8"]
        _sc, _f, advice = la.run(doc)
        self.assertIn("ring_count", [a["rule"] for a in advice])

    def test_fix_is_clean_and_stable(self):
        doc = ring_doc()
        set_ring(doc, "p2", 74.5)
        set_ring(doc, "p5", 202.5, radius=4.3)
        find(doc, "p7")["rotation"][2] += 20.0
        sc, _f, _a = la.run(doc)
        once = la.fixed_document(sc)
        clean = ring_doc()
        for o in clean["objects"]:
            f = find(once, o["id"])
            for k in range(3):
                self.assertAlmostEqual(f["position"][k], o["position"][k], places=5)
                self.assertAlmostEqual(la.wrap180(f["rotation"][k] - o["rotation"][k]), 0,
                                       places=5)
        sc2, findings2, _a2 = la.run(once)
        self.assertEqual(findings2, [])


PROOF = os.path.join(HERE, "..", "tools", "proof")
sys.path.insert(0, PROOF)
import lab_scene  # noqa: E402
import ring_scene  # noqa: E402


class ProofScenes(unittest.TestCase):
    """The lab and ring proof scenes: every planted error is found with its
    exact delta, nothing else is flagged, and the fix restores the design."""

    def check(self, doc, module):
        sc, findings, advice = la.run(doc)
        got = sorted((f["rule"], f["object"]) for f in findings)
        want = sorted((r, o) for r, o, _d in module.EXPECTED)
        self.assertEqual(got, want)
        for rule, oid, delta in module.EXPECTED:
            if delta is None:
                continue
            f = [x for x in findings if x["rule"] == rule and x["object"] == oid][0]
            d = f["delta"]
            for key, val in zip(("lateral_cm", "forward_cm", "up_cm", "yaw_deg"), delta):
                self.assertAlmostEqual(d[key], val, places=2, msg="%s %s %s" % (rule, oid, key))
        self.assertEqual([a for a in advice if a["rule"] != "intentional_asymmetry"], [])
        planted = set(p[0] for p in module.PERTURBATIONS)
        self.assertEqual(planted, set(f["object"] for f in findings))
        return sc

    def check_fix(self, sc, design):
        fixed = la.fixed_document(sc)
        for o in design["objects"]:
            f = find(fixed, o["id"])
            for k in range(3):
                self.assertAlmostEqual(f["position"][k], o["position"][k], places=4,
                                       msg=o["id"])
                self.assertAlmostEqual(la.wrap180(f["rotation"][k] - o["rotation"][k]), 0.0,
                                       places=3, msg=o["id"])
        _sc, findings, _a = la.run(fixed)
        self.assertEqual(findings, [])

    def test_lab(self):
        self.assertEqual(la.run(lab_scene.document("design"))[1], [])
        sc = self.check(lab_scene.document("before"), lab_scene)
        self.check_fix(sc, lab_scene.document("design"))

    def test_ring(self):
        self.assertEqual(la.run(ring_scene.document("design"))[1], [])
        sc = self.check(ring_scene.document("before"), ring_scene)
        self.check_fix(sc, ring_scene.document("design"))

    def test_committed_blender_exports(self):
        # the scene_before.json files in docs/proof come from the Blender
        # adapter, with measured bounds; they must give the same findings
        for name, module in (("lab", lab_scene), ("ring", ring_scene)):
            path = os.path.join(HERE, "..", "docs", "proof", name, "scene_before.json")
            if not os.path.exists(path):
                continue
            with open(path) as fh:
                self.check(json.load(fh), module)


class Cli(unittest.TestCase):
    def test_cli_writes_reports_and_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene = os.path.join(tmp, "scene.json")
            with open(scene, "w") as fh:
                json.dump(perturbed(), fh)
            out = os.path.join(tmp, "audit")
            fixed = os.path.join(tmp, "fixed.json")
            script = os.path.join(SCRIPTS, "layout_audit.py")
            r = subprocess.run([sys.executable, script, scene, "--out", out, "--svg",
                                "--fix", fixed, "--strict"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(r.returncode, 2, r.stderr)
            for name in ("report.md", "report.json", "layout.svg"):
                self.assertTrue(os.path.exists(os.path.join(out, name)), name)
            with open(os.path.join(out, "layout.svg")) as fh:
                self.assertTrue(fh.read().startswith("<svg"))
            r2 = subprocess.run([sys.executable, script, fixed, "--strict", "--quiet"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(r2.returncode, 0, r2.stderr)


if __name__ == "__main__":
    unittest.main()
