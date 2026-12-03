"""Layout data for the ring chamber proof scene. No bpy: the Blender builder
(build_scene.py) and the unit tests both import it.

A round puzzle chamber, 17 m across, centred on the origin. The player enters
from the south and arrives at (0, -8) looking north (+y). A puzzle device
stands at the centre with its face toward the entrance. Eight pedestals stand
on a 4 m ring around it, 45 deg apart and turned to face it, each over a
square socket set into the floor. A pair of braziers flanks the entrance
path, and an exit gate stands on the axis in the north wall.

Blender frame: x lateral (right), y forward, z up, yaw in degrees about z, an
object's front is its local +y. Ring angles are measured from +y toward +x.
"""

import math

GRID = 0.25
ROTATION_STEP = 15.0
ARRIVAL = (0.0, -8.0, 1.6)
RING_RADIUS = 4.0
RING_COUNT = 8
RING_PHASE = 22.5   # first pedestal angle; keeps the axis between pedestals
ROOM_RADIUS = 8.5


def ring_angle(k):
    return RING_PHASE + k * 360.0 / RING_COUNT


def ring_pos(angle_deg, radius=RING_RADIUS):
    a = math.radians(angle_deg)
    return [radius * math.sin(a), radius * math.cos(a), 0.0]


def facing_yaw(angle_deg):
    """Blender yaw that turns local +y from a ring slot toward the centre."""
    return (180.0 - angle_deg + 180.0) % 360.0 - 180.0


# Exact changes applied to the BEFORE scene. Units: metres and degrees.
# "orbit" turns an object about the ring centre (position and yaw together),
# "radial" moves it away from the centre, "x", "y", "z" move along a world
# axis and "yaw" turns it in place.
PERTURBATIONS = [
    ("Pedestal_2", "orbit", +7.0, "pedestal 2 at 74.5 deg instead of 67.5 "
                                  "(gaps 52 and 38 deg instead of 45)"),
    ("Pedestal_5", "radial", +0.30, "pedestal 5 30 cm outside the ring"),
    ("Pedestal_4", "z", +0.10, "pedestal 4 floating 10 cm above the floor"),
    ("Pedestal_7", "yaw", +20.0, "pedestal 7 turned 20 deg away from the centre"),
    ("Puzzle_Device", "yaw", +12.0, "centre device turned 12 deg off the entrance axis"),
    ("Brazier_R", "y", +0.40, "right brazier 40 cm further in than the left one"),
    ("Exit_Gate", "x", -0.30, "exit gate 30 cm left of the axis"),
]

# What the audit must report for the BEFORE scene: (rule, object, delta).
EXPECTED = [
    ("not_square_to_axis", "Puzzle_Device", (0, 0, 0, -12.0)),
    ("off_axis", "Exit_Gate", (30.0, 0, 0, 0)),
    ("ring_off_radius", "Pedestal_5", None),
    ("ring_uneven_spacing", "Pedestal_2", None),
    ("height_mismatch", "Pedestal_4", (0, 0, -10.0, 0)),
    ("ring_not_facing_centre", "Pedestal_2", (0, 0, 0, +7.0)),
    ("ring_not_facing_centre", "Pedestal_7", (0, 0, 0, -20.0)),
    ("mirror_mismatch", "Brazier_R", (0, -40.0, 0, 0)),
]

SIZES = {
    "device": (2.5, 1.5, 1.95),
    "pedestal": (0.7, 0.7, 1.15),
    "brazier": (0.72, 0.72, 0.96),
    "gate": (3.4, 0.6, 4.4),
    "marker": (0.0, 0.0, 0.0),
}


def objects():
    """The intended layout: list of dicts with name, kind, pos, yaw, tags."""
    out = []

    def add(name, kind, pos, yaw=0.0, **tags):
        out.append({"name": name, "kind": kind, "pos": list(pos), "yaw": yaw,
                    "tags": tags})

    add("Ring_Centre", "marker", (0.0, 0.0, 0.0), 0.0, role="ring", ring="pedestals",
        ring_radius=RING_RADIUS, ring_count=RING_COUNT)
    add("Puzzle_Device", "device", (0.0, 0.0, 0.0), 0.0, role="hero")
    for k in range(RING_COUNT):
        ang = ring_angle(k)
        add("Pedestal_%d" % (k + 1), "pedestal", ring_pos(ang), facing_yaw(ang),
            ring="pedestals")
    for side, x in (("L", -1.75), ("R", 1.75)):
        add("Brazier_" + side, "brazier", (x, -5.5, 0.0), 0.0, pair="braziers")
    add("Exit_Gate", "gate", (0.0, 8.25, 0.0), 0.0, role="axis")
    return out


def perturb(objs):
    by_name = dict((o["name"], o) for o in objs)
    for name, what, amount, _note in PERTURBATIONS:
        o = by_name[name]
        x, y, z = o["pos"]
        if what == "yaw":
            o["yaw"] += amount
        elif what == "orbit":
            ang = math.degrees(math.atan2(x, y)) + amount
            r = math.hypot(x, y)
            o["pos"][:2] = ring_pos(ang, r)[:2]
            o["yaw"] -= amount
        elif what == "radial":
            r = math.hypot(x, y)
            k = (r + amount) / r
            o["pos"][0], o["pos"][1] = x * k, y * k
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
