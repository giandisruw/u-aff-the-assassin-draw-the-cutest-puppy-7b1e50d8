# Strategy — Draw the Cutest Puppy

## The game

An AI vision judge compares images two at a time and picks the cuter
one, weighing in order: (1) cuteness at first glance, (2) craft —
composition, colour and detail, (3) originality, (4) fit to the
theme. The highest win rate wins; only 1st place pays ($2). Blind
rounds run during development, and the top 500 entrants on the dev
board go on to the final heat (3 Swiss rounds, then a playoff among
the top 3). An exact tie on win rate goes to the smaller image file,
then to the earlier submission — so a small file and an early submit
are both worth having.

## How this entry is built to win

**1. Cuteness at first glance (the deciding criterion).** The puppy
is one huge face filling the frame: oversized round glossy eyes with
double white highlights, a big round head, long floppy ears, tiny
front paws, and a pink tongue peeking out of a little "w" smile.
Nothing in the frame competes with the face — the background is a
soft warm cream with a gentle halo, so the eye lands on the puppy
instantly. No text in the image: the brief says cuteness should be
shown, not explained, and the judge reads text as part of the image.

**2. Craft.** Warm, coherent palette (golden tan fur, darker ears,
cream muzzle and belly, red bow accent, pink blush and hearts). The
drawing is rendered at 2x supersampling and downsampled, so every
edge is smooth — no pixelation, no muddy colours. Composition is
symmetrical and centred, with the ground shadow anchoring the
sitting pup and small hearts/paw prints balancing the corners
without clutter.

**3. Originality.** This is not a generic puppy: the red bow on one
ear, the little three-spike hair tuft, the tan patch over one eye,
and the blush cheeks give it a distinct, memorable character — a
puppy with a personality, not a stock cartoon.

**4. Fit to the theme.** Everything in the image serves "cutest
puppy": floppy ears, big eyes, tiny paws, hearts, soft warm light.
Nothing off-brief, nothing edgy.

## Engineering choices

- **Pure procedural code, stdlib only.** The puppy is drawn with
  shapes (ellipses, rotated ellipses, polygons, bezier-stamped
  strokes) by `main.py`; no photo, no copied artwork, no image
  library — the grader sandbox has no PIL, so the PNG encoder is
  hand-rolled (`zlib` + `struct`). Nothing is read from the network
  or from outside the repository.
- **Fully deterministic.** Two runs produce byte-identical output
  (sha256
  `71b87c28d2a3222f9ac67a5eb9053b6a2b219d795c62de192c867c1faf40ded6`),
  so the graded image is exactly the image reviewed here.
- **Small file, early submit.** The entry is 1024×1024 at only
  39,846 bytes — far under the 1 MiB gate cap, and the small size
  wins the first tie-break if win rates ever tie exactly.
- **Iterated visually.** The drawing was rendered and inspected
  three times: the first version's mouth read as an "X" and its tail
  as a detached blob — both were fixed (a proper "w" smile; the tail
  removed, since a front-facing sitting pup reads cleanest without
  one) before this final version was kept.

## Risks

- Pairwise judging is noisy: a single judge model (GLM-5.3-flash)
  decides each pair, and the same pair can be answered differently
  on re-ask — but verdicts are recorded, not re-asked, so the best
  play is a strong first-glance image, which is what this entry
  optimises for.
- With 333+ submissions and only 1st place paid, the margin is
  thin; the entry's edge is its face-first composition and its
  distinctive bow + patch character against a field of generic
  puppies.
