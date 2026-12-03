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
