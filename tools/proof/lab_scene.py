"""Layout data for the science lab proof scene. No bpy: the Blender builder
(build_scene.py) and the unit tests both import it.

A 12 x 14 m classroom lab. The door is in the back wall at y = 0 and the
player arrives at (0, 0.5) looking along +y. Twelve student benches stand in
four columns and three rows with a 1.4 m centre aisle on the focal axis. Each
bench carries the same kit: a microscope on the left, a desk lamp on the
right, a stool behind. The teacher's demo table and the whiteboard sit on the
axis at the front. Windows run along the left wall, cabinets with posters
above them along the right wall.

Blender frame: x lateral (right), y forward, z up, yaw in degrees about z, an
object's front is its local +y. Positions are the bottom centre of each object.
"""

import math

GRID = 0.25
ROTATION_STEP = 15.0
ARRIVAL = (0.0, 0.5, 1.6)

COLS = (-3.75, -1.5, 1.5, 3.75)
ROWS = (3.0, 5.25, 7.5)
WALL_Y = (5.0, 7.5, 10.0, 12.5)
BENCH_TOP = 0.9

# Exact changes applied to the BEFORE scene. Units: metres and degrees.
# Each entry: (object, what, amount, note). "x", "y", "z" move along that
# world axis; "yaw" turns about z.
STATION = ("Bench_r1_c3", "Scope_r1_c3", "Lamp_r1_c3", "Stool_r1_c3")
PERTURBATIONS = [
    ("Demo_Table", "x", +0.30, "demo table 30 cm right of the axis"),
    ("Demo_Table", "yaw", +8.0, "demo table turned 8 deg"),
] + [
    (name, "x", -0.30, "front-right station (bench, microscope, lamp, stool) "
                       "30 cm left, into the centre aisle")
    for name in STATION
] + [
    ("Scope_r1_c2", "yaw", +20.0, "microscope at row 1, column 2 turned 20 deg"),
    ("Stool_r2_c2", "x", +0.30, "stool at row 2, column 2 30 cm right of its bench"),
    ("Scope_r2_c3", "z", +0.10, "microscope at row 2, column 3 floating 10 cm "
                                "above the bench top"),
    ("Window_L2", "z", +0.40, "second left window 40 cm higher than the others"),
    ("Poster_R2", "y", +0.45, "second right poster 45 cm forward, off its cabinet"),
]

# What the audit must report for the BEFORE scene: (rule, object, delta).
# Deltas are the fix, in cm and degrees (lateral, forward, up, yaw).
EXPECTED = [
    ("off_axis", "Demo_Table", (-30.0, 0, 0, 0)),
    ("not_square_to_axis", "Demo_Table", (0, 0, 0, -8.0)),
] + [
    ("row_misaligned", name, (30.0, 0, 0, 0)) for name in STATION
] + [
    ("row_rotation_mismatch", "Scope_r1_c2", (0, 0, 0, -20.0)),
    ("row_misaligned", "Stool_r2_c2", (-30.0, 0, 0, 0)),
    ("height_mismatch", "Scope_r2_c3", (0, 0, -10.0, 0)),
    ("height_mismatch", "Window_L2", (0, 0, -40.0, 0)),
    ("uneven_spacing", "Poster_R2", (0, -45.0, 0, 0)),
]

# Footprint (lateral, forward, height) per kind, used for the bounds in
# document(); the Blender export measures the real meshes instead.
SIZES = {
    "demo_table": (2.4, 0.9, 1.25),
    "whiteboard": (4.0, 0.06, 1.3),
    "bench": (1.6, 0.7, BENCH_TOP),
    "stool": (0.36, 0.36, 0.62),
    "scope": (0.24, 0.3, 0.42),
    "lamp": (0.3, 0.4, 0.5),
    "window": (0.08, 1.6, 1.7),
    "cabinet": (0.5, 1.6, 0.9),
    "poster": (0.04, 0.9, 1.2),
}


def objects():
    """The intended layout: list of dicts with name, kind, pos, yaw, tags."""
    out = []

    def add(name, kind, pos, yaw=0.0, **tags):
        out.append({"name": name, "kind": kind, "pos": list(pos), "yaw": yaw,
                    "tags": tags})

    add("Demo_Table", "demo_table", (0.0, 10.5, 0.0), 0.0, role="hero", interact=True)
    add("Whiteboard", "whiteboard", (0.0, 13.97, 0.9), 0.0, role="axis", grid=False)
    for r, y in enumerate(ROWS, 1):
        for c, x in enumerate(COLS, 1):
            side = "outer" if c in (1, 4) else "inner"
            add("Bench_r%d_c%d" % (r, c), "bench", (x, y, 0.0), 0.0,
                row="benches_c%d" % c, pair="benches_r%d_%s" % (r, side))
            add("Stool_r%d_c%d" % (r, c), "stool", (x, y - 0.75, 0.0), 0.0,
                row="stools_c%d" % c)
            # yaw 0: the eyepiece and the lamp head point back at the student
            add("Scope_r%d_c%d" % (r, c), "scope", (x - 0.5, y, BENCH_TOP), 0.0,
                row="scopes_c%d" % c)
            add("Lamp_r%d_c%d" % (r, c), "lamp", (x + 0.5, y, BENCH_TOP), 0.0,
                row="lamps_c%d" % c)
    for i, y in enumerate(WALL_Y, 1):
        add("Window_L%d" % i, "window", (-5.97, y, 1.0), 0.0, row="windows_L", grid=False)
        add("Cabinet_R%d" % i, "cabinet", (5.75, y, 0.0), 0.0, row="cabinets_R")
        add("Poster_R%d" % i, "poster", (5.98, y, 1.4), 0.0, row="posters_R", grid=False)
    return out


def perturb(objs):
    by_name = dict((o["name"], o) for o in objs)
    for name, what, amount, _note in PERTURBATIONS:
        o = by_name[name]
        if what == "yaw":
            o["yaw"] += amount
        else:
            o["pos"]["xyz".index(what)] += amount
    return objs


def layout_objects(variant):
    objs = objects()
    return perturb(objs) if variant == "before" else objs


def _bounds(o):
    sx, sy, sz = SIZES[o["kind"]]
    a = math.radians(o["yaw"])
    ex = abs(math.cos(a)) * sx / 2 + abs(math.sin(a)) * sy / 2
    ey = abs(math.sin(a)) * sx / 2 + abs(math.cos(a)) * sy / 2
    x, y, z = o["pos"]
    return {"min": [x - ex, y - ey, z], "max": [x + ex, y + ey, z + sz]}


def document(variant="design"):
    """The scene as level-composition/1 JSON, without Blender."""
    return {
        "format": "level-composition/1", "frame": "blender", "unit": "m",
        "layout": {"origin": [0, 0, 0], "forward": [0, 1, 0], "grid": GRID,
                   "rotation_step": ROTATION_STEP},
        "arrival": {"position": list(ARRIVAL), "forward": [0, 1, 0]},
        "objects": [{"id": o["name"], "name": o["name"], "position": o["pos"],
                     "rotation": [0.0, 0.0, o["yaw"]], "scale": [1, 1, 1],
                     "bounds": _bounds(o), "tags": o["tags"]}
                    for o in layout_objects(variant)],
    }
