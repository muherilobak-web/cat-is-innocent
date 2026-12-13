# The Birthday Alibi

[![make.fun](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/muherilobak-web/cat-is-innocent/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/muherilobak-web/cat-is-innocent/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

A cat sits statue-still beside a birthday cake, eyes serenely closed,
the picture of innocence. The cake disagrees: a paw-shaped scoop is
pressed deep into its pink frosting, frosting pawprints lead across
the floor straight to the suspect, and the cat's own raised paw -
plus its nose and one whisker - is coated in the evidence.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `$MAKEFUN_OUTPUT_DIR/entry.png`
(falling back to `/output/entry.png`). Pure Python standard library:
the scene is rasterized from flat shapes at 2x and downsampled for
anti-aliasing, then encoded as PNG with `zlib`/`struct`. Deterministic,
no network, no text in the image.
