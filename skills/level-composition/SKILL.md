---
name: level-composition
description: Use when placing, arranging or moving objects, props, furniture, puzzles or rooms in a 3D or VR scene (Unity, Blender, Godot, Unreal, three.js or any engine), when writing code or tool calls that set object positions or rotations, and when reviewing a level layout or screenshot for alignment. Gives a placement workflow (focal axis, mirrored pairs, grid and rotation snapping, rows, heights), numeric defaults, VR comfort ranges, puzzle readability rules, and a stdlib Python audit that measures off-axis, unmirrored, unevenly spaced, off-ring, off-grid and unsnapped objects and writes a corrected transform file. Handles turned axes, sub-axes (wings), multiple floors and objects resting on other objects.
---

# Level composition

Place objects from a declared structure, then measure. Do not type coordinates
that "look about right". Small errors such as a hero 18 cm off centre, a lamp
4 cm too high or a bench turned 3° are easy for a player to see and hard to
spot in a list of numbers.

## Workflow

1. Pick the focal axis before placing anything. Write down its origin, its
   forward direction (from the arrival point toward the hero) and the arrival
   point. In most rooms the axis runs from the main door to the hero object.
2. Place the hero (the puzzle, altar, console or reward) on the axis, square
   to it (yaw a multiple of 90° relative to the axis), with its readable face
   toward the arrival point.
3. Place everything else as mirror pairs across the axis, or balance it by
   visual weight if a mirror is wrong for the space. Compute the partner:
   lateral offset negated, forward and height equal, yaw negated relative to
   the axis.
4. Snap: floor positions to the grid, rotations to the step. Compute values
   from the grid (for example `x = 3.5`, `y = 3 + i * 3`) instead of typing
   them one by one.
5. Align rows (columns, lights, seats) on one line with equal gaps, one
   height and one yaw. Put objects around a centre on a ring: one radius,
   equal angles (`360 / n`), one height, each turned to face the centre.
   Compute them in the axis frame, `(u, v) = centre + r * (sin a, cos a)`
   with `a = phase + i * 360 / n`, rather than typing each one.
6. Rooms with more than one floor, wings on their own axis, or objects
   standing on other objects: tag `floor`, `subaxis` and `on` (see Tags and
   [references/rules.md](references/rules.md)), and parent group members to
   their sub-axis in the engine so a group moves as one.
7. Asymmetry is allowed only on purpose. Tag the object with the reason
   (`asymmetric: "light comes from the window"`) so the audit leaves it alone
   and the reason is visible to the next person.
8. Export the scene and run the audit (below). Fix every finding, by applying
   `--fix` or by hand, then run it again until it reports zero findings.
9. Look at two views before calling the layout done: a top-down orthographic
   view with the axis drawn, and the player's eye view from the arrival
   point. Check the hero is centred in the second one.

## Defaults

Use these unless the project states its own. All lengths in metres.

| Setting | Default | Notes |
|---|---|---|
| Floor grid | 0.25 m | 0.5 m or 1 m for large spaces; 0.05 m for tabletop detail |
| Rotation step | 15° | One value per scene; for 90° architecture, audit it as a separate export |
| Position tolerance | 1 cm | Anything larger is a finding |
| Rotation tolerance | 0.5° | |
| Equal spacing tolerance | 2 % of the mean gap | |
| Eye height (standing VR) | 1.6 m | Seated: 1.2 m |
| Comfortable reach | 0.5 to 0.7 m from the chest | Interactive surfaces 0.8 to 1.4 m above the floor |
| Hero in view at arrival | within ±15° of the forward view | No head turn needed to find it |

Details and reasons: [references/rules.md](references/rules.md) and
[references/vr-comfort.md](references/vr-comfort.md).

## Tags

The audit cannot guess intent. Tag objects (custom properties in Blender,
the `LayoutTag` component in Unity, node metadata in Godot, or the `tags`
object in the JSON):

| Tag | Meaning |
|---|---|
| `role: hero` | On the axis, square to it, visible from the arrival point |
| `role: axis` | On the axis and square to it (arches, windows, altars) |
| `pair: <id>` | Two objects mirrored across the axis |
| `row: <id>` | Three or more objects in a straight, evenly spaced line |
| `level: <id>` | Objects that share one height |
| `ring: <id>` | Objects on one circle, evenly spaced, facing its centre |
| `role: ring` | Marks a ring's centre (with the same `ring` id); optional `ring_radius`, `ring_count`, `ring_facing` (`in`, `out`, `none`), `ring_phase` (deg) or `ring_align` (another ring id) |
| `floor: <id>` | Stands on that floor; a marker with `role: floor` and the same id sits at the floor height |
| `role: subaxis` | Origin and direction of a sub-axis (a wing, a side room) |
| `subaxis: <id>` | Placed in that sub-axis's frame; moves with it |
| `on: <id>` | Rests on that object (which carries `top: <m>`); moves with it; `align: true` keeps it square to it |
| `asymmetric: <reason>` | Left out of symmetry rules on purpose (its pair is not checked); add `free: true` to also skip grid and rotation |
| `free: true` | No grid or rotation snapping (rubble, clutter) |
| `grid: false` | No grid snapping only |
| `interact: true` | Check standing reach height |
| `anchor: true` | Reference member of a pair when the two disagree |

One marker object with `role: layout` gives the axis origin and forward
direction (and optional `grid`, `rotation_step`). One with `role: arrival`
marks the player's entry point.

## Audit

`scripts/layout_audit.py` is plain Python 3 with no dependencies.

```sh
python3 scripts/layout_audit.py scene.json --out audit/ --svg --fix scene.fixed.json
```

It writes `audit/report.md`, `audit/report.json` and `audit/layout.svg` (top
view with axis, grid, red rings on findings and green outlines at the fixed
positions), and `scene.fixed.json` with corrected transforms. `--strict`
exits with code 2 when there are findings, for CI.

Checks, in the order the fix applies them: hero and axis objects on the axis
and square to it; objects on their floor; objects resting on their support
and turned with it; rows in line, evenly spaced, one height and one yaw;
rings on one radius, in phase, evenly spaced, one height, facing the centre;
height groups; mirror pairs; floor grid; rotation step (ring members are
exempt from the last two). Objects on a sub-axis are checked in its frame,
and a fix to a sub-axis or a support carries everything on it. Advice that is not
auto-fixed: row gaps that are not a multiple of the grid, hero outside the
arrival view cone, arrival off the axis,
interactive surfaces outside reach height, pairs without two members, rings
whose member count differs from `ring_count`.

Engine adapters export the JSON and apply the fixed file back:

- Blender: `adapters/blender/level_composition_blender.py`
  (`blender -b level.blend --python level_composition_blender.py -- export scene.json`,
  then `-- apply scene.fixed.json --save`)
- Unity: `adapters/unity/` (menu Tools > Level Composition, or
  `-executeMethod LevelComposition.LevelCompositionUnity.ExportBatch`)
- Godot 4: `adapters/godot/level_composition_godot.gd` (EditorScript, File > Run)

For any other engine, write the JSON described in
[references/scene-format.md](references/scene-format.md).

## When the audit and the design disagree

The fix is mechanical. It keeps the member of a pair that already sits on the
grid, keeps the end points of a row and spreads the middle evenly, and uses
the median height of a group. If that is not what you meant, tag the
reference (`anchor: true`) or the exception (`asymmetric`), re-run, and say
which findings you left in place and why.

## Puzzle readability

A layout can be perfectly symmetric and still unreadable. For puzzles:

- One idea per beat. Each room or puzzle asks one new question.
- Readable without text. The player should see what can be touched, what
  changed when they touched it, and what the goal state looks like.
- Teach, test, twist. First a safe version of the mechanic, then a version
  that needs it, then one that combines it with something known.
- Put the goal in sight from the entrance; put the first interactive piece
  within reach of the first step in.
- Give feedback within 100 ms of an action (sound, light, motion).

More in [references/puzzle-readability.md](references/puzzle-readability.md).

## Reporting back

When you hand a layout back, give the audit result (finding count before and
after), list any intentional asymmetry with its reason, and attach or describe
the top-down and eye-level views. Do not say a layout is aligned without a
zero-finding audit or a stated reason for each remaining finding.
