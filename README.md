# level-composition

An agent skill for placing objects in 3D and VR levels on purpose, plus a
small audit tool that measures the result.

![Before and after: a 157-object observatory hub turned 30 degrees off the world axes, with 32 planted errors, then after the audit's fix](docs/proof/stress/before_after_web.jpg)

*Stress test: an observatory and museum hub of 157 tagged objects, turned 30°
off the world axes, on three floor levels (a pit 1.2 m down, the entrance
floor, a mezzanine 4 m up), with two wings on their own sub-axes and items
resting on cases and pedestals. Planted: 32 errors, including a whole wing
(31 objects) turned 3° and shifted 40 cm, an exit gate that is off the axis,
turned and floating at once, an inner ring turned 8° against the outer one, a
pedestal across the 0°/360° seam, and errors of 1.5 cm and 0.8° just over
tolerance. Also planted, and correctly left alone: six errors just under
tolerance (0.6 to 0.8 cm, 0.3 to 0.4°), and a reception desk set to one side
off the grid and the rotation step and a toppled statue, both tagged as
intentional. Audit: 39 findings before, 0
after, no false positives or misses; after the fix every other object is
within 0.002 cm of the design. The eye view barely changes, and the 1 to
2 cm errors cannot be seen at this size; the mezzanine view shows the rings
in the pit, and the top view marks every finding. Breakdown in
[findings.md](docs/proof/stress/findings.md).*

![Before and after: a science lab with planted placement errors, then after the audit's fix](docs/proof/lab/before_after_web.jpg)

*Science lab. Planted: demo table 30 cm off the axis and turned 8°, the
front-right station 30 cm into the centre aisle, a microscope turned 20°,
another floating 10 cm, a stool 30 cm off its bench, a window 40 cm high, a
poster 45 cm out of step. Audit: 11 findings before, 0 after.*

![Before and after: a round puzzle chamber with planted errors, then after the fix](docs/proof/ring/before_after_web.jpg)

*Ring chamber. Planted: one pedestal 7° along the ring (gaps of 52° and 38°
instead of 45°), one 30 cm outside the ring, one floating 10 cm, one turned
20° away from the centre, the centre device turned 12°, one brazier 40 cm
further in than its partner, the exit gate 30 cm off the axis. Audit: 8
findings before, 0 after.*

![Before and after: a temple hall with seven small errors, then after the fix](docs/proof/before_after_web.jpg)

*Temple hall. Planted: hero 18 cm off the axis and turned 7°, a pillar 12 cm
out of step, a brazier 4 cm high, a bench turned 3°, the back arch 6 cm off
the axis, a bench 7 cm ahead of its partner. Audit: 7 findings before, 0
after. Most of these are too small to see in the eye view.*

In each image the left half is the file as built, with the errors, and the
right half is the same file after `layout_audit.py --fix` was applied through
the Blender adapter. Top row: the player's view from the entrance (the
stress test adds a view from its mezzanine). Bottom row: a top view with the
focal axis and a grid; rings mark the objects the audit flagged (red) and
moved (green), and in the stress test blue rings mark the intentional ones.
Details in [Proof](#proof).

## The problem

When an AI agent builds a level, it types coordinates. They are usually close
but not exact: the centrepiece ends up 18 cm off the aisle, one of two lamps
sits 4 cm higher than the other, a bench is turned 3°, the gaps between
pillars differ by a few percent. Each error is small in a list of numbers and
obvious to a player standing in the room, especially in VR. This skill gives
the agent a placement method (focal axis first, then mirror pairs, rows, grid
and rotation steps) and a checker that reports every deviation in
centimetres and degrees, with the corrected transform.

## Install

With the [skills CLI](https://github.com/vercel-labs/skills) (installs into
the current project; add `-g` for all projects, `-a claude-code` to pick the
agent):

```sh
npx skills add Huzzzaif/level-composition-skill --skill level-composition
```

By hand, copy the skill folder into your user or project skills directory:

```sh
git clone https://github.com/Huzzzaif/level-composition-skill
cp -r level-composition-skill/skills/level-composition ~/.claude/skills/
# or, for one project:
cp -r level-composition-skill/skills/level-composition .claude/skills/
```

As a Claude Code plugin (the repo is also a one-plugin marketplace):

```
/plugin marketplace add Huzzzaif/level-composition-skill
/plugin install level-composition@huzzzaif-level-composition
```

The agent loads the skill when you ask it to place or review objects in a
scene. You can also name it: "use the level-composition skill".

## Usage

The audit runs on a JSON export of the scene. Tag the objects that have a
layout relationship (hero, mirror pair, row, ring, height group), export, audit,
apply the fix.

```sh
python3 skills/level-composition/scripts/layout_audit.py scene.json \
    --out audit/ --svg --fix scene.fixed.json
```

This writes `audit/report.md`, `audit/report.json`, `audit/layout.svg` and
`scene.fixed.json`. Add `--strict` to exit with code 2 when anything is
found. Python 3 standard library only.

### Blender

Tags are custom properties named `lc_role`, `lc_pair`, `lc_row`, `lc_ring`, `lc_level`
and so on. An Empty with `lc_role = "layout"` marks the axis (location = origin,
local +Y = forward); an Empty with `lc_role = "arrival"` marks the door.

```sh
blender -b level.blend --python skills/level-composition/adapters/blender/level_composition_blender.py -- export scene.json
python3 skills/level-composition/scripts/layout_audit.py scene.json --out audit --svg --fix scene.fixed.json
blender -b level.blend --python skills/level-composition/adapters/blender/level_composition_blender.py -- apply scene.fixed.json --save
```

### Unity

Copy `adapters/unity/Runtime/LayoutTag.cs` and
`adapters/unity/Editor/LevelCompositionUnity.cs` into your project (the
second one inside an `Editor` folder). Add a `LayoutTag` component to each
object that matters, plus one with role `layout` (its forward is the axis)
and optionally one with role `arrival`. Then use Tools > Level Composition >
Export Scene JSON and Apply Fixed JSON, or run it in batch mode:

```sh
Unity -batchmode -quit -projectPath . \
  -executeMethod LevelComposition.LevelCompositionUnity.ExportBatch \
  -lcScene Assets/Scenes/Level.unity -lcOut Temp/level.json
Unity -batchmode -quit -projectPath . \
  -executeMethod LevelComposition.LevelCompositionUnity.ApplyBatch \
  -lcScene Assets/Scenes/Level.unity -lcIn Temp/level.fixed.json
```

### Godot 4

Open `adapters/godot/level_composition_godot.gd` in the Script Editor, set
`MODE` and the paths at the top, and use File > Run. Tags are node metadata
(`lc_role`, `lc_pair`, ...). The node with `lc_role = "layout"` marks the axis
(its -Z is forward).

### Other engines

Write the JSON described in
[references/scene-format.md](skills/level-composition/references/scene-format.md)
and read the fixed file back.

## What the audit checks

| Rule | What it means | Default tolerance |
|---|---|---|
| `off_axis` | A hero or axis object is not on the focal axis | 1 cm |
| `not_square_to_axis` | A hero or axis object is not turned a multiple of 90° to the axis | 0.5° |
| `mirror_mismatch` | Two paired objects are not mirror images across the axis (position, height, yaw) | 1 cm, 0.5° |
| `row_misaligned` | A member of a row is out of line | 1 cm |
| `uneven_spacing` | Gaps in a row differ from the mean gap | 2 % |
| `ring_off_radius` | A ring member is not at the ring's radius | 1 cm |
| `ring_uneven_spacing` | A ring member is off its slot (slots are 360°/n apart) | 1 cm of arc |
| `ring_not_facing_centre` | A ring member is not turned toward the ring's centre | 0.5° |
| `height_mismatch` | Objects in one row, ring or height group sit at different heights | 1 cm |
| `row_rotation_mismatch` | A member of a row is turned differently from the rest | 0.5° |
| `off_grid` | A floor position is not on the grid (a row moves as one unit, so only its first member is checked) | 0.25 m grid, 1 cm |
| `rotation_not_snapped` | A rotation is not on the step | 15° step, 0.5° |
| `off_floor` | An object tagged with a floor is floating above it or sunk into it (bounds bottom vs floor height) | 1 cm |
| `off_support` | An object resting on another (`on`) is floating above its top or sunk into it | 1 cm |
| `support_rotation` | An object resting on another is turned relative to it (`align`) or off the step | 0.5° |
| `ring_phase` | A whole ring is turned away from its declared phase or from the ring it should line up with | 1 cm of arc |

Wings and side rooms can have their own sub-axis (`role: subaxis`); their
members are checked in that frame and move with it, so a wing that drifted
as a whole comes back as one move.

It also gives advice it does not fix: a row whose gap is not a multiple of
the grid, the hero more than 15° off the view from the arrival point, an arrival point off the axis, interactive surfaces
outside 0.8 to 1.4 m, pairs without exactly two members, rings with a
different member count than declared, floors used but not declared, supports
without a `top`, rings whose `ring_align` cannot line up, and a list of
objects tagged as intentionally asymmetric.

The skill itself (SKILL.md and `references/`) covers what the audit cannot
check: choosing the axis, balancing a room that should not be mirrored, VR
comfort ranges, and puzzle readability (one idea per beat, readable without
text, teach then test then twist).

## Proof

Everything in [docs/proof](docs/proof) comes from `tools/proof/run_proof.sh`
in headless Blender 4.5. For each example the script builds the intended
layout from primitives, builds a BEFORE copy with the planted errors listed
below, exports it, audits it, applies `--fix` to the BEFORE `.blend` through
the Blender adapter, exports again, audits again, compares every object with
the intended layout, and renders both files with Cycles from the same cameras
(two per example, three for the stress test). The errors imitate what an
agent typing coordinates gets wrong. Their exact values live in
`tools/proof/stress_scene.py`, `tools/proof/lab_scene.py`,
`tools/proof/ring_scene.py` and `tools/proof/build_demo.py`, and the tests check that each one is found
with that value and that nothing else is flagged.

### Stress test

[docs/proof/stress](docs/proof/stress): the three examples below are single
rooms on one axis. This one is built to break that. The whole building is
turned 30° in the world and its origin is not at the world origin. An
entrance hall (gate, two colonnades of five columns, two pairs of statues,
twenty wall lamps on two heights, a reception desk) leads to a rotunda with a
sunken pit: an orrery in the middle, an inner ring of 6 pedestals, an outer
ring of 12 each carrying an artifact, benches and a stair down. A mezzanine
4 m up carries six telescopes facing out and four benches, reached by two
stairs. Two mirrored wings leave the rotunda at ±60°, each on its own
sub-axis, each with a 3 × 4 grid of display cases with one item on each, a
meteorite at the far end and six wall lamps. The Blender hierarchy follows
the tags: wing members are children of the wing's sub-axis empty, items are
children of their case or pedestal.

The audit needed four additions for this scene, each with unit tests:
floors (`floor`), sub-axes (`subaxis`), objects resting on others (`on`) and
ring alignment (`ring_align`, `ring_phase`). Two smaller changes: a pair
with an intentionally asymmetric member is skipped instead of reported as
incomplete, and changes under 0.1 mm or 0.001° count as float noise, since a
turned axis spreads Blender's float32 rounding over both floor coordinates.
The Blender adapter now applies parents before children: with the fixed file
in reverse order, the old adapter left 79 findings in the result.

| Object | Change in BEFORE |
|---|---|
| Wing_R (sub-axis) | turned 3° about the middle of its case grid and shifted 40 cm; its 12 cases, 12 items, 6 lamps and meteorite move with it |
| Exit_Gate | 22 cm left of the axis, turned 4°, floating 6 cm |
| Orrery (hero) | 1.5 cm right of the axis |
| Pedestal_O0 | at 358.8° instead of 0° on the outer ring |
| Pedestal_O3 | at 95° instead of 90° |
| Pedestal_O7 | 25 cm outside the ring |
| Pedestal_O9 | turned 10° away from the centre |
| Pedestal_O5 | sunk 3 cm into the pit floor |
| Artifact_O6 | floating 5 cm above its pedestal |
| Inner ring (6 pedestals) | all turned 8° off the outer ring's slots |
| Statue_R1 | 60 cm ahead of its partner (visible from the door) |
| Statue_R2 | turned 0.8° |
| Column_L2 | 25 cm into the hall |
| Lamp_L_low_3 | 35 cm forward (gaps 3.35 and 2.65 m instead of 3 m) |
| Lamp_R_high_2 | at the low lamp height, 2.25 m too low |
| Pit_Bench_R_front | 10 cm out of mirror |
| Telescope_2 | floating 12 cm above the mezzanine |
| Mezz_Stairs_R | turned 0.8° |
| Mezz_Bench_L_front | floating 1.5 cm |
| Arch_R (wing entrance) | 12 cm out of mirror |
| Case_R_c2_r3 | 20 cm off the right wing's sub-axis (on top of the wing's drift) |
| Item_R_c2_r1, Item_R_c1_r4 | sunk 3 cm; floating 1.5 cm |
| Case_L_c1_r2 | 30 cm out of its column |
| Case_L_c3_r2 | turned 6° |
| Item_L_c3_r3, Item_L_c2_r4 | floating 8 cm; turned 25° on its case |
| WLamp_L_L2 | 30 cm out of step |
| Meteorite_L | 10 cm off its sub-axis, turned 5° |

Not flagged, as intended: the entrance gate 0.8 cm off the axis, a column
0.7 cm out of line, the pit stair turned 0.4°, a telescope turned 0.3°, a
mezzanine bench sunk 0.6 cm and an item floating 0.6 cm (tolerance is 1 cm
and 0.5°); the telescopes and benches on the mezzanine, 4 m above the
entrance floor; and the reception desk and the toppled statue, tagged
`asymmetric` and `free`, which the report lists with their
reasons and the fix does not touch.

[audit_before/report.md](docs/proof/stress/audit_before/report.md) has 39
findings: the wing drift is one finding on the wing's sub-axis marker that
carries 31 objects, the inner ring gives one `ring_phase` finding per
pedestal, and a case or pedestal that moves carries its item without a
finding for the item.
[audit_after/report.md](docs/proof/stress/audit_after/report.md) has none.
[findings.md](docs/proof/stress/findings.md) has the counts by rule, the
planted list next to what was reported, and the distance from the design
after the fix: the six under-tolerance errors stay as planted, and every
other object is within 0.002 cm and 0.0001° (Blender's float32 rounding).

### Science lab

[docs/proof/lab](docs/proof/lab): twelve benches in four columns and three
rows with a 1.4 m centre aisle on the focal axis. Each bench has a
microscope, a desk lamp and a stool. The demo table and the whiteboard sit on
the axis; windows run along the left wall, cabinets with posters above them
along the right. Lit by ceiling panels.

| Object | Change in BEFORE |
|---|---|
| Demo_Table (hero) | 30 cm right of the axis, turned 8° |
| Bench, microscope, lamp and stool at row 1, column 3 | all 30 cm left, into the centre aisle |
| Scope_r1_c2 | turned 20° |
| Scope_r2_c3 | 10 cm above the bench top |
| Stool_r2_c2 | 30 cm right of its bench |
| Window_L2 | 40 cm higher than the other three windows |
| Poster_R2 | 45 cm forward, so the gaps are 2.95 m and 2.05 m instead of 2.5 m |

[audit_before/report.md](docs/proof/lab/audit_before/report.md) has 11
findings on 10 objects, each with the delta above; the moved station counts
once per object.
[audit_after/report.md](docs/proof/lab/audit_after/report.md) has none, and
[residuals.md](docs/proof/lab/residuals.md) shows every object back on the
intended layout.

### Ring chamber

[docs/proof/ring](docs/proof/ring): a round chamber 17 m across. Eight
pedestals stand on a 4 m ring at 22.5° + k × 45°, each over a square floor
socket and turned to face the puzzle device in the centre. The device faces
the entrance, two braziers flank the entrance path, and an exit gate stands
on the axis in the far wall. Lit by the procedural sky, a sun and the
braziers.

| Object | Change in BEFORE |
|---|---|
| Pedestal_2 | at 74.5° instead of 67.5° (moved along the ring and turned with it), so the gaps are 52° and 38° |
| Pedestal_5 | 30 cm outside the ring |
| Pedestal_4 | 10 cm above the floor |
| Pedestal_7 | turned 20° away from the centre |
| Puzzle_Device (hero) | turned 12° |
| Brazier_R | 40 cm further in than Brazier_L |
| Exit_Gate | 30 cm left of the axis |

[audit_before/report.md](docs/proof/ring/audit_before/report.md) has 8
findings on 7 objects. Pedestal_2 gets two: the fix moves it back to its slot,
then turns it 7° so it faces the centre from there.
[audit_after/report.md](docs/proof/ring/audit_after/report.md) has none, and
[residuals.md](docs/proof/ring/residuals.md) shows every object back on the
intended layout. The three ring rules were added to the audit for this
example; the hall and the lab do not use them.

### Temple hall

The first example, in [docs/proof](docs/proof). A hall with two rows of
pillars, benches, braziers and a puzzle pedestal on the axis.

| Object | Change in BEFORE |
|---|---|
| Puzzle_Pedestal (hero) | 18 cm right of the axis, turned 7° |
| Pillar_L3 | 12 cm forward, so the left row's gaps are 3.12 m and 2.88 m (4 % uneven) |
| Brazier_Hero_R | 4 cm higher than the other three braziers |
| Bench_L2 | turned 3° |
| Back_Arch | 6 cm left of the axis |
| Bench_R1 | 7 cm forward of its partner |

[audit_before/report.md](docs/proof/audit_before/report.md) has 7 findings on
6 objects, [audit_after/report.md](docs/proof/audit_after/report.md) none,
and [residuals.md](docs/proof/residuals.md) shows every object within
0.001 cm and 0.001° of the intended design. Changes of 4 cm or 3° are hard to
see in the eye view; that is what the lab and ring examples are for. The
full-size PNGs are kept for this example only
([before_after.png](docs/proof/before_after.png)); the other two keep the
1600 px JPEG.

All four demos are built to be fixable: the intended layouts sit on the grid
and their pairs, rows and rings agree with each other. A real level with
conflicting tags can need more than one pass or a human decision.

To rebuild them (one Blender process at a time, a few minutes on an Apple
silicon laptop):

```sh
BLENDER=/path/to/blender LC_TEXTURES=/path/to/polyhaven-textures sh tools/proof/run_proof.sh
# or only some: sh tools/proof/run_proof.sh lab ring
sh tools/proof/run_proof.sh stress
```

`LC_TEXTURES` is optional. The hall and the ring chamber used the CC0 Poly
Haven textures [Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02),
[Rock Face 03](https://polyhaven.com/a/rock_face_03) and
[Metal Plate](https://polyhaven.com/a/metal_plate); they are not included in
this repository. Without them the script uses plain colours. The lab uses no
image textures. The stress test also uses
[Rock Face 03](https://polyhaven.com/a/rock_face_03),
[Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02) and
[Rocks Ground 02](https://polyhaven.com/a/rocks_ground_02) (CC0, Poly Haven),
with Blender's procedural sky and a sun.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

79 tests. In `tests/test_stress.py`: floors (floating, sunk, an upper floor
that is only "floating" if the levels are ignored, centre pivots, unknown
floors), sub-axes (a member off its sub-axis, rotation measured from the
sub-axis, a drifted wing fixed as one unit, and the known limit when the
members drift without their marker), supports (floating, sunk, turned,
carried along when the support moves, a missing `top`), ring phase (an inner
ring turned 8°, across the seam, a declared phase, steps that cannot line
up), the same wing drift and support errors in the Unity and Godot frames,
a pair with an intentional member, float noise on a turned axis, and the
stress scene itself (every planted error found with its delta, nothing else,
the under-tolerance and intentional objects left alone, the fix back to the
design, that removing the intentional tags would get those objects moved,
and the committed Blender export). In `tests/test_layout_audit.py` and
`tests/test_blender_roundtrip.py`, the original 42 tests: the rules one by one, including the ring rules (spacing,
radius, facing, height, a member across the 0°/360° seam, facing out or not
at all, a ring without a centre marker, the count advice, a Unity-frame ring);
the planted errors of all three demos (each must be found with the right
delta, and nothing else flagged), also on the Blender exports committed in
`docs/proof`; `audit(fix(x))` is clean and `fix(fix(x)) == fix(x)`; the Unity
and Godot axis conventions; a rotated axis; the command line; and a Blender
round trip per demo that is skipped when Blender is not installed (the
stress round trip applies the fixed file in reverse order to check that
parents are set before children). They pass
on Python 3.11 (Blender's bundled Python) and 3.15.

## What is verified and what is not

- The audit, its tests and the Blender adapter have been run, including the
  full proof pipeline above in Blender 4.5.3.
- The Unity adapter, including its ring fields, compiles against the Unity
  6000.5 reference assemblies (`UnityEngine.CoreModule`,
  `UnityEditor.CoreModule`, `UnityEngine.JSONSerializeModule`) with `mcs`,
  but it has not been run inside the Unity Editor. Treat it as untested until
  someone does. The floor, sub-axis and support fields added for the stress
  test (`floor`, `subaxis`, `restsOn`, `align`, `top`, `ringPhase`,
  `ringAlign`) and the parents-first apply were compile-checked against the
  6000.4.0f1 assemblies only.
- Group drift is found through the sub-axis marker. If a wing's members
  moved and its marker did not (they are not its children in the engine),
  the audit fixes them member by member, and a drift over half a grid cell
  lands on the wrong cell. A test pins this.
- `ring_align` rounds to the nearest slot of the other ring, so a ring turned
  by more than half of that ring's step is put on the next slot, not the
  intended one.
- The support check covers height and yaw, not where on the top surface an
  object sits.
- The Godot adapter has not been run or parsed by Godot (or by any GDScript
  linter). Expect small fixes. The same goes for its ring, floor, sub-axis
  and support tags and its parents-first apply.
- The `npx skills` and `/plugin` commands were checked against a local copy
  (`npx skills add <path> --list` finds the skill; `claude plugin validate`
  passes for the plugin and marketplace files). The GitHub forms are
  untested until the repository is public.
- The audit cannot read intent. It only knows what the tags say. It does not
  judge visual weight, sightlines past occluders, lighting or whether a
  puzzle is fun.
- Rotations are treated as one Euler triple per object with yaw on the up
  axis. Strongly tilted objects should be tagged `free`.
- The rotation step is one value per scene, so 15° props and 90° walls in the
  same export are both held to the same step.
- Tested versions: Python 3.11 and 3.15, Blender 4.5.3. The Godot script
  targets Godot 4.2 or later.

## Repository layout

```
skills/level-composition/
  SKILL.md                 workflow, defaults, tags
  references/              rules, VR comfort, puzzle readability, JSON format
  scripts/layout_audit.py  the audit (stdlib Python)
  adapters/                Blender, Unity, Godot export and apply
tests/                     unittest suite
tools/proof/               demo scenes, renders and the pipeline script
docs/proof/                temple hall images and audit reports
docs/proof/lab/, ring/     the lab and ring chamber examples
docs/proof/stress/         the stress test: composite, reports, findings.md
docs/LINKEDIN_POST.md      draft announcement
```

## License

MIT, see [LICENSE](LICENSE). The rendered images in `docs/proof` are released
under the same license.
