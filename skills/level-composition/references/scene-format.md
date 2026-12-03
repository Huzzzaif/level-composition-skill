# Scene JSON format (level-composition/1)

The audit reads one JSON object. Engine adapters write it; for other engines,
write it yourself. Units are metres and degrees, world space.

```json
{
  "format": "level-composition/1",
  "frame": "blender",
  "unit": "m",
  "layout": {
    "origin": [0, 0, 0],
    "forward": [0, 1, 0],
    "grid": 0.25,
    "rotation_step": 15,
    "tolerance": {"position": 0.01, "rotation": 0.5, "spacing": 0.02},
    "hero_view_max_deg": 15,
    "interact_height": [0.8, 1.4]
  },
  "arrival": {"position": [0, 1, 1.6], "forward": [0, 1, 0]},
  "objects": [
    {
      "id": "Puzzle_Pedestal",
      "name": "Puzzle_Pedestal",
      "position": [0.18, 10, 0],
      "rotation": [0, 0, 7],
      "scale": [1, 1, 1],
      "bounds": {"min": [-0.7115, 9.1085, 0], "max": [1.0715, 10.8915, 1.1]},
      "tags": {"role": "hero", "interact": true}
    }
  ]
}
```

## Fields

`frame` sets the axis conventions:

| frame | up | floor plane | yaw component | object front |
|---|---|---|---|---|
| `blender` | Z | X, Y | rotation[2] | +Y |
| `unity` | Y | X, Z | rotation[1] | +Z |
| `godot` | Y | X, Z | rotation[1] | -Z |

There is no Unreal adapter. Unreal is Z up, left-handed, X forward, so its
transforms can be written in the `unity` frame: Unity x = Unreal Y, Unity
y = Unreal Z, Unity z = Unreal X, and Unity yaw (rotation[1]) = Unreal yaw.
Convert centimetres to metres. This mapping has not been tested.

`layout.forward` is a world vector; only its floor-plane part is used. All
`layout` fields except `origin` and `forward` are optional and default to the
values shown.

`objects[].id` must be unique; adapters use it to find the object again when
applying a fix (Blender object name, Unity hierarchy path, Godot node path).
`bounds` is the world axis-aligned box of the object and its children; it is
used for the SVG and the reach-height check and is optional.

A ring centre is an object with `"tags": {"role": "ring", "ring": "<id>"}`
and optionally `"ring_radius": 4.0`, `"ring_count": 8` and
`"ring_facing": "in"`; its members carry `"ring": "<id>"`. In Blender and
Godot the centre is usually an Empty or a plain node, so its bounds are a
single point.

`tags` are described in SKILL.md. Untagged objects are still checked for
grid and rotation step unless `free: true`. Adapters only export objects that
carry at least one tag, so walls and floors stay out of the audit.

## Fixed file

`--fix out.json` writes the same document with corrected `position` and
`rotation` (and bounds shifted by the same move) plus `"fixed_by":
"layout_audit.py"`. Adapters apply position and rotation only; scale is
never changed.

## Report

Ring rules report `ring_off_radius`, `ring_uneven_spacing` and
`ring_not_facing_centre`, and the SVG draws each ring as a dashed blue
circle at its fixed centre and radius.

`report.json` has `findings` (rule, object, message, delta in cm and
degrees), `advice` (not auto-fixed), and `suggested` (one entry per moved
object with the old and new transform and the total delta).
