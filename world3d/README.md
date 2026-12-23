# The 3-D world (`world3d`)

One 3-D world holding the foundation, the wedge dome and the wedge zome, with their jigs and
skins, each built by its own solver. You can walk around, pick any piece and read its sizes
and cuts, add or cut pieces, and save your edits. Edits are stored as a log of operations that
is replayed on top of the solved structures, so a change to a solver flows through.

```bash
py -3.12 -m world3d                                    # the window (F1 lists every control)
py -3.12 -m world3d --still out.png --view dome        # one picture, no window
py -3.12 -m world3d --view cover                       # the removable cloth cover (see COVER.md)
py -3.12 -m world3d --selftest
```

Views: `overview`, `foundation`, `dome`, `zome`, `foundation_jig`, `dome_jig`, `zome_jig`,
`alt_dome`, `cover`.

| File | What it does |
|---|---|
| `structures.py` | Builds every structure from its solver, and the layers you can show or hide |
| `pieces.py` | A piece: its solid, section, edge lengths, end cuts and board feet |
| `document.py` | The edit log: add, move, cut and delete, replayed on load |
| `app.py`, `window.py` | Stills and the interactive window |
| `cover*.py`, `COVER.md` | The cloth cover: faces covered, seams, hem, and roll layout |
| `cinema*.py`, `sketch_gpt.py` | The cinematic director: scouting shots and camera moves over this world |

To add a new structure, add it here rather than in a separate window.
