# Gallery

Every picture here was drawn by the code in this repository, from the same models that give
the cut lists and prices. None is an illustration. Each says how to make it again.

## Every style the Dome Creator ships

![All twelve Dome Creator designs](../assets/images/readme/every-dome-style-social-preview.jpg)

All twelve shipped designs at true relative size, from timber and split log to steel, concrete,
glass and mirror. This is the opening of the *All Domes* film (`two_v_demo/lesson_all_domes.py`),
drawn with the Dome Creator's own meshes and shader. Re-make it with `py -3.12 tools/social_preview.py`.

## The raw-wedge dome

![The raw-wedge dome in the 3-D world](../assets/images/readme/raw-wedge-dome.jpg)

The flagship: a 2V dome framed from split-log wedges, on its half-trunk foundation, as the
solver builds it. `py -3.12 -m world3d --still dome.png --view dome`

![The alternating wedge dome](../assets/images/gallery/alternating-wedge-dome.jpg)

The alternating dome: wedges set point-in and point-out by turns (light and dark), and the keys
that close each seam. `py -3.12 -m world3d --still alt.png --view alt_dome`

## The wedge zome

![The wedge zome in the 3-D world](../assets/images/gallery/wedge-zome-in-the-world.jpg)

The zome, framed from the same wedges. `py -3.12 -m world3d --still zome.png --view zome`

![The wedge zome being measured](../assets/images/gallery/wedge-zome-measured.jpg)

Its own world, with the jig table, a six-foot person for scale, and the step-by-step jig
instructions for each stick. `py -3.12 -m wedge_zome.app --still zome.png --view front`

## Mirror domes

![The Woodland Hex Mirror design](../assets/images/gallery/hex-mirror-dome.jpg)

![The Woodland Square Mirror design](../assets/images/gallery/square-mirror-dome.jpg)

The two mirror designs from the *All Domes* film. The tiles reflect a sky and a tree line the
shader computes per pixel. The 3V dome takes hexagonal tiles, the 4V square ones, and you
can see how higher frequency makes the facets read as a curve.

## The whole world

![The 3-D world overview](../assets/images/readme/world-overview.jpg)

The foundation, the dome, the zome, the alternating dome, their jigs and the cloth cover's
cutting pattern, in one world with its layer panel.
`py -3.12 -m world3d --still world.png --view overview`
