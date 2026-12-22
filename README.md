# Night Shift, Register Two

[![make.fun · u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/Fauziwildan0856/makefun-cat-night-shift-20261222/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5/Fauziwildan0856/makefun-cat-night-shift-20261222/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-a-cat-working-the-night-shift-at-a-025e94c5)

One image: a cat working the night shift at a convenience store.

An exhausted orange tabby in a teal staff vest sits behind the register at
3 a.m. — one paw on the barcode scanner over a tin of tuna, the other
propping up its cheek, heavy-lidded eyes and dark eye bags doing all the
acting. Its tail is curled around a steaming mug of coffee on the counter.
Around it: a till with a receipt spilling all the way to the floor, snack
shelves, a glowing drinks fridge, a wall clock showing three, and a crescent
moon in the dark shop window. There is no text, lettering or numerals
anywhere in the picture.

## How it is made

`main.py` is standard-library only. It rasterises the flat-vector scene with
its own tiny scanline primitives (rectangles, ellipses, polygons, thick
lines and Bézier curves) into an RGB buffer at twice the final size,
downsamples to 1024×1024, and encodes the PNG with `zlib` + `struct`.
No image libraries, no embedded artwork.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

This writes `entry.png` (1024×1024 PNG, under 1 MiB) into
`$MAKEFUN_OUTPUT_DIR` (default `/output`) and verifies the PNG signature,
dimensions and size by reading the file back.
