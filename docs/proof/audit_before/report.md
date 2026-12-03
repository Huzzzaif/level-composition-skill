# Layout audit: before.json

Frame `blender`, grid 0.25 m, rotation step 15 deg, tolerance 1 cm / 0.5 deg / 2% spacing. 18 objects checked.

7 findings. Deltas are the change the fix applies (lateral = across the axis, forward = along it).

## Off-axis hero or axis objects (2)

| Object | Problem | Fix |
|---|---|---|
| `Puzzle_Pedestal` | Puzzle_Pedestal is 18.0 cm right of the focal axis | -18.0 cm lateral |
| `Back_Arch` | Back_Arch is 6.0 cm left of the focal axis | +6.0 cm lateral |

## Hero or axis objects not square to the axis (1)

| Object | Problem | Fix |
|---|---|---|
| `Puzzle_Pedestal` | Puzzle_Pedestal is turned 7.0 deg away from the axis | -7.0 deg yaw |

## Mirror-pair mismatches (2)

| Object | Problem | Fix |
|---|---|---|
| `Bench_R1` | Bench_R1 does not mirror Bench_L1 across the axis | -7.0 cm forward |
| `Bench_L2` | Bench_L2 does not mirror Bench_R2 across the axis | -3.0 deg yaw |

## Uneven spacing in rows (1)

| Object | Problem | Fix |
|---|---|---|
| `Pillar_L3` | row 'pillars_L' gaps are [3.000, 3.120, 2.880] m (worst 4.0% off the 3.000 m mean); Pillar_L3 moved to even spacing | -12.0 cm forward |

## Misaligned heights (1)

| Object | Problem | Fix |
|---|---|---|
| `Brazier_Hero_R` | Brazier_Hero_R is 4.0 cm higher than the rest of level group 'braziers' | -4.0 cm up |

## Suggested transforms

| Object | Position now | Position fixed | Rotation now | Rotation fixed |
|---|---|---|---|---|
| `Puzzle_Pedestal` | (0.180, 10.000, 0.000) | (0.000, 10.000, 0.000) | (0.000, 0.000, 7.000) | (0.000, 0.000, 0.000) |
| `Back_Arch` | (-0.060, 15.750, 0.000) | (0.000, 15.750, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Pillar_L3` | (-3.500, 9.120, 0.000) | (-3.500, 9.000, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Brazier_Hero_R` | (1.750, 10.000, 0.040) | (1.750, 10.000, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Bench_R1` | (2.000, 4.570, 0.400) | (2.000, 4.500, 0.400) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Bench_L2` | (-2.000, 7.500, 0.400) | (-2.000, 7.500, 0.400) | (0.000, 0.000, 3.000) | (0.000, 0.000, 0.000) |
