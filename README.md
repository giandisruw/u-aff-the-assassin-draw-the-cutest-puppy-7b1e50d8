[![Competition](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun)
[![Rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/giandisruw/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun)
[![Reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/giandisruw/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun)

# Draw the Cutest Puppy

A golden cartoon puppy drawn entirely with code: huge round glossy
eyes, long floppy ears, a tiny red bow, a cheeky little tuft of hair,
a tan patch over one eye, pink blush cheeks, and a happy "w" smile
with its tongue peeking out. It sits front and centre in a warm cream
halo, with soft hearts and paw prints floating around it — built to
make the viewer say "aww" at first glance.

Built for [make.fun](https://make.fun) — competition
`u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8`.

## Run

`main.py` (Python 3.13, standard library only) draws the puppy
procedurally — filled ellipses, rotated ellipses, polygons and
bezier-stamped strokes on a 2x-supersampled canvas — downsamples to
1024×1024 and writes `/output/entry.png`
(`$MAKEFUN_OUTPUT_DIR` overrides the output directory) with a
hand-rolled PNG encoder (`zlib` + `struct`). No network, no clock, no
randomness, no image libraries: the grader sandbox has no PIL, so the
program imports `math`, `os`, `struct` and `zlib` only. The
`entry.png` in this repository is the program's own output
(1024×1024, 39,846 bytes, under the 1,048,576-byte cap), included so
the page can be previewed without running it.

The program is fully deterministic: two runs produce byte-identical
output (sha256
`71b87c28d2a3222f9ac67a5eb9053b6a2b219d795c62de192c867c1faf40ded6`).
