<div align="center">

# DomeSim

**Design, price, fabricate and teach geodesic domes and zomes, with every number computed from the geometry.**

[![License: PolyForm Noncommercial](https://img.shields.io/badge/license-PolyForm%20Noncommercial%201.0-blue)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776ab)](https://www.python.org/downloads/)
[![Checks](https://github.com/dkzeanah/DomeSimulator/actions/workflows/checks.yml/badge.svg)](https://github.com/dkzeanah/DomeSimulator/actions/workflows/checks.yml)
[![Demo videos](https://img.shields.io/badge/demos-YouTube-red)](https://youtube.com/playlist?list=PLWuR_A0_g37I)

<img src="assets/images/readme/raw-wedge-dome.jpg" alt="The raw-wedge 2V dome on its half-trunk foundation, with the alternating dome and the wedge zome behind it, in DomeSim's 3-D world" width="860">

</div>

DomeSim is a complete toolkit for geodesic structures built from **raw timber**. It solves
the geometry, cuts the parts, prices the materials, models the build in 3-D and produces the
plans, books and narrated videos that explain it. Every one of these outputs reads its
numbers from the same solvers, so a strut length in a cut list, a film and a PDF can never
disagree.

Its flagship is the **raw-wedge 2V dome**: forty triangular panels framed from logs split
into eight 45° wedges. The members are used bark-out as they come off the log, with only
square crosscuts and no mitres. The solver handles the pinwheel joints, the dihedral angles,
the seam keys and the jigs.

## What's inside

| | |
|---|---|
| **Geometry solvers** | 2V–4V icosahedral domes, the raw-wedge physical solver (pinwheel joints, seam keys, four wedge orientations, mixed in/out panels), zomes, hubless struts, foundations |
| **Dome Sketch** | A browser-based design program: pick a dome, change its size, door, windows and skin, and get cut cards drawn to scale, build steps, nesting sheets and a cost sheet. Exports DXF, CSV, OBJ, STL and glTF |
| **Steel domes** | All-steel geodesic wood stoves and water tanks, with plate nesting and weld lengths |
| **3-D world** | The foundation, dome and zome with their jigs and covers on one hilltop. Walk around, cut, move and add pieces; every edit is kept as a replayable log |
| **Costing** | Quantities counted from the solved model; prices kept in labelled, editable estimate tables |
| **Film engine** | Narrated teaching videos rendered entirely from code: camera, captions, synthesized voice and music, a landscape cut and a phone cut, and a release folder |
| **Books** | Manuscripts, figures and print-ready PDFs whose numbers come from the same functions |
| **Website** | The project site (React + Cloudflare), with its figures exported from the Python models |

<img src="assets/images/readme/world-overview.jpg" alt="DomeSim's 3-D world: the foundation, the raw-wedge dome, the alternating dome, the zome, their jigs and the cloth-cover cutting pattern" width="100%">

## Quick start

**Requirements:** Python 3.12 (3.10–3.13 work), [ffmpeg](https://ffmpeg.org/) on your PATH
for video, and Node 20+ only if you work on the website. DomeSim is developed on Windows. The
solvers and exports are plain Python and should run anywhere, but the desktop tools are only
tested on Windows.

```bash
git clone https://github.com/dkzeanah/DomeSimulator.git
cd DomeSimulator
py -3.12 -m pip install -r requirements.txt     # python3.12 -m pip ... on macOS / Linux
py -3.12 launcher.py                            # one window that opens every tool
```

Run the checks to confirm everything installed:

```bash
py -3.12 -m pytest
```

## Common tasks

| I want to… | Run |
|---|---|
| Open every tool from one window | `py -3.12 launcher.py` |
| Explore the raw-wedge dome in 3-D | `py -3.12 geodesic_raw_wedge_dome_dihedral.py` |
| Check the wedge geometry | `py -3.12 geodesic_raw_wedge_dome_dihedral.py --validate` |
| Write a fabrication package (BOM, cut schedule, jig drawings) | `py -3.12 geodesic_raw_wedge_dome_dihedral.py --fabrication` |
| Design a dome in the browser | `py -3.12 -m sketch_claude serve` → http://127.0.0.1:8767 |
| Export a design's cutting files | `py -3.12 -m sketch_claude export --preset wedge` |
| Walk the foundation, dome and zome | `py -3.12 -m world3d` |
| See which films can be made | `py -3.12 -m film list` |
| Render one still per chapter of a film | `py -3.12 -m film stills <film>` |
| Make a film (both cuts, captions, release, teaser) | `py -3.12 -m film make <film>` |
| Find any output the project has made | `py -3.12 -m medialib find <words>` |
| Run the website locally | `cd website && npm install && npm run dev` |

Everything you make lands in `deliverables/`, in its own numbered folder. Nothing is ever
overwritten: a second render becomes `-v2`.

## How it fits together

```
geometry solvers ──► costing ──► Dome Sketch (cut cards, plans, exports)
        │                 │
        ├──► 3-D world    ├──► books (figures, PDFs)
        │                 │
        └──► film engine ◄┘──► website (numbers exported from the same models)
```

| Folder / file | What it is |
|---|---|
| `geodesic_raw_wedge_dome_dihedral.py` | The raw-wedge physical solver and its interactive 3-D world |
| `two_v_demo/` | The 2V geometry, costing and the film engine (lessons, audio, captions, releases) |
| `sketch_claude/` | Dome Sketch: the design program, its dome kinds, exports, plan sets and the web renderer |
| `infill/` | The stock and timber ledger, foundations and wedge-building methodology |
| `world3d/` | The editable 3-D world and the cloth-cover study |
| `wedge_zome/`, `wedge_builder/` | Zome geometry and the wedge design builder |
| `wedge_book/`, `books/` | Book manuscripts, figures and print layouts |
| `website/` | The project website (Vite + React + Cloudflare) |
| `launcher.py` | The desktop launcher for every tool |
| `deliverables/` | Every output, numbered in the order it was made |
| `docs/` | Guides and references: start at [docs/README.md](docs/README.md) |

## Principles

- **Computed, never claimed.** Every figure traces back to a function. Values that cannot
  be derived, such as prices and labour rates, sit in labelled tables that say whether they
  are measured or estimated, and why.
- **Unflattering numbers are shown.** Where the arithmetic doesn't help the case, it is
  printed anyway.
- **One source per fact.** If two outputs state the same number, they call the same function.
- **Nothing is overwritten.** Outputs are append-only and numbered.
- **Reproducible.** [`RENDER_COMMANDS.txt`](RENDER_COMMANDS.txt) holds the one command that
  remakes each video, with no AI and no guesswork.

## Documentation

- [User guide](docs/user-guide.md): the full tour of every tool, its controls and its options
- [Documentation index](docs/README.md): every guide in one list
- [Gallery](docs/gallery.md): what the tools draw, and the command for each picture
- [Wedge-building methodology](docs/wedge-building-methodology.md): the core timber arithmetic
- [Build specification](docs/project-overview-spec.md): how the whole system is put together
- [Refactoring roadmap](docs/refactoring.md): what is being improved next
- [Website setup](website/SETUP.md): putting the site online

## Why

> **Every house is an argument about what a person is worth.** … A 2V dome is forty
> triangles and two lengths of wood. Thirty short. Thirty-five long. Cut them once, cut them
> true, and those same two numbers raise a shelter on a mountainside, on a lot outside Tulsa,
> on a field three weeks after the water went down. The geometry does not check your credit.
> … We will not tell you it beats everything. We will show you the numbers and let you disagree.

Read the full creed at the top of the [user guide](docs/user-guide.md#the-round-house-creed).

## Installing in detail

[SETUP.md](SETUP.md) covers Python, ffmpeg, the optional Local Voice Studio and platform notes.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to set
up, run the checks and keep to the project's rules.

## License

DomeSim is released under the [PolyForm Noncommercial License 1.0.0](LICENSE). You may use,
study, modify and share it for any **noncommercial** purpose: personal projects, research,
teaching, charities and public institutions. Commercial use, including selling designs, plans
or the software itself, needs a separate license. Ask through the repository's
[issues](https://github.com/dkzeanah/DomeSimulator/issues).
