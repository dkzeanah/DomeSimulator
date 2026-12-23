# Wedge Builder (`wedge_builder`)

One buyer's wedge dome, solved at their size and log and written out as a PDF cut list: saw
setups, cut families, the log plan, jigs, seams and the infill takeoff. It runs the live
raw-wedge solver, and its declared allowances are on a page of their own.

```bash
py -3.12 -m wedge_builder --diameter-ft 19.4 --log-in 10 --log-ft 16
py -3.12 -m wedge_builder.selftest
```

Without `--out`, the PDF goes to a new numbered folder in `deliverables/`.

| File | What it does |
|---|---|
| `design.py` | `solve(Request(...))`: the solver at the buyer's dimensions |
| `pdf.py` | `build(design, path)`: every page of the cut list |

zeanahlab.com sells it: `website/functions/_lib/cutlists.ts` queues a buyer's request, and
`website/scripts/render_cutlists.py` renders the queue with this package.
