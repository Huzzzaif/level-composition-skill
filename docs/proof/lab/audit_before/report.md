# Layout audit: before.json

Frame `blender`, grid 0.25 m, rotation step 15 deg, tolerance 1 cm / 0.5 deg / 2% spacing. 62 objects checked.

11 findings. Deltas are the change the fix applies (lateral = across the axis, forward = along it).

## Off-axis hero or axis objects (1)

| Object | Problem | Fix |
|---|---|---|
| `Demo_Table` | Demo_Table is 30.0 cm right of the focal axis | -30.0 cm lateral |

## Hero or axis objects not square to the axis (1)

| Object | Problem | Fix |
|---|---|---|
| `Demo_Table` | Demo_Table is turned 8.0 deg away from the axis | -8.0 deg yaw |

## Row members out of line (5)

| Object | Problem | Fix |
|---|---|---|
| `Bench_r1_c3` | Bench_r1_c3 sits 30.0 cm out of line with row 'benches_c3' | +30.0 cm lateral |
| `Lamp_r1_c3` | Lamp_r1_c3 sits 30.0 cm out of line with row 'lamps_c3' | +30.0 cm lateral |
| `Scope_r1_c3` | Scope_r1_c3 sits 30.0 cm out of line with row 'scopes_c3' | +30.0 cm lateral |
| `Stool_r2_c2` | Stool_r2_c2 sits 30.0 cm out of line with row 'stools_c2' | -30.0 cm lateral |
| `Stool_r1_c3` | Stool_r1_c3 sits 30.0 cm out of line with row 'stools_c3' | +30.0 cm lateral |

## Uneven spacing in rows (1)

| Object | Problem | Fix |
|---|---|---|
| `Poster_R2` | row 'posters_R' gaps are [2.950, 2.050, 2.500] m (worst 18.0% off the 2.500 m mean); Poster_R2 moved to even spacing | -45.0 cm forward |

## Misaligned heights (2)

| Object | Problem | Fix |
|---|---|---|
| `Scope_r2_c3` | Scope_r2_c3 is 10.0 cm higher than the rest of row 'scopes_c3' | -10.0 cm up |
| `Window_L2` | Window_L2 is 40.0 cm higher than the rest of row 'windows_L' | -40.0 cm up |

## Row rotation mismatches (1)

| Object | Problem | Fix |
|---|---|---|
| `Scope_r1_c2` | Scope_r1_c2 is turned 20.0 deg relative to row 'scopes_c2' | -20.0 deg yaw |

## Suggested transforms

| Object | Position now | Position fixed | Rotation now | Rotation fixed |
|---|---|---|---|---|
| `Demo_Table` | (0.300, 10.500, 0.000) | (0.000, 10.500, 0.000) | (0.000, 0.000, 8.000) | (0.000, 0.000, 0.000) |
| `Scope_r1_c2` | (-2.000, 3.000, 0.900) | (-2.000, 3.000, 0.900) | (0.000, 0.000, 20.000) | (0.000, 0.000, 0.000) |
| `Bench_r1_c3` | (1.200, 3.000, 0.000) | (1.500, 3.000, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Stool_r1_c3` | (1.200, 2.250, 0.000) | (1.500, 2.250, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Scope_r1_c3` | (0.700, 3.000, 0.900) | (1.000, 3.000, 0.900) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Lamp_r1_c3` | (1.700, 3.000, 0.900) | (2.000, 3.000, 0.900) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Stool_r2_c2` | (-1.200, 4.500, 0.000) | (-1.500, 4.500, 0.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Scope_r2_c3` | (1.000, 5.250, 1.000) | (1.000, 5.250, 0.900) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Window_L2` | (-5.970, 7.500, 1.400) | (-5.970, 7.500, 1.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Poster_R2` | (5.980, 7.950, 1.400) | (5.980, 7.500, 1.400) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
