# Corrections to the casual sets

Made by hand review on 2026-12-24, before any model was run on these sets.

- test 10 `rectangle 6 by 2 then turn around`: program `REPEAT 2 { REPEAT 6 { MOVE } RIGHT RIGHT REPEAT 2 { MOVE } RIGHT RIGHT } LEFT LEFT` -> `REPEAT 2 { REPEAT 6 { MOVE } RIGHT REPEAT 2 { MOVE } RIGHT } LEFT LEFT`
- test 23 `do 5, if wall right go back else go left then fwd`: program `REPEAT 5 { IF WALL_RIGHT { BACK } ELSE { LEFT MOVE } }` -> `REPEAT 5 { IF WALL_RIGHT { BACK } ELSE { LEFT MOVE MOVE } }`
- validation 6 `fwd 2, then a rectangle 3 by 4, then back 3`: program `MOVE MOVE REPEAT 2 { REPEAT 3 { MOVE } RIGHT RIGHT REPEAT 4 { MOVE } RIGHT RIGHT } BACK BACK BACK` -> `MOVE MOVE REPEAT 2 { REPEAT 3 { MOVE } RIGHT REPEAT 4 { MOVE } RIGHT } BACK BACK BACK`
- validation 7 `make a U shape 3 wide 3 deep`: program `REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE }` -> `REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE }`
- validation 20 `do 10 times, if no wall left go left else if no wall right go right else move`: program `REPEAT 10 { IF NOT WALL_LEFT { LEFT } ELSE { IF NOT WALL_RIGHT { RIGHT } ELSE { MOVE } } }` -> `REPEAT 10 { IF NOT WALL_LEFT { LEFT MOVE } ELSE { IF NOT WALL_RIGHT { RIGHT MOVE } ELSE { MOVE } } }`
- test 1 `fwd 1, back 2`: instruction `fwd 1, back 2` -> `up 1, back 2`
- test 19 `if wall ahead turn left twice else move`: instruction `if wall ahead turn left twice else move` -> `if wall ahead turn left twice else up 1`
- test 21 `repeat 4, if wall ahead turn around else go fwd 2`: instruction `repeat 4, if wall ahead turn around else go fwd 2` -> `repeat 4, if wall ahead turn around else up 2`
- validation 18 `do 8 times, if wall ahead back up else move fwd`: instruction `do 8 times, if wall ahead back up else move fwd` -> `do 8 times, if wall ahead back up else move up`

## Impossible items too close to other examples (2026-12-24)

The overlap check compares request names exactly and missed these. Changed before any model was run on these sets.

- data/v2/test.json `hop forward 4` (hop) -> `sing a song` (sing)
- data/v2/test.json `jump over that wall` (jump) -> `paint the floor red` (paint)
- data/v2/test.json `skip ahead 3` (skip) -> `take a pic` (take a picture)
- data/v2/validation.json `zigzag forward 5` (zigzag) -> `send me an email` (send an email)
- data/v2/validation.json `crawl under the table` (crawl) -> `tell me a joke` (tell a joke)

## Casual training examples (2026-12-24)

Changed after hand review, before training.

- train 24 `left 1, go until wall ahead, right 1` (`LEFT MOVE UNTIL WALL_AHEAD { MOVE } RIGHT MOVE`) -> instruction `left, go until wall ahead, right, fwd 1`, program `LEFT UNTIL WALL_AHEAD { MOVE } RIGHT MOVE`
- train 38 `if wall ahead right 2 else left 2` (`IF WALL_AHEAD { RIGHT MOVE MOVE } ELSE { LEFT MOVE MOVE }`) -> instruction `if wall ahead go right 2 else go left 2`
- train 57 `swim across` (`IMPOSSIBLE`) -> instruction `blink your lights`, request `blink lights`
- train 58 `spin around 360` (`IMPOSSIBLE`) -> instruction `wave at me`, request `wave`
- train 42 `repeat 5: if wall right turn right, move fwd 2` (`REPEAT 5 { IF WALL_RIGHT { RIGHT } MOVE MOVE }`) -> instruction `repeat 5: if wall right turn right. always move fwd 2`
- train 45 `go up 2, repeat 5 times: if wall ahead turn right, move fwd 1` (`MOVE MOVE REPEAT 5 { IF WALL_AHEAD { RIGHT } MOVE }`) -> instruction `go up 2, repeat 5 times: if wall ahead turn right. always move fwd 1`
- train 47 `go right 2, repeat 4: if wall left turn left, move fwd 1` (`RIGHT MOVE MOVE REPEAT 4 { IF WALL_LEFT { LEFT } MOVE }`) -> instruction `go right 2, repeat 4: if wall left turn left. always move fwd 1`
- train 49 `fwd 4, repeat 4: if not wall right turn right, move fwd 1` (`MOVE MOVE MOVE MOVE REPEAT 4 { IF NOT WALL_RIGHT { RIGHT } MOVE }`) -> instruction `fwd 4, repeat 4: if not wall right turn right. always move fwd 1`
- train 4 `fwd fwd back` (`MOVE MOVE BACK`) -> instruction `left`, program `LEFT`
- train 5 `fwd 2, right, fwd 2` (`MOVE MOVE RIGHT MOVE MOVE`) -> instruction `up 4`, program `MOVE MOVE MOVE MOVE`
- train 10 `back 3 then left` (`BACK BACK BACK LEFT`) -> instruction `go right`, program `RIGHT MOVE`
