---
chapter: 98
title: One Roll, One Door
strand: howto
status: draft
target: 1820
updated: 2026-12-14
---

# 98. One Roll, One Door

The owner bought one roll of twelve-ounce cotton duck: six feet wide, thirty yards
long, {{tt_ab.roll_ft2}} square feet, {{tt_ab.cloth}}. The dome it has to cover has forty
triangles and {{tt_ab.dome_ft2}} square feet of faces before a single seam is counted.
Cut the best way there is, the roll comes up {{tt_ab.short_in}} inches short. The owner
guessed right.

But the owner also wants a big bay door, and a door is cloth you do not need. Leave
one hexagon of triangles open and the roll covers everything else, with enough left
over to tape every seam. This chapter is that cut, the seam it makes, and the one
measurement to take before the scissors come out.

## Two triangles a rectangle

Here is the coincidence that makes it easy. Every triangle of a two-frequency dome has
a long edge, and on this dome the long edge is six feet. So is the roll. Lay any
triangle with its long edge straight across the cloth, selvage to selvage, and its
point lands on the roll's centre line.

So do not nest triangles. Cut the roll straight across into rectangles, each as long
as a triangle is tall:

* every {{tt_ab.h_aaa}} inches for the {{tt_ab.n_aaa}} triangles whose three edges are all
  long, {{tt_ab.r_aaa}} rectangles;
* every {{tt_ab.h_bab}} inches for the other {{tt_ab.n_bab}}, {{tt_ab.r_bab}} rectangles.

In each rectangle, cut from the two corners at one end to the middle of the other.
That gives one whole triangle and two right-angled halves of a second one. The halves
go together point to point, lapped along their selvage edges, which never fray. Two
triangles a rectangle, {{tt_ab.rects}} rectangles, {{tt_ab.faces}} panels, and nothing left
on the floor.

## Pentagon or hexagon

A pentagon door leaves five triangles open, {{tt_ab.pent_ft2}} square feet, and
{{tt_ab.pent_left}} inches of roll to spare. A hexagon leaves six open, {{tt_ab.hex_ft2}}
square feet, and {{tt_ab.hex_left}} inches to spare.

That spare cloth is the seam tape. Cut lengthwise into strips, the hexagon's spare
makes a strip {{tt_ab.hex_strip}} inches wide for every one of the {{tt_ab.seams}} seams.
The pentagon's makes {{tt_ab.pent_strip}} inches: under the {{tt_ab.min_strip}}-inch strip
a staple needs on each side of the joint. The hexagon is also the bigger door:
{{tt_ab.sill_ft}} feet at the sill, {{tt_ab.widest_ft}} feet across at its widest
(the pentagon's is {{tt_ab.pent_widest_ft}}), {{tt_ab.door_h}} tall. So the hexagon. The
cloth decides it.

## Seams on the wood

Every edge of every triangle lands on a strut, so the panels butt there and the seam
is made on the wood, never in the air between:

1. Run {{tt_ab.bead_in}} bead of silicone along the strut.
2. Press both panel edges into it.
3. Lay a strip over the joint and staple through it into the wedge.

That is {{tt_ab.bead_tubes}} tubes for {{tt_ab.seam_ft}} feet of seams. And every seam is
also a fastening line. A gust of {{tt_ab.gust}} miles an hour lifts this dome with
{{tt_ab.lift}} pounds; spread over every seam instead of only the hem, no single line
carries it. Round the base and the door there is no neighbour to lap, so a wooden
lath clamps the edge: {{tt_ab.batten_ft}} feet, about {{tt_ab.batten_usd}}.

The skin stays removable, as Chapter {{ch.one_layer}} wants: pull the staples and the
laths and it comes off in panels.

## Measure before you cut

One measurement decides whether this plan fits, so take it before the first cut. The
cut assumes the cloth spans seventy-two inches from hub to hub. But each wedge stands
its bark up to six inches outside the triangle it frames, and over the bark the same
edge is about {{tt_ab.bark_edge}} inches.

Measure along a long strut, over the frame, where the cloth will actually lie:

* up to {{tt_ab.limit}} inches, the strips still close every seam;
* at seventy-five and a half, each seam opens {{tt_ab.wide_gap}} inches, and closing them
  takes about {{tt_ab.wide_yd}} more yards of cloth.

Wet a swatch first, too. Duck that shrinks more than {{tt_ab.shrink_limit}} percent does
it on the dome, the first wet day, and pulls every seam open by that much.

The drawing of the cut, rectangle by rectangle, comes from
`py -3.12 -m dome_cover.roll_tiling --svg`; give it `--edge` with your measured edge
and `--shrink` with your swatch, and it says whether the roll still fits.
