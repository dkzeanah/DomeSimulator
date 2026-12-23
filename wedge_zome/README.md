# The wedge zome (`wedge_zome`)

A zome framed from split-log wedges: its geometry, its cut list and fabrication package, and
a 3-D world to walk around it, pull it apart and measure any stick.

```bash
py -3.12 -m wedge_zome.app                                  # the 3-D world (F1 lists controls)
py -3.12 -m wedge_zome.app --still out.png --view front     # one picture, no window
py -3.12 -m wedge_zome.app --fabrication                    # the cutting how-to package
py -3.12 -m wedge_zome.app --validate
```

| File | What it does |
|---|---|
| `geometry.py` | The zome itself: rows, sticks, sections and end cuts |
| `fabrication.py` | The cut list and the how-to package |
| `cover.py` | The skin |
| `app.py` | The 3-D world, using the wedge dome's renderer and shaders |

Dome Sketch draws the same zome as its `zome` kind.
