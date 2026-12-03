# Puzzle readability

A puzzle is readable when a player can work out what to try without being
told. Layout carries most of that information.

## One idea per beat

Each room or puzzle introduces one new question. If a room needs two new
mechanics, split it into two rooms or two stages. Write the question down in
one sentence before building ("which tiles light the door?"). If you cannot,
the player will not find it either.

## Readable without text

The player should be able to answer these from what they see:

1. What can I touch? Interactive pieces share one visual language (material,
   colour, glow, outline) that nothing decorative uses.
2. What did my action change? Every input gets a visible and audible response
   within about 100 ms, at the place the player is looking.
3. What does solved look like? Show the goal state somewhere in view: a
   pattern on the door, a lit socket, a diagram carved in the wall.

Text and voice can add flavour. They should not be the only way to learn the
rule.

## Teach, test, twist

- Teach: a safe version where the mechanic is the only thing to try and
  failure costs nothing.
- Test: the same mechanic, needed to progress, with one extra step.
- Twist: combine it with something already learned, or reverse an
  assumption the first two built.

Repeat the cycle for the next mechanic. Do not twist before the player has
succeeded at the test.

## Layout for puzzles

- Put the puzzle on the focal axis and in view from the arrival point.
- Put the goal (door, reward) behind or above the puzzle on the same axis,
  so cause and effect line up in one view.
- Put the first interactive piece within reach of the first step into the
  room.
- Keep pieces that work together close together and visibly grouped (a
  shared base, a frame, a line on the floor). Keep unrelated pieces apart.
- Use symmetry to say "these are equal" and break it on purpose to say "this
  one is different". An accidental 3° rotation reads as a clue to players
  looking for one.
- Do not hide required pieces behind the player at arrival unless the room
  teaches looking around first.

## Checks before handing off

- Can a new player say what the puzzle is about within 10 seconds of
  arriving?
- Is every interactive piece reachable from where the player stands to use
  it (see vr-comfort.md)?
- Does the solved state look clearly different from the unsolved one?
- Is any asymmetry in the room intentional and tagged with its reason?
