#!/usr/bin/env python3
"""Audit a 3D level layout for composition errors and suggest exact fixes.

Reads a scene export in the level-composition/1 JSON format (see
references/scene-format.md), checks it against the declared focal axis, grid
and rotation step, and writes:

  report.md / report.json   findings with deltas in cm and degrees
  layout.svg                top-down plan with axis, grid and violations (--svg)
  fixed JSON                corrected transforms for an engine adapter (--fix)

Python standard library only; tested on Python 3.11 and 3.15. Exit code is
0, or 2 with --strict when there are findings.

Usage:
  python3 layout_audit.py scene.json --out audit/ --svg --fix scene.fixed.json
"""

import argparse
import copy
import json
import math
import os
import sys

FORMAT = "level-composition/1"

# Per-engine conventions. "horiz" are the two world indices of the floor plane,
# "up" the vertical index, "yaw" the Euler component that turns an upright
# object, heading(fa, fb) converts a floor-plane direction into the yaw value
# that makes the object's front point along it, and front(yaw) is the inverse.
FRAMES = {
    # Blender: Z up, right-handed, object front taken as local +Y.
    "blender": {"up": 2, "horiz": (0, 1), "yaw": 2,
                "heading": lambda fa, fb: math.degrees(math.atan2(-fa, fb)),
                "front": lambda y: (-math.sin(math.radians(y)), math.cos(math.radians(y)))},
    # Unity: Y up, left-handed, front is local +Z (transform.forward).
    "unity": {"up": 1, "horiz": (0, 2), "yaw": 1,
              "heading": lambda fa, fb: math.degrees(math.atan2(fa, fb)),
              "front": lambda y: (math.sin(math.radians(y)), math.cos(math.radians(y)))},
    # Godot 4: Y up, right-handed, front is local -Z.
    "godot": {"up": 1, "horiz": (0, 2), "yaw": 1,
              "heading": lambda fa, fb: math.degrees(math.atan2(-fa, -fb)),
              "front": lambda y: (-math.sin(math.radians(y)), -math.cos(math.radians(y)))},
}

DEFAULTS = {
    "grid": 0.25,            # metres, floor-plane snap
    "rotation_step": 15.0,   # degrees
    "tolerance": {
        "position": 0.01,    # metres (1 cm)
        "rotation": 0.5,     # degrees
        "spacing": 0.02,     # fraction of the mean gap (2 %)
    },
    "hero_view_max_deg": 15.0,
    "interact_height": [0.8, 1.4],  # metres above the floor, standing VR
}

AXIS_ROLES = ("hero", "axis")
RING_FACING = ("in", "out", "none")

# Changes smaller than this are float noise from an engine export (float32
# transforms, 6 decimals, a rotated axis), not placement errors.
EPS_POS = 1e-4   # metres (0.1 mm)
EPS_ROT = 1e-3   # degrees


def wrap180(a):
    """Wrap an angle in degrees to (-180, 180]."""
    a = math.fmod(a, 360.0)
    if a <= -180.0:
        a += 360.0
    elif a > 180.0:
        a -= 360.0
    return a


def snap(value, step):
    if step <= 0:
        return value
    # round() is symmetric around zero, so mirrored pairs stay mirrored.
    return round(value / step) * step


def median(values):
    s = sorted(values)
    n = len(s)
    if n == 0:
        raise ValueError("median of empty list")
    mid = n // 2
    return s[mid] if n % 2 else 0.5 * (s[mid - 1] + s[mid])


def r6(x):
    return round(x + 0.0, 6)


class Item(object):
    """One object, held in the axis frame: u lateral, v forward, h up."""

    def __init__(self, raw, index):
        self.raw = raw
        self.index = index
        self.id = str(raw.get("id") or raw.get("name") or "object_%d" % index)
        self.name = str(raw.get("name") or self.id)
        tags = raw.get("tags") or {}
        self.tags = tags
        self.role = tags.get("role")
        self.pair = tags.get("pair")
        self.row = tags.get("row")
        self.level = tags.get("level")
        self.free = bool(tags.get("free", False))
        self.asymmetric = tags.get("asymmetric")
        self.use_grid = tags.get("grid", True) not in (False, 0, "false") and not self.free
        self.snap_rotation = not self.free and not tags.get("free_rotation", False)
        self.mirror_yaw = tags.get("mirror_yaw", True) is not False
        self.interact = bool(tags.get("interact", False))
        self.ring = tags.get("ring")
        # A ring member's position and yaw come from the ring, not the grid.
        self.on_ring = self.ring is not None and self.role != "ring"
        self.floor = tags.get("floor") if self.role != "floor" else None
        self.align = bool(tags.get("align", False))
        self.top = float(tags.get("top") or 0.0)
        # Host: the object whose frame this one is held in. "on" = rests on
        # the host's top surface; "subaxis" = placed on the host's sub-axis.
        self.host_id = None
        self.relation = None
        if tags.get("on") is not None and tags.get("subaxis") is not None:
            raise ValueError("%s has both 'on' and 'subaxis'; use one" % self.id)
        if tags.get("on") is not None:
            self.host_id, self.relation = str(tags["on"]), "on"
        elif tags.get("subaxis") is not None:
            self.host_id, self.relation = str(tags["subaxis"]), "subaxis"
        self.host = None
        self.child = self.relation == "on"
        if self.role == "floor" or self.child:
            # floor markers are not placed; a child is placed by its support rule
            self.use_grid = False
            self.snap_rotation = False
        self.base_off = 0.0     # bounds bottom minus pivot height
        self.u = self.v = self.h = 0.0
        self.yaw = 0.0          # relative to the host frame (the axis if no host)
        self.other_rot = {}     # non-yaw Euler components, absolute degrees
        self.start = None       # (u, v, h, yaw) snapshot before fixing
        self.start_main = None  # the same in the main axis frame

    def state(self):
        return (self.u, self.v, self.h, self.yaw)


class Scene(object):
    def __init__(self, doc):
        if doc.get("format") not in (None, FORMAT):
            raise ValueError("unsupported format %r" % doc.get("format"))
        self.doc = doc
        frame_name = doc.get("frame", "blender")
        if frame_name not in FRAMES:
            raise ValueError("unknown frame %r (expected one of %s)"
                             % (frame_name, ", ".join(sorted(FRAMES))))
        self.frame_name = frame_name
        self.frame = FRAMES[frame_name]
        lay = doc.get("layout") or {}
        self.origin = [float(c) for c in lay.get("origin", [0.0, 0.0, 0.0])]
        a, b = self.frame["horiz"]
        fwd = lay.get("forward")
        if fwd is None:
            fwd = [0.0, 0.0, 0.0]
            fwd[b] = 1.0 if frame_name != "godot" else -1.0
        fa, fb = float(fwd[a]), float(fwd[b])
        n = math.hypot(fa, fb)
        if n < 1e-9:
            raise ValueError("layout.forward has no floor-plane component")
        self.fwd = (fa / n, fb / n)
        self.right = (self.fwd[1], -self.fwd[0])
        self.axis_heading = self.frame["heading"](self.fwd[0], self.fwd[1])
        self.grid = float(lay.get("grid", DEFAULTS["grid"]))
        self.rot_step = float(lay.get("rotation_step", DEFAULTS["rotation_step"]))
        tol = dict(DEFAULTS["tolerance"])
        tol.update(lay.get("tolerance") or {})
        self.tol_pos = float(tol["position"])
        self.tol_rot = float(tol["rotation"])
        self.tol_spacing = float(tol["spacing"])
        self.hero_view_max = float(lay.get("hero_view_max_deg",
                                           DEFAULTS["hero_view_max_deg"]))
        self.interact_height = lay.get("interact_height",
                                       DEFAULTS["interact_height"])
        arr = doc.get("arrival")
        self.arrival = None
        if arr and arr.get("position") is not None:
            pu, pv, ph = self.to_frame(arr["position"])
            self.arrival = {"u": pu, "v": pv, "h": ph}
            af = arr.get("forward")
            if af is not None and math.hypot(af[a], af[b]) > 1e-9:
                fa2, fb2 = af[a], af[b]
                n2 = math.hypot(fa2, fb2)
                du = (fa2 * self.right[0] + fb2 * self.right[1]) / n2
                dv = (fa2 * self.fwd[0] + fb2 * self.fwd[1]) / n2
                self.arrival["dir"] = (du, dv)
            else:
                self.arrival["dir"] = (0.0, 1.0)
        self.rings = {}  # ring label -> (centre u, centre v, radius) in the main frame
        self.ring_phase = {}  # (host, ring id) -> (phase, step), filled by rule_rings
        self.items = []
        up = self.frame["up"]
        for i, raw in enumerate(doc.get("objects") or []):
            it = Item(raw, i)
            it.u, it.v, it.h = self.to_frame(raw.get("position", [0, 0, 0]))
            rot = [float(c) for c in raw.get("rotation", [0, 0, 0])]
            yi = self.frame["yaw"]
            it.yaw = wrap180(rot[yi] - self.axis_heading)
            it.other_rot = dict((k, rot[k]) for k in range(3) if k != yi)
            b = raw.get("bounds")
            if b:
                it.base_off = float(b["min"][up]) - float(raw.get("position", [0, 0, 0])[up])
            self.items.append(it)
        ids = [it.id for it in self.items]
        dupes = sorted(set(x for x in ids if ids.count(x) > 1))
        if dupes:
            raise ValueError("object ids must be unique; duplicated: %s"
                             % ", ".join(dupes))
        self.by_id = dict((it.id, it) for it in self.items)
        self._resolve_hosts()
        for it in self.items:
            it.start = it.state()
            it.start_main = self.main_pose(it)
            it.start_rot = dict(it.other_rot)
        # floor heights relative to the origin: markers, then layout.floors
        self.floors = {}
        for it in self.items:
            if it.role == "floor" and it.tags.get("floor") is not None:
                self.floors[str(it.tags["floor"])] = it.start_main[2]
        for fid, fh in (lay.get("floors") or {}).items():
            self.floors[str(fid)] = float(fh)

    def _resolve_hosts(self):
        """Link each hosted object to its host and hold it in the host's frame."""
        for it in self.items:
            if it.host_id is None:
                continue
            host = self.by_id.get(it.host_id)
            if host is None:
                raise ValueError("%s: '%s' names %r, which is not in the export"
                                 % (it.id, it.relation, it.host_id))
            if it.relation == "subaxis" and host.role != "subaxis":
                raise ValueError("%s: subaxis %r must have role 'subaxis'"
                                 % (it.id, it.host_id))
            it.host = host
        for it in self.items:
            seen, h = set([it.id]), it.host
            while h is not None:
                if h.id in seen:
                    raise ValueError("host chain of %s loops back to %s" % (it.id, h.id))
                seen.add(h.id)
                h = h.host
        # every object is still in main-frame values here; convert all at once
        main = dict((it.id, it.state()) for it in self.items)
        for it in self.items:
            if it.host is not None:
                frame = self._host_frame(it.host, it.relation, main[it.host.id])
                it.u, it.v, it.h, it.yaw = self._to_local(frame, main[it.id])
        self.children = {}
        for it in self.items:
            if it.host is not None:
                self.children.setdefault(it.host.id, []).append(it)

    def descendants(self, it):
        out, todo = [], list(self.children.get(it.id, []))
        while todo:
            c = todo.pop(0)
            out.append(c)
            todo.extend(self.children.get(c.id, []))
        return out

    # --- frames ----------------------------------------------------------
    def uv_front(self, yaw):
        """Unit front direction in the main frame for a yaw relative to the axis."""
        fa, fb = self.frame["front"](yaw + self.axis_heading)
        return (fa * self.right[0] + fb * self.right[1],
                fa * self.fwd[0] + fb * self.fwd[1])

    def _host_frame(self, host, relation, pose):
        u, v, h, yaw = pose
        if relation == "on":
            h += host.top
        return (u, v, h, yaw)

    def _to_local(self, frame, pose):
        ou, ov, oh, oy = frame
        fu, fv = self.uv_front(oy)
        du, dv = pose[0] - ou, pose[1] - ov
        return (du * fv - dv * fu, du * fu + dv * fv, pose[2] - oh, wrap180(pose[3] - oy))

    def main_pose(self, it):
        """(u, v, h, yaw) of an object in the main axis frame."""
        if it.host is None:
            return it.state()
        ou, ov, oh, oy = self._host_frame(it.host, it.relation, self.main_pose(it.host))
        fu, fv = self.uv_front(oy)
        # the host's right is its front turned 90 deg the same way as the axis
        return (ou + it.u * fv + it.v * fu, ov - it.u * fu + it.v * fv,
                oh + it.h, wrap180(oy + it.yaw))

    # --- coordinate conversion -------------------------------------------
    def to_frame(self, p):
        a, b = self.frame["horiz"]
        up = self.frame["up"]
        da = float(p[a]) - self.origin[a]
        db = float(p[b]) - self.origin[b]
        u = da * self.right[0] + db * self.right[1]
        v = da * self.fwd[0] + db * self.fwd[1]
        h = float(p[up]) - self.origin[up]
        return u, v, h

    def to_world(self, u, v, h):
        a, b = self.frame["horiz"]
        up = self.frame["up"]
        p = [0.0, 0.0, 0.0]
        p[a] = self.origin[a] + u * self.right[0] + v * self.fwd[0]
        p[b] = self.origin[b] + u * self.right[1] + v * self.fwd[1]
        p[up] = self.origin[up] + h
        return p

    def world_rotation(self, it):
        rot = [0.0, 0.0, 0.0]
        for k, val in it.other_rot.items():
            rot[k] = val
        rot[self.frame["yaw"]] = wrap180(self.main_pose(it)[3] + self.axis_heading)
        return rot

    def world_position(self, it):
        u, v, h, _yaw = self.main_pose(it)
        return self.to_world(u, v, h)


# ---------------------------------------------------------------------------
# Rules. Each rule changes item state toward the fix and returns findings.
# ---------------------------------------------------------------------------

def _finding(rule, it, message, before, after, severity="error"):
    du = after[0] - before[0]
    dv = after[1] - before[1]
    dh = after[2] - before[2]
    dyaw = wrap180(after[3] - before[3])
    return {
        "rule": rule,
        "object": it.id,
        "name": it.name,
        "severity": severity,
        "message": message,
        "delta": {"lateral_cm": r6(du * 100), "forward_cm": r6(dv * 100),
                  "up_cm": r6(dh * 100), "yaw_deg": r6(dyaw)},
    }


def _advice(rule, obj_id, name, message):
    return {"rule": rule, "object": obj_id, "name": name,
            "severity": "advice", "message": message, "delta": None}


def _constrained(it):
    return it.asymmetric is None and not it.child and it.role != "floor"


def _hkey(it):
    """Groups (rows, rings, pairs, height groups) are scoped to one host frame."""
    return it.host.id if it.host is not None else ""


def _label(kind, key):
    host, gid = key
    return "%s '%s'%s" % (kind, gid, " in %s" % host if host else "")


def rule_axis(sc):
    out = []
    for it in sc.items:
        if it.role not in AXIS_ROLES or not _constrained(it):
            continue
        before = it.state()
        if abs(it.u) > sc.tol_pos:
            it.u = 0.0
            out.append(_finding("off_axis", it,
                                "%s is %.1f cm %s of the %s"
                                % (it.name, abs(before[0]) * 100,
                                   "right" if before[0] > 0 else "left",
                                   "sub-axis of %s" % it.host.name if it.host else "focal axis"),
                                before, it.state()))
        if it.snap_rotation:
            target = snap(it.yaw, 90.0)
            if abs(wrap180(it.yaw - target)) > sc.tol_rot:
                b2 = it.state()
                it.yaw = wrap180(target)
                out.append(_finding("not_square_to_axis", it,
                                    "%s is turned %.1f deg away from the %s"
                                    % (it.name, wrap180(b2[3] - target),
                                       "sub-axis of %s" % it.host.name if it.host else "axis"),
                                    b2, it.state()))
    return out


def _row_layout(members):
    """Return ('u'|'v') for the coordinate the row runs along."""
    us = [m.u for m in members]
    vs = [m.v for m in members]
    return "v" if (max(vs) - min(vs)) >= (max(us) - min(us)) else "u"


def rule_rows(sc):
    out = []
    groups = {}
    for it in sc.items:
        if it.row is not None and _constrained(it):
            groups.setdefault((_hkey(it), str(it.row)), []).append(it)
    for key in sorted(groups):
        members = groups[key]
        rid = _label("row", key)
        if len(members) < 2:
            continue
        along = _row_layout(members)
        perp = "u" if along == "v" else "v"
        members.sort(key=lambda m: getattr(m, along))
        # 1. collinear: the perpendicular coordinate should agree
        s_target = median([getattr(m, perp) for m in members])
        for m in members:
            offset = getattr(m, perp) - s_target
            if abs(offset) > sc.tol_pos:
                before = m.state()
                setattr(m, perp, s_target)
                out.append(_finding("row_misaligned", m,
                                    "%s sits %.1f cm out of line with %s"
                                    % (m.name, abs(offset) * 100, rid),
                                    before, m.state()))
        # 2. equal spacing
        if len(members) >= 3:
            t0 = getattr(members[0], along)
            t1 = getattr(members[-1], along)
            gap = (t1 - t0) / (len(members) - 1)
            gaps = [getattr(members[i + 1], along) - getattr(members[i], along)
                    for i in range(len(members) - 1)]
            worst = max(abs(g - gap) for g in gaps)
            if gap > 1e-9 and worst / gap > sc.tol_spacing:
                gap_txt = ", ".join("%.3f" % g for g in gaps)
                for i, m in enumerate(members):
                    target = t0 + i * gap
                    if abs(getattr(m, along) - target) > 1e-9:
                        before = m.state()
                        setattr(m, along, target)
                        if abs(before[0 if along == "u" else 1] - target) <= EPS_POS:
                            continue  # already in place up to export noise
                        out.append(_finding(
                            "uneven_spacing", m,
                            "%s gaps are [%s] m (worst %.1f%% off the "
                            "%.3f m mean); %s moved to even spacing"
                            % (rid, gap_txt, 100 * worst / gap, gap, m.name),
                            before, m.state()))
        # 3. same height
        out.extend(_equalise_height(sc, members, rid))
        # 4. same rotation
        y_target = median([m.yaw for m in members])
        for m in members:
            if m.snap_rotation and abs(wrap180(m.yaw - y_target)) > sc.tol_rot:
                before = m.state()
                m.yaw = y_target
                out.append(_finding("row_rotation_mismatch", m,
                                    "%s is turned %.1f deg relative to %s"
                                    % (m.name, wrap180(before[3] - y_target), rid),
                                    before, m.state()))
    return out


def _ring_angle(du, dv):
    """Angle of an offset in the axis frame: 0 = forward, 90 = right."""
    return math.degrees(math.atan2(du, dv)) % 360.0


def _facing_yaw(sc, it, cu, cv):
    """Yaw relative to the axis that turns the item's front toward (cu, cv)."""
    du, dv = cu - it.u, cv - it.v
    wa = du * sc.right[0] + dv * sc.fwd[0]
    wb = du * sc.right[1] + dv * sc.fwd[1]
    return wrap180(sc.frame["heading"](wa, wb) - sc.axis_heading)


def _orbit(sc, m, cu, cv, delta):
    """Move a ring member delta degrees along its ring, turning it with the ring."""
    d = math.hypot(m.u - cu, m.v - cv)
    old_face = _facing_yaw(sc, m, cu, cv)
    t = math.radians(_ring_angle(m.u - cu, m.v - cv) + delta)
    m.u, m.v = cu + d * math.sin(t), cv + d * math.cos(t)
    m.yaw = wrap180(m.yaw + _facing_yaw(sc, m, cu, cv) - old_face)


def rule_rings(sc, advice):
    """Ring members: one radius, equal angular steps, one height, facing the centre.

    The centre is the object tagged role "ring" with the same ring id (its
    optional tags ring_radius, ring_count, ring_facing, ring_phase and
    ring_align apply), or the mean of the members when there is no such
    marker. The radius is ring_radius or the median member distance; the
    angular step is 360 / members; the phase is ring_phase, or the phase that
    puts the slots on the slots of the ring named by ring_align, or else the
    median of each member's offset from its slot.
    """
    out = []
    markers, groups = {}, {}
    for it in sc.items:
        if it.ring is None or not _constrained(it):
            continue
        key = (_hkey(it), str(it.ring))
        if it.role == "ring":
            markers[key] = it
        else:
            groups.setdefault(key, []).append(it)

    # rings aligned to another ring come after it
    def order(key):
        mk = markers.get(key)
        return (1 if mk is not None and mk.tags.get("ring_align") is not None else 0, key)

    for key in sorted(groups, key=order):
        members = groups[key]
        rid = _label("ring", key)
        mk = markers.get(key)
        mtags = mk.tags if mk is not None else {}
        if mk is not None:
            cu, cv = mk.u, mk.v
        else:
            cu = sum(m.u for m in members) / len(members)
            cv = sum(m.v for m in members) / len(members)
        n = len(members)
        want = mtags.get("ring_count")
        if want is not None and int(want) != n and advice is not None:
            advice.append(_advice("ring_count", None, key[1],
                                  "%s has %d members; ring_count says %d"
                                  % (rid, n, int(want))))
        if n < 3:
            if advice is not None:
                advice.append(_advice("ring_count", None, key[1],
                                      "%s has %d members; a ring needs 3 or more"
                                      % (rid, n)))
            continue
        dists = [math.hypot(m.u - cu, m.v - cv) for m in members]
        radius = float(mtags.get("ring_radius") or median(dists))
        # 1. radius
        for m, d in zip(members, dists):
            if abs(d - radius) > sc.tol_pos and d > 1e-9:
                before = m.state()
                k = radius / d
                m.u, m.v = cu + (m.u - cu) * k, cv + (m.v - cv) * k
                out.append(_finding("ring_off_radius", m,
                                    "%s is %.1f cm %s the %.3f m radius of %s"
                                    % (m.name, abs(d - radius) * 100,
                                       "outside" if d > radius else "inside",
                                       radius, rid), before, m.state()))
        # 2. phase: the whole ring turned away from its declared alignment
        step = 360.0 / n
        members.sort(key=lambda m: _ring_angle(m.u - cu, m.v - cv))
        ang = [_ring_angle(m.u - cu, m.v - cv) for m in members]
        res = [wrap180(a - i * step) for i, a in enumerate(ang)]
        phase = wrap180(res[0] + median([wrap180(r - res[0]) for r in res]))
        target, why = None, ""
        if mtags.get("ring_phase") is not None:
            target, why = float(mtags["ring_phase"]), "its ring_phase"
        elif mtags.get("ring_align") is not None:
            ref = sc.ring_phase.get((key[0], str(mtags["ring_align"])))
            if ref is None:
                if advice is not None:
                    advice.append(_advice("ring_align", None, key[1],
                                          "%s: ring_align names %r, which is not a ring "
                                          "in the same frame" % (rid, mtags["ring_align"])))
            else:
                ref_phase, ref_step = ref
                if advice is not None and abs(step / ref_step - round(step / ref_step)) > 1e-6:
                    advice.append(_advice("ring_align", None, key[1],
                                          "%s has a %g deg step, not a multiple of the %g "
                                          "deg step of ring '%s'; only some slots can line up"
                                          % (rid, step, ref_step, mtags["ring_align"])))
                target = ref_phase + ref_step * round(wrap180(phase - ref_phase) / ref_step)
                why = "the slots of ring '%s'" % mtags["ring_align"]
        if target is not None:
            # nearest equivalent of the target (the phase repeats every step)
            off = wrap180(phase - target)
            off -= step * round(off / step)
            if abs(math.radians(off)) * radius > sc.tol_pos:
                for m in members:
                    before = m.state()
                    _orbit(sc, m, cu, cv, -off)
                    out.append(_finding(
                        "ring_phase", m,
                        "%s is turned %.1f deg as a whole away from %s; %s moves along "
                        "the ring with it" % (rid, off, why, m.name), before, m.state()))
                ang = [_ring_angle(m.u - cu, m.v - cv) for m in members]
            phase = wrap180(phase - off)
        # 3. equal angular steps
        gaps = [(ang[(i + 1) % n] - ang[i]) % 360.0 for i in range(n)]
        for i, m in enumerate(members):
            slot = phase + i * step
            off = wrap180(ang[i] - slot)
            if abs(math.radians(off)) * radius > sc.tol_pos:
                before = m.state()
                t = math.radians(slot)
                m.u, m.v = cu + radius * math.sin(t), cv + radius * math.cos(t)
                out.append(_finding(
                    "ring_uneven_spacing", m,
                    "%s angular gaps are [%s] deg (should be %g); %s is %.1f deg "
                    "off its slot" % (rid, ", ".join("%.1f" % g for g in gaps), step,
                                      m.name, off), before, m.state()))
        # 4. one height
        out.extend(_equalise_height(sc, members, rid))
        # 5. facing the centre
        facing = mtags.get("ring_facing", "in")
        if facing not in RING_FACING:
            raise ValueError("ring_facing must be one of %s" % ", ".join(RING_FACING))
        if facing != "none":
            for m in members:
                tgt = _facing_yaw(sc, m, cu, cv) + (180.0 if facing == "out" else 0.0)
                off = wrap180(m.yaw - tgt)
                if m.snap_rotation and abs(off) > sc.tol_rot:
                    before = m.state()
                    m.yaw = wrap180(tgt)
                    out.append(_finding("ring_not_facing_centre", m,
                                        "%s is turned %.1f deg away from %s the centre "
                                        "of %s" % (m.name, abs(off),
                                                   "facing" if facing == "in"
                                                   else "facing away from", rid),
                                        before, m.state()))
        sc.ring_phase[key] = (phase % step, step)
        if mk is not None:
            mu, mv = sc.main_pose(mk)[:2]
        else:
            mu, mv = cu, cv  # only exact for a ring in the main frame
        sc.rings[rid] = (mu, mv, radius)
    return out


def _cleanliness(sc, it):
    """How many of an item's values already sit on the declared steps."""
    score = 0
    for val in (it.u, it.v):
        if abs(val - snap(val, sc.grid)) <= EPS_POS:
            score += 1
    if abs(wrap180(it.yaw - snap(it.yaw, sc.rot_step))) <= EPS_ROT:
        score += 1
    if abs(it.h - snap(it.h, 0.01)) <= EPS_POS:
        score += 1
    return score


def _equalise_height(sc, members, label):
    out = []
    if len(members) < 2:
        return out
    hs = [m.h for m in members]
    if max(hs) - min(hs) <= sc.tol_pos:
        return out
    if len(members) == 2:
        a, b = members
        ca, cb = _cleanliness(sc, a), _cleanliness(sc, b)
        target = a.h if ca > cb else b.h if cb > ca else 0.5 * (a.h + b.h)
    else:
        target = median(hs)
    for m in members:
        if abs(m.h - target) > sc.tol_pos:
            before = m.state()
            m.h = target
            out.append(_finding("height_mismatch", m,
                                "%s is %.1f cm %s than the rest of %s"
                                % (m.name, abs(before[2] - target) * 100,
                                   "higher" if before[2] > target else "lower",
                                   label), before, m.state()))
    return out


def rule_levels(sc):
    out = []
    groups = {}
    for it in sc.items:
        if it.level is not None and _constrained(it):
            groups.setdefault((_hkey(it), str(it.level)), []).append(it)
    for key in sorted(groups):
        out.extend(_equalise_height(sc, groups[key], _label("level group", key)))
    return out


def rule_floors(sc, advice):
    """Objects tagged floor: <id> rest on that floor (bounds bottom = floor height)."""
    out = []
    unknown = set()
    for it in sc.items:
        if it.floor is None or it.child:
            continue
        fid = str(it.floor)
        if fid not in sc.floors:
            unknown.add(fid)
            continue
        off = sc.main_pose(it)[2] + it.base_off - sc.floors[fid]
        if abs(off) > sc.tol_pos:
            before = it.state()
            it.h -= off
            out.append(_finding("off_floor", it,
                                "%s is %s floor '%s' (%.2f m)"
                                % (it.name, ("%.1f cm above" if off > 0 else "sunk %.1f cm into")
                                   % (abs(off) * 100), fid, sc.floors[fid]),
                                before, it.state()))
    if advice is not None:
        for fid in sorted(unknown):
            advice.append(_advice("unknown_floor", None, fid,
                                  "floor '%s' is used but not declared (add a role: floor "
                                  "marker or layout.floors)" % fid))
    return out


def rule_supports(sc, advice):
    """Objects tagged on: <id> rest on their support's top and turn with it."""
    out = []
    no_top = set()
    for it in sc.items:
        if not it.child:
            continue
        if it.host.tags.get("top") is None:
            no_top.add(it.host.id)
        before = it.state()
        off = it.h + it.base_off  # bottom above the support's top surface
        if abs(off) > sc.tol_pos:
            it.h -= off
            out.append(_finding("off_support", it,
                                "%s is %s the top of %s"
                                % (it.name, ("%.1f cm above" if off > 0 else "sunk %.1f cm into")
                                   % (abs(off) * 100), it.host.name),
                                before, it.state()))
        if it.free or it.tags.get("free_rotation"):
            continue
        target = 0.0 if it.align else wrap180(snap(it.yaw, sc.rot_step))
        if abs(wrap180(it.yaw - target)) > sc.tol_rot:
            b2 = it.state()
            it.yaw = target
            out.append(_finding("support_rotation", it,
                                "%s is turned %.1f deg relative to %s%s"
                                % (it.name, wrap180(b2[3] - target), it.host.name,
                                   "" if it.align else " (off the %g deg step)" % sc.rot_step),
                                b2, it.state()))
    if advice is not None:
        for hid in sorted(no_top):
            advice.append(_advice("support_top", hid, hid,
                                  "%s carries objects but has no 'top' tag; its pivot is "
                                  "taken as the support surface" % hid))
    return out


def rule_pairs(sc, advice):
    out = []
    groups = {}
    for it in sc.items:
        if it.pair is not None and not it.child and it.role != "floor":
            groups.setdefault((_hkey(it), str(it.pair)), []).append(it)
    for key in sorted(groups):
        members = groups[key]
        pid = key[1]
        if any(not _constrained(m) for m in members):
            continue  # a member is intentionally asymmetric: no mirror to check
        if len(members) != 2:
            if advice is not None:
                advice.append(_advice("pair_count", None, pid,
                                      "%s has %d members; a mirror pair needs 2"
                                      % (_label("pair", key), len(members))))
            continue
        a, b = sorted(members, key=lambda m: m.u)  # a on the left
        mismatch = (abs(a.u + b.u) > sc.tol_pos or abs(a.v - b.v) > sc.tol_pos
                    or abs(a.h - b.h) > sc.tol_pos)
        yaw_bad = (a.mirror_yaw and b.mirror_yaw and
                   abs(wrap180(a.yaw + b.yaw)) > sc.tol_rot)
        if not (mismatch or yaw_bad):
            continue
        # Reference member: an explicit anchor tag, then the member whose
        # values already sit on the grid/rotation steps, then file order.
        ka = (1 if a.tags.get("anchor") else 0, _cleanliness(sc, a), -a.index)
        kb = (1 if b.tags.get("anchor") else 0, _cleanliness(sc, b), -b.index)
        ref, other = (a, b) if ka > kb else (b, a)
        targets = {other: (-ref.u, ref.v, ref.h, -ref.yaw)}
        partner = {a: b, b: a}
        for m, (tu, tv, th, ty) in targets.items():
            before = m.state()
            m.u, m.v, m.h = tu, tv, th
            if m.mirror_yaw and partner[m].mirror_yaw:
                m.yaw = wrap180(ty)
            if max(abs(m.u - before[0]), abs(m.v - before[1]),
                   abs(m.h - before[2])) <= EPS_POS and \
                    abs(wrap180(m.yaw - before[3])) <= EPS_ROT:
                continue
            out.append(_finding("mirror_mismatch", m,
                                "%s does not mirror %s across the %s"
                                % (m.name, partner[m].name,
                                   "sub-axis of %s" % key[0] if key[0] else "axis"),
                                before, m.state()))
    return out


def _grid_shift(sc, val):
    return snap(val, sc.grid) - val


def rule_grid(sc):
    out = []
    if sc.grid <= 0:
        return out
    moved = set()
    # Rows move as a unit so that their spacing survives the snap.
    groups = {}
    for it in sc.items:
        if it.row is not None and _constrained(it) and it.use_grid:
            groups.setdefault((_hkey(it), str(it.row)), []).append(it)
    for key in sorted(groups):
        members = groups[key]
        rid = key[1] + (" in %s" % key[0] if key[0] else "")
        if len(members) < 2:
            continue
        members.sort(key=lambda m: (m.v, m.u))
        first = members[0]
        du = _grid_shift(sc, first.u)
        dv = _grid_shift(sc, first.v)
        if abs(du) > sc.tol_pos or abs(dv) > sc.tol_pos:
            for m in members:
                before = m.state()
                m.u += du
                m.v += dv
                out.append(_finding("off_grid", m,
                                    "row '%s' is off the %.2f m grid" % (rid, sc.grid),
                                    before, m.state()))
        for m in members:
            moved.add(m)
    for it in sc.items:
        if it in moved or not it.use_grid or (it.on_ring and _constrained(it)):
            continue
        before = it.state()
        du = _grid_shift(sc, it.u)
        dv = _grid_shift(sc, it.v)
        if abs(du) > sc.tol_pos or abs(dv) > sc.tol_pos:
            it.u += du if abs(du) > sc.tol_pos else 0.0
            it.v += dv if abs(dv) > sc.tol_pos else 0.0
            out.append(_finding("off_grid", it,
                                "%s is off the %.2f m grid" % (it.name, sc.grid),
                                before, it.state()))
    return out


def rule_rotation(sc):
    out = []
    if sc.rot_step <= 0:
        return out
    for it in sc.items:
        if not it.snap_rotation or (it.on_ring and _constrained(it)):
            continue
        before = it.state()
        target = wrap180(snap(it.yaw, sc.rot_step))
        tilt_bad = []
        for k, val in sorted(it.other_rot.items()):
            t = snap(val, sc.rot_step)
            if abs(val - t) > sc.tol_rot:
                tilt_bad.append((k, val, t))
        if abs(wrap180(it.yaw - target)) > sc.tol_rot or tilt_bad:
            it.yaw = target
            for k, _val, t in tilt_bad:
                it.other_rot[k] = t
            msg = "%s rotation is not on the %g deg step" % (it.name, sc.rot_step)
            if tilt_bad:
                msg += " (tilt components %s)" % ", ".join(
                    "%s %.1f->%g" % ("xyz"[k], v, t) for k, v, t in tilt_bad)
            out.append(_finding("rotation_not_snapped", it, msg,
                                before, it.state()))
    return out


def advisories(sc):
    out = []
    a, b = sc.frame["horiz"]
    if sc.arrival is not None and abs(sc.arrival["u"]) > sc.tol_pos:
        out.append(_advice("arrival_off_axis", "arrival", "arrival",
                           "arrival point is %.1f cm off the focal axis"
                           % (abs(sc.arrival["u"]) * 100)))
    rows = {}
    for it in sc.items:
        if it.row is not None and _constrained(it) and it.use_grid:
            rows.setdefault((_hkey(it), str(it.row)), []).append(it)
    for key in sorted(rows):
        members = rows[key]
        rid = key[1] + (" in %s" % key[0] if key[0] else "")
        if len(members) < 2 or sc.grid <= 0:
            continue
        along = _row_layout(members)
        ts = sorted(getattr(m, along) for m in members)
        gap = (ts[-1] - ts[0]) / (len(ts) - 1)
        if abs(gap - snap(gap, sc.grid)) > sc.tol_pos:
            out.append(_advice("row_gap_off_grid", None, str(rid),
                               "row '%s' gap is %.3f m, not a multiple of the %.2f m "
                               "grid; only its first member is on grid"
                               % (rid, gap, sc.grid)))
    for it in sc.items:
        if it.role == "hero" and sc.arrival is not None:
            mu, mv = sc.main_pose(it)[:2]
            du = mu - sc.arrival["u"]
            dv = mv - sc.arrival["v"]
            if math.hypot(du, dv) > 1e-6:
                d = sc.arrival["dir"]
                ang = math.degrees(math.atan2(du * d[1] - dv * d[0],
                                              du * d[0] + dv * d[1]))
                if abs(ang) > sc.hero_view_max:
                    out.append(_advice(
                        "hero_out_of_view", it.id, it.name,
                        "%s is %.1f deg off the arrival view direction (max %g)"
                        % (it.name, abs(ang), sc.hero_view_max)))
        if it.interact:
            bounds = it.raw.get("bounds")
            if bounds:
                up = sc.frame["up"]
                top = float(bounds["max"][up]) - sc.origin[up]
                lo, hi = sc.interact_height
                if not (lo <= top <= hi):
                    out.append(_advice(
                        "interact_height", it.id, it.name,
                        "%s top surface is at %.2f m; standing VR reach is "
                        "comfortable between %.2f and %.2f m" % (it.name, top, lo, hi)))
        if it.asymmetric is not None:
            out.append(_advice("intentional_asymmetry", it.id, it.name,
                               "excluded from symmetry rules: %s" % it.asymmetric))
    return out


def run(doc, max_passes=4):
    """Audit a scene document. Returns (scene, findings, advice)."""
    sc = Scene(doc)
    findings = []
    advice = []
    for _ in range(max_passes):
        first = advice if not findings else None  # advice once, on the first pass
        pass_findings = []
        pass_findings += rule_axis(sc)
        pass_findings += rule_floors(sc, first)
        pass_findings += rule_supports(sc, first)
        pass_findings += rule_rows(sc)
        pass_findings += rule_rings(sc, first)
        pass_findings += rule_levels(sc)
        pass_findings += rule_pairs(sc, first)
        pass_findings += rule_grid(sc)
        pass_findings += rule_rotation(sc)
        # Drop changes below tolerance that came from rounding.
        pass_findings = [f for f in pass_findings if _significant(sc, f)]
        if not pass_findings:
            break
        for f in pass_findings:
            # a host that moves carries everything placed in its frame
            carried = sc.descendants(sc.by_id[f["object"]])
            if carried:
                f["carried"] = [c.id for c in carried]
                f["message"] += " (%d attached object%s move%s with it)" % (
                    len(carried), "" if len(carried) == 1 else "s",
                    "s" if len(carried) == 1 else "")
        findings.extend(pass_findings)
    else:
        advice.append(_advice("not_converged", None, "layout",
                              "rules still disagree after %d passes; check "
                              "conflicting tags (row spacing vs grid, pairs vs rows)"
                              % max_passes))
    advice.extend(advisories(sc))
    return sc, findings, advice


def _significant(sc, f):
    d = f["delta"]
    pos = max(abs(d["lateral_cm"]), abs(d["forward_cm"]), abs(d["up_cm"])) / 100.0
    return pos > EPS_POS or abs(d["yaw_deg"]) > EPS_ROT or "tilt" in f["message"]


def suggested_transforms(sc):
    """One entry per object whose world transform changes, with the change
    in the main axis frame. Objects carried by a moved host are included."""
    out = []
    for it in sc.items:
        now, start = sc.main_pose(it), it.start_main
        moved = (max(abs(now[k] - start[k]) for k in range(3)) > 1e-9
                 or abs(wrap180(now[3] - start[3])) > 1e-9
                 or it.other_rot != it.start_rot)
        if not moved:
            continue
        pos = [r6(c) for c in sc.world_position(it)]
        rot = [r6(c) for c in sc.world_rotation(it)]
        out.append({
            "object": it.id, "name": it.name,
            "position": pos, "rotation": rot,
            "from_position": [r6(float(c)) for c in it.raw.get("position", [0, 0, 0])],
            "from_rotation": [r6(float(c)) for c in it.raw.get("rotation", [0, 0, 0])],
            "total_delta": {
                "lateral_cm": r6((now[0] - start[0]) * 100),
                "forward_cm": r6((now[1] - start[1]) * 100),
                "up_cm": r6((now[2] - start[2]) * 100),
                "yaw_deg": r6(wrap180(now[3] - start[3])),
            },
        })
    return out


def fixed_document(sc):
    doc = copy.deepcopy(sc.doc)
    for raw, it in zip(doc.get("objects") or [], sc.items):
        new_pos = sc.world_position(it)
        old_pos = [float(c) for c in raw.get("position", [0, 0, 0])]
        raw["position"] = [r6(c) for c in new_pos]
        raw["rotation"] = [r6(c) for c in sc.world_rotation(it)]
        b = raw.get("bounds")
        if b:
            shift = [new_pos[k] - old_pos[k] for k in range(3)]
            b["min"] = [r6(b["min"][k] + shift[k]) for k in range(3)]
            b["max"] = [r6(b["max"][k] + shift[k]) for k in range(3)]
    doc["fixed_by"] = "layout_audit.py"
    return doc


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

RULE_TITLES = [
    ("off_axis", "Off-axis hero or axis objects"),
    ("not_square_to_axis", "Hero or axis objects not square to the axis"),
    ("off_floor", "Objects floating above or sunk into their floor"),
    ("off_support", "Objects floating above or sunk into what they rest on"),
    ("support_rotation", "Objects turned relative to what they rest on"),
    ("mirror_mismatch", "Mirror-pair mismatches"),
    ("ring_off_radius", "Ring members off the radius"),
    ("ring_phase", "Rings turned away from their declared alignment"),
    ("ring_uneven_spacing", "Uneven angular spacing on a ring"),
    ("ring_not_facing_centre", "Ring members not facing the centre"),
    ("row_misaligned", "Row members out of line"),
    ("uneven_spacing", "Uneven spacing in rows"),
    ("height_mismatch", "Misaligned heights"),
    ("row_rotation_mismatch", "Row rotation mismatches"),
    ("off_grid", "Off-grid positions"),
    ("rotation_not_snapped", "Rotations not on the step"),
]


def report_json(sc, findings, advice, source=None):
    counts = {}
    for f in findings:
        counts[f["rule"]] = counts.get(f["rule"], 0) + 1
    return {
        "format": FORMAT + "/report",
        "source": source,
        "frame": sc.frame_name,
        "settings": {"grid_m": sc.grid, "rotation_step_deg": sc.rot_step,
                     "tolerance_position_m": sc.tol_pos,
                     "tolerance_rotation_deg": sc.tol_rot,
                     "tolerance_spacing": sc.tol_spacing},
        "objects": len(sc.items),
        "finding_count": len(findings),
        "counts": counts,
        "findings": findings,
        "advice": advice,
        "suggested": suggested_transforms(sc),
    }


def _fmt_delta(d):
    parts = []
    for key, unit in (("lateral_cm", "cm lateral"), ("forward_cm", "cm forward"),
                      ("up_cm", "cm up")):
        if abs(d[key]) >= 0.05:
            parts.append("%+.1f %s" % (d[key], unit))
    if abs(d["yaw_deg"]) >= 0.05:
        parts.append("%+.1f deg yaw" % d["yaw_deg"])
    return ", ".join(parts) or "tilt only"


def _fmt_vec(v):
    return "(%s)" % ", ".join("%.3f" % c for c in v)


def report_markdown(rep):
    lines = []
    src = rep.get("source") or "scene"
    lines.append("# Layout audit: %s" % src)
    lines.append("")
    s = rep["settings"]
    lines.append("Frame `%s`, grid %.2f m, rotation step %g deg, tolerance %.0f cm / "
                 "%.1f deg / %.0f%% spacing. %d objects checked."
                 % (rep["frame"], s["grid_m"], s["rotation_step_deg"],
                    s["tolerance_position_m"] * 100, s["tolerance_rotation_deg"],
                    s["tolerance_spacing"] * 100, rep["objects"]))
    lines.append("")
    if not rep["findings"]:
        lines.append("No findings. Every tagged object is on its axis, pair, row, "
                     "grid and rotation step within tolerance.")
        lines.append("")
    else:
        lines.append("%d findings. Deltas are the change the fix applies "
                     "(lateral = across the axis, forward = along it)."
                     % rep["finding_count"])
        lines.append("")
        by_rule = {}
        for f in rep["findings"]:
            by_rule.setdefault(f["rule"], []).append(f)
        for rule, title in RULE_TITLES:
            items = by_rule.get(rule)
            if not items:
                continue
            lines.append("## %s (%d)" % (title, len(items)))
            lines.append("")
            lines.append("| Object | Problem | Fix |")
            lines.append("|---|---|---|")
            for f in items:
                lines.append("| `%s` | %s | %s |" % (f["name"], f["message"],
                                                     _fmt_delta(f["delta"])))
            lines.append("")
    if rep["suggested"]:
        lines.append("## Suggested transforms")
        lines.append("")
        lines.append("| Object | Position now | Position fixed | Rotation now | Rotation fixed |")
        lines.append("|---|---|---|---|---|")
        for t in rep["suggested"]:
            lines.append("| `%s` | %s | %s | %s | %s |" % (
                t["name"], _fmt_vec(t["from_position"]), _fmt_vec(t["position"]),
                _fmt_vec(t["from_rotation"]), _fmt_vec(t["rotation"])))
        lines.append("")
    if rep["advice"]:
        lines.append("## Advice (not auto-fixed)")
        lines.append("")
        for a in rep["advice"]:
            lines.append("- `%s`: %s" % (a["rule"], a["message"]))
        lines.append("")
    return "\n".join(lines)


def _xml(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _footprint(sc, raw, shift=(0.0, 0.0)):
    b = raw.get("bounds")
    a, bi = sc.frame["horiz"]
    if not b:
        return None
    corners = []
    for ca, cb in ((b["min"][a], b["min"][bi]), (b["max"][a], b["min"][bi]),
                   (b["max"][a], b["max"][bi]), (b["min"][a], b["max"][bi])):
        p = [0.0, 0.0, 0.0]
        p[a], p[bi] = ca, cb
        p[sc.frame["up"]] = sc.origin[sc.frame["up"]]
        u, v, _h = sc.to_frame(p)
        corners.append((u + shift[0], v + shift[1]))
    return corners


def render_svg(sc, findings, title=""):
    """Top-down plan in the axis frame: up on the page is the forward axis."""
    pts = []
    def footprint(it, shift=(0.0, 0.0)):
        # a sub-axis marker's bounds cover its whole group; draw it as a point
        return None if it.role == "subaxis" else _footprint(sc, it.raw, shift)

    for it in sc.items:
        fp = footprint(it)
        pts.extend(fp or [(it.start_main[0], it.start_main[1])])
    if sc.arrival is not None:
        pts.append((sc.arrival["u"], sc.arrival["v"]))
    if not pts:
        pts = [(0.0, 0.0)]
    pad = 1.5
    umin = min(p[0] for p in pts) - pad
    umax = max(p[0] for p in pts) + pad
    vmin = min(p[1] for p in pts) - pad
    vmax = max(p[1] for p in pts) + pad
    half = max(abs(umin), abs(umax))
    umin, umax = -half, half  # keep the axis in the middle of the page
    scale = max(20.0, min(80.0, 900.0 / max(umax - umin, vmax - vmin)))
    head = 74
    width = (umax - umin) * scale
    height = (vmax - vmin) * scale + head

    def X(u):
        return (u - umin) * scale

    def Y(v):
        return head + (vmax - v) * scale

    o = []
    o.append('<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" '
             'viewBox="0 0 %.1f %.1f" font-family="Helvetica, Arial, sans-serif">'
             % (width, height, width, height))
    o.append('<rect width="100%" height="100%" fill="#fbfaf7"/>')
    o.append('<text x="12" y="22" font-size="15" fill="#222">%s</text>' % _xml(title))
    o.append('<text x="12" y="42" font-size="11" fill="#555">grid %.2f m, bold lines every 1 m; '
             'red dashed line = focal axis, orange = sub-axes</text>' % sc.grid)
    o.append('<text x="12" y="58" font-size="11" fill="#555">red ring = finding; '
             'green dashed outline = fixed position</text>')
    # grid
    if sc.grid > 0:
        k0 = int(math.floor(umin / sc.grid))
        k1 = int(math.ceil(umax / sc.grid))
        for k in range(k0, k1 + 1):
            u = k * sc.grid
            major = abs(u - round(u)) < 1e-6
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="%s"/>' % (X(u), Y(vmax), X(u), Y(vmin),
                                              "#c9c4b8" if major else "#ebe7de",
                                              "1" if major else "0.5"))
        k0 = int(math.floor(vmin / sc.grid))
        k1 = int(math.ceil(vmax / sc.grid))
        for k in range(k0, k1 + 1):
            v = k * sc.grid
            major = abs(v - round(v)) < 1e-6
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" '
                     'stroke-width="%s"/>' % (X(umin), Y(v), X(umax), Y(v),
                                              "#c9c4b8" if major else "#ebe7de",
                                              "1" if major else "0.5"))
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#d0342c" '
             'stroke-width="1.5" stroke-dasharray="8 5"/>' % (X(0), Y(vmax), X(0), Y(vmin)))
    for rid in sorted(sc.rings, key=str):
        cu, cv, radius = sc.rings[rid]
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#1f6fb2" '
                 'stroke-width="1.2" stroke-dasharray="6 4"/>'
                 % (X(cu), Y(cv), radius * scale))
        o.append('<text x="%.1f" y="%.1f" font-size="10" fill="#1f6fb2" '
                 'text-anchor="middle">%s</text>' % (X(cu), Y(cv + radius) - 4, _xml(rid)))
    for it in sc.items:
        if it.role != "subaxis":
            continue
        # sub-axis: dashed line from its origin along its forward, as far as its members
        u0, v0, _h, yaw = sc.main_pose(it)
        fu, fv = sc.uv_front(yaw)
        reach = max([1.0] + [m.v + 1.0 for m in sc.children.get(it.id, [])])
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#e07b00" '
                 'stroke-width="1.5" stroke-dasharray="8 5"/>'
                 % (X(u0), Y(v0), X(u0 + fu * reach), Y(v0 + fv * reach)))
    flagged = set(f["object"] for f in findings)
    fixed_shift = {}
    for it in sc.items:
        now = sc.main_pose(it)
        fixed_shift[it.id] = (now[0] - it.start_main[0], now[1] - it.start_main[1])
    for it in sc.items:
        if it.role == "floor":
            continue
        fp = footprint(it)
        colour = "#d0342c" if it.id in flagged else "#5a5f66"
        if fp:
            o.append('<polygon points="%s" fill="%s" fill-opacity="0.18" stroke="%s" '
                     'stroke-width="1"/>' % (" ".join("%.1f,%.1f" % (X(u), Y(v)) for u, v in fp),
                                             colour, colour))
        else:
            o.append('<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>'
                     % (X(it.start_main[0]), Y(it.start_main[1]), colour))
        s = fixed_shift[it.id]
        if fp and (abs(s[0]) > EPS_POS or abs(s[1]) > EPS_POS):
            # fixed position, also for objects carried by a moved host
            fp2 = footprint(it, s)
            o.append('<polygon points="%s" fill="none" stroke="#2e8b57" '
                     'stroke-width="1.2" stroke-dasharray="4 3"/>'
                     % " ".join("%.1f,%.1f" % (X(u), Y(v)) for u, v in fp2))
        if it.id in flagged:
            if fp:
                us = [p[0] for p in fp]
                vs = [p[1] for p in fp]
                r = max(max(us) - min(us), max(vs) - min(vs)) * 0.5 * scale + 8
                cx, cy = X(0.5 * (max(us) + min(us))), Y(0.5 * (max(vs) + min(vs)))
            else:
                r, cx, cy = 12, X(it.start_main[0]), Y(it.start_main[1])
            o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#d0342c" '
                     'stroke-width="2"/>' % (cx, cy, r))
            o.append('<text x="%.1f" y="%.1f" font-size="10" fill="#b0221b" '
                     'text-anchor="middle">%s</text>' % (cx, cy - r - 4, _xml(it.name)))
    if sc.arrival is not None:
        ax, ay = X(sc.arrival["u"]), Y(sc.arrival["v"])
        o.append('<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="#1f6fb2"/>'
                 % (ax, ay - 9, ax - 7, ay + 6, ax + 7, ay + 6))
        o.append('<text x="%.1f" y="%.1f" font-size="10" fill="#1f6fb2">arrival</text>'
                 % (ax + 10, ay + 4))
    o.append("</svg>")
    return "\n".join(o)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("scene", help="scene export JSON (level-composition/1)")
    p.add_argument("--out", help="directory for report.md, report.json and layout.svg")
    p.add_argument("--svg", action="store_true", help="also write layout.svg")
    p.add_argument("--fix", metavar="OUT_JSON", help="write corrected scene JSON")
    p.add_argument("--strict", action="store_true",
                   help="exit with code 2 when there are findings")
    p.add_argument("--quiet", action="store_true", help="no summary on stdout")
    args = p.parse_args(argv)

    with open(args.scene, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    sc, findings, advice = run(doc)
    rep = report_json(sc, findings, advice, source=os.path.basename(args.scene))
    md = report_markdown(rep)
    if args.out:
        if not os.path.isdir(args.out):
            os.makedirs(args.out)
        with open(os.path.join(args.out, "report.json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=2)
            fh.write("\n")
        with open(os.path.join(args.out, "report.md"), "w", encoding="utf-8") as fh:
            fh.write(md)
        if args.svg:
            with open(os.path.join(args.out, "layout.svg"), "w", encoding="utf-8") as fh:
                fh.write(render_svg(sc, findings, "Layout audit: %s (%d findings)"
                                    % (os.path.basename(args.scene), len(findings))))
    elif args.svg:
        sys.stderr.write("--svg needs --out\n")
    if args.fix:
        with open(args.fix, "w", encoding="utf-8") as fh:
            json.dump(fixed_document(sc), fh, indent=2)
            fh.write("\n")
    if not args.quiet:
        if args.out:
            print("%d findings, %d advice -> %s" % (len(findings), len(advice), args.out))
        else:
            print(md)
        if args.fix:
            print("fixed scene -> %s" % args.fix)
    return 2 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
