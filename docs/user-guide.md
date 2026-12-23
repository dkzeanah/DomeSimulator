# DomeSim user guide

The full tour of every tool in the repository. For a quick start, see the [README](../README.md).

### 📺 [Watch the full demo playlist on YouTube](https://youtube.com/playlist?list=PLWuR_A0_g37I) — every tool in this repo demonstrated on video.

---

## Review generated videos

Open **Launcher > Video Review** or double-click `Start-Video-Review.cmd` to
annotate videos, generate revised scripts and build prompts, and keep each
review round. [Video Review guide](video-review.md).

## The Round House Creed

**Every house is an argument about what a person is worth.**

The straight wall argues one way — stack them, price them, and let the
market decide who sleeps inside. The triangle argues another. The
triangle says the load should be *shared*: that no member carries the
roof alone, that strength comes from how things are joined and not from
how much they cost.

A 2V dome is forty triangles and two lengths of wood. Thirty short.
Thirty-five long. Cut them once, cut them true, and those same two
numbers raise a shelter on a mountainside, on a lot outside Tulsa, on a
field three weeks after the water went down. The geometry does not check
your credit. The geometry does not know your zip code. A sphere encloses
the most room with the least skin whether you are a developer or a
widow — and that indifference is the most democratic thing left in
construction.

So we built the whole argument into code.

One floor: no staircase to age out of, no doorway that needs an apology.
Seams that drink the rain instead of leaking it. A south face that earns
its keep in sunlight. Forty triangles from **two jigs** — which means a
shop, which means a line, which means the second house goes up faster
than the first, and the hundredth faster still. Not a handmade miracle.
A repeatable answer.

We will not tell you it beats everything. We will show you the numbers
and let you disagree. Every figure in this repository — every strut,
every dollar, every labor-hour, every tree — is **computed, never
claimed**. Where the case is strong, we make it. Where it is uncertain,
we say so out loud. Where the honest answer is *not yet*, we wrote that
down too — because a housing argument that only survives while nobody
checks it isn't an argument. It's a sales pitch.

This is for the person who has done everything right and still can't get
a key.

**Build one. Then build the next one faster.**

---

# Geodesic Dome Creator

A walkable, build-a-home style **parametric dome customizer** with
RuneScape-style controls: an orbit camera, click-to-move avatar, a
clickable toolbar, a transparent-roof aerial view, and a 28-slot
backpack for picking up and dropping workshop equipment. Change the
structure, swap the recessed panels between the struts one by one
(windows, shingles, solar, plastic sheeting, ...), stack cladding
layers, pick a foundation — and watch a complete material breakdown
(weights, costs, strut cut list, trees to harvest) update live.

This is also a live investor-demo presentation tool. Geometry stays in
real-world scale, the player/avatar is a six-foot reference, and hover
tooltips explain what the audience is seeing as you explore. Press `T`
while hovering a dome, panel, prop, or camera to edit the presentation
note; notes are saved in `dome_demo.sqlite3` and persist between
sessions.

Includes the original 360° six-point perspective renderer (press `Tab`).

The simulator starts at the desktop's native fullscreen resolution.
Optional widgets start minimized; use the toolbar to open the backpack,
help strip, key legend, and operations suites as needed.

Every dome ships with its **workshop monitoring system**: a PTZ
(pan-tilt-zoom) camera hangs from the top center of the dome looking down,
and its live video feed is always on screen in a minimap-style window.
A monitor hangs high on the north wall above the doorway (with the
computer unit tucked beneath it) — it shows the same live feed, angled
down toward the floor. Click it to **take helm**, or press `C` anywhere
for remote camera control (no leash). Steer with the arrow keys, zoom
with PgUp/PgDn or the wheel; the 960x540 feed has a camera-mounted
illuminator so it clearly sees the equipment below even in a closed
dome.

## Launcher — start here

This project has grown into several standalone tools (the dome creator
below, the [assembly line](#dome-home-assembly-line-assembly_linepy),
the [masterclass lessons](#standalone-masterclass-lessons-two_v_masterclasspy-and-friends),
[Local Voice Studio](#local-voice-studio-local_voice_studiopy), and
Presenter Studio). None of them take command-line flags anymore — every
option that used to be a `--flag` is now a field in one consolidated
GUI:

```
py -3.12 -m pip install pygame moderngl numpy
py -3.12 launcher.py
```

Each tab mirrors one tool's former CLI surface (run mode, offscreen
stills, video export + narration voice settings, build-packet export,
project folders, and so on). Clicking a launch button writes a one-shot
JSON "ticket" describing your choices, then starts that tool with no
arguments; the tool reads and deletes the ticket at startup and acts on
it. Output from self-tests, exports, and other console-only actions
streams into the log pane at the bottom of the launcher window, so
nothing requires an external terminal.

The launcher is written for people who have never touched this
codebase: every tab opens with a plain-language description of what
that tool does and why you'd use it, every non-obvious field carries
grey example text showing its expected format (never treated as a real
value — it clears the moment you click in), and every dropdown/Action
choice is explained inline. Every tab also scrolls independently with
its launch button pinned in a fixed footer, so the button that actually
runs the tool is never hidden below a long list of fields.

Running any tool directly (`py -3.12 dome_creator.py`, etc.) still
works — with no ticket present it just falls back to that tool's plain
default (usually the fullscreen live app), since the launcher is now
the only supported way to change what a run does.

## RuneScape-style interface

Everything is mouse-first. **Left-click** walks, uses, toggles, and
advances menu values; **right-click** opens a "Choose Option" context
menu whose entries depend on what's under the cursor — props offer
switch/pick up/examine, panels offer swap/apply-to-all, screens offer
take-helm, dome floors offer select/construct/examine, and open ground
offers "Build here" with every preset. The menu panel is fully
clickable (tabs included), the toolbar drives all panels, and a
collapsible **hotkey legend** (`K` or the Keys button) sits by the video
feed. WASD moves only in first-person (`P`); in the default overhead
view the arrow keys rotate the camera and clicking the ground walks.
When you're inside a dome, the structure above you automatically turns
see-through so the camera never gets blocked.

The main 3D view is framed as its own world pane with a RuneScape-style
command rail on the right. The rail contains the site minimap, selected
dome summary, and contextual dome actions so investor demos stay less
cluttered. Selecting any dome opens the Dome controls automatically,
including manual X/Y coordinates and a click-to-move action.

## Many domes

The **Domes** toolbar button opens the site manager: every dome on the
site with its style, status, live load, and vision summary. Click a row
to select it (menus, stats, BOM, and the video window all follow the
selection) and open dome actions: walk to, move, resize, simulate, or
delete. Right-click a row opens the same action menu. Use **+ Add dome**
to pick a style and click the ground to have a crew build it there.
Placement, moving, and resizing refuse overlaps with other domes so the
site remains physically credible. Save/load round-trips the entire site.

Every dome carries the same monitoring computer: its own apex PTZ
camera, wall monitor, and **vision system** that runs simulated object
detection on whatever the camera sees — counting props and people in
view and building quantitative averages over time (objects in view,
occupancy %, most-seen types). The stats appear on the camera OSD
(`DETECT 3: Person, Worktable... · avg 2.7 · occ 12%`) and in the dome
manager rows.

## Panel Lab

Menu page `LAB` is the custom panel creator: pick a base surface (ply,
glass, solar...), stack hardware components — V-brackets (8 screws
each), L-brackets, corner gussets, foam seal, silicone, hinges,
latches, LED strips — and create it as a new panel type. Custom panels
join the panel-swap cycle and fill options, render their brackets along
panel edges, add their install minutes to the construction schedule,
and roll up in the BOM as total hardware counts (e.g. 315 V-brackets,
2,520 screws for a 3-bracket panel across a 105-panel dome).

## Manufacturing operation: construction sim, power, plumbing

**Construction simulation** (`File > Simulate construction`): a worker
in a hi-vis vest builds the dome element by element in real
trailer-manufacturing order — site/foundation, floor layout, frame from
the base ring up, hubs, entrance framing, sheathing bottom-up, cladding,
rough electrical conduit, plumbing rough-in, partitions, equipment, and
commissioning. Every step carries a real-world labor estimate; the
status bar shows step, elapsed vs. total labor-hours, and the projected
schedule (e.g. ~100 h / 12 days for the Timber Workshop). `[` / `]`
change the time scale, and right-clicking the status bar opens crew
options — add workers (diminishing returns: a crew of 3 cuts a 47-hour
dome to ~2 site-days) or cancel the job. The BOM includes the full
construction estimate.

The **Crew** toolbar widget adds worker management: each worker has a
target dome, assigned task focus, detected action, labor hours, and
walking distance. Right-click the construction status bar to add/remove
workers, assign the crew to a specific dome, or shift the task focus.
PTZ cameras identify visible workers and the action they appear to be
doing, then roll those counts into the live worker display.

**Electrical system** (`File > Electrify dome`): adds a battery bank,
charge controller, and LCD power meter, rings the outer wall with wall
outlets, and converts a south band of shell panels to solar. Devices
must be within cord reach (3 m) of an outlet to draw power — click a
lamp or appliance to switch it on/off. The **Power** panel (toolbar or
`N`) is the live meter: battery %, kWh, solar input, net flow, and
per-dome load, with time accelerated ×600 so charge/drain is visible.
Drain the battery and loads shed until solar recovers it. Plumbing
rough-in (hot/cold PEX + drain runs to every water fixture) is drawn on
the floor and priced in the BOM.

**Second dome** (`File > Build second dome`): dispatches the worker to
construct a smaller dome next door — watch it rise piece by piece. It
ships with a central **power column with four concentric outlets** and
lamps plugged in around it, and it ties into the *same* battery bank
and solar input as dome 1. The power panel then tracks consumption per
dome; toggle individual lamps in either dome to vary the loads.

## Dome Home Assembly Line (`assembly_line.py`)

A standalone factory simulation of the manufactured-housing production
line: a transfer carriage rolls a dome down rails through **15 numbered
gantry stations**, each adding one build step in real trailer-plant
order, until every component of the finished home is present:

1. **Floor framing** — wood floor built into the base ring (rim,
   joists, decking)
2. **Dome shell framing** — geodesic timber frame raised bottom-up
3. **Center utility column** — floor-to-apex service column carrying
   water and power in one column, with the **crane anchor** fitting on
   the outside of the apex
4. **Water lines** — hot/cold PEX + drains through the floor, all
   terminating centrally at the column
5. **Power lines** — conduit through the floor to the column
6. **Fixtures & outlets** — toilet, shower, sinks set; outlets on the
   column and perimeter; breaker panel
7. **Insulation** — batts packed into every frame bay
8. **Sheetrock** — interior shell rocked
9. **OSB sheathing** — panel board covering the dome exterior
10. **Water barrier** — sill/water membrane over the OSB
11. **Shingle scales** — plastic-scale mechanical water barrier
12. **Fiberglass encasement** — the entire structure encased watertight
13. **Watertight hatch door** — sealed marine-style hatch, the home's
    only opening (**zero windows**)
14. **Interior fit-out** — complete kitchen, bathroom, and bedroom
    (auto interior-cutaway view while this station works)
15. **Solar array** — solar skin on the sun-facing band + final QC

At the end of the line a gantry crane hooks the apex anchor, lifts the
home off the carriage, and sets it on a **big mechanical lazy susan**.
The geared turntable then rotates automatically so the solar band
tracks the sun as it arcs across the sky.

### An investor decision tool, not just an animation

The line is driven by a real cost-and-labor model in
[al_build.py](../al_build.py), so the running demo shows the numbers an
investor actually underwrites. Dome-line assumptions live in its editable
`ASSUMPTIONS` block; the independent site-shed benchmark lives in
[site_shed.py](../site_shed.py).

- **Four product lines.** The same line builds a **Dome Home** (full
  15-station build), a **Storage Shed** (frame + corrugated sheet metal),
  a **Greenhouse** (aluminium frame + polycarbonate glazing + grow
  benches), and a **Storm Shelter** (small welded short-strut steel-plate
  dome). Each has its own station sequence, materials, size range, and
  pricing; the build sequence and checklist adapt per type.
- **Real per-element economics.** Every strut, pipe, panel, and fixture
  carries a material cost and an install-labor time. A per-station crew
  (default **2 workers**, adjustable live) **fetches each element from a
  material stockpile** and walks it to its spot at a real human stride
  (0.76 m/step); **steps, distance, labor-hours, and dollars accrue live**
  as ground-truth numbers, and a **fade-away `+$cost` popup** rises off
  every element as it's placed.
- **Random product mix, persisted.** Each run randomizes the dome (type,
  size, frequency, layout, cladding). Finished units are serialized,
  saved to SQLite (`dome_yard.sqlite3`), and **stacked in a growing yard
  that survives across sessions** until you clear it. Startup performs an
  idempotent, column-by-column schema migration so older yard databases gain
  new fields without deleting units or requiring a manual reset.
- **Advanced finished-dome inspection.** Click any yard dome to open a
  **Photoshop-style LAYERS panel** — toggle each layer visible/hidden and
  solid/transparent to peel the shell back — plus a **buyer TOUR** camera
  (eye-level walk-through with the shell x-rayed) and live **material
  variance** swapping. The whole shell is also togglable to see-through
  mid-build with **X-RAY** (button or `X`) so the interior stays visible.
- **Fixed conventional comparison shed.** A **24 × 16 × 10 ft** site-built
  gable shed is parked beside the finished-dome yard and never enters the
  assembly line. This is intentionally a bare-minimum **sub-$10k** shell:
  compacted gravel strips, 15 precast deck blocks, pressure-treated skids,
  2×6 floor framing and plywood, 2×4 walls, site-built 3:12 rafters,
  structural T1-11 siding, economy shingles, and double plywood doors—no
  slab, windows, utilities, or finish package. Click it—or press
  **SHED VS**—to peel its nine build layers apart and see the itemized
  **$8,720 build / $9,689 quote** beside the
  selected/reference dome: floor area, enclosed volume, cost, quote,
  $/ft², labor, modeled crew, and working days. This benchmark is excluded
  from factory throughput, sales, and the production ledger.
- **Sales without disappearing inventory.** A sales office sits by the lot;
  each dome shows a
  **price + buy-here-pay-here monthly sign**. Customers walk over, buy a
  dome (it flips to **SOLD**), and then leave it in its assigned yard slot.
  Sold and unsold domes both persist, accumulate, and remain clickable for
  inspection; **SELL** only records ownership/revenue. The SOLD status is
  displayed with—not instead of—the original price and BHPH monthly payment.
- **Full-page live pricing editor.** Press **PRICES** or `P` to edit all 21
  catalog element categories used across Dome Home, Storage Shed,
  Greenhouse, and Storm Shelter builds. Material $/element, labor minutes,
  weight, burdened wage, overhead/labor-hour, and each product's base and
  per-m² sale price are editable. **APPLY + RESTART** reprices the current
  run and persists the settings in `assembly_pricing.json`; **RESET
  DEFAULTS** restores the shipped model.
- **Live dockable panels** (tab row, top-right): **P&L** (materials +
  labor + overhead vs. sale price = gross margin, with lumber/resin/wage
  **sensitivity toggles**), **FLOW** (per-station takt time, the
  bottleneck, single-piece vs. pipelined throughput, QC first-pass yield,
  downtime cost), **BOM**, **VS** (dome vs. the fixed site shed),
  **VALUE** (solar kW, R-value, off-grid autonomy, embodied carbon,
  OSHA), **SCALE** (1/3/6-line scenarios + break-even), and **YARD**
  (production & sales ledger — built, retained on lot, sold, revenue).
- **Interactive.** Speed slider, pause/step, follow / cutaway / **x-ray**
  / **cinematic** (drag to change angle while it orbits) cameras, snapshot
  export, **hover any placed element** to inspect its cost/labor/weight,
  a **pre-run configurator** (pick type/layout/size/frequency/cladding or
  randomize), **crew size** control, **disruption injection** (supply
  delay, breakdown, worker absence), **SELL**, **PRICES**, **SHED VS**, and
  **clear yard**. A faint bottom legend keeps every keyboard and camera
  control visible in normal and inspection views.

```
py -3.12 launcher.py                 # Assembly Line tab: windowed/fullscreen,
                                      # self-test, offscreen-stills options
py -3.12 assembly_line.py            # direct run, fullscreen, no options
```

Controls: `Space` pause, `[` / `]` speed (x0.25–x8), on-screen speed
slider, mouse-drag orbit, wheel zoom, `F` follow/free camera (WASD pans
when free), `C` interior cutaway, `X` x-ray shell, `V` cinematic orbit,
`-` / `=` crew size, `P` / **PRICES** open the full pricing editor,
**SHED VS** open the site-shed comparison,
left/right arrows orbit in their matching on-screen direction,
`R` start a new random dome, `Esc` quit / exit
inspection. Everything else (panel tabs, control-bar buttons,
configurator, yard domes, layer toggles) is clickable; the bottom toolbar
remains active in both normal and inspection views. Every dollar and
time figure is editable live through **PRICES**, or directly in
[al_build.py](../al_build.py) (dome line) and [site_shed.py](../site_shed.py)
(site-built comparison).

## Every render is a release, and now a teaser too

An export used to produce a film. It now produces the film, the phone
cut beside it, the release folder of thumbnails and platform copy --
and **the teaser**, cut from the same lesson's own chapters into
`deliverables/teasers/`. That last one used to be a separate thing
somebody had to remember to ask for, which is why most films did not
have one. It is part of what "render" means now, for every film, and
`teaser=False` in a ticket is the only way to skip it.

**A number in the corner.** Every chapter of every film now carries
its own beat number in the top left -- `03 /26` -- so a note about a
film can say *beat 17 is wrong* instead of describing the picture and
hoping. It is in `MasterclassApp.draw_beat_badge`, it is on by default
for every lesson, it stays out of the way of the title card and the
math overlays, and `beat_badge=False` on a `Lesson` turns it off for a
film that wants a clean frame.

**Labels in a phone frame.** A 9:16 picture has a fraction of the
room a 16:9 one does, and the vertical cuts were handing every world
label to the layout resolver and drawing whatever came back --
including the ones the resolver had explicitly reported as
unplaceable. The result was a pile of overlapping panels with the
subject somewhere underneath. `portrait_ui` now budgets the area
labels may cover, drops what will not fit clear of its neighbours,
and resolves the survivors a second time so they spread into the room
that freed up. Six labels you can read beat eleven you cannot, and
`portrait_ui.validate_portrait_ui()` keeps it that way.

## The teaching-video engine

The Masterclass started as one lesson about domes and is now a general
engine for programmatic teaching video: you write a Python module that
computes its own facts and paints its own pictures, and it produces a
narrated, subtitled, deterministic MP4. Nothing in the engine knows what
a dome is.

`docs/video-engine.md` is the architecture, with Mermaid diagrams of the
render loop, the Lesson model, and how measured speech sets the timeline.

```powershell
py -3.12 scaffold_lesson.py mysubject "My Subject Masterclass"
npm install                        # once: diagram tooling
npm run diagrams                   # docs/*.md -> docs/diagrams/*.svg
```

`scaffold_lesson.py` writes a facts module and a lesson module that
already render and already prove themselves, so the first thing you do on
a new subject is replace placeholder facts rather than write boilerplate.

Every video the repository produces is listed in
`two_v_demo/deliverables.py`. The Masterclass tab's `render_all` action
rebuilds all of them in order, one at a time.

## Standalone Masterclass lessons (`two_v_masterclass.py` and friends)

The Masterclass is a separate ModernGL world for teaching and YouTube
capture. It does not enter the Dome Creator site or the assembly-line factory.
One renderer plays every lesson below, chosen from a Lesson dropdown (24 of them at the time of writing, including six montage cuts and the micro-drama):

* **`2v` - 2V Geodesic Masterclass, 14 chapters.** Reconstructs the geometry
  from phi coordinates, normalizes the parent icosahedron, animates midpoint
  projection, discovers the two chord classes numerically, audits the supplied
  72 in / 63.5 in members, builds the 30-SHORT / 35-LONG hemisphere cut list,
  and raises the dome from the base ring to the apex.
* **`build` - 2V Dome Construction, 46 chapters.** The same derivation, then
  everything that comes after it: choosing a radius, choosing a hub system,
  centre length versus cut length, end-cut angles, panel bevels, hub types,
  stock lengths and offcut, saw jigs, setting out the base decagon,
  foundations, riser walls, raising ring by ring, closing the crown, the
  measurement loop, skinning, openings, and the four mistakes that actually
  stop domes going up. It shows that a ten-sided base ring amplifies a strut
  error by exactly phi.
* **`hex` - Hexagonal Dome Masterclass, 20 chapters.** Why a sheet of
  hexagons will never curve, why every hexagon cage needs exactly twelve
  pentagons, the single-hexagon frame dome you can cut from one strut length
  (twenty regular hexagons, ninety identical struts), and what raising the
  frequency costs: more strut lengths, more hexagon shapes, and panels that
  stop lying flat.
* **`zome` - Zome Construction Masterclass, 19 chapters.** Rooms swept from a
  star of directions: every face a parallelogram and therefore flat by
  construction, one strut length, hubs on perfectly level rings, a true point
  at the top, and the rhombic triacontahedron whose thirty identical panels
  have diagonals in the golden ratio.
* **`line` - Assembly Line Energy Masterclass, 24 chapters.** What building
  one dome actually costs the two people who build it. An articulated
  two-person crew is animated through all six motions of every part
  placement - walk, lift, carry, position, fasten, recover - with the
  mechanical work computed limb by limb from Winter's anthropometric tables
  and the food energy totalled per motion, per station and per shift. It
  keeps two numbers strictly apart: the mechanical work is computed and
  exact, the metabolic cost is modelled from published task intensities and
  the Pandolf load-carriage equation, and every borrowed constant is named
  on screen and in the report. The finding it exists to deliver: across a
  whole dome, lifting is a fraction of one per cent of the fuel, while
  fastening - which raises nothing at all - is ninety per cent of it.
* **`master` - The Dome Simulator Master Presentation, 108 chapters.**
  The one film that walks the whole project end to end: a tour of every
  tool's 3D world (Dome Creator, Dome Forge and its Jig Shop, the
  Assembly Line, the video engine itself), the case against the square
  house, the complete 2V construction masterclass, the hubless method
  and the compound cut, raising the frame — cables in the trees
  included — the frankendome and why it exists, the starter home priced
  four ways, and the factory case. It introduces the **math screen**:
  chapters that keep the picture live on the left while a worksheet
  panel derives every figure step by step and lands on a conclusion
  band — thirteen of them, one per major claim, every line formatted
  from the same modules the interactive tools run on
  (`two_v_demo/master_facts.py`), so full transparency is a property of
  the film rather than a promise in it.
* **`world` - Every Dome In The World, 27 chapters.** All twelve Dome
  Creator presets, one chapter each. Every dome in it is rebuilt live
  with `dome_model.DomeModel` from the same configuration the Preset
  button loads, and its struts, panels and hubs are painted from that
  model — so the Whole Trunk Lodge on screen *is* the Whole Trunk
  Lodge, and every count and dollar beside it is read off the same
  bill of materials the tool shows you. Twelve designs stand together
  at true relative size, then math screens derive the frequency ladder
  (including why odd frequencies give a dome taller than a
  hemisphere), hub versus hubless framing, price per square foot
  across the catalogue, envelope per square foot of floor, and the
  flat parts list at three sizes. To check any figure, open the tool,
  load that preset, and read the BOM.
* **`world_chatgpt` - 10 Dome Builds, The Accountable Master Cut, 30
  chapters.** A second pass over the same catalogue with a different
  emphasis: ten real Dome Creator presets shown with Dome Forge and
  Assembly Line context, and for each build a material breakdown, a
  construction-event labor breakdown, and a modeled direct-sale price.
  Its figures are stated as what they are — code-model outputs, not
  bids — with site, permits, freight, tax and local engineering
  explicitly outside the model.
* **`scratch` - From Scratch: Every Calculation Behind A Dome On
  Screen, 46 chapters.** The one lesson aimed squarely at somebody who
  has never written a line of code, and the only one that follows the
  job past the geometry and all the way to the pixel. The first half
  derives the **shape**: phi placing twelve points, the divide that
  makes them a unit-free recipe, Euler's V - E + F = 2 proving the
  surface closed, the midpoints that land fifteen per cent too deep,
  the single division that makes the shape geodesic, the two chord
  factors that fall out of it four different ways, and the one
  multiplication that turns all of it into a cut list. The second half
  derives the **picture**: why a strut has to become an eight-sided
  tube of twenty-eight triangles, what a cross product tells you about
  a face, what the graphics card actually receives (10 floats a vertex,
  3,900 triangles, 457 KB), how two angles and a distance place a
  camera, why the world is moved instead of the camera, what the
  projection matrix does and does not do, the divide by w that *is*
  perspective, the stretch onto a pixel, the depth buffer and where its
  precision goes, backface culling, and the three dot products that
  decide how bright a surface is. Eighteen math screens, and the second
  half is unusual even by this repository's standards: the camera,
  projection and pixel figures are produced by calling the renderer's
  own functions, and the field of view, near/far planes, light
  direction and lighting weights are *parsed back out of* `app.py` and
  the fragment shader rather than retyped, so changing the renderer and
  forgetting the lesson raises an error instead of quietly putting a
  lie on screen (`two_v_demo/scratch_facts.py`). The pictures obey the
  same rule: the clip-space chapter really multiplies this dome by the
  real matrix and divides by w — that is why it leans — the culling
  chapter really counts which faces point away from the real eye, and
  the lighting chapter draws the same four vectors its math screen
  prints.
* **`wedge` - Eight Cuts To A House, 29 chapters.** The same 2V
  hemisphere, built straight from the tree. Each member is a raw
  45-degree log sector -- split half, quarter, eighth, crosscut once --
  used with the curved bark face outward and the pith line inward, so
  the tree's densest wood ends up on the weather side and nothing is
  squared, edged or trimmed off first. The shell is forty independent
  triangular frames: inside each one the three members run as a
  same-handed pinwheel, every head cut square against the side of the
  next member and every tail running on through the previous member's
  band, which makes the mathematical corners *reference points that no
  stick reaches* and removes every mitre and bevel from the job.
  Neighbouring panels never share a stick -- each brings its own member
  to a shared edge and the pair meets through a spline, key or hose
  gasket, which is what absorbs the four and a half degrees of dihedral
  variation that would otherwise have to be cut into the timber seam by
  seam. Ten math screens compute the trunk's board feet from its taper,
  pack true 2x4s into the same sections row by row, cost the ripping
  kerf, measure the joint's bearing and vertex gap, and solve the
  pinwheel backwards for the dome two six-foot members size. It also
  disagrees with its own source: the brief estimates 32 true 2x4s per
  tree and an honest packing gives 25, so the comparison is made twice
  and the film says so on camera (`two_v_demo/wedge_geometry.py`).
* **`why` - Why Wedges: A Dome That Does Not Need A Sawmill, 39
  chapters, about 21 minutes.** The combined cut: it borrows the
  mechanism chapters and three math screens outright from `wedge`
  (the member, the pinwheel joint, the shell the trees size) so the
  two films cannot drift apart, and spends its own chapters on where
  the method came from and what it is worth.

  It opens with the **frankendome** -- forty triangles joined edge to
  edge, deliberately strut-agnostic, with a ten-piece crown pentagon
  instead of the usual fifteen -- and the **V bracket** that made
  edge-to-edge joining of odd-shaped members possible. Once the
  connector stopped caring about section, the section became a choice,
  and the cheapest possible member turned out to be a log with three
  saw cuts in it.

  The economics are **measured, not estimated**. Two timed cutting
  sessions: twelve wedges in two hours on ten dollars of fuel and bar
  oil, and separately forty-two feet of rip at six inches of depth in
  one hour. Those measured different things, so dividing one by the
  other gives feet of cut per wedge -- **7.00 ft** -- and the geometry
  predicts the same figure independently at **6.12 ft**, because eight
  sectors take seven passes down a section. They agree to 12%, and the
  gap is rolling the log, setting up and sharpening. That agreement is
  the only reason any rate in the film is worth quoting.

  One wedge from a twelve-inch trunk carries **2.69 dressed studs'
  worth of section**; the estimate on site was 2.5 and planning uses
  2.0. At $8.88 a stud plus tax, the rule of thumb ($10.00/wedge) and
  the strict calculation ($10.10/wedge) land **1% apart**, because a
  conservative multiplier and a generous length cancel. Five wedges an
  hour is **$50/hour gross, $45 net of fuel**.

  Against buying: enough studs to match the section the wedges provide,
  **plus** the 10% you buy and reject, the 3% lost in transit, the
  truck loads and the hours they take. **$1,476 in cash to buy this
  dome's frame against $120 of fuel to cut it.** Fifteen sets of hands
  are enumerated between a standing tree and a rack, and every margin
  is inside that shelf price.

  The structural chapter carries a **condition rather than a boast**.
  Section grows with the square of the radius and bending with the
  cube, so whether a raw sector beats a two-by-four is a question about
  diameter. The film solves for the crossover: above **7.31 in** of
  trunk a sector has more section than a dressed 2x4, above **9.14 in**
  it is stiffer, above **11.00 in** it beats a full-dimension one. At
  the twelve-inch trunks actually being cut it is at 269% of a stud's
  area and 226% of its bending, and every interior edge carries two of
  them. Below nine inches the argument fails, and the film says so.

  Also: 88% of the tree kept split against 45% packed with rectangles;
  three named machines leaving the chain; why a bend costs a six-foot
  piece **2.7 times less** than a sixteen-foot stick; what turning the
  wedge about its own axis is worth (same area to a thousandth of an
  inch, 1.25x the section modulus); the 4.43 deg of dihedral variation
  that lives in a key instead of in 55 bevels; and the twelve-step jig
  whose head-end cut is never measured.

  Sixteen math screens. Every geometric figure is pulled out of the
  raw-wedge simulator at render time through
  `two_v_demo/raw_wedge_bridge.py`; the measured figures and the
  remaining estimates are kept in two separate declared tables and put
  on screen before any money is discussed
  (`two_v_demo/wedge_why_facts.py`).
* **`drama` - EP_DOME_001, four beats, 60 seconds, shot vertical.**
  Not a lesson at all: the first episode out of the **narrative
  module**, a character-and-drama engine layered on the same renderer.
  A script is JSON -- beats, camera cues, rig actions, dialogue -- and
  the director turns it into blocking, proximity, eye contact, timed
  character kinematics and a camera that moves shot by shot. Seven rig
  actions (slap, gasp, invasive step, disdainful turn, clenched fist,
  lapel grab, point-command) run on the same posable figure the
  assembly-line lesson walks around; the dome supplies the staging
  (apex power position, curved-wall pinning, LED rim light on real
  struts); and every shot is framed 9:16 with the subject's eye-line
  computed onto the upper third and *measured* on a 1080x1920 frame
  rather than eyeballed. It is written to disagree with its own
  specification where the specification does not survive contact with a
  tall frame: a 35-to-85 mm "push-in" would dolly backwards, a 0.4 m
  over-the-shoulder fills the frame with the back of a head, and 25
  degrees of up-tilt sinks the subject out of the picture. Each is
  changed, checked, and the reason written down where the number is
  (`two_v_demo/drama_camera.py`).
* **`hype` - Frankendome, 36 beats.** Not a lesson, and it does not
  pretend to be one. The montage runs full-frame with a single line of
  type over it, at a quicker speech rate than the masterclasses, and it
  argues the case: build the geodesic skeleton once, keep the bones, and
  replace, repair, upgrade and Frankenstein everything else for the next
  fifty years. Its pictures are drawn from the same 2V hemisphere the
  lessons use, because the claim is precisely that this one skeleton can
  carry fifty years of different panels.

Nothing in the five lessons is a typed-in number. Each has a geometry module
that computes and then proves its own claims, and `Action = selftest` runs
those proofs before any of the figures reach a frame.

```powershell
py -3.12 -m pip install -r two_v_demo/requirements.txt
py -3.12 launcher.py               # Masterclass tab: every option below
py -3.12 two_v_masterclass.py      # direct run: 2V geometry lesson
py -3.12 dome_build_masterclass.py # direct run: construction lesson
py -3.12 hex_masterclass.py        # direct run: hexagonal dome lesson
py -3.12 zome_masterclass.py       # direct run: zome lesson
py -3.12 line_masterclass.py       # direct run: assembly-line energy lesson
py -3.12 frankendome_hype.py       # direct run: the Frankendome montage
```

### Video presets — reproduce any published render with no setup

Every video here was produced by a specific combination of lesson,
action, resolution, frame rate, narration voice, speech rate and
segment choices. Remembering which combination made which file is
exactly the knowledge that makes a repository impossible for anyone
else to rebuild, so it lives in [render_presets.py](../render_presets.py)
as data instead.

The Masterclass tab opens with a **Video preset** dropdown. Pick one
and every field below it fills in with the exact setup that produced
that file; press **Launch Masterclass** and you get the same video.
Nothing to configure, nothing to remember. The fields are only filled
in, never locked, so you can still change anything afterwards.

The voice settings are part of the render rather than decoration:
chapter lengths are measured from the synthesized speech, so changing
a voice or a rate moves every chapter boundary after it. That is why
each preset states voice, rate, pitch and volume explicitly.

Twenty-two presets ship — the master presentation, every dome in the
world, the from-scratch explainer, the radial-wedge build, each teaching lesson, the montage
and campaign films, the dome-house lookbook, plus five quick jobs
(contact-sheet stills for any of the three big films or the lookbook, a
voice audition, and `render_all` to rebuild
the entire published set from a fresh clone). The launcher's smoke test drives every one of them,
asserting that each fills the fields and produces the right ticket, so
the "no setup" promise is checked rather than claimed.

Self-test, calculation report, narration script/SRT, build-packet export
(CSV cut list + OBJ + field guide), offscreen stills, video export with
neural narration, voice preview/listing, and the ffmpeg/ffprobe paths are
all fields on the launcher's **Masterclass** tab now, in place of the
former `--selftest` / `--report` / `--script` / `--build-packet` /
`--shots` / `--export-video` / `--voice*` / `--ffmpeg` flags.

See [two_v_demo/README.md](../two_v_demo/README.md) for presenter controls,
voice audition/selection, measurement conventions, and video-export notes.
The exporter also contains a compatibility audio mixer for older FFmpeg builds
that lack `adelay`/`loudnorm`, so generated chapter audio is still assembled
and embedded in the final MP4.

## Raw Wedge Dome (`geodesic_raw_wedge_dome_dihedral.py`)

A self-contained ModernGL world for the dome built out of raw log
wedges, and for the jig that makes its joints repeatable. It is one
file on purpose -- it is the thing you hand somebody who wants this
dome and nothing else -- and the launcher's **Raw Wedge Dome** tab
configures it.

**The four orientations.** A 45-degree sector is not symmetric, so
which way it faces about its own long axis is a decision, and there
are exactly four. The panel in the bottom-right corner draws all four
as a cross-section through **one seam**, with each stick in its own
panel's frame, because panel-inward points in opposite directions on
the two sides of a seam. Read as a pair, the four states are the four
things two wedge points can do: both in toward the centre of the dome,
both out at the sky, apart into their own triangles, or toward each
other across the seam. Press `U` to cycle.

**Two ends, two different operations.** The butt end is cut *before*
assembly, off the jig, to the compound angle its receiving neighbour
presents -- the same cut for every member of a family, so it batches.
The head end is not cut at all. It arrives long, hangs off the board,
and stays long while all three butts are pulled up tight and the
pinwheel closes; only then does a saw run flat along a fence and take
it off at the plane the neighbouring member has already established.
Nothing is measured. Press `4` to switch between the long head and the
flush-cut one, `7`/`8` to change the allowance.

**The jig, one step at a time.** The fixture used to appear all at
once, fully built and fully loaded, which made it impossible to see
what any part of it was for. `9` and `0` now walk twelve steps: bare
bench, triangle struck, axis rails, red/green orientation fences, the
two cut planes, the butt cut made off the jig, the three members
arriving one at a time (the last one backed off along its own axis,
because a closed pinwheel captures it at both ends), the loop pulled
up tight, the three heads flush-cut, and the finished panel leaving.
A panel at the top right names the step, says what you are looking at,
says what that part of the fixture physically enforces, and carries a
legend for every colour on the bench. `L` flies the camera to the jig
and then to each corner joint in turn.

Headless modes write the whole fabrication package -- cut schedule
(now stating for each end whether it is cut before or after assembly,
and where), seam join schedule, a two-phase jig cut sequence, the jig
walk-through as plain language, per-panel jig SVGs and reusable
fixture OBJs.

**What it costs, in the same window.** Press `F3`, or click the
buttons along the bottom left, and a cost calculator opens over the
scene. It prices the dome you are standing in -- the 2V frame on a
six-foot longest member, the standard *seed* -- line by line: the
frame, the open floor, the insulation bladders and pop-in panels, the
removable shell, the utility column and seal cap, the machinery, the
utility panels and the shop labour, then what it costs to build and
what it sells for.

Nothing in it is typed in by hand. The member count, the panel areas,
the shell area, the cavity volume and the cooling load are all
measured off the same solved geometry the tool is drawing; the prices
are declared in one table with a unit and a reason on each, and eleven
of them are borrowed from `two_v_demo/dome_costing.py` and
`two_v_demo/dome_performance.py` rather than restated. Four pages:
**QUOTE** is one dome in full, **PRICES** is every input with a way to
type your own number, **LEVERS** ranks what each single saving is
worth off the price, and **SEEDS** is the catalogue side by side. SAVE
writes your prices to `seed_prices.json`, EXPORT writes the quote out
as a spreadsheet to a new file every time.

## The seed dome (`seed_model.py`, `seed_world.py`, `seed_console.py`)

The product this shop manufactures: a *stem-cell dome*, shipped bare,
built on top of. A 2V hemisphere on a six-foot longest member,
wedge-cut framing, 19.42 ft across and 276.99 sq ft of ten-sided
floor. Its geometry comes from the raw-wedge solver and is checked
against Zip Tie Domes' published 2V calculator figure by figure; they
agree to four decimal places, because both are the same icosahedron.

**The interface boundary.** Power and water arrive in the middle of
the pad, come up through the floor, up the utility column past the
fixtures, and out through a sleeve at the apex. The top of the dome is
a socket, not a roof. A gasketed **seal cap** bolts over it -- meant
to stay shut for years and come off in ten minutes -- and under it a
line can be run down the outside of the shell to a **utility panel**
hanging off the rim, mostly outside the footprint, reaching back in
through a gasketed port. Adding an exhaust fan, a tankless heater or
an air conditioner therefore never cuts a new hole in a weathertight
surface.

**Why "stem cell".** Because the frame has not decided what it is
yet. It is forty identical triangular openings, and it does not know
or care what is in one -- a panel compression-fits against the wedge's
own lip, and lifting it out puts the opening back. So the *function of
the building is a set of panels*: mirrors and deadening make a gym,
skylights and louvres make a workshop, three base bays replaced by one
wide opening make a garage. Nothing structural is touched to do any of
it, which means this is not a building that *has* a use; it is a
building that has a use at the moment. The catalogue is
`seed_model.PANELS` -- blank, window, opening window, door, open-bay
door, skylight, louvre, exhaust, solar bay, flue, acoustic, mirror,
serving hatch -- and `seed_world.build_panels` draws whichever set a
fit-out asks for, which is how the film swaps a guest house into a
garage on camera.

**The shell comes apart as well as off.** It is moulded in four slices
meeting down an **S-lip** seam -- one edge folds out, the next folds in, a
gasket sits in the return and the latch pulls the joint shut, so it is
watertight because of the shape rather than the sealant. The same lip runs
round the bottom and snaps onto the pad. `seed_world.build_seed_shell(split=)`
fans the slices along their own bearings, which is how the film shows it. The
number that goes with it is on camera and is not the flattering one: a quarter
of this shell is **427 lb** -- four people or the yard crane, not two people.
Eight slices halve it and double the seam. `seed_model.heaviest_piece()` holds
that figure, and the film's selftest refuses any narration that says "two
people can carry".

**The buildings a homestead wants second.** Most people who would
build one of these already have somewhere to live; what they are short
of is a *second* building. Nursery $38,877, gym $40,716, studio
$40,857, guest house $43,141, garage $44,047, workshop $46,173 -- same
120 members, same pad, same core, same hardware, different bays. The
frame line of the quote does not change between any of them, which is
the whole manufacturing argument. The shapes do the same thing: a
sauna is the same forty panels stretched up, a jacuzzi the same forty
turned over, a bunker the same forty with soil against them, a
treehouse the same forty on a saddle.

**The shell is a boat hull, and it is priced like one.**
`hull_laminate.py` holds four named systems anybody in the marine
composites trade would recognise -- sheathed ply in epoxy, the
boatyard polyester schedule, premium marine polyester, and a vinyl
ester hull -- with their real fabric weights and a supplier's
published prices. Laminates are costed **by weight**: ounces of glass
per square foot times a resin-to-glass ratio, which is the industry's
own method and the thing the first version of this model got wrong.
Over this dome's 1,325 sq ft of laminate, with the S-lip seams of a
four-slice shell in each, the four come to $5,395, $6,045, $6,668 and
$9,144 -- $4.07 to $6.90 a square foot.

**Whose bill is whose.** The deck, the barrier, the service port, the
tank and the under-floor storage are the landowner's -- $7,412, built
once, kept when the dome leaves. That is passive income with no
building to maintain, and it is what lets a dome be sold for what a
dome costs rather than what a dome plus a foundation plus a piece of
land costs. None of it is in the dome's price.

**The bay, which is what a wedge is actually for.** A wedge is not a
rectangle: its inward face stands proud of where the panel sits, so
every bay has a 0.75 in lip already cut into it by the shape of a
split log. An inner panel drops onto that lip, a 6 in cavity sits
behind it, an outer panel compression-fits from outside, and the
shell lands on the frame rather than on any of it. Nothing in the
stack is screwed to anything.

**Why split a log instead of milling it.** Squaring a round trunk
means throwing the round part away. Split into wedges you take
**88.4%** of it, 391 board feet; milled into 2x4s you take **45.2%**,
200 board feet. Nearly twice the building out of the same tree, +191
bf each, and both figures come from `wedge_geometry.py` packing the
same bucked sections both ways.

**The seam channel.** A wedge is a triangle in section, so two sawn
faces meeting at a dihedral angle do not close flush. Everyone else
machines that out; left alone it is 309 ft of continuous channel
reaching every vertex, which nobody had to route. It carries the
services -- and the consequence is worth more than the conduit: **you
always know where the lines are.** They are in the corners of the
seams and nowhere else, so every person who ever works on this dome
knows the one place not to put a drill. Cap it and it is also a duct,
and it is meant to run both ways: fan inside blowing out and no part
of a wooden frame sits in damp air; fan outside drawing in and 9,870
gallons a year goes down the channels into the tank on purpose, by the
route we chose, instead of finding its own. Priced at $1,326 and
deliberately **not** in the standard article, because it is an
experiment being run rather than a result being reported.

**It gets warmer every winter.** The cavity ships empty. Lift the
shell, lay in a quilted layer of recycled fabric, put it back: $605
buys R-1.6, and seven layers take the assembly from R-1.5 to R-12.7.
Put on seven t-shirts and tell me how cold you are.

**Two things that multiply.** This dome's envelope is 583 sq ft
against 997 for a box with the same floor -- **41.5% less** skin to
lose heat through, free and already true. Paint the weather face with
one of the barium-sulphate radiative coatings and the surface under a
clear sky runs **48 F cooler** than dark, taking another **15.1%** off
the cooling load for $742. The two *multiply* rather than add, because
the second works on what the first left: against a painted box, about
**half**. The physics is `dome_performance.sky_cooling`, which goes
through sol-air temperature rather than assuming reflectance walks
straight into the building.

**Running it on nothing.** Sized against this dome's own modelled
draw, not a guess: 4.59 kWh a day covering its heating and cooling
year plus the light and the fan. 800 W of panel -- on the sunward bays
or up a mast -- makes 2.87 kWh a day at 4.6 sun hours, **63%** of it;
a 10 kWh bank carries 2.2 days with no sun and refills from empty in
3.5. Panels, battery and a 3 kW inverter: **$5,490**. Two honest
notes, both on screen: square cells waste the corners of a triangular
bay and triangular ones are not orderable yet, and "3000" on the
battery must have meant watt hours, because at kilowatt hours it is
$1.23m of cells and two years of autonomy.

Every timber figure is scaled off one shelf price: a 2x6x12 at $14
rips into four 2x3x6 struts at $3.50 each, so 120 of them is $420.
A wedge off a 12 in trunk is 3.77 times one of those, which is where
the owner's own "three to four times by weight" lands.

A standard dome is **$19,810 to build and $30,477 to sell**, 277 sq
ft at $110.03; every real saving lever pulled takes it to $21,706 with
the margin untouched. The frame is
not shipped at all -- it is split out of the buyer's own standing
timber, about one and a half trees, and the joining hardware is sized
to fit this dome and the next two sizes up.

Findings the model produces and does not hide: the pinwheel, which is
what lets every cut be a plain angle, costs 80% more stock than a
shared-strut dome -- 120 members and 664 ft against 65 and 369, which
sits awkwardly beside the harvest number until you put the two
together: 1.80x the stock against 1.95x more of the tree is **92% of
the trees a mitred dome would take**, so splitting wins by 8% and not
by a headline (`seed_model.trees_against_mitred`). No panel of this
dome fits a four-foot sheet in any rotation. And the computed cooling
load is 3,698 BTU/h, which is a window unit and not a mini-split.

`py -3.12 seed_model.py` prints the whole thing. See
[docs/seed-dome-brief.md](seed-dome-brief.md).

There is a campaign film of it: twenty-six chapters, three of which
argue against the pitch on camera, and one of which swaps a gym into a
guest house into a garage on the same frame. Render it from the Render
tab as **stem-cell-dome-campaign.mp4**, or look at **stem cell dome --
one still per chapter** first.

## Dome Park (`dome_park.py`)

An RV park for domes: the host builds serviced pads, the dome owner
brings the house and plugs in. Every pad is priced by `park_model.py`
and the arithmetic in the corner is the same arithmetic the film
quotes.

**Click a pad to select it.** Click it again, or press `F`, and the
camera locks onto it: it glides in, and from then on orbiting turns
around *that* pad rather than around the middle of the site. `O` or
`Home` pulls back out to the whole park. Picking is done against a
sphere over each pad rather than against the drawn mesh, because a
dome is mostly holes and somebody clicking a gap between two struts
means the dome.

Set **Domes** to `seeds` in the launcher tab and the park fills with
this shop's own product line instead of other people's buildings --
one pad per seed, every one of them the same wedge frame, laid in two
short rows. A road runs past the front row, because the advertiser
dome with its forty lit faces is only worth anything beside one, and a
yard crane stands off the back row, because a removable shell needs
something to remove it with. `K` takes a shell off, `L` has the crane
lift it clear, `C` swings the boom, and the panel on the right shows
what the selected dome costs to build and what it sells for.

## Presenter Studio (`presenter_studio.py`)

Presenter Studio is a fourth standalone world: a scriptable text-to-video
engine built on the Masterclass's rendering core. A `Presentation` is
pure data — scenes with a free-text environment prompt, shots with a lens
(macro/portrait/wide/ultrawide), a 1-6 point camera perspective (1-3
linear, 4 cylindrical, 5 fisheye, 6 full 360), a snap-to focus target,
animatable object parameters, narration lines, a lower-third caption, and
a floatable overlay panel (bullets/equations/stats) — so the same
deterministic frame renders identically live and in the exported MP4.

```powershell
py -3.12 launcher.py            # Presenter Studio tab: every option below
py -3.12 presenter_studio.py    # direct run, opens the Scene Composer
```

Pick a **Built-in demo**, or point at a presentation script (a `.py` with
a `build()` function, or a saved `.json`), or type a free-text
**production brief** ("seven scenes each of three shots, a close up,
macro and ultra wide shot of elements 1, 2 and 3") and the engine drafts a
skeleton `Presentation` from it. Action / Export MP4 / narration toggle /
fps / size / still-frame times / fullscreen / self-test are all launcher
fields, in place of the former CLI flags.

### The Scene Composer — building a movie from scratch

Set **Action** to `compose`, leave the three Source boxes empty, and the
launcher opens a real editing suite (`presenter/studio.py`) on an empty
movie. It opens **full screen** so the whole desktop is usable from the
start; **F11** (or the top-bar button) drops it to a **resizable window**,
and either way all four panels reflow to fit whatever size the window is,
from a small laptop screen up to 4K. Nothing about it is a mock-up of the
renderer: the viewport uses the same engine, frame function and camera rig
the exporter does, so what you arrange is exactly what renders.

Four panes, in the shape of a video editor:

- **Library** — every placeable object, in six categories. Click one to
  drop it on the current scene's stage.
- **Viewport** — the live 3-D scene at the playhead. Drag to orbit,
  wheel to zoom.
- **Timeline** — scenes as bands, shots as clips, sized by duration.
  Drag a clip to reorder it (including across a scene boundary), drag its
  right edge to change its length, click the ruler to scrub, wheel to
  zoom. Each clip shows its name, length, lens, what the camera is
  pointed at, and what is said over it.
- **Inspector** — three tabs. **Shot**: length, lens, 1-6 point
  perspective, focus target (offered from what the scene actually
  built), orbit, dolly, start angle, camera height, the on-screen
  caption, and the narration. **Stage**: what is on stage, reorderable,
  with every object's own knobs as labelled sliders. **Scene**: title,
  the plain-English backdrop prompt, movie title, and scene ordering.

Any numeric knob has a **move** button beside it, which turns that knob
into an animation: it sweeps from its current value to the other end of
its range across the shot. That is how a door swings open, a wall builds
up layer by layer, a tank fills, or a square frame racks over — on
camera, with no keyframing.

Save and reopen the movie as JSON, and render it to MP4 from inside the
window. `Ctrl+Z` undoes, `Space` plays, arrow keys step shots.

**The object library** (`presenter/library.py`) holds 39 placeable
objects, each with a plain-English description and its own tunable knobs:

- **Dome** — the 2V frame, the layer-by-layer shell build-up, a solar
  array laid on the faces that really do face the sun, a deck hatch, an
  entry door, glazed window bands, and a skylight. Windows and skylights
  glaze the dome's *own* triangles, so they are part of the structure
  rather than holes pasted onto it.
- **Air & water** — the perimeter plenum, blower, moving air, a gutter
  ring and downspout with running water, and a cistern with a fill line.
- **Inside** — the utility column, fixture massing blocks, a full
  kitchen run (sink, range, refrigerator), a living set, a loft deck with
  ladder, a wood stove with flue, a battery bank with inverter, and a
  ductless heat pump with its outdoor condenser.
- **Outside** — an exterior deck with rail and steps.
- **Diagrams** — box-vs-dome comparison, and the racking test.
- **Dome Forge layers** — all sixteen layers the dome builder draws
  (strut frame, triangle frames, hubs, dimpled panels, micro-drains,
  seam veins, vein water, panel runoff, shell, collector ring, downpipe,
  cistern, rain and the rest), bridged in as-is. A movie showing the
  water-harvesting dome is showing the real modelled dome, not a
  stand-in built twice.

### Choosing what gets written on the picture

**Writing on the picture** in the launcher (or the button in the
composer's top bar, or `C` while playing) sets how much text is burned
into the frames:

| Setting | What the video shows |
| --- | --- |
| `full` | title, the spoken lines as captions, info panel, progress bar |
| `no_captions` | everything except the spoken lines across the bottom |
| `titles_only` | title and progress bar only |
| `clean` | nothing at all — just the 3-D scene |

The voiceover is spoken either way, and a matching `.srt` subtitle file
is always written next to the video, so a caption-free render can still
be subtitled later — or handed to another editor for its own titles.

### Rendering every demo at once

**Action** `export_all` renders every built-in presentation to its own
MP4 in one folder, one after another, with the same on-screen-text
setting applied to all of them. The optional demo list narrows it to a
few by name. The composer's **Export all demos** button does the same
thing from inside the editor.

Thirteen built-in demos ship in `presentations/`:

- **`airflow`** — *The Dome That Breathes*: a perimeter-plenum tube
  ringing a 2V dome's base, one leaf blower holding the whole envelope at
  negative pressure, and the same loop reversed into a central vacuum.
- **`accessibility`** — *A Home That Meets You Halfway*: the case that a
  single-level dome suits wheelchair users and anyone with limited
  mobility, carried by a wheelchair that actually rolls up the ramp, in
  through the door, turns a full circle in place, and tours the open
  floor while the narration builds the argument. Every dome figure (floor
  diameter, area, clear height, door width) is computed from the
  geometry; the ADA standards it compares against are cited as external
  references, kept visibly separate from the model's own measurements.
  The method behind it is written up in
  [`docs/programmatic-video-guide.md`](programmatic-video-guide.md)
  as a reusable, LLM-agnostic recipe for generating explanatory and
  persuasive video.
- **`housing_case`** — *The 2V Housing Case*: the convergent
  housing-market argument for 2V domes — fundamentals (including a live
  debunk of the golden-ratio myth), a station-by-station build of all 15
  stages the assembly-line simulator uses, the real shed- and home-tier
  cost comparisons from `al_build.building_comparisons()`, a hedged
  structural/energy case, the manufacturing and factory-economics case, an
  explicit list of claims the project will not make, and the real product
  line and financing math. Every number on screen comes from the same
  modules the interactive tools use, not a hardcoded figure.
- **The ten-part `case_*` series** — the same convergent argument as
  `housing_case`, split into ten standalone, full-length presentations,
  one per argument, each with its own hook, evidence, honest hedge, and
  close: `case_manufacturing` (the standardized-product/manufacturing
  case), `case_bare_shell` (the shed-tier cost comparison),
  `case_more_room` (the home-tier comparison — a small honest price gap,
  a real volume win), `case_triangles` (the structural-rigidity
  argument, built from a first-principles degrees-of-freedom count),
  `case_benchmark` (vs. a conventional manufactured home, plus the
  factory throughput/break-even math), `case_energy` (the hedged
  off-grid/solar case), `case_resilience` (the hedged wind/seismic case
  and the resilience claims this project refuses to make),
  `case_financing` (real BHPH financing math across every product
  tier), `case_utility_core` (the curved-wall objection and the rest of
  [presentation.txt](sources/presentation.txt)'s "what must be solved" list), and
  `case_market_fit` (honest market fit — where this is, and is not, the
  right product, closing the ten-part series). All numbers in every one
  of the ten come from `presentations/_numbers.py`, computed once from
  the same modules the interactive tools use, shared so a figure can
  never drift out of sync between presentations.

Every shot in every demo carries on-screen text — a caption plus, where
there is a real claim to make, an overlay panel — so the argument reads
complete with the sound off; narration is a second channel, not the only
one.

## Dome Forge (`dome_forge.py`)

Dome Forge is a **single-dome builder made of layers** — the way an image
is made of layers in a paint program, or a character is made of
adjustable parts in a game's character creator. There is no site, no
factory, and no timeline: exactly one dome, at the origin, that you can
orbit and take apart.

Every part of the dome is its own layer that can be hidden, faded with an
opacity slider, reordered, duplicated, deleted, and tuned through its own
named controls. Thirteen layer types ship:

| Layer | What it is |
| --- | --- |
| Ground pad | The slab, for scale and orientation |
| Triangle frames (hubless) | 40 separate bolted triangles — how these domes are really built |
| Strut frame | A simpler stick diagram of the same edges, for teaching |
| Hub connectors | The joints where struts meet (only for the stick diagram) |
| Panels | The triangular skin — flat, or dished inward like a golf-ball dimple |
| Micro-drains | An outlet at the low point of each dished panel |
| Seam veins (gasket) | A channel along the inside of every seam, held clear of the skin |
| Water in the veins | Animated flow, running downhill toward the base |
| Runoff on panels | Droplets sliding to each panel's micro-drain |
| Shell surface | A surface at any depth — liner, vapour barrier, or insulation |
| Collector ring | The gutter every vein empties into |
| Downpipe | The pipe down to the tank |
| Cistern | The tank under the dome, with an adjustable fill level |
| Rain | Falling rain, so the capture story reads at a glance |

### The water-harvesting dome it opens with

The default stack is built around turning the classic leaky-dome
complaint into plumbing. Panels are dished inward so rain runs to one low
point per panel instead of sheeting across the seams; a micro-drain sits
at each of those low points; and a **vein network runs along the inside of
every one of the 65 seams, standing off from the outer skin by a
deliberate gap** — so anything that does get past a seam lands in a
channel instead of dripping inside, and the gap stays an inspectable air
space rather than wet material sealed against the structure. The veins
drain downhill into a collector ring, through a downpipe, into a cistern
under the dome. Press `C` for the cutaway and watch it move.

### Per-triangle make-up, and the Panel Creator

Click any triangle in the 3D view to select it, then change what *that
one* is made of. Each triangle carries its own **fill** and its own
**strut on each of its three edges** — and the three edges deliberately
do not have to match, because real builds mix sections.

Struts (18): quarter-round, half-round and full-round split logs; 2x2,
2x4, 2x6 and wide plank lumber; bamboo; steel rod, tube, square tube and
angle; the aluminium equivalents; PVC pipe and square tube; solid
plastic bar. Fills (19): glass, polycarbonate, acrylic, Fresnel lens,
mirror, solar panel, louvered vent, AC unit, fabric, screen mesh, stone,
metal sheet, wood sheet, wood planks, shingles, plastic sheet, insulated
panel, door, or open.

Press `m` a second time for the **Panel Creator**: build one panel on a
bench from any three struts plus a fill, look at it up close, then send
it to the selected triangle or to the whole dome.

Every choice opens a **dropdown**, laid out in as many columns as the
window can take, rather than making you click through a list one item at
a time.

**Selecting works the same way in every editor.** In the dome you click
triangles; in the **Panel Creator** you click individual **struts** on
the bench; in the **group editors** you click triangles too, but only
ones belonging to the group you are working on, so a stray click cannot
drag an unrelated face in. That means a pentagon is not all-or-nothing —
select one, two, or all five of its triangles and change just those. The
floating toolbar follows the selection in every case.

Click a component to select it; **ctrl-click** (or
shift-click) adds and removes others.

The toolbar has keyboard equivalents, live whenever something is
selected: `F` fill, `T` strut, `R` roll 90, `X` mirror, `]` and `[`
pop-out, `Del` clear. **Left and right arrows step the selection through
its own variants** — a selected strut walks the profile catalogue, a
selected triangle walks the fills. With nothing selected the arrows go
back to stepping through groups or jig steps. Selected pieces light up and
**pop out** of the shell — they lift straight off along their own
normal so you can orbit right around a piece and see it whole, without
hiding anything or leaving a hole where it came from. A **floating
toolbar** appears over the 3D view whenever anything is selected and
acts on the whole selection: fill, strut, roll, mirror, pop-out
distance, and clear.

**Struts can be rolled about their own axis.** For anything that is not
symmetrical this changes the build, not just the look: a quarter-round
can show its curve to the inside, to the outside, or turn its right-angle
corner where you want it, and a half-round can sit flat-face-out or
flat-face-in. Rolling is stored in the strut key (`log_quarter/2`), so
older presets that carry a bare key still mean "unrolled". Rolling a
non-square section genuinely changes its footprint — a half-round is
180 mm wide flat but 90 mm on edge — and the selftest asserts exactly
that, along with checking that every roll of every profile still anchors
to its seam line instead of drifting off it.

Rolling is a **toolbar action on the selection**, not a set of entries
in the strut list: rolling is something you do *to* the piece you have
already picked. That keeps the strut list at 18 honest profiles instead
of 72 near-duplicates. Swapping a profile keeps whatever roll the strut
already had.

Mixing sections is a geometry problem, not a paint job. Struts of
different widths push their inner faces in by different amounts, so the
opening left in the middle is *not* a scaled-down triangle. The inner
outline is therefore built by intersecting each edge's own offset line
with its neighbour's, and the selftest asserts that every inner corner
sits exactly its own edge's width in from that edge — for a deliberately
mismatched half-round / 2x2 / quarter-round set.

The **splitlog** starting dome in the launcher matches a real split-log
build: half-round logs on the long seams, quarter-round on the short
ones, 2x2 on the ten equilateral caps. Split a trunk once for two
half-rounds; split those again for four quarter-rounds per log.

### Cover patterns (flat developments)

A dome is doubly curved, but it is made of flat triangles, so any
connected patch develops into a flat cutting pattern exactly -- the way
a sailmaker or a stitch-and-glue boatbuilder flattens a curved surface
into panels cut from flat stock. `m` reaches a **Cover Patterns** mode
(arrows change the shape) that does this and lays the result on your
sheet, to scale, with real dimensions:

- **Single / double / triple** triangles develop as *strips* -- a chain
  of triangles has no loop around a vertex, so it flattens with no gap:
  an exact, seamless pattern. The ridge between triangles is a fold line
  (score it, don't cut).
- **Pentagon** (five triangles) and **hexagon** (six) develop as *fans*
  around their centre vertex. Going all the way around meets the
  **angular deficit** -- the flat angles don't add to 360 degrees -- so
  the fan leaves an open wedge: a **~15.7 deg dart** for a pentagon,
  **~17.7 deg** for a hexagon. Lay the sheet flat, close the dart (sew,
  or lap and staple), and the centre lifts into the dome's curve. That
  dart *is* the "upward centre".

Set your dome's long strut (72 in for the reference dome, giving a
63.67 in / 63⅝ in short strut) and your sheet size, add a seam / wrap
allowance for the slack that folds around the frame and staples, and the
drawing shows the cut line, the finished edge, the fold lines, and the
dart, dimensioned in feet and inches.

**It is a nesting layout, not a single-pattern viewer.** Add several
pieces onto the cover material, drag them to rearrange, or **Auto-arrange**
to shelf-pack them -- overflowing onto extra sheets when they don't all
fit one, so you can maximise a roll and split coverage across two pieces
of fabric on purpose. A whole pentagon on a 25 x 10 ft sheet does **not**
fit (it develops to about 10.5 x 10.6 ft), so it also ships as a
**3-piece + 2-piece split**: two seamless strips that partition the
pentagon exactly and nest side by side on one sheet. Hexagons split 4+2
the same way. Select a piece to see it fully dimensioned, then **drag the
gold knob** that appears beside it to rotate it to any angle so its edges
line up with a neighbour's -- hold **Shift** to snap in 15° steps, or tap
**R** for a quarter-turn. Both spin the piece about its own centre so it
turns in place instead of jumping. The selected piece's live angle is
shown in the side panel. Remove a piece with `Del`, step sheets with the
arrows, and save each sheet as an image to print.

Every length in every pattern is developed from `two_v_demo`'s own
geometry and checked in the selftest to equal the true 3D edge to
within 1e-6 in, so a printed pattern is cut to the same numbers the
frame was built to.

### The design library

The whole tool is built around one chain, and it is now explicit:

```text
strut profiles  ->  a triangle  ->  a pentagon or an hourglass  ->  a dome
```

A **triangle design** is three strut specs plus a fill — exactly what the
Panel Creator makes. Save one with a name, load it back onto the bench,
or apply it to whatever is selected in the dome. A **pentagon design** is
five references to triangle designs, and an **hourglass design** is two
plus the joint at its waist.

Groups store **references, not copies**, so fixing a shared triangle
fixes every group built from it. Saving a group captures each distinct
face composition as a triangle design and reuses one that already
matches — save a pentagon whose five faces are all the same part and you
get one new part, not five. Renaming is never destructive either: saving
over an existing name adds a suffix rather than overwriting, and deleting
a part also removes the groups that referenced it rather than leaving
them pointing at something gone.

Designs live in the preset file next to the layers, so a saved dome
carries the parts it was made from and not just the finished result.
Nine starter designs ship, including the split-log mix (half-round,
2x2, quarter-round) this project was asked about.

### Pentagons and hourglasses

Nobody thinks about a dome one triangle at a time, so `m` also reaches a
**Groups** mode (Tab swaps between the two kinds, arrows step through
them, and the selected group lights up on the dome):

- A **pentagon** is the five isosceles triangles ringing a five-way
  vertex, meeting at the apex between their two short sides. **Six** per
  hemisphere.
- An **hourglass** is two equilateral triangles touching at **exactly
  one vertex** — point to point, waist in the middle. **Ten** per
  hemisphere, filling the gaps between the pentagons.

Both are found from the geometry, and the selftest asserts the counts
and, for every hourglass, that its two triangles share exactly one
vertex — two shared vertices would make them edge neighbours, which is a
different thing entirely.

Pentagons ship with **16 ready-made designs** — all glazed, glass cap,
solar cap, solid, planked, shingled, skylight-plus-solid, vent pair,
alternating glass and solid, entry pentagon with a door, mirror cluster,
Fresnel collector, a plant pentagon with an AC unit, insulated,
split-log solid, and a light 2x2 frame — so a whole five-triangle
assembly drops in with one pick.

Because an equilateral triangle has three corners, one triangle belongs
to more than one hourglass. A joint therefore belongs to the **waist**,
not to either triangle. Six waist joints ship:

| Joint | What it is |
| --- | --- |
| Bare tips | The points just touch — fine for dry-fitting, carries nothing |
| Metal banding | Steel strap wrapped round both tips and tensioned |
| Square wooden braces | Blocks bridging the two sides that form each point, bolted through to the block opposite |
| Monolithic waist | Both points are one continuous piece — strongest, least forgiving |
| Steel gusset plate | A flat plate over the waist, bolted into both triangles |
| Bolted lap | Tips halved in thickness and overlapped so they finish flush |

The wooden braces are the point worth understanding: they put the load
into the *sides* of the triangles rather than into their mitered tips,
which are end grain and the weakest part of the whole assembly.

### Hubless construction, and the Jig Shop

The frame layer models the way these domes are actually built: **40
separate triangles**, each three flat-laid boards mitered at the corners,
bolted to their neighbours. Because every triangle brings its own board
to a shared seam, each seam ends up two boards thick — and there are no
hub connectors anywhere in the dome.

Press **`m`** for the **Jig Shop**, a second world in the same tool. A
2V hemisphere has 40 triangles but only **two shapes** (10 equilateral,
30 isosceles), so two jigs produce the whole dome. Nine steps walk
through building each one — base plate, scribed triangle, fences, corner
stops, cutting, loading, fastening — with the exact cut list at every
step, all following the radius you set:

| | Equilateral (×10) | Isosceles (×30) |
| --- | --- | --- |
| Corner angles | 60° / 60° / 60° | 55.569° / 55.569° / 68.862° |
| Saw miter | 60° all six cuts | 62.215° / 62.215° / 55.569° |
| Edge bevel | 9.0146° (all LONG) | 9.0146° LONG, 11.2295° SHORT |

Two things here catch people out, and the last step is about both. The
**boards are trapezoids, not rectangles** — the outer edge runs the full
chord while the inner edge is shorter, because both ends are mitered
inward. And the flat interior angles meeting at a vertex do **not** sum
to 360°: they fall short by 15.69° at a five-way vertex and 17.72° at a
six-way one. That shortfall is exactly what curves the dome, and it means
the mitered tips converge on a *line through the vertex* rather than
meeting at a point on a plane — so expect a small void at each vertex,
and blunt the tips rather than chasing a perfect point.

Every one of those figures is computed from `two_v_demo/geometry.py` and
then **re-measured straight off the assembled 3D faces** by
`dome_forge/jigs.py`'s `verify()`, which the selftest runs. If the shop
drawing and the dome ever disagree, it raises instead of quietly
shipping a jig that builds the wrong triangle.

```powershell
py -3.12 launcher.py     # "Dome Forge" tab, then press m
```

Mouse: drag to orbit, scroll to zoom, click a layer to select it, click
its square to hide it, drag the bar under its name to fade it. Keys:
`space` pause/play the water, `c` cutaway, `1`–`4` preset views
(outside / inside / top-down / ground level), `s` save, `l` load,
`Escape` quit. The launcher's `shots` action renders four stills
headlessly, and `selftest` checks the geometry and every layer type
without opening a window.

Every count and dimension in the readout — 65 struts (30 short, 35
long), 40 panels, 26 hubs, both strut lengths, the floor area — is
computed from the same `two_v_demo/geometry.py` used by the masterclass
and the presentations, scaled by the radius slider. None of it is written
down twice.

## Dome interiors, the cast, and the Dome Composer (`dome_composer.py`)

The rest of this project proves domes. This part furnishes one, puts
people in it, and gives you an editor to move everything around by hand.
(Not to be confused with Presenter Studio's Scene Composer above, which
edits the shots of a film. This one edits the room.)

**The Dome Composer** is a build-a-park editor pointed at a geodesic
room. You hold one piece at a time — a sofa, a clothes rail, a fitting
pod, a planter, or one of the eight characters. Two keys walk the
categories, two more walk the pieces inside them, `R` turns the piece
fifteen degrees, `Enter` drops it. `G` picks a placed piece back up, and
`Z` undoes. The piece you are holding is drawn as a see-through ghost —
green where it fits, red where it does not — with the reason written
underneath in plain words. Press `F1` in the editor for the whole list.

**The refusals are the point.** A dome has no straight walls, so how
tall a thing can be depends on how far out it stands. Every candidate is
measured against the *faceted* shell the renderer actually draws — a ray
cast straight up against the hemisphere's own triangles, at the four
corners of the piece's rotated footprint, with the tightest corner
deciding. That is a lower ceiling than the sphere those triangles are
inscribed in, and it is the honest one: a flat panel is a chord, so it
hangs below the sphere it approximates. A two-metre wardrobe goes in the
middle of a small dome and nowhere near its wall. Turn a long piece
ninety degrees near the edge and the answer changes, because the corners
moved. Nothing in the catalogue carries a list of legal spots; the
geometry decides, every time, and says which rule stopped you:

```
the shell is 1.82 m here and this is 2.20 m tall
that reaches outside the dome -- the base ring is a 10-sided polygon,
    so between struts the building stops 0.39 m inside the circle
hung here it would leave 1.60 m to walk under, and 2.05 m is the minimum
she is sitting down and there is nothing under her
```

**Two sets, one catalogue.** `DOME_STORE` is sixteen metres across, lit
flat and pale, with rails, plinths, fitting pods, a cash desk, a runway
strip and a triple mirror. `DOME_HOME` is thirteen metres, warm and low,
with a platform bed, a kitchen run that follows the curve, a soaking tub
and a stove whose flue wants the crown. Forty-odd pieces in all, each one
a footprint, a height and a builder function. Seat height, table height
and counter height are **derived from the seated pose** — sit a figure
down, ask where her hips landed, and that is the seat — so furniture and
people cannot disagree about how high a chair is.

**The cast** is eight women, cast deliberately wide: Ghanaian, Afro-
Dominican, Chinese, Tamil, Turkish, Māori, Polish and Zapotec, each with
her own skin tone, hair style, signature colour, stature, heel, resting
expression and way of standing. No two share a tone, a hair style or a
colour, and the module refuses to load a cast where two of them do,
because a fast cut has to identify them.

- **Hair is geometry, not a texture.** Twelve styles — an afro halo, deep
  curls, box braids, locs, a blunt bob, a crown braid, a sleek bun with
  laid edges, a wet-look slick-back and more — built strand by strand off
  the scalp. Each strand leaves along the direction it grew, hands over to
  gravity a head radius later, drapes around the skull rather than through
  it, and carries a wave or a helix depending on the style. Hair rooted on
  the forehead is *combed* off the face at the root, which is why nobody
  renders with a fringe over her eyes. Length is a body landmark, so one
  style fits every height in the cast.
- **Clothes are lofted from the body's own cross-section.** An outfit is a
  list of pieces — a bodice from this height to that one, a skirt to the
  knee with this much flare, a sleeve, a heel — and every shell is built
  from the same rings the body is, inflated. A garment therefore cannot
  come out the wrong size for the woman wearing it. Twenty-three looks
  across four dressed modes (poolside, going out, editorial, shop floor),
  each pulling the wearer's own colour, so one dress on two women is still
  recognisably two women.
- **Every hem is a landmark**, not a number: mid-thigh, the knee, the
  waist, the floor, resolved against the posed skeleton when the frame is
  drawn. The same gown fits a 1.62 m woman and a 1.80 m one, and the code
  proves it rather than claiming it.
- **The fifth mode is the studio form** — no garment pieces at all, the
  silhouette in her own skin tone, which is what a shop's dress form looks
  like and what the composer shows when you cycle the clothes off a
  figure. It carries no anatomy, because a lofted ellipse has none to
  carry. The self-test checks that every one of the four dressed modes
  actually covers the chest and hip bands, read off the piece list rather
  than taken on trust, and that the form mode is the only one that does
  not.

The body itself is the same skeleton `two_v_demo/figure.py` uses to
measure the work in lifting a panel — Drillis and Contini segment lengths,
Winter's segment masses — with two stature fractions moved for a female
silhouette and a surface lofted over it. Those two moved values are art
direction and say so; everything else is the sourced table.

**Where it lives:** the **Dome Composer** tab on the launcher, or
`py -3.12 dome_composer.py`. The `look` lesson (`The Dome House Lookbook`,
eleven chapters) plays the whole thing through the ordinary Masterclass
renderer, exporter and narration, and its self-test runs the entire
stack: cast, body, hair, wardrobe, figure, interiors, composer and the
editor's pure parts, in one call.

## Local Voice Studio (`local_voice_studio.py`)

Local Voice Studio is a third standalone program for recording speech you own,
curating 24 kHz voice clips, building a locked reference profile, and
synthesizing narration locally. It uses no hosted inference API. Chatterbox
Turbo provides optional local reference-voice generation, faster-whisper
provides optional local transcription, and the F5 adapter exports an
`audio_file|text` dataset for advanced fine-tuning.

```powershell
py -3.11 -m venv .venv-voice
.\.venv-voice\Scripts\python.exe -m pip install `
    -r .\local_voice_studio\requirements-core.txt
py -3.12 launcher.py   # Local Voice Studio tab: project folder, self-test,
                       # diagnose — replaces --project / --selftest / --diagnose
```

The launcher spawns most tools with whichever Python interpreter it is
itself running under. Local Voice Studio is the one exception: if a
`.venv-voice` folder exists (see setup above), the launcher always uses
that environment for Local Voice Studio specifically, regardless of
which Python started the launcher window — so installing the optional
local-AI backends there is enough on its own; you do not also need to
relaunch the whole launcher with a different interpreter. Run
`.\local_voice_studio\setup-windows.ps1 -WithLocalAI` once to create
`.venv-voice` with Chatterbox and faster-whisper installed. Voice
Studio still opens normally without it and reports those backends as
"not ready," with the exact fix, rather than failing; its own "How
this works" panel (Project tab, inside the tool's window) and its
"diagnose" action explain the same thing.

The Dome Narration tab generates chapter WAVs, a loudness-normalized local
track, timing JSON, and SRT, then passes that existing track to the 2V exporter.
See [local_voice_studio/README.md](../local_voice_studio/README.md) for setup,
privacy behavior, model downloads, licensing, and the complete workflow.

## Preset setups

Twelve out-of-the-box designs ship in [presets.py](../presets.py) — cycle
them with the toolbar **Preset** button or load one from menu page
`4·FILE`:

1. **Timber Workshop** — 3V lumber, metal brackets, concrete slab, full
   shop fit-out (default at startup)
2. **Glass Studio Loft** — 4V glass on a wood deck, office/lounge/bath
3. **Split-Log Homestead** — 2V hubless quarter-wedge frame, cedar
   shakes, kitchen/bath/lounge
4. **Whole Trunk Lodge - 20 ft** — massive full-round tree-trunk frame,
   scaled so its longest members are just under 20 ft, using 25 in
   circumference trunks; trunk stock counts appear in the live material
   panel and BOM
5. **Grow Dome** — aluminum + polycarb greenhouse with grow racks
6. **Hex Cell Pavilion** — structural-steel hex frame with composite
   hexagonal tiles and a presentation-ready studio fit-out
7. **Continuous Steel Arc Hangar** — large curved steel ribs with
   fabrication, access, safety, and site-power equipment
8. **Rebar Garden Dome** — dense meridian-and-ring rebar lattice with
   water and climate-control equipment
9. **Concrete Monocoque Form** — rebar/formwork system with a poured
   concrete shell, shoring, scaffold, mixer, and rebar bender
10. **Woodland Hex Mirror** — hexagonal mirror tiles that reflect the
    procedural sky, ground, trunks, and wooded site perimeter
11. **Woodland Square Mirror** — square mirror tile variant on a
    structural-steel frame
12. **Treehouse Canopy Dome** — elevated hex-tile dome on a supported
    timber platform with braces and ladder access

Applying a preset replaces the whole design — save yours first (`F5`).

## Workshop fit-out

The dome floor is divided into **10 sections** — a center hub plus nine
40° wedges. On menu page `2·ROOMS` each section gets a function (office,
bathroom, wood shop, metal shop, electronics, 3D printing, storage, grow
room, ...). Assigned sections get colored floor markings, and adjacent
wedges with *different* functions get partition walls with doorway gaps
(Low or Full, chosen under "Partition style") — same-function neighbors
merge into one larger room. The PTZ camera knows what it is looking at:
the video OSD reports `WATCH S4 WOOD SHOP · sawing, sanding, assembly`,
the contextual grounding for the vision system's likely-scenario
narrowing.

The **Props** toolbar button activates an equipment-target cursor in the
3D world. Click an empty dome-floor location to open a full two-pane
context menu there: hover or click a category on the left, then click an
item with visible price, weight, and power details on the right to place
it at the targeted point. Arrow keys and Enter remain available for
keyboard navigation. Right-clicking an empty dome floor opens the same
menu directly. Its 39 placeable items include
the original furniture and utilities plus
generators, compressors, welding and cutoff stations, rebar/concrete
tools, shoring, scaffold, ladders, mirror racks, water storage, climate
equipment, and fire/first-aid stations. Pick one, aim at
the floor (green ghost = valid), click to place, `,` / `.` to rotate,
right-click or Esc to finish, and `Del` removes an aimed prop. Placed
lamps actually light the interior. Every prop carries weight, cost, and
power draw — the stats panel and exported BOM include the full fit-out
with a total equipment power budget.

## Beats and Beat Studio (`beat_studio.py`)

A film in this project used to be one indivisible render. The wedge film is
twenty-nine minutes, which is about ninety minutes of machine time, so changing
one camera angle cost ninety minutes and there was no way to reorder or replace
a section by hand. The unit of work was wrong.

A **beat** is one chapter, or a small group of chapters that only make sense
together, rendered to its own MP4 with its own narration, subtitles and voice
cache. `two_v_demo/beats.py` divides the wedge film into **40 beats across 10
sections**, grouped by idea rather than by running order — a claim and the math
screen that proves it are one beat, because showing either alone misrepresents
the argument.

Render them from the Masterclass tab with the **`render_beats`** action. It
skips anything already on disk, so it resumes after an interruption, and it
re-aims a single GL context at each sub-lesson rather than building a window per
beat.

Then the important part: **sections and the whole film are concatenations of the
beats, not separate renders.** Joining is a stream copy, so it costs seconds and
the picture is bit-for-bit what the renderer produced. Fixing one chapter means
re-rendering thirty seconds and rebuilding — every level stays consistent by
construction.

```
beats/why/
  manifest.json            what each beat is, for the studio's labels
  01-origin/01-open.mp4    beat + its own narration, .srt and voice cache
  ...
  sections/01-origin.mp4   join of that section's beats
  why-full-from-beats.mp4  join of the sections
  cuts/                    whatever you build by hand
```

**Beat Studio** is the bench where they go back together. Its library populates
itself from `beats/` the moment the window opens — there is no import step, and
anything you drop into that folder from a phone, a screen capture or another
editor appears on the next start. Pick beats on the left, send them to the
sequence on the right, reorder, slice any clip at a timestamp, and Build. Cuts
save as plain JSON, so a composition is a file you can keep, diff and send.

Beat output lives in `beats/` and never in `deliverables/`, and is gitignored:
it is working material, regenerated on demand. The plan that defines it is
tracked.

### Rendered output is append-only

Nothing in this repository overwrites a finished render. `next_version_path`
picks the first free `-v2` / `-v3` name and `export_video` calls it, so a
re-render after a fix lands beside the previous cut instead of destroying it —
which matters when the old one may already have been published. `CLAUDE.md`
states the rule for anyone (or anything) working in this directory; the code
enforces it regardless.

## Install & run

```
py -3.12 -m pip install pygame moderngl numpy
py -3.12 launcher.py           # consolidated GUI for every tool, or:
py -3.12 dome_creator.py       # this tool directly (fullscreen, no options)
```

(Any Python 3.10–3.13 with prebuilt wheels for `pygame`/`moderngl` works;
3.14 currently has no wheels for these packages.)

## What you can customize

| Category | Options |
| --- | --- |
| Structure | Frequency 1V–4V (flat-base class I), radius 2–15 m |
| Strut shape | Round tube, square tube, dimensional lumber, hex |
| Frame | Steel, aluminum, timber, PVC, bamboo + strut width + color |
| Panels | Recessed slot in every triangle; depth adjustable 5–95 % |
| Panel types | Open, plywood, glass window, acrylic window, polycarb, plastic sheeting, insulated SIP, shingle, metal, solar, canvas |
| Layers | Up to 3 stacked cladding shells: plastic film, house wrap, foam, asphalt shingles, cedar shakes, EPDM, green roof |
| Site | Bare ground, grass pad, gravel, concrete slab, wood deck, pavers |

Every choice feeds the live bill of materials: strut count and cut-list
classes (A/B/C...), hub count, cross-section-accurate frame weight, panel
areas/weights/costs, layer and foundation totals, floor/shell area, even
total solar kW.

## Frame engineering

- **Frame style** — `Hub & Strut` (classic: struts meet at hubs) or
  `Hubless Doubled`: every triangle is its own complete 3-strut frame
  (a 2V dome reads exactly "40 triangles × 3 struts = 120 pcs"),
  neighbours run side by side along shared edges and are through-bolted —
  the BOM counts the bolts instead of hubs.
- **Hub style** — `Node Puck` or `Metal Brackets` (steel gusset plates
  radiating along each incoming strut).
- **Quarter Wedge struts** — split a log in half, then quarters: the
  right-angle split faces point outward and the bark arc curves into the
  dome, so the panel recess forms against the curve naturally. "Wedge
  curve: Outside" flips it. The BOM reports **trees to harvest** at four
  quarter-wedges per log.

## Controls (RuneScape-style by default)

| Input | Action |
| --- | --- |
| `Left-click` ground | Walk there (yellow beacon marks the spot) |
| `Left-click` prop | Walk over and move it; powered devices switch on/off |
| `Left-click` wall monitor | Walk over and take helm of the PTZ camera |
| `C` | Remote camera control from anywhere (toolbar: Cam) |
| `Left-click` lamp/appliance | Switch it on/off (walks over if far) |
| `N` / toolbar **Power** | Open the full energy-control suite |
| Toolbar **Crew** | Worker assignments, actions, and stats |
| Toolbar **Materials** | Show or hide the live material breakdown |
| Toolbar **Help** / click help strip | Show or collapse the contextual help strip |
| `[` / `]` | Construction sim speed |
| `Del` | Pack the aimed prop into the backpack |
| Toolbar **Preset** | Cycle the out-of-the-box dome setups |
| Select/right-click dome row | Move, resize, simulate, or delete that dome |
| Right command rail | Minimap and selected-dome controls |
| `Left-click` minimap | Walk to that site coordinate, including inside a dome |
| `Right-click` minimap dome | Open that dome's contextual actions |
| `Left-click` exterior panel | Select its dome and swap that panel |
| `Ctrl+click` exterior panel | Walk to that panel from outside |
| `Right-click` exterior panel | Open contextual panel and dome actions |
| `Right-click` empty dome floor | Open the equipment menu at that location |
| Interior shell panels | Transparent to picking so floor and items remain interactive |
| `Middle-drag` / `Arrows` | Rotate the orbit camera |
| `Shift+drag` overlay widget | Move that widget |
| `Ctrl+drag` overlay widget | Resize that widget (50% to 200%) |
| Live camera | Anchored unobstructed at the top-left of the world view |
| Build / Domes / Rooms / Crew / Materials / Power / Lab | Open the full-window operations suite |
| Props button | Toggle the in-world equipment targeting cursor |
| Equipment cursor click | Open category and item submenus at that floor point |
| Equipment menu `Up` / `Down` or wheel | Browse equipment |
| Equipment menu `Left` / `Right` | Change equipment category |
| Equipment menu `Enter` / `Space` | Place the selected equipment |
| `Esc` in operations suite | Return to the 3D world |
| Hover object/dome + `T` | Edit persistent investor-demo tooltip |
| Mouse wheel | Zoom the camera (PTZ zoom while at helm) |
| Toolbar | Build / Rooms / Props / Bag / Roof / POV / 360 / Save / BOM |
| `R` | Toggle transparent roof (aerial view of the interior) |
| `B` or `I` | Toggle the backpack |
| Backpack slot click | Place that item (ghost preview); right-click drops at feet |
| `P` | Switch first-person walk mode (mouse look, WASD, crosshair) |
| `M`, `1`–`4` | Menu, menu pages |
| `,` `.` | Rotate the placement ghost; `Del` removes an aimed prop |
| `Arrows` (at helm) | Pan / tilt; `PgUp`/`PgDn` zoom |
| `V` | Apply the aimed panel's type to all panels |
| `Tab` | 360° six-point projection (switches to first-person) |
| `G`, `H` | Guide grid, HUD |
| `F5` / `F9` / `F6` | Save / load design, export BOM |
| `Esc` | Cancel placement / release helm / quit (press twice) |

## Code map

- `materials.py` — the material database: frame materials, strut profiles,
  panel types, cladding layers, foundations, color palettes. All physical
  numbers (kg/m³, kg/m², $/kg, $/m²) live here; edit them and every stat
  updates.
- `dome_model.py` — parametric geodesic geometry (any frequency, base ring
  flattened onto the ground plane), the `panel_overrides` map that makes
  panels individually interchangeable in code, ray picking, stats and BOM.
- `mesh_builder.py` — turns the model into GPU geometry: profile-swept
  struts oriented radially, hubs, recessed panel triangles, offset layer
  shells, foundation discs.
- `workshop.py` — the workshop fit-out layer: room types with vision-system
  hints, the 10-section floor math, partition wall generation, and the
  full prop library (each prop is a small parametric model with weight /
  cost / wattage). Add a new prop by writing one builder function and one
  `PropType` entry.
- `overlay_ui.py` — menu / stats / help widgets drawn with pygame fonts.
- `dome_creator.py` — the app: renderer (normal + six-point), pattern
  shaders (shingles, solar cells, wood grain, concrete, deck planks...),
  input, and the live rebuild loop.

Dome interiors and the cast (all under `two_v_demo/`):

- `glam_cast.py` — the eight characters as data: skin tone, hair, colour,
  stature, heel, resting expression, wardrobe per mode. No geometry.
- `glam_body.py` — the female frame, the torso silhouette as a stack of
  elliptical rings, and the landmark table (`waist`, `knee`, `floor`…)
  that both hems and hair lengths resolve against. `torso_ring` is the
  one description of the silhouette; the body and every garment read it.
- `glam_hair.py` — twelve hair styles built as strands off the scalp,
  with the combing rule that keeps hair off the face.
- `glam_wardrobe.py` — garments as `Piece` records and one drawing
  routine that renders any list of them, plus the coverage proof.
- `glam_figure.py` — poses with attitude, and the one call that draws a
  woman: body, clothes, hair, face, in that order.
- `dome_interiors.py` — the two sets, the prop catalogue, and
  `shell_clearance`, which is the faceted ceiling every placement is
  measured against.
- `scene_composer.py` — the editor's rules and state: the palette, the
  cursor, placement checks with reasons, undo, and the JSON scene format.
  Draws nothing.
- `composer_app.py` — the window: orbit camera, ghost piece, the heads-up
  display, the key map, and a headless turntable renderer.
- `lesson_lookbook.py` — the `look` lesson that presents all of it.

Presenter Studio's own modules:

- `presenter/script.py` — the document: `Presentation` / `Scene` / `Shot`
  / `OverlayPanel`, all immutable, plus JSON round-tripping. The engine
  can trust that time *t* always yields the same frame.
- `presenter/world.py` — the stage: drawing primitives, environments, the
  star objects, and `all_emitters()`, which merges the accessories and
  the bridged Dome Forge layers into one registry.
- `presenter/accessories.py` — dome accessories and appliances (door,
  windows, skylight, wood stove, tank, batteries, heat pump, loft, deck,
  rain catchment, kitchen, furniture), each parametric and each
  registering a focus target.
- `presenter/library.py` — the catalogue: what is placeable, in which
  category, described in plain English, with a `ParamSpec` per knob so
  the editor can show a real labelled slider instead of a raw dict.
- `presenter/edit.py` — every editing operation as a pure function from
  one presentation to the next (add/move/trim/delete shots and scenes,
  place and tune objects, animate a parameter). No pygame, so all of it
  is testable without a display.
- `presenter/engine.py` — rendering, the overlay levels, and the
  deterministic exporter.
- `presenter/studio.py` — the Scene Composer: library, viewport, timeline
  and inspector, built on the engine by giving it a sub-rect viewport and
  its own overlay.

## Working with panels in code

Panels are keyed by their unit-sphere centroid direction, so assignments
survive radius and material changes:

```python
from dome_model import DomeModel

model = DomeModel()
model.config.panel_overrides[model.panels[0].key] = "Glass Window"
model.rebuild()
print(model.bom_text())
```
