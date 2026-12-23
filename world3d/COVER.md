# Removable cloth cover in the wedge world

Run the existing world with `py -3.12 -m world3d --view cover`. Install the additional
geometry dependency with `py -3.12 -m pip install -r world3d/requirements-cover.txt`
if needed, alongside the world's existing graphics dependencies.

Press **H** for the cover and cutting-layout camera, **C** to cycle through
37, 36, 35 and 34 covered faces, and **Ctrl+E** to export the current pattern,
coordinates and fit report into a new numbered deliverables folder. The layer
panel separately toggles the cover and ground pattern. World saves include the
cover settings.

The timber uses the original wedge solver: its reference radius is approximately
9.708 feet, consistent with the owner's roughly 9.7-foot dome. The cloth uses a
10-foot radius, giving approximately 3.50 inches of radial grow room. This does
not resize any timber. Cloth shrinkage compensation is separate and defaults to
zero until measured.

The door opening removes only the bottom three triangles of one six-triangle
section. Its upper three stay covered. The optimized default covers 34 faces:
it also omits three larger lower-tier triangles for cloth economy. The crown
and middle tier remain covered. No structural members are removed.

The declared material is a 72-inch-wide, 1,080-inch-long roll. The optimized
preset uses the owner's approved 1/4-inch allowance at sewn edges, a 1-inch
perimeter hem and a 1/8-inch nesting
gap. Adjacent pairs unfold exactly about a shared edge; that edge becomes a
fold rather than a seam. Individual triangular pieces are also available.
The layout verifies exact triangle edge lengths, width and polygon overlap.
Packing is a heuristic, not a proof of optimality. Grain restrictions are not
currently imposed.

**The current 34-face preset fits with 30 cut pieces**, down from 80. It uses
approximately 505.13 square feet of cloth within the full 1,080-inch length
and 72-inch width. Larger connected panels retain folds across neighboring
facets. Concave outlines nest together without filling their notches. Two
small finishing patches remain; this is not a patch-free design.

Computed joining seams fall from 284.42 to 186.86 feet, about 34% less.
The 96.03-foot perimeter hem is unchanged. Including that hem, total sewing
edge length falls from 380.44 to 282.88 feet, about 26% less. These are
geometric lengths, not machine time or a count of repeated stitch passes.
Tabs at acute splice corners are clipped while preserving edge allowances.
Test the narrower seam construction in the actual cloth; strength is not
established by the nesting calculation.

The previous 80-piece preset is retained as `--cover-grouping optimized`
with `--cover-seam .5 --cover-hem 1`. The new default is `large`, with
`--cover-seam .25 --cover-hem 1`. Existing numbered exports are retained.

The independent verifier checks actual cut outlines, cutting gaps, per-edge
allowances, the original facet geometry, and reconstruction of each covered
face. Numerical coverage tolerance is 0.005 inch, with less than 0.01 square
inch missing on any facet. Numerical slivers below both limits are not
separate sewing patches. This is a verified geometric layout, not a claim
of globally optimal packing or the simplest possible sewing plan.

The fit assumes the entire nominal roll is usable and shrinkage is zero.
Measure usable width/length and shrinkage before fabrication. Changing those
inputs invalidates the saved preset and calculates a fresh paired layout,
which may not fit. The earlier 37-face patterns still exceed the roll;
35-face searches did not produce a verified fit.

Examples:

```powershell
py -3.12 -m world3d --view cover --cover-faces 34 --cover-grouping large --cover-seam .25 --cover-hem 1
py -3.12 -m world3d --cover-faces 37 --export-cover
py -3.12 -m world3d --cover-grouping triangles --cover-shrinkage 3 --export-cover
py -3.12 -m world3d --selftest
```

Exports include an SVG overview, a face-by-face assembly map, a JSON report,
roll cutting coordinates and face-local sewing coordinates in inches. The
SVGs are overviews, not calibrated full-size print templates.
Black outlines are cuts, brown dashes are finished/sewing boundaries, and blue
dashes are internal folds. Geometry represents nominal solver faces rather
than a survey of the installed wooden surface. Attachment hardware, cloth
stretch, drainage and connection capacities are not calculated here.
