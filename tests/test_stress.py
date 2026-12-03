import sys
sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder
"""Tests for floors, sub-axes, supports, ring phase and the stress-test scene.

Run from the repo root:  python3 -m unittest discover -s tests -v
"""

import copy
import json
import math
import os
import random
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "level-composition", "scripts"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "proof"))

import layout_audit as la  # noqa: E402
import stress_scene as ss  # noqa: E402


def front(yaw):
    a = math.radians(yaw)
    return (-math.sin(a), math.cos(a))


class Doc(object):
    """Build a Blender-frame scene in axis-frame values, with a turned axis.

    add() takes (u, v, h, yaw) in the frame of the object's host, like the
    audit holds them, and writes world transforms.
    """

    def __init__(self, heading=30.0, origin=(6.0, -3.0, 0.0)):
        self.heading, self.origin = heading, origin
        self.objs, self.local = [], {}

    def main(self, name):
        u, v, h, yaw, host, rel, top = self.local[name]
        if host is None:
            return (u, v, h, yaw)
        hu, hv, hh, hy = self.main(host)
        if rel == "on":
            hh += self.local[host][6]
        fu, fv = front(hy)
        return (hu + u * fv + v * fu, hv - u * fu + v * fv, hh + h, hy + yaw)

    def add(self, name, u, v, h=0.0, yaw=0.0, size=(0.5, 0.5, 1.0), host=None, rel=None,
            **tags):
        if host is not None:
            tags["on" if rel == "on" else "subaxis"] = host
        self.local[name] = (u, v, h, yaw, host, rel, tags.get("top", 0.0))
        self.objs.append((name, size, tags))

    def doc(self):
        fu0, fv0 = front(self.heading)
        ru0, rv0 = fv0, -fu0
        objects = []
        for name, size, tags in self.objs:
            u, v, h, yaw = self.main(name)
            x = self.origin[0] + u * ru0 + v * fu0
            y = self.origin[1] + u * rv0 + v * fv0
            z = self.origin[2] + h
            objects.append({"id": name, "name": name, "position": [x, y, z],
                            "rotation": [0.0, 0.0, yaw + self.heading], "scale": [1, 1, 1],
                            "bounds": {"min": [x - size[0] / 2, y - size[1] / 2, z],
                                       "max": [x + size[0] / 2, y + size[1] / 2, z + size[2]]},
                            "tags": dict(tags)})
        return {"format": la.FORMAT, "frame": "blender",
                "layout": {"origin": list(self.origin), "forward": [fu0, fv0, 0.0],
                           "grid": 0.25, "rotation_step": 15},
                "objects": objects}


def rules(findings):
    return sorted((f["rule"], f["object"]) for f in findings)


def get(findings, rule, oid):
    hits = [f for f in findings if f["rule"] == rule and f["object"] == oid]
    assert len(hits) == 1, (rule, oid, rules(findings))
    return hits[0]


def same_positions(test, doc_a, doc_b, places=5, skip=()):
    a = dict((o["id"], o) for o in doc_a["objects"])
    for o in doc_b["objects"]:
        if o["id"] in skip:
            continue
        for k in range(3):
            test.assertAlmostEqual(a[o["id"]]["position"][k], o["position"][k], places=places,
                                   msg=o["id"])
            test.assertAlmostEqual(la.wrap180(a[o["id"]]["rotation"][k] - o["rotation"][k]),
                                   0.0, places=places - 1, msg=o["id"])


def floors_doc(mezz_h=4.0, **changes):
    d = Doc()
    d.add("Floor_Ground", 0, 0, 0.0, role="floor", floor="ground")
    d.add("Floor_Mezz", 0, 0, mezz_h, role="floor", floor="mezz")
    d.add("Bench", 2, 3, changes.get("bench_h", 0.0), floor="ground")
    d.add("Scope", -2, 3, changes.get("scope_h", 4.0), floor=changes.get("scope_floor", "mezz"))
    return d


class Floors(unittest.TestCase):
    def test_on_its_floor_is_quiet(self):
        self.assertEqual(la.run(floors_doc().doc())[1], [])

    def test_floating_and_sunk(self):
        _sc, f, _a = la.run(floors_doc(bench_h=0.05, scope_h=3.97).doc())
        self.assertEqual(rules(f), [("off_floor", "Bench"), ("off_floor", "Scope")])
        self.assertAlmostEqual(get(f, "off_floor", "Bench")["delta"]["up_cm"], -5.0, places=4)
        self.assertAlmostEqual(get(f, "off_floor", "Scope")["delta"]["up_cm"], 3.0, places=4)
        self.assertIn("sunk 3.0 cm", get(f, "off_floor", "Scope")["message"])

    def test_upper_floor_is_not_floating(self):
        # 4 m above the ground is only "floating" if the floor levels are ignored
        self.assertEqual(la.run(floors_doc().doc())[1], [])
        _sc, f, _a = la.run(floors_doc(scope_floor="ground").doc())
        self.assertEqual(rules(f), [("off_floor", "Scope")])
        self.assertAlmostEqual(f[0]["delta"]["up_cm"], -400.0, places=4)

    def test_below_tolerance_is_quiet(self):
        self.assertEqual(la.run(floors_doc(bench_h=0.006, scope_h=3.994).doc())[1], [])

    def test_bottom_comes_from_bounds(self):
        # pivot in the middle of a 1 m box: the bounds bottom is what rests
        doc = floors_doc().doc()
        b = [o for o in doc["objects"] if o["id"] == "Bench"][0]
        b["position"][2] = 0.5
        self.assertEqual(la.run(doc)[1], [])
        b["bounds"]["min"][2] = 0.05
        _sc, f, _a = la.run(doc)
        self.assertAlmostEqual(get(f, "off_floor", "Bench")["delta"]["up_cm"], -5.0, places=4)

    def test_layout_floors_and_unknown_floor(self):
        d = Doc()
        d.add("Crate", 0, 2, 1.5, floor="loft")
        d.add("Box", 0, 4, 0.0, floor="cellar")
        doc = d.doc()
        doc["layout"]["floors"] = {"loft": 1.5}
        _sc, f, a = la.run(doc)
        self.assertEqual(f, [])
        self.assertEqual([x["rule"] for x in a], ["unknown_floor"])


def wings_doc(drift=None, member_drift=None):
    """Two mirrored wings on sub-axes at +-60 deg off a turned main axis."""
    d = Doc()
    for side, s in (("L", -1), ("R", 1)):
        w = "Wing_" + side
        d.add(w, 10.5 * s, 32.0, 0.0, -60.0 * s, role="subaxis", pair="wings")
        for j, cu in enumerate((-2.0, 0.0, 2.0)):
            for i, cv in enumerate((3.0, 5.5, 8.0)):
                cid = "Case_%s_%d%d" % (side, j, i)
                tags = dict(row="c%d" % j, top=0.9)
                if cu == 0:
                    tags["role"] = "axis"
                else:
                    tags["pair"] = "r%d" % i
                d.add(cid, cu, cv, 0.0, 0.0, host=w, rel="subaxis", **tags)
                d.add("Item_%s_%d%d" % (side, j, i), 0, 0, 0, 0, host=cid, rel="on",
                      align=True)
    if drift is not None:
        shift_u, turn, pivot_v = drift
        u, v, h, yaw, host, rel, top = d.local["Wing_R"]
        fu, fv = front(yaw)
        pu, pv = u + pivot_v * fu, v + pivot_v * fv
        t = math.radians(turn)
        nu = pu + (u - pu) * math.cos(t) - (v - pv) * math.sin(t) + shift_u
        nv = pv + (u - pu) * math.sin(t) + (v - pv) * math.cos(t)
        d.local["Wing_R"] = (nu, nv, h, yaw + turn, host, rel, top)
    if member_drift is not None:
        # every member moved, the sub-axis marker left where it was
        du, dv = member_drift
        for name, val in list(d.local.items()):
            if val[4] == "Wing_R":
                d.local[name] = (val[0] + du, val[1] + dv) + val[2:]
    return d


class SubAxes(unittest.TestCase):
    def test_clean_wings_are_quiet(self):
        _sc, f, a = la.run(wings_doc().doc())
        self.assertEqual(f, [])
        self.assertEqual(a, [])

    def test_member_off_its_sub_axis(self):
        d = wings_doc()
        u, v, h, yaw, host, rel, top = d.local["Case_L_11"]
        d.local["Case_L_11"] = (0.2, v, h, yaw, host, rel, top)
        _sc, f, _a = la.run(d.doc())
        self.assertEqual(rules(f), [("off_axis", "Case_L_11")])
        x = f[0]
        self.assertAlmostEqual(x["delta"]["lateral_cm"], -20.0, places=4)  # in the wing's frame
        self.assertIn("sub-axis of Wing_L", x["message"])
        self.assertEqual(x["carried"], ["Item_L_11"])

    def test_rotation_snaps_relative_to_the_sub_axis(self):
        d = wings_doc()
        d.add("Bench", 0, 1.5, 0.0, 7.0, host="Wing_L", rel="subaxis")
        _sc, f, _a = la.run(d.doc())
        self.assertEqual(rules(f), [("rotation_not_snapped", "Bench")])
        self.assertAlmostEqual(f[0]["delta"]["yaw_deg"], -7.0, places=4)

    def test_group_drift_moves_as_one_unit(self):
        design = wings_doc().doc()
        _sc0, _f0, _a0 = la.run(design)
        sc, f, _a = la.run(wings_doc(drift=(0.4, 3.0, 5.5)).doc())
        self.assertEqual(rules(f), [("mirror_mismatch", "Wing_R")])
        self.assertAlmostEqual(f[0]["delta"]["yaw_deg"], -3.0, places=4)
        self.assertEqual(len(f[0]["carried"]), 18)  # 9 cases and 9 items
        fixed = la.fixed_document(sc)
        same_positions(self, fixed, design)
        self.assertEqual(la.run(fixed)[1], [])

    def test_member_drift_without_the_marker_is_not_undone(self):
        # Known limit: when the members move but the sub-axis marker stays,
        # the members are fixed one rule at a time in the marker's frame. A
        # shift of more than half a grid cell then lands on the wrong cell.
        design = wings_doc().doc()
        sc, f, _a = la.run(wings_doc(member_drift=(0.0, 0.4)).doc())
        self.assertGreater(len(f), 1)
        fixed = la.fixed_document(sc)
        moved = [o["id"] for o, p in zip(fixed["objects"], design["objects"])
                 if math.dist(o["position"], p["position"]) > 0.01]
        self.assertTrue(moved)

    def test_subaxis_must_name_a_subaxis_marker(self):
        d = wings_doc()
        d.add("Stray", 0, 1, host="Case_L_00", rel="subaxis")
        with self.assertRaises(ValueError):
            la.run(d.doc())

    def test_host_loop_is_rejected(self):
        d = Doc()
        d.add("A", 0, 1, top=1.0)
        d.add("B", 0, 2, top=1.0)
        doc = d.doc()
        doc["objects"][0]["tags"]["on"] = "B"
        doc["objects"][1]["tags"]["on"] = "A"
        with self.assertRaises(ValueError):
            la.run(doc)

    def test_unknown_host_is_rejected(self):
        d = Doc()
        d.add("A", 0, 1)
        doc = d.doc()
        doc["objects"][0]["tags"]["on"] = "Nobody"
        with self.assertRaises(ValueError):
            la.run(doc)


def table_doc(**item):
    d = Doc()
    d.add("Table", 0, 3, 0.0, 0.0, size=(1.2, 0.8, 0.9), top=0.9)
    d.add("Vase", item.get("u", 0.2), item.get("v", 0.1), item.get("h", 0.0),
          item.get("yaw", 0.0), size=(0.2, 0.2, 0.3), host="Table", rel="on",
          align=item.get("align", True))
    return d


def convert(doc, frame):
    """The same scene written in the Unity or Godot frame.

    Blender (x, y, z), yaw counter-clockwise -> Unity (x, z, y), yaw negated
    (left-handed, front +Z); Godot (x, z, -y), same yaw (front -Z)."""
    doc = copy.deepcopy(doc)

    def p(v):
        x, y, z = v
        return [x, z, y] if frame == "unity" else [x, z, -y]

    def yaw(r):
        return [0.0, -r[2] if frame == "unity" else r[2], 0.0]

    doc["frame"] = frame
    doc["layout"]["origin"] = p(doc["layout"]["origin"])
    doc["layout"]["forward"] = p(doc["layout"]["forward"])
    for o in doc["objects"]:
        o["position"] = p(o["position"])
        o["rotation"] = yaw(o["rotation"])
        lo, hi = p(o["bounds"]["min"]), p(o["bounds"]["max"])
        o["bounds"] = {"min": [min(lo[k], hi[k]) for k in range(3)],
                       "max": [max(lo[k], hi[k]) for k in range(3)]}
    return doc


class OtherFrames(unittest.TestCase):
    def test_group_drift_and_supports_in_unity_and_godot(self):
        before = wings_doc(drift=(0.4, 3.0, 5.5))
        u, v, h, yaw, host, rel, top = before.local["Item_L_10"]
        before.local["Item_L_10"] = (u, v, 0.05, 20.0, host, rel, top)
        for frame in ("unity", "godot"):
            sc, f, _a = la.run(convert(before.doc(), frame))
            self.assertEqual(rules(f), [("mirror_mismatch", "Wing_R"),
                                        ("off_support", "Item_L_10"),
                                        ("support_rotation", "Item_L_10")], frame)
            self.assertEqual(len(get(f, "mirror_mismatch", "Wing_R")["carried"]), 18)
            same_positions(self, la.fixed_document(sc), convert(wings_doc().doc(), frame))


class Supports(unittest.TestCase):
    def test_resting_is_quiet(self):
        self.assertEqual(la.run(table_doc().doc())[1], [])

    def test_floating_and_sunk(self):
        f = la.run(table_doc(h=0.08).doc())[1]
        self.assertEqual(rules(f), [("off_support", "Vase")])
        self.assertAlmostEqual(f[0]["delta"]["up_cm"], -8.0, places=4)
        f = la.run(table_doc(h=-0.03).doc())[1]
        self.assertAlmostEqual(f[0]["delta"]["up_cm"], 3.0, places=4)
        self.assertIn("sunk 3.0 cm", f[0]["message"])

    def test_below_tolerance_is_quiet(self):
        self.assertEqual(la.run(table_doc(h=0.006, yaw=0.4).doc())[1], [])

    def test_aligned_item_turned(self):
        f = la.run(table_doc(yaw=25.0).doc())[1]
        self.assertEqual(rules(f), [("support_rotation", "Vase")])
        self.assertAlmostEqual(f[0]["delta"]["yaw_deg"], -25.0, places=4)

    def test_unaligned_item_snaps_to_the_step(self):
        # without align: true, 25 deg is only off the 15 deg step, so it goes to 30
        f = la.run(table_doc(yaw=25.0, align=False).doc())[1]
        self.assertAlmostEqual(f[0]["delta"]["yaw_deg"], 5.0, places=4)

    def test_item_moves_with_its_support(self):
        d = table_doc()
        d.local["Table"] = (0.3, 3.0, 0.0, 8.0, None, None, 0.9)
        d.objs[0][2]["role"] = "axis"
        sc, f, _a = la.run(d.doc())
        self.assertEqual(rules(f), [("not_square_to_axis", "Table"), ("off_axis", "Table")])
        fixed = la.fixed_document(sc)
        same_positions(self, fixed, self._axis_design())  # the vase came along
        self.assertEqual(la.run(fixed)[1], [])

    def _axis_design(self):
        d = table_doc()
        d.objs[0][2]["role"] = "axis"
        return d.doc()

    def test_missing_top_is_advised(self):
        d = Doc()
        d.add("Shelf", 0, 3)
        d.add("Book", 0, 0, 0.0, host="Shelf", rel="on", align=True)
        _sc, f, a = la.run(d.doc())
        self.assertEqual(f, [])
        self.assertEqual([x["rule"] for x in a], ["support_top"])


def rings_doc(inner_turn=0.0, align=True, phase=None, inner_n=6):
    d = Doc()
    d.add("Centre_Outer", 0, 10, role="ring", ring="outer", ring_radius=4.5, ring_count=12)
    tags = dict(role="ring", ring="inner", ring_radius=2.5)
    if align:
        tags["ring_align"] = "outer"
    if phase is not None:
        tags["ring_phase"] = phase
    d.add("Centre_Inner", 0, 10, **tags)
    for k in range(12):
        a = k * 30.0
        d.add("O%d" % k, 4.5 * math.sin(math.radians(a)), 10 + 4.5 * math.cos(math.radians(a)),
              0.0, 180.0 - a, ring="outer")
    for k in range(inner_n):
        a = k * 360.0 / inner_n + inner_turn
        d.add("I%d" % k, 2.5 * math.sin(math.radians(a)), 10 + 2.5 * math.cos(math.radians(a)),
              0.0, 180.0 - a, ring="inner")
    return d


class RingPhase(unittest.TestCase):
    def test_aligned_rings_are_quiet(self):
        self.assertEqual(la.run(rings_doc().doc())[1], [])

    def test_inner_ring_turned_as_a_whole(self):
        sc, f, _a = la.run(rings_doc(inner_turn=8.0).doc())
        self.assertEqual(rules(f), [("ring_phase", "I%d" % k) for k in range(6)])
        for x in f:
            self.assertAlmostEqual(x["delta"]["yaw_deg"], 8.0, places=4)
        same_positions(self, la.fixed_document(sc), rings_doc().doc())

    def test_turn_across_the_seam(self):
        sc, f, _a = la.run(rings_doc(inner_turn=-8.0).doc())
        self.assertEqual(len(f), 6)
        same_positions(self, la.fixed_document(sc), rings_doc().doc())

    def test_without_alignment_an_even_ring_is_fine(self):
        # the ring is evenly spaced; only a declared alignment makes 8 deg wrong
        self.assertEqual(la.run(rings_doc(inner_turn=8.0, align=False).doc())[1], [])

    def test_declared_phase(self):
        f = la.run(rings_doc(inner_turn=0.0, align=False, phase=30.0).doc())[1]
        self.assertEqual(len(f), 6)
        self.assertAlmostEqual(abs(f[0]["delta"]["yaw_deg"]), 30.0, places=4)

    def test_step_that_cannot_align_is_advised(self):
        _sc, _f, a = la.run(rings_doc(inner_n=5).doc())
        self.assertIn("ring_align", [x["rule"] for x in a])


class IntentionalPairs(unittest.TestCase):
    def test_pair_with_an_intentional_member_is_left_alone(self):
        d = Doc()
        d.add("Statue_L", -3, 5, -0.15, -70.0, free=True, pair="statues",
              asymmetric="toppled for the story")
        d.add("Statue_R", 3, 5, 0.0, 90.0, pair="statues")
        sc, f, a = la.run(d.doc())
        self.assertEqual(f, [])
        self.assertEqual([x["rule"] for x in a], ["intentional_asymmetry"])
        self.assertEqual(la.suggested_transforms(sc), [])


class ExportNoise(unittest.TestCase):
    def test_float_noise_is_not_a_finding(self):
        # float32 transforms on a turned axis carry about 1e-6 m of noise
        rnd = random.Random(7)
        doc = ss.document("design")
        for o in doc["objects"]:
            o["position"] = [c + rnd.uniform(-3e-6, 3e-6) for c in o["position"]]
            o["rotation"][2] += rnd.uniform(-2e-5, 2e-5)
        sc, f, _a = la.run(doc)
        self.assertEqual(f, [])
        sc, f, _a = la.run(_noisy(ss.document("before"), rnd))
        self.assertEqual(rules(f), sorted((r, o) for r, o, _d in ss.EXPECTED))


def _noisy(doc, rnd):
    for o in doc["objects"]:
        o["position"] = [c + rnd.uniform(-3e-6, 3e-6) for c in o["position"]]
    return doc


class StressScene(unittest.TestCase):
    """The stress-test proof scene: every planted error over tolerance is
    found with its delta, nothing else is flagged, the planted errors under
    tolerance and the intentional objects are left alone, and the fix gives
    back the design apart from the under-tolerance errors."""

    def check(self, doc):
        sc, f, advice = la.run(doc)
        self.assertEqual(rules(f), sorted((r, o) for r, o, _d in ss.EXPECTED))
        for rule, oid, delta in ss.EXPECTED:
            if delta is None:
                continue
            d = get(f, rule, oid)["delta"]
            for key, val in zip(("lateral_cm", "forward_cm", "up_cm", "yaw_deg"), delta):
                self.assertAlmostEqual(d[key], val, places=2, msg="%s %s %s" % (rule, oid, key))
        self.assertEqual(sorted(a["object"] for a in advice
                                if a["rule"] == "intentional_asymmetry"),
                         sorted(ss.INTENTIONAL))
        self.assertEqual([a for a in advice if a["rule"] != "intentional_asymmetry"], [])
        below = set(p[0] for p in ss.BELOW_TOLERANCE)
        self.assertFalse(below & set(x["object"] for x in f))
        moved = set(t["object"] for t in la.suggested_transforms(sc))
        self.assertFalse(moved & (below | set(ss.INTENTIONAL)))
        return sc, f

    def test_design_is_clean(self):
        self.assertEqual(la.run(ss.document("design"))[1], [])
        self.assertEqual(la.run(ss.document("tolerated"))[1], [])

    def test_before(self):
        sc, f = self.check(ss.document("before"))
        self.assertEqual(len(ss.document("before")["objects"]), 157)
        self.assertEqual(len(f), 39)
        wing = get(f, "mirror_mismatch", "Wing_R")
        self.assertAlmostEqual(wing["delta"]["yaw_deg"], -3.0, places=4)
        self.assertEqual(len(wing["carried"]), 31)  # 12 cases, 12 items, 6 lamps, meteorite

    def test_fix_gives_back_the_design(self):
        sc, _f, _a = la.run(ss.document("before"))
        fixed = la.fixed_document(sc)
        same_positions(self, fixed, ss.document("tolerated"), places=4)
        below = set(p[0] for p in ss.BELOW_TOLERANCE)
        same_positions(self, fixed, ss.document("design"), places=4, skip=below)
        self.assertEqual(la.run(fixed)[1], [])
        sc2, _f2, _a2 = la.run(fixed)
        again = la.fixed_document(sc2)
        same_positions(self, again, fixed, places=5)

    def test_intentional_tags_do_work(self):
        # without its tags, each intentional object would be moved
        for oid in ss.INTENTIONAL:
            doc = ss.document("design")
            o = [x for x in doc["objects"] if x["id"] == oid][0]
            o["tags"].pop("asymmetric")
            o["tags"].pop("free", None)
            f = la.run(doc)[1]
            self.assertIn(oid, set(x["object"] for x in f), oid)

    def test_ignoring_floor_levels_would_flag_the_mezzanine(self):
        doc = ss.document("design")
        for o in doc["objects"]:
            if o["tags"].get("floor") and o["tags"].get("role") != "floor":
                o["tags"]["floor"] = "entry"
        f = la.run(doc)[1]
        flagged = set(x["object"] for x in f if x["rule"] == "off_floor")
        self.assertIn("Telescope_0", flagged)
        self.assertIn("Mezz_Bench_L_front", flagged)
        self.assertIn("Orrery", flagged)  # the sunken pit too

    def test_committed_blender_export(self):
        path = os.path.join(HERE, "..", "docs", "proof", "stress", "scene_before.json")
        if not os.path.exists(path):
            self.skipTest("stress proof not built")
        with open(path) as fh:
            self.check(json.load(fh))


if __name__ == "__main__":
    unittest.main()
