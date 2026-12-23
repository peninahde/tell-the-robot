# Labels to check by hand

The checker (mistralai/mistral-5-flash) disagreed with these. Either side may be wrong.

## test: 3 flagged

- **test 13** (repeat): Make a U shape: go forward 4, turn right, go forward 3, turn around, go back 3, then turn right and go forward 4.
  - dataset: `REPEAT 4 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 4 { MOVE }`
  - checker: `MOVE MOVE MOVE MOVE RIGHT MOVE MOVE MOVE RIGHT RIGHT BACK BACK BACK RIGHT MOVE MOVE MOVE MOVE`
- **test 14** (repeat): Draw a U that is 3 squares deep and 5 squares across, opening to the back.
  - dataset: `REPEAT 5 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 5 { MOVE }`
  - checker: `MOVE MOVE MOVE RIGHT MOVE MOVE MOVE MOVE MOVE RIGHT MOVE MOVE MOVE`
- **test 15** (repeat): Do a nested zigzag: repeat the block of 2 forward, turn, 2 forward, turn back, for 3 blocks, then draw a square of side 3.
  - dataset: `REPEAT 3 { REPEAT 2 { MOVE } RIGHT REPEAT 2 { MOVE } LEFT } REPEAT 4 { REPEAT 3 { MOVE } RIGHT }`
  - checker: `REPEAT 3 { MOVE MOVE RIGHT MOVE MOVE RIGHT RIGHT } REPEAT 4 { MOVE MOVE MOVE RIGHT }`

## validation: 2 flagged

- **validation 6** (repeat): Make 5 quick spins on the spot in the same direction, turning right each time, then move forward 2 squares.
  - dataset: `REPEAT 5 { RIGHT } REPEAT 2 { MOVE }`
  - checker: `REPEAT 5 { REPEAT 4 { RIGHT } }
REPEAT 2 { MOVE }`
- **validation 24** (combined): Keep backing up until there is a wall behind you is not possible to check, so instead: go forward until a wall is ahead, and if a wall is on your left, go back one square and turn right. Do that twice.
  - dataset: `REPEAT 2 { UNTIL WALL_AHEAD { IF WALL_LEFT { BACK RIGHT } MOVE } }`
  - checker: `REPEAT 2 { UNTIL WALL_AHEAD { MOVE } IF WALL_LEFT { BACK RIGHT } }`

## train: 10 flagged

- **train 39** (simple): Turn around twice in a row.
  - dataset: `LEFT LEFT LEFT LEFT`
  - checker: `RIGHT RIGHT`
- **train 48** (repeat): Zigzag left and right 7 times, moving just one square between turns.
  - dataset: `REPEAT 7 { MOVE RIGHT MOVE LEFT }`
  - checker: `REPEAT 7 { LEFT MOVE RIGHT MOVE }`
- **train 53** (repeat): Build a zigzag that goes left and right 4 times, each leg 3 squares long, starting with a turn to the left.
  - dataset: `LEFT REPEAT 4 { REPEAT 3 { MOVE } RIGHT RIGHT LEFT }`
  - checker: `REPEAT 4 { LEFT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } }`
- **train 56** (repeat): First go straight ahead 3 squares, then make a zigzag with 5 turns, 2 squares per leg, then finish with 2 squares straight.
  - dataset: `REPEAT 3 { MOVE } REPEAT 5 { REPEAT 2 { MOVE } RIGHT REPEAT 2 { MOVE } LEFT } REPEAT 2 { MOVE }`
  - checker: `REPEAT 3 { MOVE } LEFT REPEAT 2 { MOVE } RIGHT REPEAT 2 { MOVE } LEFT REPEAT 2 { MOVE } RIGHT REPEAT 2 { MOVE } LEFT REPEAT 2 { MOVE } REPEAT 2 { MOVE }`
- **train 63** (repeat): Zigzag backwards and forwards 3 squares at a time, 4 full zigzags, then move forward 1 to finish.
  - dataset: `REPEAT 4 { REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } LEFT } MOVE`
  - checker: `REPEAT 4 { REPEAT 3 { MOVE } REPEAT 3 { BACK } } MOVE`
- **train 77** (repeat): Go up 3 stairs on the left side, then go straight 4 squares, then do 3 stairs on the right side.
  - dataset: `REPEAT 3 { MOVE LEFT MOVE RIGHT } REPEAT 4 { MOVE } REPEAT 3 { MOVE RIGHT MOVE LEFT }`
  - checker: `IMPOSSIBLE`
- **train 79** (repeat): Draw a rectangle 5 squares long and 3 squares wide.
  - dataset: `REPEAT 3 { MOVE } RIGHT REPEAT 5 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 5 { MOVE } RIGHT`
  - checker: `REPEAT 2 { REPEAT 5 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT }`
- **train 128** (if): When you get to the corner, if a wall is on the right, back up one square. If not, turn right and move forward.
  - dataset: `IF WALL_RIGHT { BACK } ELSE { RIGHT MOVE }`
  - checker: `UNTIL WALL_AHEAD { MOVE } IF WALL_RIGHT { BACK } ELSE { RIGHT MOVE }`
- **train 167** (combined): Move ahead 10 times. If there's a wall on your left, move backward once, then move forward.
  - dataset: `REPEAT 10 { IF WALL_LEFT { BACK } MOVE }`
  - checker: `REPEAT 10 { MOVE } IF WALL_LEFT { BACK MOVE }`
- **train 187** (combined): Drive forward until a wall is ahead. If a wall is on your left, back up and turn left; otherwise move forward. Repeat three times.
  - dataset: `REPEAT 3 { UNTIL WALL_AHEAD { IF WALL_LEFT { BACK LEFT } MOVE } }`
  - checker: `REPEAT 3 { UNTIL WALL_AHEAD { MOVE } IF WALL_LEFT { BACK LEFT } ELSE { MOVE } }`
