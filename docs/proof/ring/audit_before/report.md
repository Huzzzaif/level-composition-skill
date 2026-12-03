# Layout audit: before.json

Frame `blender`, grid 0.25 m, rotation step 15 deg, tolerance 1 cm / 0.5 deg / 2% spacing. 13 objects checked.

8 findings. Deltas are the change the fix applies (lateral = across the axis, forward = along it).

## Off-axis hero or axis objects (1)

| Object | Problem | Fix |
|---|---|---|
| `Exit_Gate` | Exit_Gate is 30.0 cm left of the focal axis | +30.0 cm lateral |

## Hero or axis objects not square to the axis (1)

| Object | Problem | Fix |
|---|---|---|
| `Puzzle_Device` | Puzzle_Device is turned 12.0 deg away from the axis | -12.0 deg yaw |

## Mirror-pair mismatches (1)

| Object | Problem | Fix |
|---|---|---|
| `Brazier_R` | Brazier_R does not mirror Brazier_L across the axis | -40.0 cm forward |

## Ring members off the radius (1)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_5` | Pedestal_5 is 30.0 cm outside the 4.000 m radius of ring 'pedestals' | +11.5 cm lateral, +27.7 cm forward |

## Uneven angular spacing on a ring (1)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_2` | ring 'pedestals' angular gaps are [52.0, 38.0, 45.0, 45.0, 45.0, 45.0, 45.0, 45.0] deg (should be 45); Pedestal_2 is 7.0 deg off its slot | -15.9 cm lateral, +46.2 cm forward |

## Ring members not facing the centre (2)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_2` | Pedestal_2 is turned 7.0 deg away from facing the centre of ring 'pedestals' | +7.0 deg yaw |
| `Pedestal_7` | Pedestal_7 is turned 20.0 deg away from facing the centre of ring 'pedestals' | -20.0 deg yaw |

## Misaligned heights (1)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_4` | Pedestal_4 is 10.0 cm higher than the rest of ring 'pedestals' | -10.0 cm up |

## Suggested transforms

| Object | Position now | Position fixed | Rotation now | Rotation fixed |
|---|---|---|---|---|
| `Puzzle_Device` | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 12.000) | (0.000, 0.000, 0.000) |
| `Pedestal_2` | (3.855, 1.069, 0.000) | (3.696, 1.531, 0.000) | (0.000, 0.000, 105.500) | (0.000, 0.000, 112.500) |
| `Pedestal_4` | (1.531, -3.696, 0.100) | (1.531, -3.696, 0.000) | (0.000, 0.000, 22.500) | (0.000, 0.000, 22.500) |
| `Pedestal_5` | (-1.646, -3.973, 0.000) | (-1.531, -3.696, 0.000) | (0.000, 0.000, -22.500) | (0.000, 0.000, -22.500) |
| `Pedestal_7` | (-3.696, 1.531, 0.000) | (-3.696, 1.531, 0.000) | (0.000, 0.000, -92.500) | (0.000, 0.000, -112.500) |
| `Brazier_R` | (1.750, -5.100, 0.000) | (1.750, -5.500, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Exit_Gate` | (-0.300, 8.250, 0.000) | (0.000, 8.250, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
