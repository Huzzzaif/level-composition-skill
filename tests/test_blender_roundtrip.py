import sys
sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder
"""Round trip through the Blender adapter in headless Blender.

Skipped unless Blender is found: set BLENDER=/path/to/blender or put
`blender` on PATH. Builds each proof scene (temple hall, science lab, ring
chamber) with its perturbations, exports it, fixes it with layout_audit.py,
applies the fix in Blender, exports again and checks that the result matches
the intended design.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ADAPTER = os.path.join(ROOT, "skills", "level-composition", "adapters", "blender",
                       "level_composition_blender.py")
AUDIT = os.path.join(ROOT, "skills", "level-composition", "scripts", "layout_audit.py")
PROOF = os.path.join(ROOT, "tools", "proof")
SCENES = {
    "hall": [os.path.join(PROOF, "build_demo.py"), "--"],
    "lab": [os.path.join(PROOF, "build_scene.py"), "--", "--scene", "lab"],
    "ring": [os.path.join(PROOF, "build_scene.py"), "--", "--scene", "ring"],
}


def find_blender():
    cand = os.environ.get("BLENDER") or shutil.which("blender")
    mac = "/Applications/Blender.app/Contents/MacOS/Blender"
    if not cand and os.path.exists(mac):
        cand = mac
    return cand


BLENDER = find_blender()


@unittest.skipUnless(BLENDER, "Blender not found")
class BlenderRoundTrip(unittest.TestCase):
    def blender(self, *args):
        env = dict(os.environ)
        env.pop("LC_TEXTURES", None)  # plain colours are enough here
        r = subprocess.run([BLENDER, "-b", "--factory-startup"] + list(args),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        self.assertEqual(r.returncode, 0, r.stdout.decode()[-2000:])
        self.assertNotIn(b"Traceback", r.stdout, r.stdout.decode()[-2000:])
        return r.stdout.decode()

    def test_round_trip_hall(self):
        self.round_trip("hall")

    def test_round_trip_lab(self):
        self.round_trip("lab")

    def test_round_trip_ring(self):
        self.round_trip("ring")

    def round_trip(self, scene):
        build = SCENES[scene]
        with tempfile.TemporaryDirectory() as tmp:
            j = lambda name: os.path.join(tmp, name)  # noqa: E731
            for v in ("design", "before"):
                self.blender("--python", *build, "--variant", v, "--out", j(v + ".blend"))
                self.blender(j(v + ".blend"), "--python", ADAPTER, "--", "export", j(v + ".json"))
            r = subprocess.run([sys.executable, AUDIT, j("before.json"), "--fix",
                                j("fixed.json"), "--quiet", "--strict"])
            self.assertEqual(r.returncode, 2)  # findings expected
            self.blender(j("before.blend"), "--python", ADAPTER, "--", "apply",
                         j("fixed.json"), "--save-as", j("after.blend"))
            self.blender(j("after.blend"), "--python", ADAPTER, "--", "export", j("after.json"))
            r = subprocess.run([sys.executable, AUDIT, j("after.json"), "--quiet", "--strict"])
            self.assertEqual(r.returncode, 0)
            with open(j("design.json")) as fh:
                design = dict((o["id"], o) for o in json.load(fh)["objects"])
            with open(j("after.json")) as fh:
                after = dict((o["id"], o) for o in json.load(fh)["objects"])
            self.assertEqual(set(design), set(after))
            for oid, d in design.items():
                for k in range(3):
                    self.assertAlmostEqual(after[oid]["position"][k], d["position"][k],
                                           places=4, msg=oid)
                    diff = (after[oid]["rotation"][k] - d["rotation"][k] + 180) % 360 - 180
                    self.assertAlmostEqual(diff, 0.0, places=3, msg=oid)


if __name__ == "__main__":
    unittest.main()
