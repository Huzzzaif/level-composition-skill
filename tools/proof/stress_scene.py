"""Layout data for the stress-test proof scene. No bpy: the Blender builder
(stress_build.py) and the unit tests both import it.

An observatory and museum hub of 157 tagged objects. The whole building is
turned 30 deg off the world axes and its origin is not at the world origin.
In the axis frame (u to the right, v forward, h up; metres):

- Entrance hall, v 0 to 14: entrance gate on the axis, two colonnades of
  five columns, two pairs of statues, wall lamps in four rows (two heights on
  each wall), and a reception desk set to one side on purpose. One statue of
  the second pair is broken and tilted, also on purpose.
- Rotunda centred at v = 26: a sunken pit 1.2 m below the entrance floor with
  an orrery (the hero) in the middle, an inner ring of 6 pedestals and an
  outer ring of 12 (each outer pedestal carries an artifact), benches and a
  stair down on the axis. A mezzanine ring 4 m up carries 6 telescopes facing
  out and 4 benches, reached by two stairs. Exit gate on the axis at the far
  wall.
- Two mirrored gallery wings leave the rotunda at +-60 deg, each on its own
  sub-axis: a 3 x 4 grid of display cases with one item resting on each case,
  a meteorite on the sub-axis at the far end, and two rows of wall lamps.

Blender frame: x lateral, y forward, z up, yaw about z in degrees, front is
local +y. Positions are the bottom centre of each object (wall lamps: the
mounting point). Every value below is in the axis frame or in the frame of
the object's host (its sub-axis or the case it rests on); document() turns
them into world coordinates.
"""

import math

GRID = 0.25
ROTATION_STEP = 15.0
ORIGIN = (6.0, -3.0, 0.0)     # world position of the axis origin (entrance)
HEADING = 30.0                # world yaw of the focal axis, degrees
ARRIVAL = (0.0, 1.5, 1.6)     # axis frame
CENTRE_V = 26.0               # rotunda centre on the axis
FLOORS = {"entry": 0.0, "sunken": -1.2, "mezzanine": 4.0}
OUTER_R, OUTER_N = 4.5, 12
INNER_R, INNER_N = 2.5, 6
SCOPE_R, SCOPE_N = 10.75, 6
PEDESTAL_TOP = 1.1
CASE_TOP = 0.9
ROOM_R = 12.0                 # rotunda wall (inner face)
PIT_R = 7.0
MEZZ_R = (9.5, 12.0)
WING_ORIGIN = (10.5, 32.0)    # right wing; the left one is mirrored
WING_YAW = 60.0
CASE_U = (-2.0, 0.0, 2.0)
CASE_V = (3.0, 5.5, 8.0, 10.5)
WLAMP_V = (3.0, 6.5, 10.0)
HALL_LAMP_V = (1.5, 4.5, 7.5, 10.5, 13.5)
COLUMN_V = (2.5, 5.0, 7.5, 10.0, 12.5)

INTENTIONAL = ("Reception_Desk", "Statue_L2")

SIZES = {   # (lateral, forward, height) for document() bounds
    "gate": (5.0, 0.8, 5.0), "exit_gate": (3.6, 0.6, 3.6), "arch": (4.0, 0.8, 3.6),
    "column": (0.8, 0.8, 6.0), "statue": (0.9, 0.9, 2.6), "desk": (2.4, 0.9, 1.1),
    "lamp": (0.3, 0.35, 0.5), "orrery": (3.2, 3.2, 4.2), "marker": (0, 0, 0),
    "pedestal": (0.7, 0.7, PEDESTAL_TOP), "artifact": (0.35, 0.35, 0.5),
    "pedestal_small": (0.5, 0.5, 0.8), "bench": (1.8, 0.5, 0.45),
    "pit_stairs": (2.0, 1.6, 1.2), "mezz_stairs": (1.4, 6.0, 4.0),
    "telescope": (0.8, 1.2, 1.8), "case": (1.0, 0.7, CASE_TOP),
    "item": (0.3, 0.3, 0.4), "meteorite": (1.2, 1.2, 1.6),
}


def ring_uv(angle_deg, radius, centre=(0.0, CENTRE_V)):
    a = math.radians(angle_deg)
    return [centre[0] + radius * math.sin(a), centre[1] + radius * math.cos(a)]


def facing_in(angle_deg):
    """Yaw (relative to the axis) that turns local +y from a ring slot to the centre."""
    return (180.0 - angle_deg + 180.0) % 360.0 - 180.0


def objects():
    """The intended layout: list of dicts with name, kind, host, rel, pos, yaw, tags."""
    out = []

    def add(name, kind, pos, yaw=0.0, host=None, rel=None, tilt=0.0, **tags):
        if host is not None:
            tags["on" if rel == "on" else "subaxis"] = host
        out.append({"name": name, "kind": kind, "host": host, "rel": rel,
                    "pos": [float(c) for c in pos], "yaw": float(yaw),
                    "tilt": float(tilt), "tags": tags})

    for fid, fh in FLOORS.items():
        add("Floor_" + fid.capitalize(), "marker",
            (0.0, 0.0 if fid == "entry" else CENTRE_V, fh), role="floor", floor=fid)
    # entrance hall
    add("Entrance_Gate", "gate", (0, 0, 0), role="axis", floor="entry")
    for side, s in (("L", -1), ("R", 1)):
        for k, v in enumerate(COLUMN_V):
            add("Column_%s%d" % (side, k + 1), "column", (5.0 * s, v, 0),
                row="columns_" + side, pair="columns_%d" % (k + 1), floor="entry")
        for k, v in enumerate(HALL_LAMP_V):
            for lvl, h in (("low", 2.25), ("high", 4.5)):
                add("Lamp_%s_%s_%d" % (side, lvl, k + 1), "lamp", (6.75 * s, v, h),
                    90.0 * s, row="lamps_%s_%s" % (side, lvl),
                    pair="lamps_%s_%d" % (lvl, k + 1))
    add("Statue_L1", "statue", (-2.75, 4.5, 0), -90, pair="statues_1", floor="entry")
    add("Statue_R1", "statue", (2.75, 4.5, 0), 90, pair="statues_1", floor="entry")
    # the second pair: the left statue fell in the story and stays fallen
    add("Statue_L2", "statue", (-3.1, 11.8, -0.15), -70, tilt=14.0, pair="statues_2",
        free=True, asymmetric="broken statue, toppled on purpose for the story")
    add("Statue_R2", "statue", (2.75, 11.5, 0), 90, pair="statues_2", floor="entry")
    # off the grid and off the 15 deg step on purpose, so its tags have work to do
    add("Reception_Desk", "desk", (3.6, 2.1, 0), 110, floor="entry", free=True,
        asymmetric="reception desk by the door on the right, angled to greet visitors")
    # rotunda: pit, rings, hero
    c = (0.0, CENTRE_V)
    add("Orrery", "orrery", (0, CENTRE_V, FLOORS["sunken"]), role="hero", floor="sunken")
    add("Ring_Outer", "marker", (0, CENTRE_V, FLOORS["sunken"]), role="ring", ring="outer",
        ring_radius=OUTER_R, ring_count=OUTER_N)
    add("Ring_Inner", "marker", (0, CENTRE_V, FLOORS["sunken"]), role="ring", ring="inner",
        ring_radius=INNER_R, ring_count=INNER_N, ring_align="outer")
    for k in range(OUTER_N):
        a = k * 360.0 / OUTER_N
        add("Pedestal_O%d" % k, "pedestal", ring_uv(a, OUTER_R, c) + [FLOORS["sunken"]],
            facing_in(a), ring="outer", floor="sunken", top=PEDESTAL_TOP)
        add("Artifact_O%d" % k, "artifact", (0, 0, 0), 0.0, host="Pedestal_O%d" % k,
            rel="on", align=True)
    for k in range(INNER_N):
        a = k * 360.0 / INNER_N
        add("Pedestal_I%d" % k, "pedestal_small", ring_uv(a, INNER_R, c) + [FLOORS["sunken"]],
            facing_in(a), ring="inner", floor="sunken")
    for side, s in (("L", -1), ("R", 1)):
        for where, v, yaw in (("front", CENTRE_V - 4.5, 45.0), ("back", CENTRE_V + 4.5, 135.0)):
            add("Pit_Bench_%s_%s" % (side, where), "bench", (4.5 * s, v, FLOORS["sunken"]),
                yaw * s, pair="pit_bench_" + where, floor="sunken")
    add("Pit_Stairs", "pit_stairs", (0, CENTRE_V - PIT_R, FLOORS["sunken"]), role="axis",
        floor="sunken")
    # mezzanine
    for side, s in (("L", -1), ("R", 1)):
        add("Mezz_Stairs_" + side, "mezz_stairs", (10.5 * s, 22.0, 0), 0.0,
            pair="mezz_stairs", floor="entry")
        for where, v, yaw in (("front", 16.75, 30.0), ("back", 35.25, 150.0)):
            add("Mezz_Bench_%s_%s" % (side, where), "bench",
                (5.5 * s, v, FLOORS["mezzanine"]), yaw * s,
                pair="mezz_bench_" + where, floor="mezzanine")
    add("Ring_Scopes", "marker", (0, CENTRE_V, FLOORS["mezzanine"]), role="ring", ring="scopes",
        ring_radius=SCOPE_R, ring_count=SCOPE_N, ring_facing="out")
    for k in range(SCOPE_N):
        a = k * 360.0 / SCOPE_N
        add("Telescope_%d" % k, "telescope", ring_uv(a, SCOPE_R, c) + [FLOORS["mezzanine"]],
            facing_in(a + 180.0), ring="scopes", floor="mezzanine")
    add("Exit_Gate", "exit_gate", (0, CENTRE_V + ROOM_R, 0), role="axis", floor="entry")
    # wings, each on its own sub-axis
    wu, wv = WING_ORIGIN
    for side, s in (("L", -1), ("R", 1)):
        wing = "Wing_" + side
        add("Arch_" + side, "arch", (wu * s, wv, 0), -WING_YAW * s, pair="wing_arches",
            floor="entry")
        add(wing, "marker", (wu * s, wv, 0), -WING_YAW * s, role="subaxis", pair="wings")
        for j, cu in enumerate(CASE_U):
            for i, cv in enumerate(CASE_V):
                cid = "Case_%s_c%d_r%d" % (side, j + 1, i + 1)
                tags = dict(row="c%d" % (j + 1), floor="entry", top=CASE_TOP)
                if cu == 0:
                    tags["role"] = "axis"
                else:
                    tags["pair"] = "cases_r%d" % (i + 1)
                add(cid, "case", (cu, cv, 0), 0.0, host=wing, rel="subaxis", **tags)
                add("Item_%s_c%d_r%d" % (side, j + 1, i + 1), "item", (0, 0, 0), 0.0,
                    host=cid, rel="on", align=True)
        for k, v in enumerate(WLAMP_V):
            for ls, lsign in (("L", -1), ("R", 1)):
                add("WLamp_%s_%s%d" % (side, ls, k + 1), "lamp", (4.0 * lsign, v, 2.25),
                    90.0 * lsign, host=wing, rel="subaxis", row="wlamps_" + ls,
                    pair="wlamps_%d" % (k + 1))
        add("Meteorite_" + side, "meteorite", (0, 12.75, 0), 0.0, host=wing, rel="subaxis",
            role="axis", floor="entry")
    return out


# --------------------------------------------------------------------------
# planted errors
# --------------------------------------------------------------------------

# Exact changes applied to the BEFORE scene, in the frame of each object's
# host (the axis frame for objects without one). Units: metres and degrees.
#   "u", "v", "h"  move along the host frame's lateral, forward or up axis
#   "yaw"          turn in place
#   "orbit"        move along its ring by that many degrees, turning with it
#   "radial"       move away from the ring centre
#   "ring_turn"    orbit every member of the named ring (the object is the ring id)
#   "drift"        (shift_u, turn_deg, pivot_v): turn the object about a point
#                  pivot_v metres along its own forward axis, then shift it
#                  along the main axis frame's u; everything it hosts moves along
PERTURBATIONS = [
    ("Exit_Gate", "u", -0.22, "exit gate 22 cm left of the axis"),
    ("Exit_Gate", "yaw", +4.0, "... and turned 4 deg"),
    ("Exit_Gate", "h", +0.06, "... and floating 6 cm"),
    ("Orrery", "u", +0.015, "orrery 1.5 cm right of the axis (just over the 1 cm tolerance)"),
    ("Column_L2", "u", +0.25, "column L2 25 cm into the hall"),
    ("Statue_R1", "v", +0.60, "statue R1 60 cm ahead of its partner"),
    ("Statue_R2", "yaw", +0.8, "statue R2 turned 0.8 deg (tolerance 0.5)"),
    ("Lamp_L_low_3", "v", +0.35, "middle lamp of the left low row 35 cm forward"),
    ("Lamp_R_high_2", "h", -2.25, "a lamp of the right high row at the low height"),
    ("Pedestal_O0", "orbit", -1.2, "outer pedestal 0 at 358.8 deg instead of 0 "
                                   "(across the 0/360 seam)"),
    ("Pedestal_O3", "orbit", +5.0, "outer pedestal 3 at 95 deg instead of 90"),
    ("Pedestal_O7", "radial", +0.25, "outer pedestal 7 25 cm outside the ring"),
    ("Pedestal_O9", "yaw", +10.0, "outer pedestal 9 turned 10 deg away from the centre"),
    ("Pedestal_O5", "h", -0.03, "outer pedestal 5 sunk 3 cm into the pit floor"),
    ("Artifact_O6", "h", +0.05, "artifact on pedestal 6 floating 5 cm"),
    ("inner", "ring_turn", +8.0, "the whole inner ring turned 8 deg off the outer "
                                 "ring's slots"),
    ("Pit_Bench_R_front", "u", +0.10, "front-right pit bench 10 cm out of mirror"),
    ("Telescope_2", "h", +0.12, "telescope 2 floating 12 cm above the mezzanine"),
    ("Mezz_Stairs_R", "yaw", +0.8, "right mezzanine stair turned 0.8 deg"),
    ("Mezz_Bench_L_front", "h", +0.015, "mezzanine bench floating 1.5 cm"),
    ("Wing_R", "drift", (0.40, 3.0, 6.75), "right wing (marker, 12 cases, 12 items, "
                                           "6 lamps, meteorite) turned 3 deg about its "
                                           "grid centre and shifted 40 cm"),
    ("Case_R_c2_r3", "u", +0.20, "right-wing centre case r3 20 cm off the sub-axis"),
    ("Item_R_c2_r1", "h", -0.03, "item sunk 3 cm into its case (right wing)"),
    ("Item_R_c1_r4", "h", +0.015, "item floating 1.5 cm (right wing)"),
    ("Case_L_c1_r2", "u", -0.30, "left-wing case c1 r2 30 cm out of its column"),
    ("Case_L_c3_r2", "yaw", +6.0, "left-wing case c3 r2 turned 6 deg"),
    ("Item_L_c3_r3", "h", +0.08, "item floating 8 cm (left wing)"),
    ("Item_L_c2_r4", "yaw", +25.0, "item turned 25 deg on its case (left wing)"),
    ("WLamp_L_L2", "v", +0.30, "left-wing lamp 30 cm out of step"),
    ("Meteorite_L", "u", +0.10, "left meteorite 10 cm off its sub-axis"),
    ("Meteorite_L", "yaw", +5.0, "... and turned 5 deg"),
    ("Arch_R", "u", +0.12, "right wing arch 12 cm out of mirror"),
]

# Errors below tolerance: planted, and they must NOT be flagged. They stay in
# the fixed scene, so they are the only residuals expected after the fix.
BELOW_TOLERANCE = [
    ("Entrance_Gate", "u", +0.008, "entrance gate 0.8 cm off the axis"),
    ("Column_R2", "u", +0.007, "column R2 0.7 cm out of line"),
    ("Pit_Stairs", "yaw", +0.4, "pit stair turned 0.4 deg"),
    ("Telescope_4", "yaw", +0.3, "telescope 4 turned 0.3 deg"),
    ("Mezz_Bench_R_back", "h", -0.006, "mezzanine bench sunk 0.6 cm"),
    ("Item_L_c1_r1", "h", +0.006, "item floating 0.6 cm"),
]

# What the audit must report for the BEFORE scene: (rule, object, delta).
# Deltas are the fix in the host frame: (lateral cm, forward cm, up cm, yaw deg).
# None = checked separately (moves along a ring or a rigid group move).
EXPECTED = [
    ("off_axis", "Exit_Gate", (22.0, 0, 0, 0)),
    ("not_square_to_axis", "Exit_Gate", (0, 0, 0, -4.0)),
    ("off_floor", "Exit_Gate", (0, 0, -6.0, 0)),
    ("off_axis", "Orrery", (-1.5, 0, 0, 0)),
    ("row_misaligned", "Column_L2", (-25.0, 0, 0, 0)),
    ("mirror_mismatch", "Statue_R1", (0, -60.0, 0, 0)),
    ("rotation_not_snapped", "Statue_R2", (0, 0, 0, -0.8)),
    ("uneven_spacing", "Lamp_L_low_3", (0, -35.0, 0, 0)),
    ("height_mismatch", "Lamp_R_high_2", (0, 0, 225.0, 0)),
    ("ring_uneven_spacing", "Pedestal_O0", None),
    ("ring_not_facing_centre", "Pedestal_O0", (0, 0, 0, -1.2)),
    ("ring_uneven_spacing", "Pedestal_O3", None),
    ("ring_not_facing_centre", "Pedestal_O3", (0, 0, 0, 5.0)),
    ("ring_off_radius", "Pedestal_O7", None),
    ("ring_not_facing_centre", "Pedestal_O9", (0, 0, 0, -10.0)),
    ("off_floor", "Pedestal_O5", (0, 0, 3.0, 0)),
    ("off_support", "Artifact_O6", (0, 0, -5.0, 0)),
] + [
    ("ring_phase", "Pedestal_I%d" % k, None) for k in range(INNER_N)
] + [
    ("mirror_mismatch", "Pit_Bench_R_front", (-10.0, 0, 0, 0)),
    ("off_floor", "Telescope_2", (0, 0, -12.0, 0)),
    ("mirror_mismatch", "Mezz_Stairs_R", (0, 0, 0, -0.8)),
    ("off_floor", "Mezz_Bench_L_front", (0, 0, -1.5, 0)),
    ("mirror_mismatch", "Wing_R", None),
    ("off_axis", "Case_R_c2_r3", (-20.0, 0, 0, 0)),
    ("off_support", "Item_R_c2_r1", (0, 0, 3.0, 0)),
    ("off_support", "Item_R_c1_r4", (0, 0, -1.5, 0)),
    ("row_misaligned", "Case_L_c1_r2", (30.0, 0, 0, 0)),
    ("row_rotation_mismatch", "Case_L_c3_r2", (0, 0, 0, -6.0)),
    ("off_support", "Item_L_c3_r3", (0, 0, -8.0, 0)),
    ("support_rotation", "Item_L_c2_r4", (0, 0, 0, -25.0)),
    ("uneven_spacing", "WLamp_L_L2", (0, -30.0, 0, 0)),
    ("off_axis", "Meteorite_L", (-10.0, 0, 0, 0)),
    ("not_square_to_axis", "Meteorite_L", (0, 0, 0, -5.0)),
    ("mirror_mismatch", "Arch_R", (-12.0, 0, 0, 0)),
]


# --------------------------------------------------------------------------
# frames
# --------------------------------------------------------------------------

def _front(yaw):
    a = math.radians(yaw)
    return (-math.sin(a), math.cos(a))


def main_pose(o, by_name):
    """(u, v, h, yaw) of an object in the axis frame, through its host chain."""
    u, v, h = o["pos"]
    if o["host"] is None:
        return (u, v, h, o["yaw"])
    host = by_name[o["host"]]
    hu, hv, hh, hy = main_pose(host, by_name)
    if o["rel"] == "on":
        hh += host["tags"]["top"]
    fu, fv = _front(hy)
    return (hu + u * fv + v * fu, hv - u * fu + v * fv, hh + h, hy + o["yaw"])


def to_world(u, v, h):
    ru, rv = math.cos(math.radians(HEADING)), math.sin(math.radians(HEADING))
    fu, fv = _front(HEADING)
    return [ORIGIN[0] + u * ru + v * fu, ORIGIN[1] + u * rv + v * fv, ORIGIN[2] + h]


def world_yaw(rel):
    return (rel + HEADING + 180.0) % 360.0 - 180.0


def ring_centre(name, by_name):
    """Centre of the ring an object stands on, in its host frame."""
    return (0.0, CENTRE_V)


def _apply(objs, changes):
    by_name = dict((o["name"], o) for o in objs)
    for name, what, amount, _note in changes:
        if what == "ring_turn":
            members = [o for o in objs if o["tags"].get("ring") == name
                       and o["tags"].get("role") != "ring"]
            for m in members:
                _orbit(m, amount)
            continue
        o = by_name[name]
        if what in ("u", "v", "h"):
            o["pos"]["uvh".index(what)] += amount
        elif what == "yaw":
            o["yaw"] += amount
        elif what == "orbit":
            _orbit(o, amount)
        elif what == "radial":
            cu, cv = ring_centre(name, by_name)
            du, dv = o["pos"][0] - cu, o["pos"][1] - cv
            r = math.hypot(du, dv)
            o["pos"][0], o["pos"][1] = cu + du * (r + amount) / r, cv + dv * (r + amount) / r
        elif what == "drift":
            shift_u, turn, pivot_v = amount
            fu, fv = _front(o["yaw"])
            pu, pv = o["pos"][0] + pivot_v * fu, o["pos"][1] + pivot_v * fv
            t = math.radians(turn)   # counter-clockwise, like a positive Blender yaw
            du, dv = o["pos"][0] - pu, o["pos"][1] - pv
            o["pos"][0] = pu + du * math.cos(t) - dv * math.sin(t) + shift_u
            o["pos"][1] = pv + du * math.sin(t) + dv * math.cos(t)
            o["yaw"] += turn
        else:
            raise ValueError(what)
    return objs


def _orbit(o, amount):
    cu, cv = 0.0, CENTRE_V
    du, dv = o["pos"][0] - cu, o["pos"][1] - cv
    r = math.hypot(du, dv)
    a = math.degrees(math.atan2(du, dv)) + amount
    o["pos"][0], o["pos"][1] = ring_uv(a, r, (cu, cv))
    o["yaw"] -= amount


def layout_objects(variant):
    """design, before (planted errors and the below-tolerance ones), or
    tolerated (design plus only the below-tolerance ones: what the fix
    should give back)."""
    objs = objects()
    if variant == "before":
        _apply(objs, PERTURBATIONS + BELOW_TOLERANCE)
    elif variant == "tolerated":
        _apply(objs, BELOW_TOLERANCE)
    elif variant != "design":
        raise ValueError(variant)
    return objs


def world_objects(variant):
    """Each object with its world position, world yaw and tilt."""
    objs = layout_objects(variant)
    by_name = dict((o["name"], o) for o in objs)
    out = []
    for o in objs:
        u, v, h, yaw = main_pose(o, by_name)
        out.append(dict(o, world_pos=to_world(u, v, h), world_yaw=world_yaw(yaw), main=(u, v, h, yaw)))
    return out


def _bounds(o):
    sx, sy, sz = SIZES[o["kind"]]
    a = math.radians(o["world_yaw"])
    ex = abs(math.cos(a)) * sx / 2 + abs(math.sin(a)) * sy / 2
    ey = abs(math.sin(a)) * sx / 2 + abs(math.cos(a)) * sy / 2
    x, y, z = o["world_pos"]
    return {"min": [x - ex, y - ey, z], "max": [x + ex, y + ey, z + sz]}


def document(variant="design"):
    """The scene as level-composition/1 JSON, without Blender."""
    fwd = _front(HEADING)
    arr = to_world(*ARRIVAL)
    return {
        "format": "level-composition/1", "frame": "blender", "unit": "m",
        "layout": {"origin": list(ORIGIN), "forward": [fwd[0], fwd[1], 0.0], "grid": GRID,
                   "rotation_step": ROTATION_STEP},
        "arrival": {"position": arr, "forward": [fwd[0], fwd[1], 0.0]},
        "objects": [{"id": o["name"], "name": o["name"], "position": o["world_pos"],
                     "rotation": [o["tilt"], 0.0, o["world_yaw"]], "scale": [1, 1, 1],
                     "bounds": _bounds(o), "tags": o["tags"]}
                    for o in world_objects(variant)],
    }
