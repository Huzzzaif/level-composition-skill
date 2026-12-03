# Layout audit: before.json

Frame `blender`, grid 0.25 m, rotation step 15 deg, tolerance 1 cm / 0.5 deg / 2% spacing. 157 objects checked.

39 findings. Deltas are the change the fix applies (lateral = across the axis, forward = along it).

## Off-axis hero or axis objects (4)

| Object | Problem | Fix |
|---|---|---|
| `Orrery` | Orrery is 1.5 cm right of the focal axis | -1.5 cm lateral |
| `Exit_Gate` | Exit_Gate is 22.0 cm left of the focal axis | +22.0 cm lateral |
| `Meteorite_L` | Meteorite_L is 10.0 cm right of the sub-axis of Wing_L | -10.0 cm lateral |
| `Case_R_c2_r3` | Case_R_c2_r3 is 20.0 cm right of the sub-axis of Wing_R (1 attached object moves with it) | -20.0 cm lateral |

## Hero or axis objects not square to the axis (2)

| Object | Problem | Fix |
|---|---|---|
| `Exit_Gate` | Exit_Gate is turned 4.0 deg away from the axis | -4.0 deg yaw |
| `Meteorite_L` | Meteorite_L is turned 5.0 deg away from the sub-axis of Wing_L | -5.0 deg yaw |

## Objects floating above or sunk into their floor (4)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_O5` | Pedestal_O5 is sunk 3.0 cm into floor 'sunken' (-1.20 m) (1 attached object moves with it) | +3.0 cm up |
| `Mezz_Bench_L_front` | Mezz_Bench_L_front is 1.5 cm above floor 'mezzanine' (4.00 m) | -1.5 cm up |
| `Telescope_2` | Telescope_2 is 12.0 cm above floor 'mezzanine' (4.00 m) | -12.0 cm up |
| `Exit_Gate` | Exit_Gate is 6.0 cm above floor 'entry' (0.00 m) | -6.0 cm up |

## Objects floating above or sunk into what they rest on (4)

| Object | Problem | Fix |
|---|---|---|
| `Artifact_O6` | Artifact_O6 is 5.0 cm above the top of Pedestal_O6 | -5.0 cm up |
| `Item_L_c3_r3` | Item_L_c3_r3 is 8.0 cm above the top of Case_L_c3_r3 | -8.0 cm up |
| `Item_R_c1_r4` | Item_R_c1_r4 is 1.5 cm above the top of Case_R_c1_r4 | -1.5 cm up |
| `Item_R_c2_r1` | Item_R_c2_r1 is sunk 3.0 cm into the top of Case_R_c2_r1 | +3.0 cm up |

## Objects turned relative to what they rest on (1)

| Object | Problem | Fix |
|---|---|---|
| `Item_L_c2_r4` | Item_L_c2_r4 is turned 25.0 deg relative to Case_L_c2_r4 | -25.0 deg yaw |

## Mirror-pair mismatches (5)

| Object | Problem | Fix |
|---|---|---|
| `Mezz_Stairs_R` | Mezz_Stairs_R does not mirror Mezz_Stairs_L across the axis | -0.8 deg yaw |
| `Pit_Bench_R_front` | Pit_Bench_R_front does not mirror Pit_Bench_L_front across the axis | -10.0 cm lateral |
| `Statue_R1` | Statue_R1 does not mirror Statue_L1 across the axis | -60.0 cm forward |
| `Arch_R` | Arch_R does not mirror Arch_L across the axis | -12.0 cm lateral |
| `Wing_R` | Wing_R does not mirror Wing_L across the axis (31 attached objects move with it) | -58.5 cm lateral, +30.1 cm forward, -3.0 deg yaw |

## Ring members off the radius (1)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_O7` | Pedestal_O7 is 25.0 cm outside the 4.500 m radius of ring 'outer' (1 attached object moves with it) | +12.5 cm lateral, +21.7 cm forward |

## Rings turned away from their declared alignment (6)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_I0` | ring 'inner' is turned 8.0 deg as a whole away from the slots of ring 'outer'; Pedestal_I0 moves along the ring with it | -34.8 cm lateral, +2.4 cm forward, +8.0 deg yaw |
| `Pedestal_I1` | ring 'inner' is turned 8.0 deg as a whole away from the slots of ring 'outer'; Pedestal_I1 moves along the ring with it | -15.3 cm lateral, +31.3 cm forward, +8.0 deg yaw |
| `Pedestal_I2` | ring 'inner' is turned 8.0 deg as a whole away from the slots of ring 'outer'; Pedestal_I2 moves along the ring with it | +19.5 cm lateral, +28.9 cm forward, +8.0 deg yaw |
| `Pedestal_I3` | ring 'inner' is turned 8.0 deg as a whole away from the slots of ring 'outer'; Pedestal_I3 moves along the ring with it | +34.8 cm lateral, -2.4 cm forward, +8.0 deg yaw |
| `Pedestal_I4` | ring 'inner' is turned 8.0 deg as a whole away from the slots of ring 'outer'; Pedestal_I4 moves along the ring with it | +15.3 cm lateral, -31.3 cm forward, +8.0 deg yaw |
| `Pedestal_I5` | ring 'inner' is turned 8.0 deg as a whole away from the slots of ring 'outer'; Pedestal_I5 moves along the ring with it | -19.5 cm lateral, -28.9 cm forward, +8.0 deg yaw |

## Uneven angular spacing on a ring (2)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_O3` | ring 'outer' angular gaps are [30.0, 35.0, 25.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 28.8, 31.2] deg (should be 30); Pedestal_O3 is 5.0 deg off its slot (1 attached object moves with it) | +1.7 cm lateral, +39.2 cm forward |
| `Pedestal_O0` | ring 'outer' angular gaps are [30.0, 35.0, 25.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0, 28.8, 31.2] deg (should be 30); Pedestal_O0 is -1.2 deg off its slot (1 attached object moves with it) | +9.4 cm lateral, +0.1 cm forward |

## Ring members not facing the centre (3)

| Object | Problem | Fix |
|---|---|---|
| `Pedestal_O3` | Pedestal_O3 is turned 5.0 deg away from facing the centre of ring 'outer' (1 attached object moves with it) | +5.0 deg yaw |
| `Pedestal_O9` | Pedestal_O9 is turned 10.0 deg away from facing the centre of ring 'outer' (1 attached object moves with it) | -10.0 deg yaw |
| `Pedestal_O0` | Pedestal_O0 is turned 1.2 deg away from facing the centre of ring 'outer' (1 attached object moves with it) | -1.2 deg yaw |

## Row members out of line (2)

| Object | Problem | Fix |
|---|---|---|
| `Column_L2` | Column_L2 sits 25.0 cm out of line with row 'columns_L' | -25.0 cm lateral |
| `Case_L_c1_r2` | Case_L_c1_r2 sits 30.0 cm out of line with row 'c1' in Wing_L (1 attached object moves with it) | +30.0 cm lateral |

## Uneven spacing in rows (2)

| Object | Problem | Fix |
|---|---|---|
| `Lamp_L_low_3` | row 'lamps_L_low' gaps are [3.000, 3.350, 2.650, 3.000] m (worst 11.7% off the 3.000 m mean); Lamp_L_low_3 moved to even spacing | -35.0 cm forward |
| `WLamp_L_L2` | row 'wlamps_L' in Wing_L gaps are [3.800, 3.200] m (worst 8.6% off the 3.500 m mean); WLamp_L_L2 moved to even spacing | -30.0 cm forward |

## Misaligned heights (1)

| Object | Problem | Fix |
|---|---|---|
| `Lamp_R_high_2` | Lamp_R_high_2 is 225.0 cm lower than the rest of row 'lamps_R_high' | +225.0 cm up |

## Row rotation mismatches (1)

| Object | Problem | Fix |
|---|---|---|
| `Case_L_c3_r2` | Case_L_c3_r2 is turned 6.0 deg relative to row 'c3' in Wing_L (1 attached object moves with it) | -6.0 deg yaw |

## Rotations not on the step (1)

| Object | Problem | Fix |
|---|---|---|
| `Statue_R2` | Statue_R2 rotation is not on the 15 deg step | -0.8 deg yaw |

## Suggested transforms

| Object | Position now | Position fixed | Rotation now | Rotation fixed |
|---|---|---|---|---|
| `Column_L2` | (-0.614, -1.045, 0.000) | (-0.830, -1.170, 0.000) | (0.000, 0.000, 30.000) | (0.000, 0.000, 30.000) |
| `Lamp_L_low_3` | (-3.771, 0.423, 2.250) | (-3.596, 0.120, 2.250) | (0.000, 0.000, -60.000) | (0.000, 0.000, -60.000) |
| `Lamp_R_high_2` | (9.596, 4.272, 2.250) | (9.596, 4.272, 4.500) | (0.000, 0.000, 120.000) | (0.000, 0.000, 120.000) |
| `Statue_R1` | (5.832, 2.792, 0.000) | (6.132, 2.272, 0.000) | (0.000, 0.000, 120.000) | (0.000, 0.000, 120.000) |
| `Statue_R2` | (2.632, 8.334, 0.000) | (2.632, 8.334, 0.000) | (0.000, 0.000, 120.800) | (0.000, 0.000, 120.000) |
| `Orrery` | (-6.987, 19.524, -1.200) | (-7.000, 19.517, -1.200) | (0.000, 0.000, 30.000) | (0.000, 0.000, 30.000) |
| `Pedestal_O0` | (-9.331, 23.366, -1.200) | (-9.250, 23.414, -1.200) | (0.000, 0.000, -148.800) | (0.000, 0.000, -150.000) |
| `Artifact_O0` | (-9.331, 23.366, -0.100) | (-9.250, 23.414, -0.100) | (0.000, 0.000, -148.800) | (0.000, 0.000, -150.000) |
| `Pedestal_O3` | (-2.922, 21.418, -1.200) | (-3.103, 21.767, -1.200) | (0.000, 0.000, 115.000) | (0.000, 0.000, 120.000) |
| `Artifact_O3` | (-2.922, 21.418, -0.100) | (-3.103, 21.767, -0.100) | (0.000, 0.000, 115.000) | (0.000, 0.000, 120.000) |
| `Pedestal_O5` | (-3.103, 17.267, -1.230) | (-3.103, 17.267, -1.200) | (0.000, 0.000, 60.000) | (0.000, 0.000, 60.000) |
| `Artifact_O5` | (-3.103, 17.267, -0.130) | (-3.103, 17.267, -0.100) | (0.000, 0.000, 60.000) | (0.000, 0.000, 60.000) |
| `Artifact_O6` | (-4.750, 15.620, -0.050) | (-4.750, 15.620, -0.100) | (0.000, 0.000, 30.000) | (0.000, 0.000, 30.000) |
| `Pedestal_O7` | (-7.000, 14.767, -1.200) | (-7.000, 15.017, -1.200) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Artifact_O7` | (-7.000, 14.767, -0.100) | (-7.000, 15.017, -0.100) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Pedestal_O9` | (-10.897, 17.267, -1.200) | (-10.897, 17.267, -1.200) | (0.000, 0.000, -50.000) | (0.000, 0.000, -60.000) |
| `Artifact_O9` | (-10.897, 17.267, -0.100) | (-10.897, 17.267, -0.100) | (0.000, 0.000, -50.000) | (0.000, 0.000, -60.000) |
| `Pedestal_I0` | (-7.937, 21.835, -1.200) | (-8.250, 21.682, -1.200) | (0.000, 0.000, -158.000) | (0.000, 0.000, -150.000) |
| `Pedestal_I1` | (-5.461, 21.487, -1.200) | (-5.750, 21.682, -1.200) | (0.000, 0.000, 142.000) | (0.000, 0.000, 150.000) |
| `Pedestal_I2` | (-4.524, 19.169, -1.200) | (-4.500, 19.517, -1.200) | (0.000, 0.000, 82.000) | (0.000, 0.000, 90.000) |
| `Pedestal_I3` | (-6.063, 17.199, -1.200) | (-5.750, 17.352, -1.200) | (0.000, 0.000, 22.000) | (0.000, 0.000, 30.000) |
| `Pedestal_I4` | (-8.539, 17.547, -1.200) | (-8.250, 17.352, -1.200) | (0.000, 0.000, -38.000) | (0.000, 0.000, -30.000) |
| `Pedestal_I5` | (-9.476, 19.865, -1.200) | (-9.500, 19.517, -1.200) | (0.000, 0.000, -98.000) | (0.000, 0.000, -90.000) |
| `Pit_Bench_R_front` | (-0.766, 17.920, -1.200) | (-0.853, 17.870, -1.200) | (0.000, 0.000, 75.000) | (0.000, 0.000, 75.000) |
| `Mezz_Bench_L_front` | (-7.138, 8.756, 4.015) | (-7.138, 8.756, 4.000) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Mezz_Stairs_R` | (4.093, 21.303, 0.000) | (4.093, 21.303, 0.000) | (0.000, 0.000, 30.800) | (0.000, 0.000, 30.000) |
| `Telescope_2` | (3.750, 19.517, 4.120) | (3.750, 19.517, 4.000) | (0.000, 0.000, -90.000) | (0.000, 0.000, -90.000) |
| `Exit_Gate` | (-13.191, 29.799, 0.060) | (-13.000, 29.909, 0.000) | (0.000, 0.000, 34.000) | (0.000, 0.000, 30.000) |
| `Case_L_c1_r2` | (-24.593, 17.163, 0.000) | (-24.593, 17.463, 0.000) | (0.000, 0.000, 90.000) | (0.000, 0.000, 90.000) |
| `Item_L_c1_r2` | (-24.593, 17.163, 0.900) | (-24.593, 17.463, 0.900) | (0.000, 0.000, 90.000) | (0.000, 0.000, 90.000) |
| `Item_L_c2_r4` | (-29.593, 19.463, 0.900) | (-29.593, 19.463, 0.900) | (0.000, 0.000, 115.000) | (0.000, 0.000, 90.000) |
| `Case_L_c3_r2` | (-24.593, 21.463, 0.000) | (-24.593, 21.463, 0.000) | (0.000, 0.000, 96.000) | (0.000, 0.000, 90.000) |
| `Item_L_c3_r2` | (-24.593, 21.463, 0.900) | (-24.593, 21.463, 0.900) | (0.000, 0.000, 96.000) | (0.000, 0.000, 90.000) |
| `Item_L_c3_r3` | (-27.093, 21.463, 0.980) | (-27.093, 21.463, 0.900) | (0.000, 0.000, 90.000) | (0.000, 0.000, 90.000) |
| `WLamp_L_L2` | (-25.893, 15.463, 2.250) | (-25.593, 15.463, 2.250) | (0.000, 0.000, 0.000) | (0.000, 0.000, 0.000) |
| `Meteorite_L` | (-31.843, 19.563, 0.000) | (-31.843, 19.463, 0.000) | (0.000, 0.000, 95.000) | (0.000, 0.000, 90.000) |
| `Arch_R` | (-0.803, 30.023, 0.000) | (-0.907, 29.963, 0.000) | (0.000, 0.000, -30.000) | (0.000, 0.000, -30.000) |
| `Wing_R` | (-0.250, 29.994, 0.000) | (-0.907, 29.963, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c1_r1` | (-0.670, 33.575, 0.000) | (-1.139, 33.561, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c1_r1` | (-0.670, 33.575, 0.900) | (-1.139, 33.561, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c1_r2` | (0.465, 35.803, 0.000) | (0.111, 35.726, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c1_r2` | (0.465, 35.803, 0.900) | (0.111, 35.726, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c1_r3` | (1.600, 38.030, 0.000) | (1.361, 37.891, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c1_r3` | (1.600, 38.030, 0.900) | (1.361, 37.891, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c1_r4` | (2.735, 40.258, 0.000) | (2.611, 40.056, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c1_r4` | (2.735, 40.258, 0.915) | (2.611, 40.056, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c2_r1` | (1.112, 32.667, 0.000) | (0.593, 32.561, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c2_r1` | (1.112, 32.667, 0.870) | (0.593, 32.561, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c2_r2` | (2.247, 34.895, 0.000) | (1.843, 34.726, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c2_r2` | (2.247, 34.895, 0.900) | (1.843, 34.726, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c2_r3` | (3.560, 37.031, 0.000) | (3.093, 36.891, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c2_r3` | (3.560, 37.031, 0.900) | (3.093, 36.891, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c2_r4` | (4.517, 39.350, 0.000) | (4.343, 39.056, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c2_r4` | (4.517, 39.350, 0.900) | (4.343, 39.056, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c3_r1` | (2.894, 31.759, 0.000) | (2.325, 31.561, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c3_r1` | (2.894, 31.759, 0.900) | (2.325, 31.561, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c3_r2` | (4.029, 33.987, 0.000) | (3.575, 33.726, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c3_r2` | (4.029, 33.987, 0.900) | (3.575, 33.726, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c3_r3` | (5.164, 36.214, 0.000) | (4.825, 35.891, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c3_r3` | (5.164, 36.214, 0.900) | (4.825, 35.891, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Case_R_c3_r4` | (6.299, 38.442, 0.000) | (6.075, 38.056, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `Item_R_c3_r4` | (6.299, 38.442, 0.900) | (6.075, 38.056, 0.900) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |
| `WLamp_R_L1` | (-2.452, 34.483, 2.250) | (-2.871, 34.561, 2.250) | (0.000, 0.000, -117.000) | (0.000, 0.000, -120.000) |
| `WLamp_R_R1` | (4.676, 30.851, 2.250) | (4.057, 30.561, 2.250) | (0.000, 0.000, 63.000) | (0.000, 0.000, 60.000) |
| `WLamp_R_L2` | (-0.863, 37.602, 2.250) | (-1.121, 37.592, 2.250) | (0.000, 0.000, -117.000) | (0.000, 0.000, -120.000) |
| `WLamp_R_R2` | (6.265, 33.970, 2.250) | (5.807, 33.592, 2.250) | (0.000, 0.000, 63.000) | (0.000, 0.000, 60.000) |
| `WLamp_R_L3` | (0.726, 40.720, 2.250) | (0.629, 40.623, 2.250) | (0.000, 0.000, -117.000) | (0.000, 0.000, -120.000) |
| `WLamp_R_R3` | (7.854, 37.088, 2.250) | (7.557, 36.623, 2.250) | (0.000, 0.000, 63.000) | (0.000, 0.000, 60.000) |
| `Meteorite_R` | (5.539, 41.355, 0.000) | (5.468, 41.005, 0.000) | (0.000, 0.000, -27.000) | (0.000, 0.000, -30.000) |

## Advice (not auto-fixed)

- `intentional_asymmetry`: excluded from symmetry rules: broken statue, toppled on purpose for the story
- `intentional_asymmetry`: excluded from symmetry rules: reception desk by the door on the right, angled to greet visitors
