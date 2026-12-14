---
chapter: 84
title: The Software That Wrote This Book
strand: reference
status: draft
target: 980
updated: 2026-09-25
---

# 84. The Software That Wrote This Book

Not one figure in this book was typed into a sentence.

Every dimension, count, angle, percentage and price is a token in the
manuscript that gets filled in, at the moment the book is made, by the same
software that draws the three-dimensional models. When this book says the dome
is {{dome.diameter_ft}} feet across, that number came out of a solver about a
second before it reached the page.

That software comes with the book. {{tool.total}} programs — {{tool.worlds}}
worlds you can fly around in, {{tool.models}} that are arithmetic with no
picture, and the desks where the book and the films are made.

## Why a builder would open any of it

The short answer: **because your tree is not my tree.**

Every number in these pages is for one specific dome, cut from one specific
size of log, at one split count, with one orientation. Change any of those and
every downstream figure changes — the chords, the cuts, the seam key, the
timber, the price. The tables at the back are a snapshot of one solve.

The tools are how you take your own.

## Three kinds of thing

**Worlds** are three-dimensional environments with a window, a camera and
keys. This is where you go to *look* at something — to turn one decision and
watch what it does to the joint.

**Models** are arithmetic with no picture. They answer a question and print a
table: what does this cost, how long is that stick, what does the platform
take off to.

**Desks** are where you make something: this book, the films, the calculators.

## What each one is for

    {{tool.table}}

## One codebase, several faces

<!-- concept: world_chatgpt/cg_open -->
<!-- concept: world_chatgpt/ms_forge -->
<!-- concept: world_chatgpt/ms_engine -->
<!-- concept: world_chatgpt/cg_close -->

Most of those programs are faces of one codebase, and they all read the same
geometry module, so a strut length in one cannot disagree with the same strut
in another. Four of them do most of the work behind Parts 9 to 12:

- **The Dome Creator** -- the walkable site with a live bill of materials,
  where every design in Chapter {{ch.twelve}} comes from.
- **The Dome Forge** -- one dome taken apart like the layers of a paint
  program: frame, panels, drains, veins, ring, pipe, tank, rain, each a layer
  you can hide, fade, reorder or tune. Its default stack answers the oldest
  complaint there is, that domes leak: the panels dish inward and drain to one
  point each, a vein runs along the inside of every seam standing off the
  skin, and anything that gets past a joint lands in a channel instead of on
  the floor, runs downhill to a collector ring, and goes down a pipe into a
  cistern. The leak becomes the water supply.
- **The Assembly Line** -- the factory model that prices every screw, every
  wage and every overhead, and turns a bill of materials into a planning price
  (Chapter {{ch.choices}}).
- **The film engine** -- which is what drew every plate in this book. Every
  frame it makes is a pure function of time, every scene is drawn by code, and
  every figure on screen is computed by a module that proves itself before a
  frame renders. Generative video cannot be asked to be correct. This can.

So the point of a film made this way is not that you have to trust it. It is
that you do not have to: open the tools, change a preset, run it again, and
every dome, dollar and labour hour has a path back to code.

## The one that matters most

If you open exactly one thing, open the solver, and press the key that
explodes the panels apart.

Everything difficult about this method is in the gap between two panels — the
key, the angle, why the point faces inward, where the error goes. It is
invisible in an assembled dome and obvious the moment you can see into a seam,
and no drawing in this book, including the section in Chapter
{{ch.pinwheel}}, teaches it as quickly as turning it in your hands for a
minute.

## How the numbers get from there to here

Worth stating once, because it is the unusual part.

The manuscript is Markdown with holes in it. A sentence that needs a figure names
the number it wants -- `dome.diameter_ft` in double braces -- rather than
printing one. At build time a
resolver fills every one of them from the solver, the geometry and the cost
model, and an **unknown token is a hard error** — the book refuses to build
rather than printing a blank.

The reason is not showing off. A number typed into a paragraph is correct on
the day it is typed and silently wrong from the first time anybody changes
anything. Nothing fails. The book just quietly becomes untrue in places nobody
remembers.

So the arithmetic in this book is a test suite. It runs, it checks itself
against the geometry, and it fails loudly.

## It caught four things

This is not theoretical. An audit reads the finished prose and checks every
figure in it — every number carrying three or more decimals, and every dollar
figure — against what the code can actually produce. It found:

* a set of reference designs that **scaled the pinwheel's bite with the
  dome**, which is the exact error Chapter {{ch.two_lengths}} spends a page
  warning about. Every stick of the smallest dome was an inch too long;
* a triangle altitude printed as 52.520 where the solve says
  {{seam.narrowest}} — in the sentence that tells a reader whether plywood
  fits;
* four prices from before the shell lost a waterproof layer, still being
  quoted as current;
* a chapter quoting the cost of a whole upgrade as the cost of two of its
  three parts, double-counting the third.

Every one of those was written by somebody being careful. That is the point:
care is not a method for keeping numbers true across time

![What one costs, line by line.](plate-price-line-by-line.png), and a program that
re-checks them on every build is.

## Change the tree and rebuild

The whole of it — geometry, prices, figures, this book — regenerates from one
set of inputs.

Change the trunk diameter to what you actually felled. Change the split count
to what your saw and your log will give you. Rebuild. Every chapter that mentions a figure now
says your figure, without anybody going looking, and the pictures are redrawn
from your solve.

That is what "the software comes with the book" means here. It is not a
companion download. It is the thing the book is a printout of.

![Three things this says against itself.](plate-against-itself.png)

## The commands, in one place

Other chapters say what the software draws and send you here for how. Each line
runs from the folder you unpacked, with Python 3.12. The first two cloth drawings
take `--edge` with your measured strut edge, in inches; the jacket cuts are drawn
for the 72-inch edge.

| What you get | Command |
|---|---|
| The foundation, the dome and the zome in one 3-D world | `py -3.12 -m world3d` |
| The cloth cut, rectangle by rectangle (add `--shrink`) | `py -3.12 -m dome_cover.roll_tiling --svg` |
| Every jacket pattern on the roll | `py -3.12 -m dome_cover.jacket --svg` |
| The jacket cut loose for the layers under it | `py -3.12 -m dome_cover.jacket_overfit --draw` |
| The original jacket cut, inside the 72-inch roll | `py -3.12 -m dome_cover.jacket_cut72 --draw` |
