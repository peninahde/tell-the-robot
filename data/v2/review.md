# Labels to check by hand

The checker (mistralai/mistral-5-flash) disagreed with these. Either side may be wrong.

## test: 2 flagged

- **test 9** (repeat): rectangle 6 by 2 then turn around
  - dataset: `REPEAT 2 { REPEAT 6 { MOVE } RIGHT RIGHT REPEAT 2 { MOVE } RIGHT RIGHT } LEFT LEFT`
  - checker: `REPEAT 2 { MOVE MOVE MOVE MOVE MOVE MOVE RIGHT MOVE MOVE RIGHT } LEFT LEFT`
- **test 22** (combined): do 5, if wall right go back else go left then fwd
  - dataset: `REPEAT 5 { IF WALL_RIGHT { BACK } ELSE { LEFT MOVE } }`
  - checker: `REPEAT 5 { IF WALL_RIGHT { BACK } ELSE { LEFT MOVE MOVE } }`

## validation: 3 flagged

- **validation 5** (repeat): fwd 2, then a rectangle 3 by 4, then back 3
  - dataset: `MOVE MOVE REPEAT 2 { REPEAT 3 { MOVE } RIGHT RIGHT REPEAT 4 { MOVE } RIGHT RIGHT } BACK BACK BACK`
  - checker: `MOVE
MOVE
REPEAT 2 {
  REPEAT 3 { MOVE }
  RIGHT
  REPEAT 4 { MOVE }
  RIGHT
}
BACK
BACK
BACK`
- **validation 6** (repeat): make a U shape 3 wide 3 deep
  - dataset: `REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE } RIGHT REPEAT 3 { MOVE }`
  - checker: `REPEAT 3 { MOVE }
RIGHT
REPEAT 3 { MOVE }
RIGHT
REPEAT 3 { MOVE }`
- **validation 19** (combined): do 10 times, if no wall left go left else if no wall right go right else move
  - dataset: `REPEAT 10 { IF NOT WALL_LEFT { LEFT } ELSE { IF NOT WALL_RIGHT { RIGHT } ELSE { MOVE } } }`
  - checker: `REPEAT 10 { IF NOT WALL_LEFT { LEFT MOVE } ELSE { IF NOT WALL_RIGHT { RIGHT MOVE } ELSE { MOVE } } }`
