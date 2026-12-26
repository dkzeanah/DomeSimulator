"""Mark It Out: laying the jacket's pieces out on the cloth with lengths, not angles (web engine).

The owner's question of 2026-12-23: what is the most accurate way to lay the jacket's pieces out
on the cloth -- angles, or a tape -- and how is the layout checked before it is cut, when the tape
does not seem to line up on cloth that may be warped or stretched from being wet.

The pieces are :mod:`dome_cover.jacket_cut72`'s bare-frame cut inside the 72 in roll, the spare
roll shared out evenly as the margin at each end of every piece (the owner's choice, the same day).
The method and every number are :mod:`dome_cover.marking`'s: a degree's error at the long edge,
two measuring sticks, sections measured from the roll's start, each piece marked from its middle
triangle outward where two arcs cross, the middle ring's bottom that is not a straight line, cap
A's short lap (the number that does not help), the check diagonals and what a corner from the wrong
crossing does to one, the frame measured before the sheets are trusted, tabs, the cut, and the
first piece as the pattern for the rest.

The pictures are ``sketch_claude/static/stage_markout.js`` on :func:`web_stage`'s data.

    py -3.12 -m film stills cabin_mark_out
    py -3.12 -m film make cabin_mark_out
"""
from __future__ import annotations

import numpy as np

from dome_cover import jacket as jk
from dome_cover import marking as mk

from . import cabin_world as cw
from . import nested_frame as nf
from .lessons import Chapter, Lesson

F = mk.facts()
M = cw.landmarks()
V, FACES, EDGES, _W = nf.dome()
R = float(np.linalg.norm(V[0]))
t = {k.split(".", 1)[1]: v for k, v in mk.token_values().items()}
t["n_rest"] = str(F["n_mid"] - 1)


def ch(number, slug, title, promise, narration, equations=(), motion=None, overlay=None):
    return Chapter(slug, f"{number:02}", title, promise, (narration,), tuple(equations),
                   max(8, len(narration.split()) / 2.5 + 1.5), (0.35, -0.9, 0.32), slug, overlay,
                   motion=motion)


def mv(does, camera, also=(), actor="builder", **more):
    return {"actor": actor, "does": does, "also": list(also), "camera": camera, **more}


CHAPTERS = (
    ch(1, "degree", "A degree is an inch and a quarter", f"{t['deg']} inches at the end of a {t['long']}-inch edge.",
       f"Lay a {t['long']}-inch edge off by one degree, and its far end lands {t['deg']} inches from where it belongs. "
       "That is about as close as a protractor reads on cloth, and it is more than the hem meant to hide it. "
       "So these pieces are marked with lengths, never angles. Every triangle is fixed by its three edges. "
       "Swing two lengths from two marks, and where the arcs cross is the corner: nothing to read, "
       "and no error that grows with distance.",
       motion=mv("measure", "push", ("swing",))),
    ch(2, "inputs", "What is given, and who decided it", "The roll, the edges, the lap, the tolerance.",
       f"Before a single mark, what this method takes as given. The roll: {t['roll_w']} inches wide and {t['roll_yd']} yards long, "
       f"the owner's. The edges: {t['long']} and {t['short']} inches, the solver's frame, bare, nothing sewn on. "
       f"The lap: {t['lap']} inches on every downhill edge, the owner's, over a {t['hem']}-inch hem, which is standard. "
       f"And two tolerances that are ours, not measured: within {t['good']} of an inch is good, and within {t['ok']} "
       f"is acceptable, because the {t['hem']}-inch hem takes it up.",
       (f"Roll: {t['roll_w']} in x {t['roll_yd']} yd                     OWNER",
        f"Edges: {t['long']} / {t['short']} in, bare frame            SOLVER",
        f"Lap: {t['lap']} in downhill; hem {t['hem']} in        OWNER / STANDARD",
        f"Good: within {t['good']} in; acceptable: {t['ok']} in     ASSUMPTION",
        f"One degree off at {t['long']} in: {t['deg']} in          COMPUTED"),
       mv("walk", "track"), "math"),
    ch(3, "dry", "Dry, flat, and not drum-tight", "Mark it the way you will cut it.",
       "The tape seemed not to line up, and wet cloth is the first suspect. Cotton duck changes size as it wets and dries, "
       "and that change is not measured here, so do not guess it: let the cloth dry right through, "
       "and mark it dry, the same day you cut it. Lay it flat. Pin the edges with an even, light pull, never drum-tight, "
       "because cloth stretched one way comes up short the other. Then leave it alone. "
       "Cloth pulled again halfway through is different cloth.",
       motion=mv("hammer", "dolly", ("drive",))),
    ch(4, "sticks", "Two sticks, not one tape", f"{t['long_t']} and {t['short_t']} inches.",
       f"Make two measuring sticks: straight strips of wood with a nail hole near each end, one at exactly {t['long_t']} inches "
       f"between the holes, one at {t['short_t']}. Check each against the tape once, carefully, and from then on the stick is the measure. "
       "A stick does not sag, does not stretch, and has no hook to slide. When you do use the tape, read it from the ten-inch mark, "
       "not the hook, and take ten off. Every edge of this jacket is one stick or the other.",
       motion=mv("saw", "push", ("tape",))),
    ch(5, "sections", "Seven sections, the whole roll", f"{t['margin']} inches at each end of every piece.",
       f"Down the roll, each piece gets a section of its own. The pieces take what they take, and the rest of the "
       f"{t['roll_l']} inches is shared out evenly: {t['margin_t']} inches at each end of every piece, so the {t['pieces']} sections "
       "use all of it and the spare sits right where a mistake would need it. Mark every section line square across the roll, "
       "measured from the start of the roll each time, never from the last line, so one error cannot carry down the whole roll.",
       motion=mv("measure", "track", ("tape", "drop_in"))),
    ch(6, "first_edge", "Two points from the sheet", "Every other corner from them.",
       "In each piece, only two points come from the sheet's coordinates: the two ends of the middle triangle's outside edge. "
       f"On a middle ring piece that is the top edge, {t['long']} inches. Measure each one along the section from its own line "
       "and up from the roll's edge, mark it, and lay the long stick across both marks. If the stick will not reach both, "
       "one mark is wrong: find it now. Everything else hangs from this edge, and it is the middle one so that errors spread "
       "both ways instead of piling up at one end.",
       motion=mv("measure", "push", ("tape",))),
    ch(7, "swing", "Where two arcs cross", "Centre first, then out.",
       "Pin the long stick at one end of that edge and swing an arc. Pin it at the other end and swing again. "
       f"Where the arcs cross is the bottom of the middle triangle: {t['long']} on all three sides. Now the short stick: "
       f"from that point and from one top corner, two arcs of {t['short_t']} give a bottom corner, and the same from the other side "
       "gives the last. Two arcs always cross twice. Take the crossing away from the triangle you already have; "
       "the other one folds the new triangle back over it.",
       motion=mv("measure", "orbit", ("swing",))),
    ch(8, "bottom", "The bottom is not a straight line", f"{t['bend']} inches off it.",
       f"Here is one place the tape seems not to line up. A middle ring piece's bottom edge is two {t['short']}-inch edges, "
       f"and they meet at an angle. Run a tape from one bottom corner to the other and it reads {t['mid_span_t']}, not "
       f"{t['mid_twice']}, and the middle corner stands {t['bend']} inches out from the tape. Draw that bottom as one straight line "
       "and nothing closes. Draw it as two edges, from the arcs, and every piece will.",
       motion=mv("point", "pan", ("tape", "glow"))),
    ch(9, "cap", "The cap pieces, the same way", "The hub in the middle.",
       "The cap pieces are fans: triangles round the hub that sits under the dome's top. The same rule marks them. "
       f"The middle triangle's outside edge first, {t['long']} inches, from the sheet. The hub where two short arcs cross. "
       "Then each rim point: one short arc from the hub, one long arc from the corner beside it. "
       "Cap piece B is the same, with two triangles.",
       motion=mv("measure", "crane", ("swing",))),
    ch(10, "short_lap", "The number that does not help", f"Cap A's lap: {t['cap_lap']} inches, not {t['lap']}.",
       f"One number does not help. Inside a {t['roll_w']}-inch roll, with nothing sewn on, cap piece A cannot carry the full lap. "
       f"Its downhill tab is {t['cap_tab_low']} inches, a lap of {t['cap_lap']}, against {t['lap']} on every other piece. "
       "So along A's edges the cap laps the middle ring short. The owner chose to cut it that way rather than sew on a strip. "
       "It is marked on the sheet in red, and it is the first place to look after a storm.",
       motion=mv("point", "pull", ("glow",))),
    ch(11, "check", "Check before the knife", f"{t['mid_diag_t']}, {t['mid_diag_t']}, {t['mid_span_t']}.",
       "Now certify it. Every strut line first, each one against its stick. Then the check diagonals, corner to corner across "
       f"the piece, the lines nobody draws: on a middle ring piece {t['mid_diag_t']} twice and {t['mid_span_t']}; on cap A "
       f"{t['cap_diag_t']} twice and {t['cap_span_t']}; on cap B {t['capb_diag_t']}. Within {t['good']} of an inch is good, "
       f"{t['ok']} is acceptable. Take a corner from the wrong crossing and its check reads {t['wrong_t']} instead of "
       f"{t['mid_diag_t']}. A check off by a little means the cloth crept or small errors added up: re-swing the corners it runs to. "
       "The two sides are mirror images, so their checks must match each other too.",
       motion=mv("measure", "dolly", ("tape", "glow"))),
    ch(12, "frame", "Measure the frame you built", "Cut to the frame, not the drawing.",
       f"The sheets are drawn for the solver's frame: {t['long']} and {t['short']} inches, hub to hub. The frame on the hill "
       "was built by hand. Run the tape hub to hub along a few of its struts, long and short. If they read the same as the sticks, "
       "the sheets stand. If they do not, make the sticks to the frame and swing the same arcs, "
       "and take the checks from the frame's own numbers, not these.",
       motion=mv("measure", "orbit", ("tape",))),
    ch(13, "cut", "Tabs, then the cut, then a pattern", f"One piece marks the next {t['n_rest']}.",
       f"Only now the cut line. Stand every edge out by its tab: {t['hem']} inch on a hem, {t['tab_low']} on a downhill edge "
       "where the lap goes, measured square off the strut line at two points along it, then joined. Over the folds the cloth "
       f"is never cut. Cut on the outer line. Then the first middle ring piece, checked and cut, is the pattern for the other "
       f"{t['n_rest']}: weight it down on the next section, trace round it, and check the copy the same way.",
       motion=mv("lift", "track", ("drop_in",))),
    ch(14, "challenge", "Beat it", "Please do.",
       "Housing is death by a thousand cuts, over ten thousand days. "
       f"This jacket is {t['pieces']} cuts on one roll, and every one is checked before the knife touches the cloth. "
       "Bare minimums: two sticks, a tape and a pencil, and every part doing two jobs. The sticks are the measure and the check. "
       "The spare at each end is cutting room and patch stock. The first piece is a piece and the pattern. "
       "If you can mark it faster and truer, show us. Please do.",
       motion=mv("cheer", "crane", ("glow",))),
)


# ----------------------------------------------------------------------
# The web stage
# ----------------------------------------------------------------------

def _v(a) -> list:
    return [round(float(x), 5) for x in a]


def _in(a) -> list:
    return [round(float(x) * nf.IN, 5) for x in a]


def _piece(p: dict) -> dict:
    """One piece for the stage, in metres local to its section: x along the roll from the section's
    line, y up from the roll's lower edge."""
    x0 = p["sec_x0"]
    loc = lambda q: _in([q[0] - x0, q[1]])
    return {"name": p["name"], "net": [loc(q) for q in p["net"]], "cut": [loc(q) for q in p["cut"]],
            "folds": [[loc(a), loc(b)] for a, b in p["folds"]], "tab": p["tab"], "short": p["short"],
            "secLen": p["sec_len"] * nf.IN, "x0": p["margin"] * nf.IN,
            "checks": [[i, j, round(L, 2), jk.tape(L)] for i, j, L in p["checks"]],
            "first": list(p["steps"]["first"]),
            "then": [[k, [[a, r * nf.IN] for a, r in arcs]] for k, arcs in p["steps"]["then"]],
            "wrong": [[i, j, round(L, 2), round(w, 2), jk.tape(w)] for i, j, L, w in p["wrong"]],
            "wrongAt": loc(p["wrong_at"]),
            "bends": [[i, j, k, round(s, 2)] for i, j, k, s in p["bends"]]}


def tiers() -> dict:
    """The solver's faces in the jacket's sections by height: the five round the apex, the fifteen of
    the middle ring, the twenty of the bottom (the bands :mod:`dome_cover.jacket` cuts)."""
    apex = int(np.argmax(V[:, 2]))
    crown = [i for i, f in enumerate(FACES) if apex in f]
    low = min(float(V[k][2]) for k in range(len(V)))
    skirt = [i for i, f in enumerate(FACES) if min(V[k][2] for k in f) < low + 1e-6]
    middle = [i for i in range(len(FACES)) if i not in crown and i not in skirt]
    assert (len(crown), len(middle), len(skirt)) == (5, 15, 20), (len(crown), len(middle), len(skirt))
    return {"crown": crown, "middle": middle, "skirt": skirt}


def web_stage() -> dict:
    vw = V + M.dome_centre
    edges = [tuple(map(int, e)) for e in EDGES]
    return {
        "module": "/static/stage_markout.js",
        "lm": {k: (_v(v) if hasattr(v, "__len__") else float(v)) for k, v in vars(M).items()},
        "dome": {"verts": [_v(p) for p in vw], "edges": [list(e) for e in edges],
                 "faces": [list(map(int, f)) for f in FACES], "radius": R, "axial": [0.0] * len(edges), "base": []},
        "door": {"faces": [], "gone": []},
        "tiers": tiers(), "bottom": [],
        "IN": nf.IN,
        "rollW": F["roll_w"] * nf.IN, "rollL": F["roll_l"] * nf.IN,
        "long": F["long"] * nf.IN, "short": F["short"] * nf.IN, "degIn": F["deg_in"] * nf.IN,
        "mid": _piece(F["mid"]), "capA": _piece(F["cap_a"]), "capB": _piece(F["cap_b"]),
        "sections": [{"name": n, "x0": x0 * nf.IN, "len": L * nf.IN, "count": c, "section": s} for n, x0, L, _, c, s in F["sections"]],
        "roll": [{"section": q["section"], "cut": [_in(p) for p in q["cut"]], "net": [_in(p) for p in q["net"]]} for q in F["pieces"]],
        "labels": {
            "degree": [f"1 DEGREE OFF: {t['deg']} IN", f"AT THE END OF {t['long']} IN", "LENGTHS, NOT ANGLES"],
            "inputs": [f"ROLL {t['roll_w']} IN x {t['roll_yd']} YD"],
            "dry": ["DRY RIGHT THROUGH", "EVEN, LIGHT PULL", "NOT DRUM-TIGHT"],
            "sticks": [f"LONG STICK: {t['long_t']} IN", f"SHORT STICK: {t['short_t']} IN", "READ FROM 10, TAKE 10 OFF"],
            "sections": [f"{t['pieces']} SECTIONS, {t['used']} IN", f"{t['margin']} IN EACH END", "MEASURE FROM THE ROLL'S START"],
            "first_edge": ["2 POINTS FROM THE SHEET", f"THE STICK: {t['long_t']} IN"],
            "swing": [f"{t['long']} x 3", f"{t['short_t']} ARCS", "THE OTHER CROSSING: WRONG"],
            "bottom": [f"TAPE: {t['mid_span_t']} IN", f"NOT {t['mid_twice']}", f"{t['bend']} IN OFF THE LINE"],
            "cap": ["THE MIDDLE TRIANGLE FIRST", "THE HUB, THEN THE RIM"],
            "short_lap": [f"CAP A LAP: {t['cap_lap']} IN", f"EVERY OTHER: {t['lap']} IN"],
            "check": [f"WITHIN {t['good']} IN: GOOD", f"WITHIN {t['ok']} IN: ACCEPTABLE", f"WRONG CROSSING: {t['wrong_t']}"],
            "frame": [f"SHEET: {t['long']} / {t['short']} IN", "YOUR FRAME: MEASURE IT"],
            "cut": [f"TAB {t['hem']} IN HEM", f"TAB {t['tab_low']} IN DOWNHILL", f"PATTERN FOR {t['n_rest']} MORE"],
            "challenge": [f"{t['pieces']} CUTS", "ONE ROLL", "BEAT IT"],
        },
    }


def web_equations() -> dict[str, list[str]]:
    return {c.slug: list(c.equations) for c in CHAPTERS if c.equations}


SHEET_TITLES = {"inputs": "WHAT IS GIVEN"}

BANNED = ("figure of speech", "rhetorical", "just an expression", "manner of speaking")
#: Words that would ask the charter for a process this film does not show (film_charter.json, process).
NOT_SAID = (" band", " strap", " rain", " slices", " spray", " drive", " chainsaw", " smoke", " flue", " duct", " hoist")


def validate_cabin_mark_out() -> None:
    mk.validate_marking()
    slugs = [c.slug for c in CHAPTERS]
    assert len(set(slugs)) == len(slugs) == 14
    assert [c.number for c in CHAPTERS] == [f"{i:02}" for i in range(1, 15)]
    for c in CHAPTERS:
        text = " ".join(c.narration).lower()
        assert not any(b in text for b in BANNED), c.slug
        assert not any(w in f" {text}" for w in NOT_SAID), (c.slug, [w for w in NOT_SAID if w in f" {text}"])
        for word in (" he ", " his ", " him ", " she ", " her "):
            assert word not in f" {text} ", (c.slug, word)
        assert c.motion and c.motion.get("does") and c.motion.get("camera"), c.slug
        for line in c.equations:
            assert len(line) <= 66, (c.slug, line)
    stage = web_stage()
    assert set(stage["labels"]) <= set(slugs)
    for key in ("mid", "capA", "capB"):
        p = stage[key]
        assert len(p["then"]) == len(p["net"]) - 2 and p["checks"], key
        assert max(x for x, _ in p["cut"]) <= p["secLen"] + 1e-6 and min(x for x, _ in p["cut"]) >= -1e-6, key
        assert max(y for _, y in p["cut"]) <= stage["rollW"] + 1e-6, key
    assert stage["capA"]["short"] and not stage["mid"]["short"]
    assert abs(sum(s["len"] for s in stage["sections"]) - stage["rollL"]) < 1e-6
    print(f"cabin_mark_out OK: {len(CHAPTERS)} chapters; 1 deg = {t['deg']} in; checks {t['mid_diag']} / {t['mid_span']}")


def report() -> str:
    return "\n".join(f"{c.number} {c.slug:10s} {c.motion['does']:8s} {c.motion['camera']:6s} "
                     f"{'+'.join(c.motion['also']):14s} {c.title}" for c in CHAPTERS)


CABIN_MARK_OUT_LESSON = Lesson(
    key="cabin_mark_out", brand="DOMESIM",
    title="Mark It Out: Lengths, Not Angles, for the Dome's Cloth Jacket",
    chapters=CHAPTERS, selftest=validate_cabin_mark_out, report=report,
    snapshot_prefix="cabin_mark_out", ground="off", engine="web",
    audio_bed="beds/cabin-explained", audio_bed_gain=0.12,
)


if __name__ == "__main__":
    validate_cabin_mark_out()
    print(report())
