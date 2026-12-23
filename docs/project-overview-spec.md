# DomeSim: Full Build Specification

*This spec is detailed enough to rebuild the whole repository from scratch. It describes
behaviour, data models, interfaces, file layout and acceptance tests. It does not contain
source code. Where a value is given, it is what the current implementation uses, and a
rebuild should match it.*

---

## Contents

0. How to read this spec
1. What the project is
2. Non-negotiable engineering principles
3. Repository layout
4. Phase 1: Geometry core (2V teaching geometry)
5. Phase 2: The raw-wedge physical solver
6. Phase 3: Stock, timber and methodology ledger
7. Phase 4: Costing
8. Phase 5: Dome Sketch (the design program)
9. Phase 6: The 3-D world
10. Phase 7: Media library and append-only outputs
11. Phase 8: The film engine (data model, both renderers, audio, release)
12. Phase 9: The film charter
13. Phase 10: The brush set
14. Phase 11: Books
15. Phase 12: The website
16. Phase 13: Desktop launcher and tools
17. Phase 14: Reproducibility (RENDER_COMMANDS)
18. Cross-cutting conventions
19. Acceptance test checklist
20. Build order and milestones
21. Build it better: deliberate departures from the current code

---

## 0. How to read this spec

- **MUST** means a rule the existing code enforces. A rebuild that breaks it has failed.
- Each phase lists its **modules**, **data models** (fields and types), **functions**
  (what goes in, what comes out), the **CLI**, and the **selftest** it must pass.
- Lengths are **inches** unless a name ends in `_ft` or `_m`. Dome Sketch uses metres
  internally. Angles are **degrees** in public interfaces and **radians** internally.
- Python 3.12, numpy, Pillow, pygame + moderngl (desktop GL renderer), ffmpeg on PATH,
  `edge-tts` (neural TTS), Three.js (web renderer), Node 20+ for the website.
- Every Python package is runnable as `py -3.12 -m <package> ...`.

---

## 1. What the project is

A single-owner monorepo that argues for, designs, prices and teaches the building of
**low-cost geodesic dome homes from raw timber**. Every number it shows is computed from
geometry. Inputs that cannot be computed sit in labelled constants tables.

The flagship structure is the **raw-wedge 2V geodesic dome**:

- A 2-frequency icosahedral **hemisphere**: 40 triangular faces, 65 edges in two length
  classes (30 SHORT, 35 LONG), 10 edges on the base ring.
- The default nominal LONG edge is **72 in**. The SHORT edge follows from the chord
  factors.
- Each member is a **radial wedge**: a log is split into **8 sectors of 45°**. The curved
  bark face points one way and the pith point the other. The member is used as split,
  not milled into rectangles.
- **Pinwheel panels**: each of the 40 triangles is an independent frame. Within a frame
  the three members run same-handed: one end of each member butts square into the *side*
  of the next, and its other end runs past the mathematical vertex so the previous member
  can butt into it. Every cut is a square crosscut. Nothing is mitred, coped or shaved.
  The triangle's corners are reference points, not wood endpoints.
- **Seams**: neighbouring panels never share a member. Each panel carries its own member
  along the shared edge. The two meet through a separate **key/spline**, a rigid spacer or
  a rubber-hose gasket, so the wood is never cut to fit its neighbour.

Around that structure the repository is a production studio. It contains solvers, a paid
design program, a 3-D editable world, a code-driven video engine (two renderers), a book
pipeline, a website with accounts and a shop, and tooling that keeps AI agents
consistent.

---

## 2. Non-negotiable engineering principles

1. **Numbers are computed, never typed.** No figure appears in prose, on screen, in a book
   or on the site unless a function returned it. Prose holds **unit tokens**
   (`{m:1.2345}`, `{deg:31.7}`) or template references, which are resolved at render
   time.
2. **Declared inputs.** Anything that cannot be derived (prices, labour rates, tree
   sizes) lives in a constants table whose rows are `(name, value, unit, kind, reason)`.
   `kind` is one of `measured`, `assumption`, `estimate` or `choice`. Measured values and
   estimates are kept in separate tables. A film shows its constants table on screen
   before it uses any of the values.
3. **One source per fact.** If two outputs show the same figure, they call the same
   function. The website gets its numbers from a Python export script. The books and
   films read the same modules.
4. **Unflattering numbers are shown.** If the arithmetic contradicts an optimistic brief,
   both figures are reported and the disagreement is stated in the docstring and on
   screen.
5. **Append-only deliverables.** Rendered output is never overwritten. `next_version_path`
   returns `-v2`, `-v3`, and so on, and every exporter calls it. There is no `--force`.
6. **Corrections on camera.** A published error is fixed by a new chapter that names the
   error and corrects it.
7. **Reuse over re-implementation.** A film about the dome renders the solver's own
   meshes. A second dome generator is a defect.
8. **Every render is a release.** One command produces the landscape cut, a phone cut,
   captions, per-chapter thumbnails and platform copy.
9. **Reproducible without AI.** A generated `RENDER_COMMANDS.txt` holds one command per
   video, and `--check` fails if it is stale.
10. **Validators everywhere.** Each module exposes `validate_*()` or `selftest()`. A
    registry refuses inconsistent entries. A launcher smoketest runs every validator.
11. **Determinism.** Every frame is a pure function of `(chapter, progress, film_time)`.
    Randomness uses seeded generators only. A still, a preview and a render of the same
    instant are identical.
12. **Pronouns.** The builder and the owner are "they" in all generated copy.

---

## 3. Repository layout

```
/                              Python entry modules (film.py, film_charter.py, medialib.py,
                               assetlib.py, render_commands.py, render_presets.py, brushset.py,
                               seed_model.py, launcher.py, launcher_common.py, ...)
geodesic_raw_wedge_dome_dihedral.py   the physical raw-wedge solver + interactive GL world
two_v_demo/                    the film engine (GL renderer, lessons, audio, release, geometry)
  geometry.py                  2V teaching geometry
  hubless_geometry.py          hubless strut / compound-cut / nesting / airflow
  wedge_geometry.py            log -> radial wedges -> panels -> joints
  dome_costing.py              shelf-price cost study
  raw_wedge_bridge.py          imports the solver, converts meshes for lessons
  lessons.py                   Lesson / Chapter dataclasses
  lesson_registry.py           every lesson key -> Lesson
  lesson_*.py                  one module per film (~55)
  app.py                       MasterclassApp: GL renderer + export_video
  audio.py narration.py callouts.py mascot.py score.py segments.py teasers.py
  cabin_world.py               the shared set
  deliverables.py release.py
infill/                        stock ledger, foundation, solids, wedge methodology
sketch_claude/                 Dome Sketch: server, kinds, model, costing, exports, plans,
  static/                      web engine JS (engine, cast, motion, cine, lesson, units...)
world3d/                       editable 3-D world (document + op log), cover nesting
wedge_book/ books/ kids_book/ master_book/   book pipelines
website/                       Vite/React/TS site + Cloudflare Functions + D1 migrations
web/                           earlier site; still provides export_facts.build()
brushset/                      BRUSHES.md, brushes.sqlite, viewer.html, scan reel
rerender/                      re-render queue CLI
deliverables/                  NNNN-concept[-vN]/ output folders, INDEX.md, index.html, _moves/
assets/                        catalogued images/clips (catalogue.json)
docs/                          guides; wedge-building-methodology.md is required reading
film_charter.json film_charter.html film_charter.history.jsonl
RENDER_COMMANDS.txt CLAUDE.md AGENTS.md
```

---

## 4. Phase 1: Geometry core (`two_v_demo/geometry.py`)

The pure mathematical model behind every teaching scene. The renderer never invents a
dimension.

### Terminology
Use `SHORT` and `LONG`, not A/B, because published calculators disagree on the letters.
The lessons may *display* A=LONG and B=SHORT, labelled as this project's convention.

### Construction
1. `raw_icosahedron()`: 12 vertices from `(0, ±1, ±φ)` and its cyclic permutations, with
   20 faces. φ = (1+√5)/2.
2. Rotate so that a canonical vertex `(0, -1, φ)` points to +Z (north):
   `icosahedron_north_rotation()` uses `rotation_from_to`.
3. Subdivide each face once at the edge midpoints, then project to the unit sphere. The
   result is 42 vertices, 80 faces and 120 edges.
4. Classify edges by length (tolerance-based) into `EdgeClass` records. Classify triangles
   by their side-name tuple into `TriangleClass` records.
5. The hemisphere is the faces whose **every vertex** has z ≥ −1e-9 after the rotation.
   This fivefold orientation has a genuine z=0 equatorial ring, giving 40 faces, 65 edges
   and a 10-vertex base ring. Assert exactly 2 edge-length classes: SHORT factor
   0.546533 (30 in the hemisphere) and LONG factor 0.618034 (35).

### Data models (frozen dataclasses)
- `EdgeClass(name, factor, central_angle_deg, full_sphere_count, hemisphere_count)`
- `TriangleClass(name, side_names, full_sphere_count, hemisphere_count, angles_deg, planar_area_factor)`
- `DemoGeometry(raw_vertices, base_faces, ico_vertices, ico_edges, flat_midpoints, vertices, faces, edges, edge_class_by_edge, edge_classes, hemisphere_faces, hemisphere_edges, base_ring, triangle_classes)`
  with properties `short_factor`, `long_factor`, `ratio`.
- `MeasurementFit(radius, long_residual, short_residual, ...)`: `fit_measurements(long_length, short_length)`
  finds the radius that best fits two measured strut lengths.
- `DomeMeasurements`: radius → strut lengths, heights, floor area, shell area.
- `calculation_report(...) -> str`: a printable report.

### Selftest `validate_geometry()` MUST assert
- raw: 12 vertices, 20 faces, 30 edges
- subdivided: 42 vertices, 80 faces, 120 edges; V − E + F = 2
- hemisphere: 40 faces, 65 edges, base ring of 10
- short_factor = 0.5465330578 (rel 1e-8), long_factor = 1/φ, ratio LONG/SHORT = 1.1308263606
- edge class hemisphere counts sum to 65; triangle class counts sum to 40
- `fit_measurements(72.0, 63.5)` gives residuals under 0.2 in

### Also in Phase 1
- `hubless_geometry.py`: hubless struts with compound mitre/bevel setups
  (`compound_setups()`), checked against a typical mitre-saw maximum of 50°; panel classes;
  sheet nesting with 1/8 in kerf and 1/2 in edge margin; an airflow model; a "franken"
  salvage hardware build. Exposes `hubless_summary()`, `hubless_report(radius)` and
  `validate_hubless()`.
- `wedge_geometry.py`: tapered trunk volume, radial split kerf losses, wedge volume, and a
  computed grid-pack of true 2×4s from the same log, reported next to the optimistic
  estimate. Panel pinwheel geometry and joint gasket spacing. Board foot = 144 in³.

---

## 5. Phase 2: The raw-wedge physical solver

`geodesic_raw_wedge_dome_dihedral.py` is one large self-contained file (~6,100 lines). It
works as a library, a CLI and an interactive GL application.

### `DomeConfig` (dataclass, JSON-serialisable)
| field | default | meaning |
|---|---|---|
| `long_edge_in` | 72.0 | nominal LONG geodesic edge (not the stock cut length) |
| `trunk_diameter_in` | 8.0 | log diameter |
| `radial_splits` | 8 | sectors per log (45° each) |
| `arc_segments` | 12 | tessellation of the bark arc |
| `panel_joint_mode` | `cyclic_pinwheel_butt` | |
| `panel_joint_handedness` | `clockwise` | viewed from outside |
| `wedge_orientation` | `point_dome_in` | one of `point_dome_in`, `point_panel_in`, `point_dome_out`, `point_panel_out`: where the sector point faces |
| `orientation_pattern` | `uniform` | `uniform`, `alternate_ground`, `alternate_lower`, `least_angle` |
| `pattern_ground_in` | `auto` | `auto`, `AAA`, `BAB` |
| `vertex_trim_mode` | `triangle_envelope` | the through-end is clipped by the incoming edge plane extruded along the panel normal, so nothing spikes past a vertex |
| `spacer_mode` | `rigid` | `rigid`, `hose`, `none` |
| seam system | `raw_trapezoid` / `shaved_flat` | keep the raw 1/8-log faces and fill the gap with a trapezoid key, or shave both faces parallel and use a flat key |

**Mixed orientations.** Only `point_dome_in` and `point_dome_out` can be mixed. Across a
seam between an in-wedge and an out-wedge the sawn faces are parallel before the fold, so
the key gap is the fold angle alone. Two in-wedges leave sector − fold, and two out-wedges
leave sector + fold. An out-pointing panel in a mixed dome is lifted one log radius
outward, so both kinds occupy the same shell band.
`solve_orientation_pattern(config, topology)` fixes the ground pattern and then solves
every other panel for the least extra seam angle.

### Topology and physical model
- `build_2v_hemisphere(long_edge_in) -> GeodesicTopology(vertices, faces: list[FaceInfo], edges: dict[(i,j)->EdgeInfo], sphere_radius_in, long_edge_in, short_edge_in)`
- `EdgeInfo(key, length, edge_type, adjacent_faces, is_base)`
- `FaceInfo(index, vertices, normal, center, face_type)`; faces are wound
  outward-canonical.
- `build_physical_model(config) -> DomePhysicalModel(config, topology, members, seams, joints, panel_orientations)`
- `MemberInfo`: id, face, local edge, edge key and type, directed start/end, receiving
  and butt vertices, nominal endpoints, tangent, face normal, inward vector, point offset,
  nominal length, `receives_member_id`, `butt_into_member_id`, handedness, the receiving
  cut plane (point, normal, axis parameter, setback, extension, cut polygon), the butt
  plane (point, normal, setback, contact polygon), `physical_axis_length_in`,
  `physical_stock_length_in`, `volume_equivalent_length_in`, orientation.
- `PanelJointInfo`: id, face, corner vertex, virtual vertex, terminating and receiving
  member, contact plane and points, receiving setback, vertex trim plane.
- `SeamInfo`: id, edge, faces a/b, start/end/tangent, `fold_angle_deg`,
  `internal_dihedral_deg`, `raw_gap_angle_deg`, member point offset, contact depth, spacer
  base width, hose max radius/diameter, both normals and inward vectors, apex line and
  both point lines.
- `validate_topology(topo)` and `validate_physical_model(model)` check counts, closure,
  that every member butts into exactly one other member and receives exactly one, that no
  member passes the triangle envelope, positive stock lengths and consistent seam
  angles.

### Fabrication exports (all into a directory created by the versioned-path helper)
`export_bom`, `export_cut_schedule` (CSV), `export_panel_jig_svg(panel)`,
`export_seam_join_schedule`, `export_jig_cut_sequence`, `butt_cut_setups` (saw settings
per unique member recipe), `export_jig_walkthrough`, and `export_fabrication_package(dir)`,
which bundles them all. Members and panels are grouped by a *recipe signature* so that
identical cuts collapse into one row with a count.

### Meshes
`MeshAccumulator` and `LineAccumulator` build `MeshData(positions, normals, colors, indices)`
and `LineData`:
- `add_raw_sector_member`: the 45° sector extruded along the member and clipped by its
  receive and butt planes
- `add_jig_butt_hangoff`, `add_head_overfit`, `add_rigid_spacer`, hose centreline
- `build_flush_cut_lines`, `build_pinwheel_debug_lines`
- `build_fabrication_jig(model, panel, stage)`: the plywood jig table, rails, stops and
  clamps at each **jig stage** (`jig_stage_index(slug)`)
- `build_world_meshes(model) -> dict[name, MeshData|LineData]`; `build_single_panel_mesh`;
  `build_selected_seam_lines`; `export_mesh_obj`

### Interactive app (pygame + moderngl)
`DomeWorldApp`: first-person camera (mouse-look, wheel zoom about the centre X, arrow-key
pan at max zoom), HUDs (controls, seam minimap, join solution, jig stage, crosshair), panel
explosion, solo panel inspection. `run_figure_shots(spec_path)` renders scripted camera
shots to PNG for books.

### CLI
`--validate`, `--fabrication`, `--extract-resources`, and a JSON **launch ticket** read at
startup (see Phase 13).

### Bridge (`two_v_demo/raw_wedge_bridge.py`)
Imports the solver as a module and exposes `model(orientation=...)`, `orientations()`,
`jig_stages()`, `seam_pair_reading(orientation)` and `world_batches(...)`, which converts
solver meshes into the GL lesson batches so films draw the real dome.

---

## 6. Phase 3: Stock, timber and methodology ledger (`infill/`, `seed_model.py`)

### `infill/methodology.py`: the core ledger
- `EXTERNAL_CONSTANTS = (("usable_trunk_ft", 60.0, "ft", "assumption", reason), ("frame_blank_in", 72.0, "in", "assumption", reason), ("opening_inset_fraction", 0.5, "wedge chord", "assumption", reason))`
- `OVERLAPS = (0.0, 0.25, 0.5, 0.75, 1.0)`
- `coverage_length(area_sqft, pair_pitch_in, pieces_per_pair=2)`: wedge footage from a
  *continuous* face pitch. The docstring MUST say that this is not the section span.
- `pair_section(log_in, splits, engagement) -> dict`
- `reference(long_chord_in=72, log_in=12) -> dict`, `dome_budget(...)`, `live()` (reads
  the live solver through `seed_model`), `pentagon(side_in)`, `assumptions() -> str`,
  `token_values() -> dict[str,str]` (the `wm.*` tokens books use), `report()`,
  `validate_methodology()`
- Every public function validates its inputs: finite, positive, integer where required.
  Failures raise `ValueError` with the parameter name.
- It distinguishes **nominal edges**, **physical cuts** and **uncut blanks**, and handles
  opposed points, alternating points and points-both-inward as different layouts. Pair
  coverage is labelled an assumption until it is measured.

### `infill/` (others)
- `base.py`: the foundation is a pentagon of five 20 ft half-trunks on edge, mitred at the
  corners, holding an interior pattern (star, spokes, beams, rings) of *primary* members
  on piers and *secondary* infill. `BaseOptions`, `pentagon`, `apothem`,
  `layout_members`, `loads`, `stock_plan`, `build`, `member_recipe`, and a
  `constants_table()`.
- `solids.py`: each piece is a cross-section run along its length and clipped by planes,
  with tagged faces (sawn face, bark, cut name). It gives exact edge lengths after both
  end cuts. `Plane`, `Solid`, `clip`, `prism`, `slab`, `length`, `validate_solids`.
- `stock.py`, `rounds.py`, `section.py`, `patterns.py`, `recipes.py`, `frame.py`,
  `export.py`, `render.py`, `sawview.py`, `studio.py` (a GUI), `selftest.py`.

### `seed_model.py`: the "seed/stem-cell" dome economics (~4,000 lines)
- Constants: `SEED_LONG_EDGE_IN=72`, `SEED_TRUNK_DIAMETER_IN=12`, `SEED_RADIAL_SPLITS=8`.
- `seed_geometry(long_edge_in, ...) -> SeedGeometry` with `FaceClass` and `MemberClass`.
- **Overrides**: `seed_prices.json` holds user price overrides. Provides `load_overrides`,
  `save_overrides`, `set_override`, `clear_override`, `is_overridden`,
  `declared(name)`, `units_of`, `note_of` and `external_constants()`. Values *borrowed*
  from other modules' tables are referenced, never copied.
- Laminate shell plans: `RESINS = ("boatyard","sheathed","marine","vinylester")`,
  `shell_plan(...) -> ShellPlan`, `resin_price(resin)`.
- Cost lines: `Line`, `Group`; per-strut and per-cubic-inch cost.

---

## 7. Phase 4: Costing

### `two_v_demo/dome_costing.py`: the shelf-price study
- Prices are `Price(key, value, unit, source, note)` rows in `PRICES`.
- Unit constants (`OZ_PER_GALLON=128`, `SQFT_PER_OSB=32`, `BOARD_LENGTH_FT=12`,
  `STRUTS_PER_BOARD=2`, `FLOOR_SHEET_WASTE=1.18`), each with a comment.
- `FLOOR_SQFT=314` (a 20 ft diameter dome); `radius_for_floor(sqft)`.
- `face_areas()`, `shell_sqft(r)`, `upper_shell_sqft(r)`.
- **Finding that MUST hold**: sorting the 40 faces by height and taking the lower 20 gives
  exactly 50.0% of the shell area (to 3 d.p.). `validate_costing` asserts it.
- `Build` variants (frame, floor, sheathing, insulation, laminate options); `Startup`
  costs; `costing_report()`. The report must state that the resin, not the timber, is the
  dominant cost.

### `sketch_claude/costing.py`: per-kind materials and cost
- Two tables kept apart: **quantities** (counted from the model) and **prices**
  (`Price(item, value, per, why)`).
- Price sources are referenced, not copied: `dome_costing.PRICES`,
  `infill.base.BASE_CONSTANTS`, `PRICE_ESTIMATES` (framed panel), `METAL_PRICES`,
  `WOOD_PRICES` and `ASSUMED`.
- `KINDS = {"panel","wedge","zome","stove","tank"} -> row builder`. Rows are
  `{item, qty_text, counted (how it was counted), key, units, qty}`.
- Steel helpers: sheet kg from thickness and density, weld wire kg from weld metres.
- `NOT_INCLUDED` lists what each kind's total leaves out.
- `materials(kind, model) -> table`, `reprice(table, overrides)` (the user edits prices
  and the total follows), `validate_costing(table)`.
- Totals are always labelled "estimate".

---

## 8. Phase 5: Dome Sketch (`sketch_claude/`), the design program

A local web app (`py -3.12 -m sketch_claude serve`, port **8767**) plus CLI exports. It is
the only place dome renders, cut cards and plan sets are made.

### Core model (`model.py`, `solids.py`)
- `solids.Mesh(verts: ndarray Nx3, faces/tris, ink edges)`, `merge`, `solid(halfspaces)`
  (a convex solid from half-spaces), `volume`, `box`, `prism(polygon, normal, t)`,
  `cylinder`, `sphere_mesh`, `clip(poly, sides, n, c, new_side)`, `poly_area`,
  `poly_thickness`.
- `Declared(value, unit, why, kind="choice"|"estimate")` and `D(name)` look up the
  defaults table.
- `CUTS = {(2,"1/2"):0.5, (3,"5/8"):0.625, (3,"1/2"):0.5, (4,"1/2"):0.5, (4,"5/8"):0.625}`
  is the fraction of the sphere's diameter kept above the base.
- `Spec` (frozen): `frequency=3, cut="5/8", diameter_m, stick_w_m, stick_d_m, riser_m, door=True, door_w_m, door_h_m, windows=5, skylight=True, skin="cabin"|"clear"|"none", furnish=True, porch=True, stove=True, people=True`.
  `Spec.from_dict` coerces types, ignores unknown keys and falls back to a valid cut for
  the frequency. `to_dict` and `title` are also provided.
- `Piece(id, name, tag, material, mesh, info, step, group, explode)`. Tags: `frame skin glass base deck door furniture person site`.
- `MATERIALS: dict[key -> {color, opacity?, emissive?, label}]` (pine, plate, ply,
  shingle, poly, glass, steel, deck, concrete, jig, rail, clamp, blade, ...).
- `Model(spec, pieces, tables, landmarks)` with `by_tag(*tags)` and `bounds(tags)`.
- `build(spec)` is cached. It builds the truncated geodesic, rotates it so a base edge is
  level at the door, cuts the door through the panels (bevels steeper than
  `MAX_CUT_BEVEL=15°` become square), and adds base sections, deck, window trim, stove,
  furniture, people and the site. Stick geometry comes from `stick_planes`,
  `saw_setting(normal, along, across, through) -> (mitre, bevel)` and `stick_figures`.

### Kinds (`kinds.py`)
Every dome type is a solver returning a `Model` plus the **five standard tables**:
- `summary`: `[label, text]` rows
- `cards`: the visual cut list, one card per cut family:
  `card(mark, title, count, rows, draw, ids, group, kind)`, where `draw` comes from
  `drawing(poly, dims, angles, notes, holes, inner, lines)` (2-D, to scale, with
  dimensions and corner angles)
- `sheets`: plate or panel nesting, sheet by sheet
- `steps`: build steps `{title, do, with, check, pieces, mode: "add"|"prep"}`
- `declared`: every non-geometric input with its reason

| kind | what | solver |
|---|---|---|
| `wedge` | raw-wedge dome (flagship) | `wedge_builder.design` + the raw-wedge solver |
| `zome` | wedge-framed zome | `wedge_zome.geometry` |
| `panel` | framed-panel 2V/3V/4V | `model.build` |
| `stove` | all-steel geodesic wood stove | `metal.build_stove(StoveSpec)` |
| `tank` | all-steel geodesic water tank | `metal.build_tank(TankSpec)` |

**Unit tokens** are produced by `m(v)`, `m2`, `litres`, `kg`, `kpa`, `mpa`, `deg` and `n`,
giving `{m:1.2345}` and so on. Prose never contains a raw number.
`exports.TOKEN = r"\{(m|m2|L|kg|kPa|MPa|deg):(-?[0-9.]+(?:e[-+]?[0-9]+)?)\}"`.
`tokens(text, units)` renders them as ft-in to the nearest 1/16 in, inches or metres.

Other kinds API: `presets()`, `defaults()`, `kind_of(d)`, `spec_from(d)`, `build(d)`,
`scene(d) -> dict` (JSON for the page: pieces as base64 float32/uint32 arrays, the tables,
scenes and door), `pieces_json`, `feature_edges(verts, tris, crease_deg=25)`, `weld`,
`soup_mesh`, `rings_mesh`, `validate_kinds()` (builds every preset, checks the tables
are present and the tokens parse, and returns a list of problems).

### Steel kinds (`metal.py`)
`METAL_CUTS = ((1,"3/4"),(2,"1/2"),(3,"1/2"),(3,"5/8"),(4,"1/2"))`. A plate shell comes
from the truncated geodesic's planes (`build_shell`). The module produces `Plate` records
with bevels between neighbours, marks plates into congruent classes (`mark_classes`),
nests plates onto sheets with a gap (`nest_plates`), and builds ring plates, tubes
(flue), annuli and floor pieces. Stove and tank forms are declared field lists that the
page renders.

### Exports (`exports.py`)
- `FORMATS`: dxf, cutlist csv, materials csv, obj (+mtl), stl, glb, design json, readme
  and a zip bundle.
- DXF writer with layers `CUT=7 SHEET=8 ETCH=3 BEVEL=5 NOTES=1 OUTLINE=4`. Edge bevels are
  etched as inward offsets. `read_dxf` exists so the selftest can round-trip.
- glTF binary writer and reader (`glb`, `read_glb`), Y-up conversion.
- `write_pack(spec)` writes every format into a **new numbered output folder**.
- `validate_exports(scene)` round-trips DXF and GLB and checks the counts.
- CLI: `py -3.12 -m sketch_claude export --preset <key>`.

### Plan set (`plans.py`)
A multi-sheet PDF `PlanSet` for panel domes: cover, welcome, at a glance, materials,
prices (reads `costing.PRICE_ESTIMATES`, so the PDF and the page agree), exploded view,
panel map, panel dims, angles, sections, cut list (30 rows per sheet), stick details,
build steps (rip, jig, rails, tails, heads, assemble), partials, windows, covering, base,
assembly and door. Hero renders come from the page's own renderer.

### Server routes (`server.py`, `ThreadingHTTPServer`)
GET: `/` (app), `/director`, `/season`, `/lesson`, `/static/*`, `/api/defaults`,
`/api/jobs`, `/api/outputs`, `/api/file`, `/api/brushset`, `/api/lesson/<key>`,
`/api/season/<id>`, `/api/series`, `/api/episodes`, `/api/episode/<id>`.
POST: `/api/model` (spec → scene), `/api/stills`, `/api/export`, `/api/export-pack`,
`/api/plans`, `/api/showcase` (panel kind only), `/api/set`, `/api/voice`,
`/api/recording`, `/api/render/start|frame|finish|abort` (the page streams PNG frames to
an ffmpeg pipe on the server), `/api/lesson-still`, `/api/lesson-finish`,
`/api/brushreel-frame`, `/api/episode`, `/api/episode-render`, `/api/season/<id>`.
Long jobs (`start_job`) run as subprocesses with progress polling.

### Front end (`static/`)
`app.js` (UI), `engine.js`, `units.js` (token formatting, which matches the Python),
`cutlist.js` (cards), `materials.js` (cost table with editable prices), `designs.js`,
`build.js` (step-through build), `tools.js`, `clock.js`, and Three.js under `vendor/`.

### Online catalogue (`web_catalogue.py`)
Solves a grid of designs (diameters × windows `(0,3,5)` × skylight × door) per kind and
writes gzipped scene JSON to a **private, gitignored** folder, then uploads to object
storage. It also writes an index into the website's `src/generated/sketch-grid.json`. The
**trial copy** (`trial_copy(scene)`) strips everything except `FREE_CARDS=2` cut cards.
Only the trial kinds (`wedge`, `stove`) and the trial specs are public.

---

## 9. Phase 6: The 3-D world (`world3d/`)

`py -3.12 -m world3d` opens a window. `--still out.png --view overview` and `--selftest`
are also supported.

- **Structures** (`structures.py`): the foundation (`infill.base`, a pentagon of half
  trunks with a star inside, whose jig is stakes and strings on the ground), the dome
  (the raw-wedge solver with its jig stages) and the zome. Each is built by its own
  solver as **pieces**.
- **Piece** (`pieces.py`): one `infill.solids.Solid` with planar polygon faces, a colour,
  a layer and a name. All three structures use this one representation.
- **Document** (`document.py`): the structures are rebuilt from their solvers on every
  open. User edits are an ordered **operation log** replayed on top:
  ```json
  {"op":"delete","pid":"D017"}
  {"op":"cut","pid":"Z03A","point":[x,y,z],"normal":[x,y,z]}
  {"op":"add","layer":"mine","kind":"wedge","a":[x,y,z],"b":[x,y,z],"log_in":12}
  {"op":"move","pid":"F07","delta":[dx,dy,dz]}      (or "layer":"zome")
  {"op":"copy","pid":"Z03A","delta":[dx,dy,dz]}
  ```
  Undo drops the last op and replays. Saved files are small and readable. A solver change
  flows into the edited world.
- **Window** (`window.py`): mouse-look with crosshair, Tab frees the mouse, wheel zoom,
  WASD/arrows walk at eye height, F to fly, PageUp/PageDown to change height in flight, R
  to reset, L to jump to the jigs, G/V/P/T to toggle grid/wood/skins/jigs.
- **Cover study** (`cover.py`, `cover_optimize.py`, `cover_large_panels.py`): a removable
  cloth cover cut from the solver's 40 faces at a 120 in reference radius. Polygon nesting
  uses the separating-axis test, allowances move and rotate with their panels, and
  Shapely verifies the result. It is labelled "a verified heuristic, never an optimality
  claim".
- **sketch-gpt / cinema** (`sketch_gpt.py`, `cinema*.py`): a drawing studio and a director
  timeline over the same world. No second dome generator.

---

## 10. Phase 7: Media library and append-only outputs

### `medialib.py`
- Layout: `deliverables/<NNNN>-<concept>[-vN]/`. `NNNN` is a global, monotonically
  increasing sequence that is never reused. One folder holds one iteration and every file
  of it: `<slug>.mp4`, `<slug>-vertical.mp4`, `.srt`, the voice folder
  `<slug>-myvoice-x<pace>/` and `release/`.
- The **slug** is the filename with the version (`-v3`) and companion suffixes
  (`-vertical`, `-narration`, `-review`, `-p1`, ...) removed.
- Functions: `slug_of`, `version_of`, `is_main`, `kind_of`, `folder_name`,
  `parse_folder`, `outputs()`, `items()`, `next_seq()`, `iteration`, `item_dir`,
  `newest_version`, `new_output`, `new_path`, `new_folder`, `release_dir`,
  `new_release_path`, `is_legacy_path`, `address`, `locate(old_path)`,
  `latest(slug, ext)`, `route(path)`.
- **Legacy addresses**: old paths such as `deliverables/book/x.pdf` are *addresses*.
  `route` sends them to the next iteration's folder. `migrate` (a dry run, then `--go`)
  moves loose files and writes a manifest to `deliverables/_moves/`.
- `INDEX.md` and `index.html` are regenerated with dates.
- CLI: (no args) rebuild the index; `find <text>`; `latest <slug> --ext .pdf`;
  `migrate [--go]`; `selftest`.

### `two_v_demo/deliverables.py`
- `next_version_path(path)`: if the target exists anywhere in the library, it returns the
  next `-vN` in a **new numbered folder** via `medialib.route`. It MUST never return an
  existing path.
- `Deliverable` registry: every video ever made, in order, with its lesson key, preset and
  output name. `render_all(root, only, force_voice?, fps, size)` rebuilds the library.
  `missing_voice_caches`, `validate_deliverables()` (refuses a deliverable that has no
  preset).

### `assetlib.py`
`assets/` is organised by kind, and each file is named **for what it shows**, never for
the tool that made it. `assets/catalogue.json` records `origin`. `image(name, version)`,
`find`, `adopt [--go]` (rename loose files), `load` and `save`.

---

## 11. Phase 8: The film engine

### 11.1 Data model (`two_v_demo/lessons.py`)

`Chapter` (frozen). Positional order matters, because older lessons construct it with 11
positional arguments:
| field | type | meaning |
|---|---|---|
| `slug` | str | id |
| `number` | str | display number |
| `title` | str | |
| `promise` | str | one-line claim, spoken first and used as the release "beat" |
| `narration` | tuple[str] | lines spoken |
| `equations` | tuple[str] | worksheet lines (math overlay) |
| `duration` | float | silent-timeline seconds (stretched to the speech) |
| `camera` | (az, el, dist) | orbit rig |
| `stage` | str | scene painter key |
| `overlay` | str\|None | `None`, `hype` (full-frame type) or `math` (picture left, equations revealed step by step) |
| `callouts` | tuple | `Callout`/`Tally` figures that land on their words |
| `mood` | str | mascot mood key (`neutral` default) |
| `mascot` | tuple[MascotCue] | when the character appears and what it says |
| `motion` | Mapping\|None | `{"actor":"builder","does":"rip","camera":"track",...}` for the charter |

New fields are always appended **after** the existing ones with empty defaults, so every
shipped film re-renders exactly as it shipped. The docstring says so.

`Lesson` (frozen): `key, brand, title, chapters, scenes: Mapping[str, ScenePainter], equations, selftest, report, snapshot_prefix, style ("teaching"|"hype"), voice_rate, audio_bed, audio_bed_gain=0.16, camera_fn(app, chapter, progress, w, h)->(eye,target,fov), label_layout, frame_fit ("auto"|"off"), profile, ground, beat_badge, backdrop, light, ui_fn, engine ("any"|"gl"|"web")`.

`ScenePainter = Callable[[app, opaque_batch, transparent_batch, progress], None]`.

### 11.2 Registration: three places
A film is registered in `lesson_registry.py` (`get_lesson(key)`, `lesson_menu()`),
`deliverables.py` (the output) and `render_presets.py` (the exact render setup:
resolution, fps, voice, rate, segments, orientation). The validators cross-check all
three. `LAUNCHER_SMOKETEST=1 py -3.12 launcher.py` runs them.

### 11.3 GL renderer (`two_v_demo/app.py`, `MasterclassApp`)
- pygame + moderngl, offscreen. Two geometry batches per frame (opaque and transparent),
  filled by the stage's painter. Teaching cards, a beat badge, lower thirds, the math
  worksheet, callouts and the mascot are drawn as a 2-D overlay.
- `export_video(path, fps, render_fps, video_encoder, video_preset, narration, chapter_range, local_narration_plan, voice, voice_rate, voice_pitch, voice_volume, ffmpeg_path, ffprobe_path, mux_audio, fresh_render)`:
  1. synthesise the narration per chapter (cached by a hash of voice, rate, pitch,
     volume and text)
  2. stretch each chapter to its speech length and write the narration plan (actual
     per-chapter seconds)
  3. render frames in **resumable chunks** and pipe them to ffmpeg
  4. mux the voice, the bed (ducked under speech) and the music
  5. compose segments (`compose_segments`)
  6. render a **phone cut** (`orientation="portrait"`, reframed by `frame_fit`) unless the
     lesson opts out
  7. call `release.build_release`
  8. resolve the output path through `next_version_path`

### 11.4 Web renderer (`sketch_claude/lesson_web.py` + `static/lesson.js`)
- Any lesson can render in the browser with Three.js. `lesson_web.spec(key)` returns
  JSON with the chapters, voiced lines with timings, stage data from the real solvers
  (`stage_2v`, `stage_rings`, ...) and equations.
- `/lesson?lesson=<key>[&orient=phone][&stills=1][&autorender=1]`. A headless browser
  (`headless(key, mode, draft, ...)`) drives stills or a full render. Frames POST to
  `/api/render/frame`, and `/api/lesson-finish` builds the release.
- `lessonstage.js`: the geometry on an exhibit plinth, from solver numbers. The unit
  sphere is drawn at radius S, z is up, and the plinth top is at z=0.
- Every look is a pure function of `(chapter, progress, film_time)`.

### 11.5 Cast and motion libraries (JS, shared and evergreen)
- **`cast.js`**: articulated characters built from primitives. Each faces +y, right is
  +x, up is +z, standing on z=0. Characters: `builder`, `hank`, `dale`, `june`, `toby`,
  `yarrow`, each with a look, height, colours and voice. **Actions** (32): idle, walk
  (limbs swing with distance travelled), talk, point, wave, shrug, hips, think, facepalm,
  cheer, laugh, hammer, carry, lift, crank, measure, flex, grunt, peek, stomp, crossed,
  ear, vision, lean, spiral, phone, saw, spray, strap, stir, fall, sit. Props go in the
  hands.
- **`motion.js`**: `PROCESSES` is a table of `name → description` that the charter reads:
  `rip` (chainsaw runs the log, kerf opens, chips flow), `spray` (mist wets cloth, it
  darkens, then cures), `rain` (beads on treated cloth, soaks into untreated), `pie`
  (builds slice by slice, the spoken slice lifts and brightens), `flow` (dashes along
  paths: load, warm air, smoke), `band` (strap wraps and cinches), `drop_in`, `rise`,
  `flip`, `glow` (parts light as named), `drive` (key driven blow by blow until it bites).
  Each is posed as a pure function of `(p, t)`. Helpers: `clamp`, `ease` (smoothstep),
  `span(p,a,b)`, `outBack`, `rand(s,i)` (deterministic hash) and cached materials.
  `cameraMove(T, kind, {from, subject, p})` with kinds `push dolly pull pan orbit crane track`.
- **`cine.js`**: lenses, composition guides, letterboxing, first-person, drone, automated
  moves and a keyframe sequencer.
- New actions and processes are added **here**, never inside one film.

### 11.6 Episodes engine (`static/engine.js`)
An episode is data in `episodes/<id>.json`: a list of beats (scenes, lines, walks,
actions, shots, cards, meme hits, sound cues) on one virtual clock. It has four modes:
`compile` (silent fast run giving every beat's start and end and the runtime), `seek`
(compile to time *t*, then draw one frame), `play` (real time with audio) and `render`
(1920×1080 frames streamed to ffmpeg, soundtrack mixed offline). Lines are timed by their
real TTS clips, so the timeline is the cut. Seasons group episodes. `set.js` holds the
recurring sets.

### 11.7 Audio
- `audio.py`: Edge neural TTS through `edge-tts`, with no API key. The house voice is
  `en-US-AndrewMultilingualNeural`. `NarrationPlan`, `spoken_chapter_text(i, chapters, speak_promise)`
  (promise, then narration), `voice_cache_slug`, `synthesize_narration`,
  `list_neural_voices`, `media_duration` (ffprobe) and `resolve_executable`.
- `voice_fill.py`: the TTS service refuses in long bursts. `prefill(key)` voices every
  line one at a time with patient retry (rounds, wait, gap) into the same cache key, so a
  render can be started and left alone.
- **Owner's voice** (`--voice mine --pace 1.5`): a local voice-clone studio produces the
  clips. They are sped up with pitch kept, each chapter is refitted to the faster speech,
  and spliced segments keep their musical length. The clips live in
  `<film>-myvoice-x<pace>/` and are reused by later versions.
- `score.py`: all music is synthesised (sines, shaped noise, envelopes) and never sampled.
  `compose(seconds, build, hits, knocks, bed, seed)` gives a drone from frame 0, a pluck
  motif that thickens through the build, a pad swell, a noise riser into each hit and a
  bloom at each hit, with reverb. `pop_bed(seconds, beat, sections, end_at, tail, seed)`
  is a beat-locked bed (kick, clap, hat, crash, bass). `write_wav` and `validate_score`.
- `narration.py`: `caption_phrases`, `narration_script`, `subtitle_file` (SRT from real
  speech durations) and `write_companion_files`.

### 11.8 Callouts (`callouts.py`)
A figure appears **when the narration says it**. `Callout(template, cue, tone, ...)`
holds a single figure. `Tally` builds a column a row at a time, each row landing on its
words, and finishes with the total. `check_tally` verifies the arithmetic. Templates
resolve from code (`resolve(template)`), never from typed numbers. Cue timing:
`spoken_text` → `cue_position` (character offset of the cue phrase) → `speech_timings`
(word boundaries from TTS) or `characters_per_second(rate)` as a fallback → `cue_seconds`
→ `schedule(...)`. Placement avoids the cards (`free_region`).
`validate_chapter` fails if a cue phrase is not in the spoken text.

### 11.9 Mascot (`mascot.py`)
A polygonal jellyfish that can stand in frame, speak in its own voice at cued moments and
show the chapter's mood. It uses `Mood(key, colour, expression, motion amount)` and
`MOODS` (7). `MascotCue` and `Showing`. Blinks are deterministic per name. The face comes
from the drama-face module. `validate_cues`, `validate_mascot`.

### 11.10 Cabin World (`cabin_world.py`): the shared set
A hilltop at sunset. The solver's own 2V dome stands on its pad with two crown triangles
still to go up and a builder reaching for the gap. In the foreground are the log (end
grain and its eight rip cuts), the stump with the chainsaw, the member stack and chips.
`landmarks() -> Landmarks` gives named points. Cameras aim at landmarks by name, never at
copied coordinates. `layer(name)`, `subject_points(name)`, `paint(app, hide, subject)`,
`sky`, `backdrop`, `Studio`, `letter`, `lower_third`, `validate_cabin_world`.

### 11.11 Segments (`segments.py`)
Reusable chapter packages: `outro` (contact card), `bio`, `share`, `build_along`, `party`
(stinger), `franken_plain`. Each `Segment` declares its placement: `start`, `end`,
`after:<slug>` or `manual`, plus `AudioCue`s. `compose(lesson, include, exclude)` returns
a new Lesson. `validate_segments`.

### 11.12 Teasers (`teasers.py`)
Every film gets a short vertical teaser built from itself: a **hook** (the sharpest claim
with its number), then 3–5 **beats** (real chapters played from where something happens,
with a steady push-in), a **call to action** over the share scene, and **outreach** (a
question to answer). `TeaserSpec`/`Beat`, hand-written `SPECS` for films that carry the
argument, `auto_spec` for the rest, `estimate_seconds`, `export(key, orientation, fps)`,
`stills`, `validate_teasers`.

### 11.13 Release (`release.py`)
`build_release(lesson, video, plan)` writes `release/` with:
- one **thumbnail per chapter**, cut from the finished video at the chapter's midpoint
  (ffmpeg)
- captions
- `description.md`: YouTube, Facebook and Instagram copy built from the script (promises
  become beats, the chapter list becomes timestamps taken from the **narration plan**,
  not the authored durations), the segments that were spliced in, and hashtags from
  `HASHTAG_BANK[lesson_key]`
CLI: `py -3.12 -m two_v_demo.release --lesson <key> --video <cut.mp4>`.

### 11.14 The one front door (`film.py`)
```
py -3.12 -m film list
py -3.12 -m film show <key>          # prints the charter check command, the preset, the target folder
py -3.12 -m film stills <key> [--engine web]
py -3.12 -m film make <key> [--voice mine --pace 1.5] [--engine web]
py -3.12 -m film teaser <key>
```
`make` (web engine): charter gate → `voice_fill.prefill` for the film and the teaser →
claim the next numbered folder → render landscape → render phone → release → teaser →
rebuild `medialib` index → rewrite `RENDER_COMMANDS.txt`. The last line printed is
exactly `film made` or `film not made`. It is designed to run in the background unattended.

### 11.15 Lesson modules
There are ~55 `lesson_*.py` modules, one per film (wedge dome, rings, irori hearth, cloth
and ground, ten-thousand-days, cabin pilot, ...). Each exports a `Lesson`, its scene
painters and a `selftest`, and imports geometry from the shared modules. One of them
(`lesson_wedge_why.py`) is the pattern for an on-camera correction chapter.

---

## 12. Phase 9: The film charter (`film_charter.py`, `film_charter.json`)

A JSON document of the owner's standing direction, checked on every build.

```json
{ "title": "...", "about": "...",
  "groups":    [{"id":"engine","title":"Engine and pipeline"}, {"id":"truth",...}, {"id":"words",...}, {"id":"motion",...}, {"id":"release",...}],
  "rules":     [{"id","group","title","rule","why","source","added","enforce":"check|code|manual","check":"<check name>","enabled","block","params","note"}],
  "questions": [{"id","film","status","question","options","choice","answer"}],
  "validations": {} }
```

Rules (25) and their automatic checks:
| id | enforce/check |
|---|---|
| engine-web | check `engine`: a new lesson has `engine="web"` |
| film-make | check `render_commands`: no staged scripts, every video has a command |
| append-only | code |
| computed | check `inputs_first`: the constants table appears before its values are used |
| unflattering, like-for-like, hazards, corrections | manual |
| motto | check `motto`: the motto is framed as death by a thousand cuts, never "a figure of speech" |
| multifunction | manual: bare minimums that grow, every part doing two or more jobs |
| hook | check `hook`: chapter 1 states the sharpest claim with a number |
| pronouns | check `pronouns`: builder and owner are "they" |
| voice | manual |
| subject | check `motion_plan`: every chapter has `motion.actor`/`does` |
| camera | check `camera_moves`: every chapter has a camera move |
| process | check `process_match`: narration verbs map to a cast action or process |
| live-charts, cabin-world, stills | manual |
| reuse-motion | check `actions_known`: every `does` exists in cast.js or `PROCESSES` |
| brush-set | check `brushset_fresh`: the brush scan is newer than cast/motion |
| release-set | check `release_set` |
| teaser | check `teaser_spec`: argument films have a hand-written teaser |
| hashtags | check `hashtags`: the film has a `HASHTAG_BANK` entry |

CLI: `serve` (an edit page at `127.0.0.1:8783`; every save is appended to
`film_charter.history.jsonl` with a diff), `check <lesson>` (exit 1 on a blocking failure),
and no arguments prints the rules. `gate(lesson)` is called by `film show` and
`film make`. When a build meets an ambiguity, it adds a `questions` entry with a proposed
answer instead of guessing.

---

## 13. Phase 10: The brush set (`brushset.py`, `brushset/`)

It scans the **code** (so the list cannot drift) for every drawable element: web
characters, actions, processes, cameras, looks and sets; GL scene painters (~650); poses,
icons and moods. Each element is recorded as
`el(kind, engine, family, name, file, line, symbol, summary, animates, params, code, used_by)`.
It writes:
- `brushset/brushes.sqlite`
- `brushset/BRUSHES.md`: counts, then one line per element with `file:line`. It is
  generated and must not be edited by hand.
- `brushset/viewer.html`: a standalone page with code, parameters, a thumbnail and each
  element's ten frames from the reel
- the scan **reel**: a video of every element (`REEL_ORDER`: whole looks first, the cast
  last, ending on the films' outro), with a bed locked to its cuts (`score.pop_bed`).
  `reel --reuse-gl` redraws only the web half.
CLI: `py -3.12 -m brushset`, `reel`, `view`.

---

## 14. Phase 11: Books

- `wedge_book/`: *The Wedge Method*, a builder's guide. `store` keeps the text in JSON,
  SQLite and a folder tree. Also `tokens` (numbers in prose are tokens resolved from
  `infill.methodology.token_values()` and the solvers), `figures`/`graphics`/`plates`
  (figures rendered from the solver, including `run_figure_shots`), `cover`/`cover_scene`
  (the cover scene, which Cabin World reuses), `kdp` (trim, bleed and margin layout for
  print-on-demand), `print_edition`, `leaks` (a check that no private or draft text ships),
  `ledger`, `glossary`, `check` and `build`. A Tkinter editor lives in
  `wedge_method_book_app/`.
- `books/`, `master_book/` and `kids_book/` are further books on the same machinery.
- Every book output goes through `medialib` into a numbered folder.

---

## 15. Phase 12: The website (`website/`)

**Stack:** Vite + React 19 + TypeScript + Tailwind 4 + react-router 7 + Three.js. It
deploys to Cloudflare Pages with Pages Functions. Storage is D1 (SQL, binding `DB`) and
three R2 buckets (`BOOKS`, `MEDIA`, `PRIVATE`). Workers AI is bound as `AI`. A preview
environment has its own bindings.

**Facts pipeline:** `npm run facts` runs `scripts/export_facts.py`, which calls the Python
models (`web/export_facts.build()` → `seed_model`, the kickstarter tiers, the book
catalogue, the dome mesh and classes, the wedge builder, zome and foundation) and writes
`src/generated/*.json` (`facts, dome-mesh, dome-classes, wedge-builder, wedge-method, wedge-milling, zome, foundation, cell-wall, creator, panel-creator, sketch-grid, episodes, sample-pages`).
React imports these, and **TS never types a figure**. `facts:check` fails when they are
stale.

**Scripts:** `dev`, `build` (assets → typecheck both tsconfigs → vite build), `db:local`
and `db:remote` (migrations), `books:*` (upload PDFs to R2), `preview`/`serve`
(`wrangler pages dev` on 8788), `setup` (an idempotent guided setup of every Cloudflare
resource), and tests for owner apps, the creator, tools and portal spaces.

**Routes (pages):** home, `book`, `sample` (an email-gated sample), `start`, `build`,
`network` (build pads with their numbers), `back` (backers), `kit/*`, `account/*`,
`recyclers`/salvage, `thanks/:ref`, `cutlist/:ref`, `checkout/test/:ref`, `kids`,
`kids/:story`, `media`, `episodes`, `episodes/:slug`, `films`, `films/:slug` (plays from a
YouTube manifest; video files are not hosted), `calculator` (wedge calculator), `sketch`
(the online Dome Sketch with trial copies), `software`, `tools`, `portal` (a shared 3-D
world with spaces, houses and an island), `card`, `links`, `domes`, `domes/:longIn`,
`socials`, auth flows (`reset`, `verify`, `confirm`, `unsubscribe`), `privacy`, and an
owner-only `admin/*` (apps, inbox, books, studio, projects, ai, list, analytics, users,
ops, agents, stories, tools).

**API:** one catch-all `functions/api/[[path]].ts` dispatches to `_lib/*_routes.ts`
modules: account/auth (sessions, login attempts, tokens, identities), catalogue/shop
(products, prices, orders, promo codes, downloads, fulfilment, Stripe checkout; card data
never touches the site), list/mail (subscribers, tags, sequences, campaigns, outbox,
suppressions, webhooks, inbound mail parsing), analytics (visits, events, conversions),
pads/backers/plaques/salvage, cut lists, stories (with audio and versions), books
(projects, documents, revisions, builds, assets), studio, projects, tools (grants, jobs),
game (saves, chat, quests, skills, XP), an AI and agent proposal queue, ops (events, logs,
jobs, audit log), settings and media. `admin/_middleware.ts` guards the admin area.

**D1 schema:** 18 ordered migrations (`0001_init` … `0018_book_renderer_targets`). The
tables include users, sessions, identities, user_tokens, login_attempts, account_meta,
subscribers, subscriber_tags, signups, sequences, sequence_steps, campaigns, outbox,
email_events, suppressions, mail_messages, mail_webhook_receipts, products, prices,
orders, promo_codes, downloads, listings, backers, plaques, salvage_logs, cutlists,
stories, story_versions, story_audio, book_projects, book_documents, book_revisions,
book_builds, book_assets, projects, tasks, tools, tool_grants, tool_jobs, jobs,
automations, ai_runs, agent_proposals, api_keys, api_calls, visits, events, conversions,
logs, ops_events, audit_log, notices, settings, assets, game_saves, game_chat, quests,
quest_requirements, skills, methods, method_xp and enrollments.

**Member life account:** each member gets a personal model of their own housing finances
("ten thousand days"), using the same arithmetic as the book.

**Secrets:** any private strategy material lives in a gitignored folder and is never
committed or bundled.

---

## 16. Phase 13: Desktop launcher and tools

- **Launch tickets** (`launcher_common.py`): every tool is configured only through the
  launcher. A tab writes `.launcher_configs/<tool>.json` and spawns the script with no
  arguments, and the script reads the ticket at startup. There are no CLI flags for GUI
  tools.
- **Launcher** (`launcher.py`, Tk): tabs for Dome Creator (the walkable customiser:
  orbit camera, click-to-move avatar, a 28-slot backpack, per-panel material swaps
  (windows, shingles, solar, sheeting), cladding layers, foundations, a live bill of
  materials with weights, costs, cut list and trees to harvest, presentation notes stored
  in SQLite, a 360° six-view renderer and a PTZ workshop camera minimap), Assembly Line,
  Presenter Studio, Masterclass (render tab with presets), Local Voice Studio, the
  Re-render Queue, Video Review and Flatten. `LAUNCHER_SMOKETEST=1` runs every validator.
- **Video Review** (`video_review.py`): annotate a video with timestamps, generate a
  revised script and build prompts, and keep every review round.
- **Re-render queue** (`rerender/`): every earlier film is queued to be remade in the
  Cabin World. `list`, `show`, `prompt`, `next`, `claim KEY --by NAME`,
  `status KEY STATUS`, `note`, `priority`, `stills`, `render`. Agents stop at `review`;
  only the owner sets `done`. Originals are never edited.
- **Project agent** (`project_agent/`): a chat REPL agent over the repository with the
  launch-ticket shape.
- **Atlas** (optional): an MCP symbol index over the Python code (`atlas_project`,
  `atlas_find`, `atlas_get`, `atlas_impact`), so agents retrieve symbols instead of
  reading files.

---

## 17. Phase 14: Reproducibility (`render_commands.py`)

`RENDER_COMMANDS.txt` holds one command per video in the library, run from a clone, with
each command rendering into a new numbered folder. It is generated from the code: the film
registry, episodes, bedtime stories, presentations and other sources (`films()`,
`episodes()`, `stories()`, `presentations()`, `others()`). `--check` exits 1 if the file
is stale **or** if `unaccounted()` finds a video in `deliverables/` that no line makes.
`film make` rewrites it after every render.

---

## 18. Cross-cutting conventions

- **Docstrings:** every module opens with prose that says what it is for, what it alone
  computes, any non-obvious findings (including unflattering ones), its conventions and
  its usage lines. Dataclass fields that were added later carry a docstring saying *why*
  and how backward compatibility is kept.
- **Style:** `from __future__ import annotations`, frozen dataclasses for values, type
  hints, `pathlib`, `lru_cache` on solver builders, numpy float64.
- **Validation functions** are named `validate_<module>()` and return or raise with
  specific messages. Registries refuse inconsistencies.
- **Naming:** plain words. Files are named for what they make. Outputs are named for the
  concept.
- **Units in UI:** the viewer picks metres, ft-in (to 1/16) or inches. Python
  (`exports.fmt`) and JS (`units.js`) format identically.
- **Determinism:** seeded randomness only, and frames are pure functions of time.
- **Never overwrite** a deliverable. **Never commit** private folders or secrets.
- **Hazards** (fire, fuel, solvents, flue gas, heights, overhead loads) are shown with a
  number and the safe method. A method the numbers show to be unsafe is called unsafe.
- **Pronouns:** "they" for the builder and the owner.

---

## 19. Acceptance test checklist

A rebuild passes when all of these hold:

1. `validate_geometry()`: all counts and factors in §4.
2. `validate_topology` / `validate_physical_model` for every `wedge_orientation` and
   `orientation_pattern`; every member receives exactly one member and butts into
   exactly one; no member exceeds its triangle envelope.
3. `--fabrication` writes a complete package into a **new** folder on every run.
4. `validate_costing()`: the lower 20 faces are exactly 50.0% of the shell area; the
   report names resin as the dominant cost.
5. `validate_methodology()`: invalid inputs raise `ValueError`; tokens resolve.
6. `validate_kinds()`: every preset of every kind builds, has the five tables, and every
   token in every string parses.
7. `validate_exports()`: DXF and GLB round-trip with the same piece and edge counts.
8. `next_version_path(p)` never returns an existing path; two exports give `-v2` in a new
   numbered folder.
9. `medialib selftest`: slugs, versions, legacy routing, monotonic numbering.
10. Each lesson's `selftest()`, plus `validate_segments`, `validate_callouts` (every cue
    phrase is in the spoken text), `validate_teasers`, `validate_score`,
    `validate_cabin_world`, `validate_deliverables` and `validate_render_presets`.
11. `film_charter check <key>` passes for a new web film.
12. `film stills <key>` renders one still per chapter in both orientations. A still at
    time *t* shows the same picture as the render's frame at *t*.
13. `film make <key>` ends with `film made` and leaves a numbered folder holding the
    landscape cut, phone cut, SRT, `release/` (thumbnails = chapter count,
    `description.md` with real timestamps) and the teaser.
14. `render_commands --check` passes.
15. `npm run facts:check`, `npm run typecheck` and `npm run build` pass. No numeric
    literal in `src/pages` states a dome figure.
16. `LAUNCHER_SMOKETEST=1 py -3.12 launcher.py` passes.

---

## 20. Build order and milestones

1. **Geometry core** (§4) with its selftest.
2. **Raw-wedge solver** (§5): topology, members, seams, validation, fabrication export.
   The GL viewer comes later.
3. **Ledger and costing** (§6–7).
4. **Append-only library** (§10). Every later phase writes through it.
5. **Dome Sketch** (§8): model, kinds, tokens, exports, server, page.
6. **Film data model and web renderer** (§11.1, 11.4–11.5): stills first, then video,
   audio, callouts, release and `film make`.
7. **Charter and brush set** (§12–13).
8. **GL renderer** (§11.3) for parity with the older films. **3-D world** (§9).
9. **Books** (§14).
10. **Website** (§15), consuming `export_facts`.
11. **Launcher, review, queue, RENDER_COMMANDS** (§16–17).

At each milestone, run the §19 checks for that phase before starting the next one.

---

## 21. Build it better: deliberate departures from the current code

The current repository grew one tool at a time. A rebuild keeps every principle in §2 and
every behaviour in §4–§17, but it MUST make the structural changes below from day one.
Where this section and an earlier one disagree about *structure*, this section wins.
Behaviour and numbers stay as specified earlier.

### 21.1 One repository, media outside it
- The whole project is one git repository from the first commit. There is never a second
  working copy that renders or commits.
- Large binaries (videos, PDFs, audio, rendered stills) live in object storage. The repo
  tracks a **media manifest** (`media/manifest.json`: path, sha256, bytes, created, the
  command that made it). `medialib` reads the manifest, never the disk, to number and
  index outputs, so the index is right on any machine.
- A `pyproject.toml` declares the package and its dependency groups (`core`, `gl`, `web`,
  `books`, `voice`). There are no auto-installs at runtime.

### 21.2 Package layout
```
src/domesim/
  geodesic/        ONE geodesic core: class-I subdivision at any frequency, projection,
                   truncation, edge/face classes, dihedrals (replaces five generators)
  wedge/           the raw-wedge physical solver: config, topology, members, seams, joints
  fabrication/     BOM, cut schedule, jigs, SVG/DXF/CSV, built on wedge/
  ledger/          stock + methodology
  costing/         quantities + declared price tables
  kinds/           Dome Sketch kinds (wedge, zome, panel, stove, tank)
  world/           document + op log + pieces
  media/           manifest, numbering, release
  film/            data model, registry, audio, callouts, charter, teasers
  books/
apps/
  sketch/          Dome Sketch server + front end
  viewer/          the interactive dome world (was inside the solver file)
  launcher/
website/
tests/
```
- No module over ~1,000 lines. The 6,100-line solver becomes `wedge/`, `fabrication/`
  and `apps/viewer/`. Nothing imports a module by file path.
- The repository root holds only config, README, the charter and generated command
  files. Scratch work goes in a gitignored `scratch/`.

### 21.3 One geodesic core, SI units inside
- `geodesic.build(frequency, truncation, radius_m)` is the only generator. The 2V
  teaching geometry, the wedge solver, the seed model, the panel dome and the steel
  shells all call it.
- All internal lengths are **metres** and all internal angles **radians**. Inches,
  feet-inches and degrees exist only in formatters. Unit tokens (§8) are the only way a
  number reaches prose, in every subsystem, not just Dome Sketch.
- Declared constants hold their value in the unit the source quoted (e.g. "72 in"), plus
  the converted SI value, so the reason stays readable.

### 21.4 One render engine
- Films render only on the web engine (Three.js), headless through Playwright. There is
  no moderngl film renderer, so there is one camera system, one stage system and one cast.
- The interactive desktop viewer may stay native, but it draws the same meshes from
  `wedge/` and `world/`.

### 21.5 One declaration per film
- A film is one module with one decorated declaration
  (`@film(key=..., preset=..., hashtags=..., teaser=...)`). The registry, deliverables
  list, render preset, hashtag bank and RENDER_COMMANDS entry are all **derived** from
  it. There are no parallel files to keep in step.
- `Chapter` and `Lesson` are `@dataclass(frozen=True, kw_only=True)`, so adding a field
  can never shift positional arguments.

### 21.6 Standard tests, CI and typed interfaces
- Every `validate_*`/`selftest` assertion is a pytest test. CI runs the suite, the charter
  checks, `render_commands --check`, `facts:check`, typecheck and build on every push.
- **Golden stills**: a few chapters per film are rendered at fixed times and compared to
  committed reference images within a tolerance.
- HTTP services use a small framework (Starlette/FastAPI) with pydantic models. JSON
  Schema is exported from those models and the TypeScript types are generated from it,
  so the site, the sketch page and Python cannot disagree on a field.

### 21.7 CLI first
- Every tool has a complete CLI (`py -m domesim <tool> ...`). The launcher is a GUI that
  builds and runs those commands. Launch tickets are an implementation detail, never the
  only way in.

### 21.8 Dependable services
- TTS goes through a provider interface with a stable primary (a paid API or a local
  model), an on-disk cache keyed by text and voice, and the free service only as a
  fallback. No render depends on waiting out an outage.
- Rendering is resumable from the manifest: a killed `film make` picks up where it
  stopped.

### 21.9 A smaller website
- The site's core is the catalogue, accounts, shop, member numbers (facts), film pages
  and Dome Sketch trials. Mail, analytics and AI agents use external services. The game,
  book studio and owner apps are separate deployable apps, each with its own migrations.

### 21.10 Rules become checks
- Every rule in the charter and in agent instructions either has an automatic check or is
  explicitly marked "by eye" with a reason. Agent instruction files point to the checks;
  they do not restate them.
