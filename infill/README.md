# Triangle infill (`infill`)

How to fill or cover the wedge dome's triangles, piece by piece: with wedges, slices, boards,
sheet goods, metal or film. It also holds the core arithmetic of the wedge method: how much
stock a dome takes.

```bash
py -3.12 -m infill               # the 3-D cutting tool
py -3.12 -m infill --selftest    # geometry, every pattern, every recipe
```

| File | What it does |
|---|---|
| `methodology.py` | The stock ledger: nominal edges against physical cuts against uncut blanks, paired one-face infill and usable-trunk equivalents. Books and films read their figures from here. Read `docs/wedge-building-methodology.md` before extending it |
| `frame.py`, `section.py`, `geom2d.py` | The triangle's frame and the opening an infill must fill |
| `patterns.py`, `recipes.py` | The ways to fill an opening, and full recipes built from them |
| `stock.py`, `rounds.py`, `sawview.py` | Logs and rounds, and how they are sawn |
| `base.py`, `solids.py` | The foundation and the solid pieces |
| `export.py`, `render.py`, `app3d.py`, `studio.py` | Exports, pictures and the tools' windows |

The planning assumptions (usable trunk length, blank length, opening inset) are in
`methodology.EXTERNAL_CONSTANTS`, each marked as an assumption with its reason.
