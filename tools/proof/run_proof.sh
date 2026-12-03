#!/bin/sh
# Rebuild the before/after proof from scratch.
#   BLENDER=/path/to/blender LC_TEXTURES=/path/to/polyhaven sh tools/proof/run_proof.sh
# LC_TEXTURES is optional (plain colours without it).
set -eu
cd "$(dirname "$0")/../.."
BLENDER="${BLENDER:-blender}"
SKILL=skills/level-composition
ADAPTER=$SKILL/adapters/blender/level_composition_blender.py
AUDIT=$SKILL/scripts/layout_audit.py
OUT=docs/proof
mkdir -p build "$OUT"

for v in design before; do
  "$BLENDER" -b --factory-startup --python tools/proof/build_demo.py -- --variant $v --out build/$v.blend
  "$BLENDER" -b build/$v.blend --factory-startup --python "$ADAPTER" -- export build/$v.json
done

python3 "$AUDIT" build/design.json --strict --quiet
python3 "$AUDIT" build/before.json --out "$OUT/audit_before" --svg --fix build/before.fixed.json

# apply the fix to the BEFORE .blend through the adapter, then export it again
"$BLENDER" -b build/before.blend --factory-startup --python "$ADAPTER" -- apply build/before.fixed.json --save-as "$PWD/build/after.blend"
"$BLENDER" -b build/after.blend --factory-startup --python "$ADAPTER" -- export build/after.json
python3 "$AUDIT" build/after.json --out "$OUT/audit_after" --svg --strict
python3 tools/proof/residuals.py build/design.json build/after.json > "$OUT/residuals.md"
cp build/before.json "$OUT/scene_before.json"
cp build/before.fixed.json "$OUT/scene_fixed.json"

"$BLENDER" -b build/before.blend --factory-startup --python tools/proof/render_views.py -- \
  --label BEFORE --scene build/before.json --flagged "$OUT/audit_before/report.json" --ring red --out "$OUT/before"
"$BLENDER" -b build/after.blend --factory-startup --python tools/proof/render_views.py -- \
  --label AFTER --scene build/after.json --flagged "$OUT/audit_before/report.json" --ring green --out "$OUT/after"
"$BLENDER" -b --factory-startup --python tools/proof/composite.py -- \
  "$OUT/before_eye.png" "$OUT/after_eye.png" "$OUT/before_top.png" "$OUT/after_top.png" "$OUT/before_after.png"
echo "proof written to $OUT"
