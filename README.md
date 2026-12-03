# level-composition

An agent skill for placing objects in 3D and VR levels on purpose, plus a
small audit tool that measures the result.

![Before and after: the same hall with seven placement errors, then after the audit's fix](docs/proof/before_after_web.jpg)

*Left: a demo hall with seven deliberate placement errors of the kind agents
make. Right: the same file after `layout_audit.py --fix` was applied through
the Blender adapter. Top row is the player's view from the door; bottom row is
a top view with the focal axis and a 1 m grid.
[Full-size PNG](docs/proof/before_after.png).*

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
layout relationship (hero, mirror pair, row, height group), export, audit,
apply the fix.

```sh
python3 skills/level-composition/scripts/layout_audit.py scene.json \
    --out audit/ --svg --fix scene.fixed.json
```

This writes `audit/report.md`, `audit/report.json`, `audit/layout.svg` and
`scene.fixed.json`. Add `--strict` to exit with code 2 when anything is
found. Python 3 standard library only.

### Blender

Tags are custom properties named `lc_role`, `lc_pair`, `lc_row`, `lc_level`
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
| `height_mismatch` | Objects in one row or height group sit at different heights | 1 cm |
| `row_rotation_mismatch` | A member of a row is turned differently from the rest | 0.5° |
| `off_grid` | A floor position is not on the grid (a row moves as one unit, so only its first member is checked) | 0.25 m grid, 1 cm |
| `rotation_not_snapped` | A rotation is not on the step | 15° step, 0.5° |

It also gives advice it does not fix: a row whose gap is not a multiple of
the grid, the hero more than 15° off the view from the arrival point, an arrival point off the axis, interactive surfaces
outside 0.8 to 1.4 m, pairs without exactly two members, and a list of
objects tagged as intentionally asymmetric.

The skill itself (SKILL.md and `references/`) covers what the audit cannot
check: choosing the axis, balancing a room that should not be mirrored, VR
comfort ranges, and puzzle readability (one idea per beat, readable without
text, teach then test then twist).

## Proof

Everything in [docs/proof](docs/proof) comes from one run of
`tools/proof/run_proof.sh` in headless Blender 4.5. Lighting is Blender's
procedural sky plus a sun and the braziers' point lights. The script builds the
intended hall from primitives, builds a BEFORE copy with these changes,
exports it, audits it, applies `--fix` to the BEFORE `.blend` through the
Blender adapter, exports again, audits again, and renders both files with
Cycles from the same cameras.

| Object | Change in BEFORE |
|---|---|
| Puzzle_Pedestal (hero) | 18 cm right of the axis, turned 7° |
| Pillar_L3 | 12 cm forward, so the left row's gaps are 3.12 m and 2.88 m (4 % uneven) |
| Brazier_Hero_R | 4 cm higher than the other three braziers |
| Bench_L2 | turned 3° |
| Back_Arch | 6 cm left of the axis |
| Bench_R1 | 7 cm forward of its partner |

Results:

- [audit_before/report.md](docs/proof/audit_before/report.md): 7 findings on
  6 objects, each with the exact delta listed above.
  [layout.svg](docs/proof/audit_before/layout.svg) is the plan view.
- [audit_after/report.md](docs/proof/audit_after/report.md): 0 findings.
- [residuals.md](docs/proof/residuals.md): after the fix, every object is
  within 0.001 cm and 0.001° of the intended design.

Some of the changes (4 cm, 3°) are hard to see in the eye-level render. That
is the point of measuring instead of eyeballing, but it also means the image
alone undersells them; the reports have the numbers. The demo is built to be
fixable: its intended layout sits on the grid and its pairs and rows are
consistent. A real level with conflicting tags can need more than one pass or
a human decision.

To rebuild it:

```sh
BLENDER=/path/to/blender LC_TEXTURES=/path/to/polyhaven-textures sh tools/proof/run_proof.sh
```

`LC_TEXTURES` is optional. The renders used the CC0 Poly Haven textures
[Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02),
[Rock Face 03](https://polyhaven.com/a/rock_face_03) and
[Metal Plate](https://polyhaven.com/a/metal_plate); they are not included in
this repository. Without them the script uses plain colours.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

27 tests: the rules one by one, the seven demo perturbations (each must be
found with the right delta, and nothing else flagged), `audit(fix(x))` is
clean, `fix(fix(x)) == fix(x)`, the Unity and Godot axis conventions, a
rotated axis, the command line, and a Blender round trip that is skipped when
Blender is not installed. They pass on Python 3.11 (Blender's bundled Python)
and 3.15.

## What is verified and what is not

- The audit, its tests and the Blender adapter have been run, including the
  full proof pipeline above in Blender 4.5.3.
- The Unity adapter compiles against the Unity 6000.5 reference assemblies
  (`UnityEngine.CoreModule`, `UnityEditor.CoreModule`,
  `UnityEngine.JSONSerializeModule`) with `mcs`, but it has not been run
  inside the Unity Editor. Treat it as untested until someone does.
- The Godot adapter has not been run or parsed by Godot (or by any GDScript
  linter). Expect small fixes.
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
tools/proof/               demo scene, renders and the pipeline script
docs/proof/                before/after images and audit reports
docs/LINKEDIN_POST.md      draft announcement
```

## License

MIT, see [LICENSE](LICENSE). The rendered images in `docs/proof` are released
under the same license.
