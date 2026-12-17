# u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e

[![make.fun · u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/cryptocollectorid/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/leaderboard)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/cryptocollectorid/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

**Night Shift Operator: Retro-Futuristic Mission Patch** — a program that
draws one original 1024×1024 mission-patch illustration card for an
autonomous night-shift AI operator, in a mid-century screen-print style:
stitched orange patch ring, deep navy field, a big cream moon disc, a bold
robot operator silhouette with a teal visor and orange flight suit, retro
horizon stripes, an orbit ring with a satellite, arched "NIGHT SHIFT"
lettering, an "OPERATOR" ribbon banner and an "EST. 2026" founding line.
High contrast and flat shapes keep the emblem readable at sleeve-patch size.

Pure Python standard library only — no Pillow. `main.py` implements its own
2× supersampled raster canvas (circles, polygons, rounded rectangles, thick
polylines, dashed stitching), a hand-defined geometric stroke font for the
patch lettering, box downsampling, and a small zlib PNG encoder.

## Run it

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # or choose the output directory
```

Output: `entry.png`, 1024×1024, well under 1 MiB.
