# level-composition

An agent skill for placing objects in 3D and VR levels on purpose, plus a
small audit tool that measures the result.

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
the Blender adapter. Top row: the player's view from the entrance. Bottom
row: a top view with the focal axis and a 1 m grid; rings mark the objects
the audit flagged (red) and moved (green). Details in [Proof](#proof).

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

It also gives advice it does not fix: a row whose gap is not a multiple of
the grid, the hero more than 15° off the view from the arrival point, an arrival point off the axis, interactive surfaces
outside 0.8 to 1.4 m, pairs without exactly two members, rings with a
different member count than declared, and a list of objects tagged as
intentionally asymmetric.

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
the intended layout, and renders both files with Cycles from the same two
cameras. The errors imitate what an agent typing coordinates gets wrong. Their
exact values live in `tools/proof/lab_scene.py`, `tools/proof/ring_scene.py`
and `tools/proof/build_demo.py`, and the tests check that each one is found
with that value and that nothing else is flagged.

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

All three demos are built to be fixable: the intended layouts sit on the grid
and their pairs, rows and rings agree with each other. A real level with
conflicting tags can need more than one pass or a human decision.

To rebuild them (one Blender process at a time, a few minutes on an Apple
silicon laptop):

```sh
BLENDER=/path/to/blender LC_TEXTURES=/path/to/polyhaven-textures sh tools/proof/run_proof.sh
# or only some: sh tools/proof/run_proof.sh lab ring
```

`LC_TEXTURES` is optional. The hall and the ring chamber used the CC0 Poly
Haven textures [Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02),
[Rock Face 03](https://polyhaven.com/a/rock_face_03) and
[Metal Plate](https://polyhaven.com/a/metal_plate); they are not included in
this repository. Without them the script uses plain colours. The lab uses no
image textures.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

42 tests: the rules one by one, including the ring rules (spacing,
radius, facing, height, a member across the 0°/360° seam, facing out or not
at all, a ring without a centre marker, the count advice, a Unity-frame ring);
the planted errors of all three demos (each must be found with the right
delta, and nothing else flagged), also on the Blender exports committed in
`docs/proof`; `audit(fix(x))` is clean and `fix(fix(x)) == fix(x)`; the Unity
and Godot axis conventions; a rotated axis; the command line; and a Blender
round trip per demo that is skipped when Blender is not installed. They pass
on Python 3.11 (Blender's bundled Python) and 3.15.

## What is verified and what is not

- The audit, its tests and the Blender adapter have been run, including the
  full proof pipeline above in Blender 4.5.3.
- The Unity adapter, including its ring fields, compiles against the Unity
  6000.5 reference assemblies (`UnityEngine.CoreModule`,
  `UnityEditor.CoreModule`, `UnityEngine.JSONSerializeModule`) with `mcs`,
  but it has not been run inside the Unity Editor. Treat it as untested until
  someone does.
- The Godot adapter has not been run or parsed by Godot (or by any GDScript
  linter). Expect small fixes. The same goes for its ring tags.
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
docs/LINKEDIN_POST.md      draft announcement
```

## License

MIT, see [LICENSE](LICENSE). The rendered images in `docs/proof` are released
under the same license.
