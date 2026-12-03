"""Compare the fixed layout with the intended design, object by object.

    python3 residuals.py build/design.json build/after.json > docs/proof/residuals.md
"""

import json
import math
import sys


def main(design_path, after_path):
    with open(design_path) as fh:
        design = dict((o["id"], o) for o in json.load(fh)["objects"])
    with open(after_path) as fh:
        after = dict((o["id"], o) for o in json.load(fh)["objects"])
    rows = []
    worst_pos = worst_rot = 0.0
    for oid in sorted(design):
        d, a = design[oid], after.get(oid)
        if a is None:
            rows.append("| `%s` | missing after fix | |" % oid)
            continue
        dp = math.sqrt(sum((a["position"][k] - d["position"][k]) ** 2 for k in range(3)))
        dr = max(abs((a["rotation"][k] - d["rotation"][k] + 180) % 360 - 180)
                 for k in range(3))
        worst_pos, worst_rot = max(worst_pos, dp), max(worst_rot, dr)
        rows.append("| `%s` | %.3f | %.3f |" % (oid, dp * 100, dr))
    print("# Residuals: fixed layout vs intended design")
    print()
    print("Distance between each object in the BEFORE scene after `--fix` was applied "
          "in Blender and the same object in the intended design.")
    print()
    print("Largest position error: %.3f cm. Largest rotation error: %.3f deg."
          % (worst_pos * 100, worst_rot))
    print()
    print("| Object | Position error (cm) | Rotation error (deg) |")
    print("|---|---|---|")
    print("\n".join(rows))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
