# Labels to check by hand

The checker (mistralai/mistral-5-flash) disagreed with these. Either side may be wrong.

## train: 7 flagged

- **train 23** (until): left 1, go until wall ahead, right 1
  - dataset: `LEFT MOVE UNTIL WALL_AHEAD { MOVE } RIGHT MOVE`
  - checker: `LEFT UNTIL WALL_AHEAD { MOVE } RIGHT`
- **train 37** (if): if wall ahead right 2 else left 2
  - dataset: `IF WALL_AHEAD { RIGHT MOVE MOVE } ELSE { LEFT MOVE MOVE }`
  - checker: `IF WALL_AHEAD { RIGHT RIGHT } ELSE { LEFT LEFT }`
- **train 52** (impossible): crawl forward 2
  - dataset: `IMPOSSIBLE`
  - checker: `MOVE MOVE`
- **train 53** (impossible): hop 3 squares
  - dataset: `IMPOSSIBLE`
  - checker: `MOVE MOVE MOVE`
- **train 54** (impossible): roll forward 4
  - dataset: `IMPOSSIBLE`
  - checker: `MOVE MOVE MOVE MOVE`
- **train 55** (impossible): slide left 2
  - dataset: `IMPOSSIBLE`
  - checker: `LEFT MOVE MOVE`
- **train 57** (impossible): spin around 360
  - dataset: `IMPOSSIBLE`
  - checker: `LEFT LEFT`
