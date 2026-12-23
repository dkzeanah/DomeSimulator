# Dome Sketch (`sketch_claude`)

The dome design program: pick a kind of dome, change its size and options, and it draws the
building, its cut cards and build steps, its plan set, and the files a shop needs. It is also
the browser engine the newer films are rendered in.

```bash
py -3.12 -m sketch_claude serve                   # the app, at http://127.0.0.1:8767
py -3.12 -m sketch_claude export --preset 2v      # DXF, CSV, OBJ/STL/glTF into a new deliverables folder
py -3.12 -m sketch_claude plans                   # a plan-set PDF
py -3.12 -m sketch_claude selftest
```

| Kind | What it builds |
|---|---|
| `wedge` | The wedge dome, framed from split-log wedges (the flagship) |
| `zome` | The wedge zome |
| `panel` | A framed-panel dome (the method from `two_v_demo.panel_method`) |
| `stove`, `tank` | A steel dome wood stove and water tank, cut from plate (`metal.py`) |

## Where things are

| File | What it does |
|---|---|
| `kinds.py` | Every kind, its options form, its cut cards and build steps; `validate_kinds()` checks every preset |
| `wedge_kind.py`, `metal.py`, `model.py` | The builders for the wedge and zome, the steel kinds, and the framed-panel dome |
| `exports.py` | DXF, cut-list and materials CSV, OBJ/STL/glTF, all from the scene the page draws |
| `costing.py` | Materials and cost; the plan set's price sheet reads the same numbers |
| `plans.py`, `draw.py`, `render.py` | The plan-set PDF and its hand-drafted drawings |
| `server.py`, `static/` | The local web app (three.js) |
| `web_catalogue.py` | The online copy on zeanahlab.com, where visitors who have not bought it get trial copies |
| `lesson_web.py`, `episode_server.py`, `storytime_render.py` | The web film engine |

Figures that cannot be computed (stock sizes, door size, screw counts) are in
`model.DECLARED`, each with its reason.
