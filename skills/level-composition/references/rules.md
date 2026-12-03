# Placement rules

These are the rules `layout_audit.py` checks, with the reasoning and the
manual method for engines without an adapter. Lengths are metres, angles
degrees.

## Frame of reference

Work in the axis frame, not in world coordinates:

- `u` (lateral): distance to the right of the focal axis. Negative is left.
- `v` (forward): distance along the axis from its origin toward the hero.
- `h` (up): height above the axis origin.
- yaw relative to the axis: object yaw minus the axis heading.

If the axis is aligned with a world axis (the usual case) the conversion is a
relabelling. If the room is rotated, convert first, place in `u, v`, then
convert back. Mixing the two is how a "symmetric" pair ends up 7 cm out.

## Axis objects

The hero sits at `u = 0`. Its yaw relative to the axis is a multiple of 90°
so its edges are parallel to the walls and the runner. The audit checks
`|u| <= 1 cm` and the yaw within 0.5° of a multiple of 90°. It does not know
which face is the front; turning the readable face toward the arrival point
is your job.

Arches, windows, altars and doors behind the hero are `role: axis` and follow
the same rule. A hero centred in front of an off-centre arch still looks
wrong.

## Mirror pairs

For a pair `A` (left) and `B` (right):

```
B.u = -A.u      B.v = A.v      B.h = A.h      B.yaw_rel = -A.yaw_rel
```

The yaw rule assumes the object's front points along the engine's forward
axis (Blender +Y, Unity +Z, Godot -Z). For objects modelled facing sideways,
set `mirror_yaw: false` and check the yaw by eye.

When the two disagree, the fix keeps one and mirrors it onto the other. The
reference is, in order: the member tagged `anchor: true`; the member whose
values already sit on the grid and rotation step; the first member in the
file.

## Rows

A row is three or more objects along one line, parallel or perpendicular to
the axis. The audit:

1. Lines them up on the median of their perpendicular coordinate.
2. Checks every gap against the mean gap `(last - first) / (n - 1)`. If any
   gap is more than 2 % off, it keeps the two end objects and spreads the
   rest evenly.
3. Sets one height (median) and one yaw (median).
4. Snaps the row to the grid as a unit, so spacing survives.

Choose a gap that is a multiple of the grid (3.0 m on a 0.25 m grid, not
2.9 m). Otherwise the row cannot be both even and on grid. The audit keeps
the even spacing, puts only the first member on the grid, and reports a
`row_gap_off_grid` advice.

## Rings

Use a ring for objects arranged around a centre: pedestals around a puzzle,
chairs around a round table, columns in a rotunda. Tag each member
`ring: <id>`, and put a marker at the centre with `role: ring` and the same
`ring` id. The marker may set `ring_radius` (metres), `ring_count` (how many
members there should be) and `ring_facing` (`in`, the default, `out` or
`none`). Without a marker the centre is the mean of the members' positions,
which one stray member drags along, so use a marker.

The audit:

1. Moves each member onto the radius: `ring_radius`, or the median distance
   from the centre.
2. Checks the angles. With `n` members the slots are `360 / n` degrees
   apart. The ring's rotation is the median of each member's offset from its
   slot, so one stray member does not pull the others. A member whose arc
   distance from its slot is over the position tolerance moves back to it.
3. Sets one height (median).
4. Turns each member so its front (Blender +Y, Unity +Z, Godot -Z) faces the
   centre, or faces away with `ring_facing: out`.

Ring members are exempt from grid snapping and the rotation step, since the
ring sets their positions and yaws. Do not also tag them as pairs or rows.
Put the centre marker on the axis and on the grid. A ring centred on the axis
is mirror-symmetric when one member sits on the axis or the axis passes
exactly between two members: with 8 members, a first slot at 0° or 22.5°.
The audit does not check that; look at the top view. If the member count does
not match `ring_count`, the audit reports it as advice, since it cannot add
or remove objects.

### Ring phase

An evenly spaced ring can still be turned the wrong way as a whole: an inner
ring of 6 that should line up with an outer ring of 12 but sits 8° off. The
member spacing is fine, so the steps above find nothing. Declare the intent
on the centre marker:

- `ring_phase: <deg>` fixes the angle of the first slot (measured from the
  forward axis toward the right).
- `ring_align: <ring id>` puts every slot of this ring on a slot of the other
  ring (same frame). The phase is rounded to the nearest slot of the other
  ring, so a turn of more than half its step lands on the next slot. If this
  ring's step is not a multiple of the other ring's step, only some slots can
  line up and the audit says so as advice.

When the whole ring is off by more than the position tolerance (as arc
length), every member moves along the ring and turns with it, and each gets
a `ring_phase` finding.

## Height groups

`level: <id>` puts objects at one height: wall lights, shelf items, every
brazier in a room. Three or more members use the median. Two members use the
cleaner value (on a whole centimetre), then the mean.

## Floors

`floor: <id>` says the object stands on that floor. Declare each floor with a
marker object (`role: floor`, the same `floor` id, placed at the floor
height) or in `layout.floors` (`{"mezzanine": 4.0}`, metres above the
origin). The audit checks that the bottom of the object's bounds sits at the
floor height, within the position tolerance, and moves it up or down if not
(`off_floor`). The bottom comes from the bounds, so centre pivots work. If an
export has no bounds, the pivot is taken as the bottom.

A level with a sunken pit and a mezzanine has three floors. A telescope 4 m
up on the mezzanine is correct when tagged `floor: mezzanine` and floating
4 m when tagged with the ground floor; tag every object with the floor it
really stands on. Wall-mounted and hanging objects get no `floor` tag.

## Sub-axes and groups

A wing, a side room or a booth often has its own axis, turned against the
main one. Give it a marker object with `role: subaxis` (its position is the
sub-axis origin, its front the sub-axis direction) and tag each member
`subaxis: <marker id>`. The members are then held in the marker's frame:

- `role: axis` and `role: hero` mean on the sub-axis and square to it.
- Rows, pairs, rings and height groups are scoped to the sub-axis: a pair is
  mirrored across the sub-axis, a row runs along or across it. Group ids only
  need to be unique within one frame.
- Grid and rotation snapping are measured from the marker.

The marker itself is an object of the main frame, so the main rules check
it: tag two mirrored wings `pair: wings`, put the marker on the grid and on
the rotation step. When the marker is wrong, the fix moves the marker, and
every member moves with it as one rigid unit (the finding lists them under
`carried`). A wing that drifted 40 cm and turned 3° comes back as one move
instead of dozens of row and grid fixes that would tear it apart.

This only works when the members moved with the marker, which is what
happens when they are its children in the engine. If the members drifted and
the marker did not, the audit sees members out of place in a correct frame
and fixes them one rule at a time; a drift larger than half a grid cell then
snaps to the wrong cell. Parent group members to the marker.

## Objects resting on others

`on: <support id>` says the object rests on another one: a vase on a table,
an exhibit on a case. The support carries `top: <m>`, the height of its top
surface above its pivot (needed because the support's bounds include what
it carries). The object is held in the support's frame, so when a fix moves
or turns the support, the object comes along with no finding of its own.

The audit checks that the object's bottom is on the top surface
(`off_support`, floating or sunk) and its yaw relative to the support
(`support_rotation`): square to the support with `align: true`, otherwise on
the rotation step. The step alone would send an item turned 25° to 30°, not
back to 0°, so use `align` for things that should line up with their
support. The audit does not check where on the top surface the object sits.

Objects carried this way are left out of the grid, the rotation step and the
floor check; their support is checked instead.

## Grid

Only the floor plane is snapped. Heights are not, because an object resting
on the floor with a centre pivot sits at half its height, which is rarely on
any grid. Default grid 0.25 m. Tag wall-mounted or scattered objects
`grid: false` or `free: true`.

## Rotation step

All Euler components snap to the step: 15° by default. The step is one value
per scene (`layout.rotation_step`). To hold architecture to 90° while props
use 15°, audit the two groups as separate exports, or check the
architecture's yaw by eye. Yaw snaps relative to the axis; tilt
components snap in world space. The audit reads one Euler triple per object
and assumes upright objects; strongly tilted props should be `free`.

## Balance without mirroring

When a mirror is wrong for the space (a window on one side, a door on the
other) balance visual weight instead: a large object near the axis on one
side can balance a smaller object further out on the other. The audit has no
model of visual weight. Tag such objects `asymmetric: "<reason>"`, and check
the top view by eye.

`asymmetric` lifts the symmetry rules only: axis, rows, rings, height groups
and pairs. If one member of a pair is asymmetric, the pair is not checked at
all and its partner keeps its own place. The grid and the rotation step still
apply; for something knocked over on purpose, also tag it `free: true`. The
report lists every asymmetric object with its reason.

## Export noise

Engine transforms are float32, and a turned axis spreads that error over
both floor coordinates: about 0.002 cm on a 50 m level. The audit treats
changes under 0.1 mm or 0.001° as noise, not findings.

## Two views, every time

Top-down orthographic, with the axis drawn, shows alignment. The player's eye
view from the arrival point shows what the player sees first. A layout that
passes the audit can still hide the hero behind a pillar; only the eye view
shows that.
