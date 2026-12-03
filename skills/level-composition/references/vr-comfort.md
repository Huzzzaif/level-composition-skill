# VR comfort ranges for placement

Starting values for standing and seated room-scale VR. These are this
skill's defaults, chosen to be conservative; they are not measurements of any
particular player. Test with real people, including shorter and seated
players, and adjust.

## Heights

| What | Standing | Seated |
|---|---|---|
| Eye height used for previews | 1.6 m | 1.2 m |
| Interactive surface (tabletop, console, puzzle top) | 0.8 to 1.4 m | 0.6 to 1.0 m |
| Button or lever centre | 0.9 to 1.3 m | 0.7 to 1.0 m |
| Lowest thing a player should have to pick up | 0.4 m | avoid floor pickups |
| Text or signage centre | eye height ±0.2 m | same |

`layout_audit.py` checks the top of an `interact: true` object against
`layout.interact_height`, default `[0.8, 1.4]`.

## Distances

| What | Range |
|---|---|
| Comfortable hand reach from the chest | 0.5 to 0.7 m |
| Puzzle pieces the player handles | within 0.6 m of where they stand |
| Readable panels and UI | 1 to 3 m away |
| Closest static geometry to the eyes | 0.5 m (closer causes eye strain) |
| Clear walking width | 1.2 m or more |

## Angles

| What | Range |
|---|---|
| Hero in view on arrival | within ±15° of the forward view (`hero_view_max_deg`) |
| Content the player reads or manipulates | within about ±30° horizontally of the forward view |
| Looking down | up to about 40° below the horizon is comfortable |
| Looking up | keep important content less than about 20° above the horizon |

## Arrival point

Put the arrival point on the focal axis, facing the hero. The first view
explains the room: the goal ahead, the path to it, the first interactive
piece within a few steps. If the room must be entered from the side, turn
the axis to start at the entry, or add a guiding feature (light, runner,
sound) that leads the eye to the hero.

## Scale cues

Players judge scale by doors, steps, railings and chairs. Keep those at real
sizes (door 2.0 to 2.2 m tall, step 0.15 to 0.18 m, rail 0.9 to 1.0 m, seat
0.42 to 0.46 m) even in stylised worlds, or the whole room reads as the
wrong size.
