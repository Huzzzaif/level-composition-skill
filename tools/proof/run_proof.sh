#!/bin/sh
# Rebuild the before/after proofs from scratch.
#   BLENDER=/path/to/blender LC_TEXTURES=/path/to/polyhaven sh tools/proof/run_proof.sh [hall] [lab] [ring]
# With no arguments all three examples are rebuilt. LC_TEXTURES is optional
# (plain colours without it). Runs one Blender process at a time.
set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
BLENDER="${BLENDER:-blender}"
SKILL=skills/level-composition
ADAPTER=$SKILL/adapters/blender/level_composition_blender.py
AUDIT=$SKILL/scripts/layout_audit.py

blender() { "$BLENDER" -b --factory-startup "$@"; }

# build design and BEFORE, audit, apply the fix through the adapter, re-export,
# re-audit, compare with the design and render both files from the same cameras
pipeline() {  # name, build dir, output dir, renders dir, build command...
  name=$1; W=$2; OUT=$3; R=$4; shift 4
  mkdir -p "$W" "$OUT" "$R"
  for v in design before; do
    blender --python "$@" --variant $v --out "$W/$v.blend"
    blender "$W/$v.blend" --python "$ADAPTER" -- export "$W/$v.json"
  done
  python3 "$AUDIT" "$W/design.json" --strict --quiet
  python3 "$AUDIT" "$W/before.json" --out "$OUT/audit_before" --svg --fix "$W/before.fixed.json"
  blender "$W/before.blend" --python "$ADAPTER" -- apply "$W/before.fixed.json" --save-as "$PWD/$W/after.blend"
  blender "$W/after.blend" --python "$ADAPTER" -- export "$W/after.json"
  python3 "$AUDIT" "$W/after.json" --out "$OUT/audit_after" --svg --strict
  python3 tools/proof/residuals.py "$W/design.json" "$W/after.json" > "$OUT/residuals.md"
  cp "$W/before.json" "$OUT/scene_before.json"
  cp "$W/before.fixed.json" "$OUT/scene_fixed.json"
  blender "$W/before.blend" --python tools/proof/render_views.py -- \
    --label BEFORE --scene "$W/before.json" --flagged "$OUT/audit_before/report.json" --ring red --out "$R/before"
  blender "$W/after.blend" --python tools/proof/render_views.py -- \
    --label AFTER --scene "$W/after.json" --flagged "$OUT/audit_before/report.json" --ring green --out "$R/after"
  blender --python tools/proof/composite.py -- \
    "$R/before_eye.png" "$R/after_eye.png" "$R/before_top.png" "$R/after_top.png" "$R/before_after.png"
  echo "$name proof written to $OUT"
}

[ $# -gt 0 ] || set -- hall lab ring
for example in "$@"; do
  case $example in
    # the temple hall keeps its full-size PNGs in docs/proof
    hall) pipeline hall build docs/proof docs/proof tools/proof/build_demo.py -- ;;
    # the lab and ring chamber keep only the web JPEG; full PNGs stay in build/
    lab|ring)
      pipeline $example build/$example docs/proof/$example build/$example \
        tools/proof/build_scene.py -- --scene $example
      cp build/$example/before_after_web.jpg docs/proof/$example/before_after_web.jpg ;;
    *) echo "unknown example: $example (hall, lab or ring)" >&2; exit 1 ;;
  esac
done
