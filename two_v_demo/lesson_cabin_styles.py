"""The 40-hour cabin, styled twelve ways: the Dome Creator's finishes on the
book's own dome, on the Cabin World's hilltop.

The cabin is the Creator's 2V dome at the solver's radius
(:mod:`two_v_demo.cabin_styles`); each chapter dresses it in the skin, colours
and foundation of one of the Creator's twelve designs and draws it with the
Creator's own meshes and shader (:mod:`two_v_demo.creator_bridge`), in place
of the deck and the solver's dome. Every price on screen is the Creator's
declared unit price multiplied by a quantity its model measured.

The book's plates for the styling chapters are taken from this lesson; it is a
short narrated film in its own right.

The film is made on the web engine (``sketch_claude/static/stage_styles.js`` on
:func:`web_stage`'s data): every chapter builds its cabin in the Creator's own
construction order (motion.js ``assemble``), the builder working at each step, the
camera moving. The moderngl painters above stay for the book's plates.

    py -3.12 -m film stills cabin_styles
    py -3.12 -m film make cabin_styles
"""

from __future__ import annotations

import math

import numpy as np

from . import cabin_stage
from . import cabin_styles as cs
from . import cabin_world as cw
from . import creator_bridge as creator
from . import shots
from .lessons import Chapter, Lesson
from .render_kit import TriangleBatch, WorldLabel

WHITE = (240, 236, 226)
AMBER = (255, 205, 130)
GREEN = (111, 235, 155)

F = cs.facts()
STYLES = [r["label"] for r in F["styles"]]
SLUGS = {name: "s_" + "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_")[:24]
         for name in STYLES}


def _label(app, point, text: str, colour=WHITE) -> None:
    app.world_labels.append(WorldLabel(np.asarray(point, dtype=np.float32), text, colour))


def _cabin(app, cfg: dict, name: str) -> None:
    cw.paint(app, hide=("deck", "dome", "builder"), subject=False)
    creator.draw(app, creator.build(cfg, name), offset=(0.0, 0.0, 0.0))


def _row(name: str) -> dict:
    return next(r for r in F["styles"] if r["label"] == name)


def p_bare(app, opaque, transparent, p):
    _cabin(app, cs.base_config(), "Bare cabin")
    b = F["base"]
    _label(app, (0.0, 0.0, F["radius_m"] + 1.2), f"THE CABIN, BARE: ${b['total']:,.0f}", AMBER)


def _style_painter(name: str):
    def paint(app, opaque, transparent, p):
        _cabin(app, cs.style_config(name), name)
        r = _row(name)
        top = F["radius_m"] + 1.2
        top = max(top, float(creator.build(cs.style_config(name), name).apex) + 1.0)
        _label(app, (0.0, 0.0, top + 0.5), name.upper(), AMBER)
        _label(app, (0.0, 0.0, top), f"${r['total']:,.0f}, {r['weight_kg'] * cs.LB:,.0f} lb, "
                                     f"{r['hours']:.0f} h", WHITE)
    paint.__name__ = "p_" + SLUGS[name]
    return paint


SCENES = {"bare": p_bare, **{SLUGS[n]: _style_painter(n) for n in STYLES}}


def _apex(slug: str) -> float:
    """How tall this chapter's building stands: a treehouse platform lifts it."""
    name = next((n for n, sl in SLUGS.items() if sl == slug), None)
    cfg = cs.style_config(name) if name else cs.base_config()
    return float(creator.build(cfg, name or "Bare cabin").apex)


def _moves() -> dict:
    out = {}
    keys = list(SCENES)
    for i, slug in enumerate(keys):
        apex = _apex(slug)
        target = np.array([0.0, 0.0, max(F["radius_m"] * 0.45, apex - F["radius_m"] * 0.75)])
        start = -120 + (i % 4) * 18
        shot = shots.orbit(target, 10.5 + max(0.0, apex - 2 * F["radius_m"]),
                           2.2 + 0.4 * (i % 3) + max(0.0, apex - 2 * F["radius_m"]) * 0.6, start, 28, 44)
        out[slug] = cabin_stage.clear_view(shot, cabin_stage.safe)
    return out


MOVES = _moves()
camera = shots.by_chapter(MOVES)


#: The camera's move for each style, in turn, so no two chapters in a row move alike.
_CAMERAS = ("orbit", "crane", "push", "track", "orbit", "pull", "pan")


def _motion(n: int) -> dict:
    """What moves: the cabin goes up in the Creator's construction order (the bare cabin from its pad,
    each style from its standing frame), and the builder does the step under way."""
    if n == 1:
        return {"actor": "builder", "does": "hammer", "also": ["assemble", "glow"], "camera": "crane"}
    return {"actor": "builder", "does": "lift", "also": ["assemble", "drop_in"],
            "camera": _CAMERAS[(n - 2) % len(_CAMERAS)]}


def _ch(n: int, slug: str, title: str, promise: str, narration: str, equations=()) -> Chapter:
    seconds = max(8.0, len(narration.split()) / 2.5 + 1.5)
    return Chapter(slug, f"{n:02d}", title, promise, (narration,), tuple(equations), seconds,
                   (0.35, -0.9, 0.32), slug, None, motion=_motion(n))


def _chapters() -> tuple[Chapter, ...]:
    b = F["base"]
    rows = [(1, "bare", "The cabin, bare", "The book's dome, in the Creator.",
             f"This is the forty-hour cabin's dome, built in the Dome Creator at its own size: two-frequency, "
             f"{F['diameter_ft']:.1f} feet across, {F['struts']} struts and {F['panels']} panels. Bare -- plywood "
             f"panels, cedar shakes and a gravel pad -- the Creator prices it at {b['total']:,.0f} dollars. Now "
             f"the same frame, dressed twelve ways.",
             [f"{F['struts']} struts, {F['panels']} panels, {F['surface_sqft']:.0f} sq ft of shell",
              f"bare: ${b['total']:,.0f}"])]
    for i, name in enumerate(STYLES, start=2):
        r = _row(name)
        skin = r["panel_name"].lower() + (" under " + " and ".join(x.lower() for x in r["layer_names"])
                                         if r["layer_names"] else "")
        rows.append((i, SLUGS[name], name, f"The cabin, dressed as the {name}.",
                     f"The {name}'s finish on the cabin's frame: {skin}, standing on "
                     f"{r['foundation_name'].lower()}. {r['total']:,.0f} dollars, {r['weight_kg'] * cs.LB:,.0f} pounds, "
                     f"and about {r['hours']:.0f} hours of work by the Creator's estimate.",
                     [f"panels ${r['panels']:,.0f}, cladding ${r['cladding']:,.0f}",
                      f"foundation ${r['foundation']:,.0f}, frame ${r['frame']:,.0f}",
                      f"total ${r['total']:,.0f}"]))
    return tuple(_ch(*row) for row in rows)


CHAPTERS = _chapters()


# ----------------------------------------------------------------------
# The web engine's stage: each chapter's Creator mesh and construction record
# ----------------------------------------------------------------------

def _style_of(slug: str) -> str | None:
    return next((n for n, sl in SLUGS.items() if sl == slug), None)


def _mesh(build) -> dict:
    """The Creator's mesh for the browser: positions, normals and colours (metres, z up, the pad's
    centre at the origin), its index lists, and the construction record as index counts."""
    v = np.asarray(build.mesh.vertices, dtype=np.float64)
    r = lambda a, d: [round(float(x), d) for x in a.ravel()]
    steps = []
    for e in build.events:
        label = str(e["label"])
        kind = ("pad" if any(w in label.lower() for w in ("site", "pad", "footing", "foundation", "slab", "pier", "platform"))
                else "strut" if "strut" in label.lower() else "panel")
        steps.append([int(e["opaque"]), int(e["transparent"]), kind, [round(float(x), 3) for x in e["pos"]],
                      round(float(e["hours"]), 2)])
    frame_done = max((i for i, st in enumerate(steps) if st[2] == "strut"), default=0)
    return {"pos": r(v[:, 0:3], 3), "nrm": r(v[:, 3:6], 2), "col": r(v[:, 6:9], 3),
            "opaque": [int(i) for i in build.mesh.opaque], "transparent": [int(i) for i in build.mesh.transparent],
            "steps": steps, "frameDone": frame_done, "apex": round(float(build.apex), 3),
            "radius": round(float(build.radius), 3)}


def web_stage() -> dict:
    """The film's stage data: the Cabin World's landmarks and pines, and each chapter's cabin."""
    import math as _m
    from . import cabin_stage as cst
    M = cw.landmarks()
    pines = sorted(cst.pines(), key=lambda t: _m.hypot(t[0], t[1]))[:46]
    b = F["base"]
    cabins, labels = {}, {}
    for ch in CHAPTERS:
        name = _style_of(ch.slug)
        cfg = cs.style_config(name) if name else cs.base_config()
        cabins[ch.slug] = _mesh(creator.build(cfg, name or "Bare cabin"))
        if name:
            r = _row(name)
            labels[ch.slug] = [name.upper(), f"${r['total']:,.0f}", f"{r['weight_kg'] * cs.LB:,.0f} LB",
                               f"{r['hours']:.0f} H"]
        else:
            labels[ch.slug] = ["THE CABIN, BARE", f"${b['total']:,.0f}", f"{F['struts']} STRUTS",
                               f"{F['panels']} PANELS"]
    lm = {k: ([round(float(x), 4) for x in v] if hasattr(v, "__len__") else float(v)) for k, v in vars(M).items()}
    return {"module": "/static/stage_styles.js", "lm": lm,
            "pines": [[round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[3]), 2)] for p in pines],
            "cabins": cabins, "labels": labels}


def web_equations() -> dict[str, list[str]]:
    return {c.slug: list(c.equations) for c in CHAPTERS if c.equations}


SHEET_TITLES = {"bare": "THE CREATOR'S PRICE", **{SLUGS[n]: n.upper() for n in STYLES}}


def validate_cabin_styles_film() -> None:
    cs.validate_cabin_styles()
    assert set(SCENES) == set(MOVES) == {c.slug for c in CHAPTERS}
    assert len({c.slug for c in CHAPTERS}) == len(CHAPTERS)
    for ch in CHAPTERS:
        for p in (0.0, 0.5, 1.0):
            eye, target, fov = MOVES[ch.slug](p)
            eye = np.asarray(eye, float)
            assert np.all(np.isfinite(eye)) and eye[2] > 0.3, ch.slug
            assert not cabin_stage.blocked(eye, target), (ch.slug, p)

    class App:
        def __init__(self):
            self.world_labels = []
            self.creator_draws = []

        def static_layer(self, key, builder, subject_points=None):
            assert len(builder().vertices) > 0, key
    for slug, painter in SCENES.items():
        app = App()
        painter(app, TriangleBatch(), TriangleBatch(), 0.5)
        assert app.world_labels and app.creator_draws, slug
    CABIN_STYLES_LESSON.validate()


CABIN_STYLES_LESSON = Lesson(
    key="cabin_styles", brand="DOMESIM", title="The 40 Hour Cabin, Styled Twelve Ways",
    chapters=CHAPTERS, scenes=SCENES, selftest=validate_cabin_styles_film,
    snapshot_prefix="cabin_styles", camera_fn=camera, ground="off",
    backdrop=cw.backdrop, light=cw.LIGHT, label_layout="declutter",
    audio_bed="beds/cabin-explained", audio_bed_gain=0.12, engine="web",
)

del math
