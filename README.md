# Deny Everything — The Golden Retriever Sofa Cushion

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/anjayammar74-ship-it/makefun-u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/anjayammar74-ship-it/makefun-u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

One editorial cartoon, drawn entirely by a program: a golden retriever
planted proudly in the middle of a sofa cushion that has well and truly
exploded. White stuffing drifts across the sofa, the rug and the air; a coil
spring has escaped; the torn cushion halves lean away on either side. The
dog — chin up, eyelids heavy, pupils slid sideways, one paw raised in the
universal sign for "wasn't me", a tuft of fluff still perched on his head
and another in the corner of his mouth — is certain nothing happened.

## How it works

`main.py` is standard-library only (no Pillow, no network). It rasterises
the scene procedurally at 2x with scanline span fills — polygons, rotated
ellipses, thick strokes, rounded rectangles, and stuffing puffs built from
overlapping lobes — then box-downsamples to 1024x1024 for clean cartoon
edges and encodes the PNG by hand with `zlib` + `struct`.

Every shape is a fixed literal, so the output is deterministic: two runs
produce byte-identical files from any working directory.

## Run

```sh
python3 main.py
```

Writes the picture to `/output/entry.png` (1024x1024 PNG, well under the
1 MiB gate). If `/output` does not exist, it writes `entry.png` in the
current directory instead.
