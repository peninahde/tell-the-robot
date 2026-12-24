# Corrections made by hand

Made after generation and before any model was scored. Indexes start at 0.

## test 14: wrong shape
- instruction (unchanged): Draw a U that is 3 squares deep and 5 squares across, opening to the back.
- program before: REPEAT 5 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 5 { MOVE }
- program after: REPEAT 3 { MOVE } RIGHT REPEAT 5 { MOVE } RIGHT REPEAT 3 { MOVE }

## train 53: did not zigzag as described
- instruction (unchanged): Build a zigzag that goes left and right 4 times, each leg 3 squares long, starting with a turn to the left.
- program before: LEFT REPEAT 4 { REPEAT 3 { MOVE } RIGHT RIGHT LEFT }
- program after: REPEAT 4 { LEFT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } }

## train 63: never went backwards; sentence clarified
- instruction before: Zigzag backwards and forwards 3 squares at a time, 4 full zigzags, then move forward 1 to finish.
- instruction after: Go forward 3 squares and back 3 squares, 4 times, then move forward 1 to finish.
- program before: REPEAT 4 { REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } LEFT } MOVE
- program after: REPEAT 4 { REPEAT 3 { MOVE } REPEAT 3 { BACK } } MOVE

## train 167: checked the wall before every step
- instruction (unchanged): Move ahead 10 times. If there's a wall on your left, move backward once, then move forward.
- program before: REPEAT 10 { IF WALL_LEFT { BACK } MOVE }
- program after: REPEAT 10 { MOVE } IF WALL_LEFT { BACK MOVE }

## test 13: 'go back' could mean two things
- instruction before: Make a U shape: go forward 4, turn right, go forward 3, turn around, go back 3, then turn right and go forward 4.
- instruction after: Make a U shape: go forward 4, turn right, go forward 3, turn around, walk 3 forward again, then turn right and go forward 4.
- program (unchanged): REPEAT 4 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 4 { MOVE }

## test 15: unclear wording
- instruction before: Do a nested zigzag: repeat the block of 2 forward, turn, 2 forward, turn back, for 3 blocks, then draw a square of side 3.
- instruction after: Three times over: forward 2, turn right, forward 2, turn left. Then draw a square with sides of 3.
- program (unchanged): REPEAT 3 { REPEAT 2 { MOVE } RIGHT REPEAT 2 { MOVE } LEFT } REPEAT 4 { REPEAT 3 { MOVE } RIGHT }

## train 48: starting side was unclear
- instruction before: Zigzag left and right 7 times, moving just one square between turns.
- instruction after: Do this 7 times: move one square, turn right, move one square, turn left.
- program (unchanged): REPEAT 7 { MOVE RIGHT MOVE LEFT }

## train 128: 'when you get to the corner' was unclear
- instruction before: When you get to the corner, if a wall is on the right, back up one square. If not, turn right and move forward.
- instruction after: If a wall is on your right, back up one square. If not, turn right and move forward.
- program (unchanged): IF WALL_RIGHT { BACK } ELSE { RIGHT MOVE }

## train 187: unclear what repeats
- instruction before: Drive forward until a wall is ahead. If a wall is on your left, back up and turn left; otherwise move forward. Repeat three times.
- instruction after: Three times over, drive forward until a wall is ahead, and whenever a wall is on your left before a step, back up and turn left.
- program (unchanged): REPEAT 3 { UNTIL WALL_AHEAD { IF WALL_LEFT { BACK LEFT } MOVE } }

## validation 9: garbled sentence
- instruction before: Go round a rectangle six squares by six? Make it a square instead: repeat six moves and a right turn four times, starting after a backward step.
- instruction after: Take one step back, then make a square with sides of six.
- program (unchanged): BACK REPEAT 4 { REPEAT 6 { MOVE } RIGHT }

## validation 19: garbled sentence
- instruction before: Check the left side first. If a wall is there, turn left into it? No — turn right instead and step forward. If the left is open, turn left and step forward.
- instruction after: If a wall is on your left, turn right and step forward. If the left is open, turn left and step forward.
- program (unchanged): IF WALL_LEFT { RIGHT MOVE } ELSE { LEFT MOVE }

## validation 24: garbled sentence
- instruction before: Keep backing up until there is a wall behind you is not possible to check, so instead: go forward until a wall is ahead, and if a wall is on your left, go back one square and turn right. Do that twice.
- instruction after: Twice over: drive until a wall is ahead, and before each step, if a wall is on your left, back up one square and turn right.
- program (unchanged): REPEAT 2 { UNTIL WALL_AHEAD { IF WALL_LEFT { BACK RIGHT } MOVE } }

## test 39: used the code word WALL_AHEAD
- instruction before: Eight times, walk until WALL_AHEAD, then back up one square, then turn right.
- instruction after: Eight times: walk until you reach a wall, back up one square, then turn right.
- program (unchanged): REPEAT 8 { UNTIL WALL_AHEAD { MOVE } BACK RIGHT }

## Impossible items too close to other examples (2026-12-24)

The overlap check compares request names exactly and missed these. Changed after the first test run, so the comparison was run again.

- data/test.json `Grab that box and carry it over to the corner of the room.` (carry an object) -> `Set a timer for five minutes.` (set a timer)
- data/test.json `Listen for a bell and move forward when you hear it ring.` (hear sound) -> `Water the plants by the window.` (water plants)
- data/test.json `Collect all the scattered coins and put them in a bag.` (collect objects into a bag) -> `Charge your battery before you go.` (charge battery)
- data/test.json `Take a couple of apples from the basket.` (take a couple of objects) -> `Dig a hole in the middle of the floor.` (dig a hole)
