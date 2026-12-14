"""The Pumpkin Suit: the owner's cloth jacket for the wedge dome (web engine).

The owner's revision of 2026-12-14. On Arctic lookout, hours at a time outside the skin of the ship,
there was one way to stay warm: seven layers of cloth and, over all of them, one big waterproof
suit. The dome gets the same: the frame is the ship, insulation added over the years is the layers,
and the cotton duck, rolled with silicone, is the suit -- one removable jacket over everything.

The jacket is cut by :mod:`dome_cover.jacket` from the owner's one roll (72 in by 30 yd): the top 20
triangles always, the 5-triangle cap lapping over the 15-triangle middle ring, the middle ring
over the bottom 20 above a gutter; every piece connected triangles, sewn into sections. Four ways
to cut the roll are compared, the one that helps the owner's way least included. The coat is
rolled on (:func:`two_v_demo.skin_coat.jacket_plan`). The last film's hexagon door and separate
triangles are named and replaced on camera.

The pictures are ``sketch_claude/static/stage_jacket.js`` on :func:`web_stage`'s data.

    py -3.12 -m film stills cabin_pumpkin_suit
    py -3.12 -m film make cabin_pumpkin_suit
"""
from __future__ import annotations

import math

import numpy as np

from dome_cover import jacket as jk

from . import cabin_world as cw
from . import nested_frame as nf
from . import skin_coat as sk
from .lessons import Chapter, Lesson

D = jk.solve()
B, A, CC, DD = D["B"], D["A"], D["C"], D["D"]
CO = sk.jacket_plan()
M = cw.landmarks()
V, FACES, EDGES, _W = nf.dome()
R = float(np.linalg.norm(V[0]))
G = {k.split(".", 1)[1]: v for k, v in jk.token_values().items()}
g = G


def ch(number, slug, title, promise, narration, equations=(), motion=None, overlay=None):
    return Chapter(slug, f"{number:02}", title, promise, (narration,), tuple(equations),
                   max(8, len(narration.split()) / 2.5 + 1.5), (0.35, -0.9, 0.32), slug, overlay,
                   motion=motion)


def mv(does, camera, also=(), actor="builder", **more):
    return {"actor": actor, "does": does, "also": list(also), "camera": camera, **more}


CHAPTERS = (
    ch(1, "lookout", "Outside the skin of the ship", "Seven layers and one suit.",
       "The owner once sailed inside the Arctic Circle, and stood lookout: hours at a time, outside the skin of the ship. "
       "There was only one way to stay warm out there. Seven layers of cloth, and over all of them, one big waterproof suit. "
       "The pumpkin suit. The cloth did the warming: every layer holds a little more still air. "
       "But cloth only works dry. Let the wind into it and the warmth goes; let the sea into it and wet cloth is worse than none. "
       "So the outermost layer did one job. It kept the weather off the seven underneath.",
       motion=mv("vision", "push", ("rain", "drop_in"))),
    ch(2, "layers", "The dome wears the same", "Frame, layers, jacket.",
       "That is this dome. The frame is the ship. The insulation, added one layer at a time as it can be paid for, "
       "is the seven layers of cloth. And the cotton duck, rolled with silicone, is the pumpkin suit: "
       "one jacket over everything, that comes off whenever a layer goes on underneath, and goes back over the top.",
       motion=mv("point", "orbit", ("rise", "drop_in"))),
    ch(3, "changed", "What changed since the last film", "No loose triangles; no door in the top.",
       "The last film cut this roll into separate triangles, with a hexagon door left open. "
       "The owner has changed the plan, and the change matters. Separate triangles make a seam on every strut, "
       f"and that hexagon took three triangles of the middle ring. Now the top twenty triangles are covered, always, "
       "and the cloth is cut in big connected sections that fold over the struts, sewn into one jacket before it goes on.",
       motion=mv("point", "orbit", ("drop_in", "glow"))),
    ch(4, "width", "Why the cap cannot be one piece", f"{g['cap_w']} inches against {g['roll_w']}.",
       "The first wish was the cap, the top five triangles, as one piece of cloth. The roll says no. "
       f"Laid flat, the cap is {g['cap_w']} inches across at its narrowest, however it is turned, and the roll is {g['roll_w']}. "
       f"One width holds at most {g['cap_per']} cap triangles with a hem. So the cap is cut in {g['cap_pieces']} pieces "
       "and sewn into one, the way a sail is sewn from cloths narrower than the sail. It is still one cap.",
       (f"Cap laid flat: {g['cap_w']} in at its narrowest",
        f"Roll: {g['roll_w']} in wide",
        f"One width: at most {g['cap_per']} cap triangles",
        f"Cap: {g['cap_pieces']} pieces, sewn into one"),
       mv("measure", "push", ("drop_in", "glow")), "math"),
    ch(5, "sections", "Cap, ring and bottom", "Every edge points downhill.",
       f"So the jacket is three sections. The cap, in {g['cap_pieces']} pieces. The middle ring, {g['mid_pieces']} pieces "
       f"of {g['mid_per']} connected triangles each, sewn into one ring. And the bottom. "
       f"The cap laps {g['lap']} inches down over the middle ring, and the middle ring laps over the bottom, "
       "above a gutter at the zigzag. Every edge points downhill, like shingles: water would have to run uphill to get in.",
       motion=mv("point", "crane", ("drop_in", "glow"))),
    ch(6, "patterns", "Four ways to cut the roll", "What the rest of the roll does for the bottom.",
       "All four ways cover the top twenty. They differ in what the rest of the roll does for the bottom twenty. "
       f"A: a skirt all round, top down: {g['a_pieces']} pieces, {g['a_ft2']} square feet. "
       f"B: most of the bottom, fully: {g['b_pieces']} pieces, {g['b_ft2']} square feet, {g['b_bottom']} bottom triangles whole. "
       f"C: separate triangles taped together: {g['c_pieces']} pieces, {g['c_ft2']}. "
       f"D: connected top, the bottom cut as triangles: {g['d_pieces']} pieces, {g['d_ft2']}. "
       f"B is the jacket: the fewest pieces, joined by {g['seams']} seams, {g['seam_ft']} feet of stitching, "
       f"and {g['b_spare']} inches of roll to spare.",
       (f"A skirt all round      {g['a_pieces']:>2} pieces  {g['a_ft2']} sq ft",
        f"B most of the bottom   {g['b_pieces']:>2} pieces  {g['b_ft2']} sq ft",
        f"C taped triangles      {g['c_pieces']:>2} pieces  {g['c_ft2']} sq ft",
        f"D connected top        {g['d_pieces']:>2} pieces  {g['d_ft2']} sq ft",
        f"B: {g['seams']} seams, {g['seam_ft']} ft sewn, {g['b_spare']} in spare"),
       mv("carry", "push", ("drop_in",)), "math"),
    ch(7, "cost", "The number that does not help", "Big pieces waste corners.",
       "Here is the number that does not help the owner's way of cutting. "
       f"Pattern C, separate triangles, puts the most cloth on the dome: {g['c_ft2']} square feet against B's {g['b_ft2']}. "
       "Big connected pieces waste the triangles' corners at the end of every run; separate triangles waste nothing, "
       f"and pay for it in {g['c_pieces']} pieces and a seam on every strut. "
       f"To cover all forty the owner's way takes about {g['finish_yd']} more yards of the same duck, about {g['finish_usd']}, "
       f"and {g['finish_pieces']} pieces. A lap of {g['lap_lo']} inches instead of {g['lap']} buys one more bottom triangle.",
       (f"C covers {g['c_ft2']} sq ft; B {g['b_ft2']}",
        f"C costs {g['c_pieces']} pieces; B {g['b_pieces']}",
        f"All 40, the owner's way: {g['finish_yd']} more yd, about {g['finish_usd']}",
        f"Lap {g['lap_lo']} in: {g['b_lo_bottom']} bottom; {g['lap_hi']} in: {g['b_hi_bottom']}"),
       mv("think", "pull", ("glow",)), "math"),
    ch(8, "fit", "Bottom first, cap last", "Shingled, and it sheds.",
       "Putting it on goes bottom up. Hang the bottom runs, their top edge tucked up where the middle will lap. "
       "Drop the middle ring over the dome. The cap goes on last. Then pull each section taut and pin it: "
       "over the struts the cloth folds; it is never cut there. Rain landing on the cap runs onto the middle ring, "
       "off the middle onto the bottom, and into the gutter.",
       motion=mv("lift", "orbit", ("drop_in", "rain"))),
    ch(9, "roll_on", "Rolled on, taut on the dome", "No motor, no switch.",
       "The coat goes on with a roller while the cloth is taut on the dome, top down. No motor and no switch, "
       "so naphtha is safe outdoors with the stove cold. "
       f"The jacket is {g['coat_ft2']} square feet of cloth with its laps and hems. One coat takes about {g['coat_gal']} gallons, "
       f"so five gallons of naphtha, carrying {g['tubes_used']} tubes, make about {g['coats']} coats. "
       "The rest of the tubes are later coats. Fresh silicone bonds to cured silicone, so they stack.",
       (f"Jacket: {g['coat_ft2']} sq ft of cloth",
        f"One coat: {g['coat_gal']} gal of solution (ESTIMATE)",
        f"5 gal + {g['tubes_used']} tubes -> {g['coats']} coats, {g['coat_g']} g/m2",
        "The other tubes: later coats; they stack",
        "Roller: no motor, no switch; outdoors, stove cold"),
       mv("spray", "track", ("spray",)), "math"),
    ch(10, "bigger", "Cut it for the dome it will wear", "The suit went over seven layers.",
       "The pumpkin suit was cut to go over seven layers, not over bare skin. The jacket is the same. "
       f"Every inch of insulation under it lengthens every edge by about {g['per_in']} inches. "
       f"Cut for four inches of insulation, the edge is {g['t4_edge']} inches, and pattern B still covers the top twenty "
       f"and {g['t4_bottom']} of the bottom: the spare roll pays for it. So measure the outermost surface the jacket "
       "will ever lie on, cut for that, and lace it snug over the bare frame until the layers arrive.",
       motion=mv("measure", "dolly", ("rise", "glow"))),
    ch(11, "door", "The door moves down", "Under the gutter.",
       "One change follows from covering the top twenty: the door. It lives in the bottom twenty now, under the gutter, "
       f"where pattern B leaves {g['b_open']} triangles open. Its head is the zigzag: {g['zig_lo']} to {g['zig_hi']} inches "
       "above the base ring, before the foundation ring and the pad raise it higher.",
       motion=mv("walk", "orbit", ("glow",))),
    ch(12, "challenge", "Beat it", "Please do.",
       "Seven layers and one suit. A frame, insulation as it can be paid for, and one roll of duck over all of it, "
       f"cut in {g['b_pieces']} pieces, rolled with silicone, lifted off whenever a layer goes on. "
       "Housing is death by a thousand cuts, over ten thousand days. This is the other way: bare minimums that grow, "
       "every part doing two jobs. If you can cut a better jacket from one roll, show us. Please do.",
       motion=mv("cheer", "crane", ("glow", "rip"))),
)


# ----------------------------------------------------------------------
# The web stage
# ----------------------------------------------------------------------

def _v(a) -> list:
    return [round(float(x), 5) for x in a]


def tiers() -> dict:
    """The solver's faces sorted into the jacket's sections by height: the five round the apex, the
    fifteen of the middle ring, the twenty of the bottom (the same bands :mod:`dome_cover.jacket` cuts)."""
    zmax = [max(V[k][2] for k in f) for f in FACES]
    apex = int(np.argmax(V[:, 2]))
    crown = [i for i, f in enumerate(FACES) if apex in f]
    low = sorted({round(float(V[k][2]), 4) for k in range(len(V))})
    # the bottom band: faces with a hub on the base ring
    skirt = [i for i, f in enumerate(FACES) if min(V[k][2] for k in f) < low[0] + 1e-6]
    middle = [i for i in range(len(FACES)) if i not in crown and i not in skirt]
    assert (len(crown), len(middle), len(skirt)) == (5, 15, 20), (len(crown), len(middle), len(skirt))
    del zmax
    return {"crown": crown, "middle": middle, "skirt": skirt}


def covered_bottom() -> list[int]:
    """Pattern B's whole bottom triangles: a run round the back of the dome, so its open run (the door)
    faces the camera's side, (0.35, -0.9)."""
    sk_ = tiers()["skirt"]
    c = [V[list(FACES[i])].mean(axis=0) for i in sk_]
    ang = [math.atan2(p[1], p[0]) for p in c]
    order = [sk_[i] for i in np.argsort(ang)]
    back = math.atan2(0.9, -0.35)                                  # the side away from the camera
    mid = int(np.argmin([abs(math.atan2(math.sin(a - back), math.cos(a - back))) for a in sorted(ang)]))
    k = B["bottom_full"]
    return [order[(mid - k // 2 + j) % 20] for j in range(k)]


def web_stage() -> dict:
    vw = V + M.dome_centre
    edges = [tuple(map(int, e)) for e in EDGES]
    t = tiers()
    cap_net = jk.piece("crown", 0, 5, lap_in=0.0)["net"]
    old_door = [int(i) for i in __import__("two_v_demo.wedge_foundation", fromlist=["door_faces"]).door_faces("hexagon")]
    return {
        "module": "/static/stage_jacket.js",
        "lm": {k: (_v(v) if hasattr(v, "__len__") else float(v)) for k, v in vars(M).items()},
        "dome": {"verts": [_v(p) for p in vw], "edges": [list(e) for e in edges],
                 "faces": [list(map(int, f)) for f in FACES], "radius": R, "axial": [0.0] * len(edges), "base": []},
        "door": {"faces": old_door, "gone": []},
        "tiers": t, "bottom": covered_bottom(),
        "IN": nf.IN,
        "cap": [[round(x * nf.IN, 4), round(y * nf.IN, 4)] for x, y in cap_net.exterior.coords],
        "roll": {"w": jk.C["roll_w_in"] * nf.IN, "l": jk.C["roll_l_in"] * nf.IN, "used": B["used_in"] * nf.IN},
        "laid": [{"section": p["section"], "count": p["count"], "poly": [[x * nf.IN, y * nf.IN] for x, y in p["poly"]]}
                 for p in B["laid"]],
        "compare": {"ft2": [A["covered_ft2"], B["covered_ft2"], CC["covered_ft2"], DD["covered_ft2"]],
                    "pieces": [A["pieces"], B["pieces"], CC["pieces"], DD["pieces"]]},
        "grow": {"t4": float(g["t4_edge"]) / 72.0},
        "zig": [float(g["zig_lo"]) * nf.IN, float(g["zig_hi"]) * nf.IN],
        "labels": {
            "lookout": ["7 LAYERS OF CLOTH", "1 WATERPROOF SUIT"],
            "layers": ["FRAME = THE SHIP", "INSULATION = THE LAYERS", "JACKET = THE SUIT"],
            "changed": ["LAST FILM: LOOSE TRIANGLES, HEXAGON DOOR", "NOW: TOP 20 ALWAYS, BIG SECTIONS"],
            "width": [f"CAP FLAT: {g['cap_w']} IN", f"ROLL: {g['roll_w']} IN", f"{g['cap_pieces']} PIECES, SEWN INTO ONE"],
            "sections": [f"CAP: {g['cap_pieces']} PIECES", f"MIDDLE: {g['mid_pieces']} x {g['mid_per']}",
                         f"BOTTOM: {g['b_bottom']} WHOLE", f"LAP {g['lap']} IN, DOWNHILL"],
            "patterns": [f"B: {g['b_pieces']} PIECES, {g['b_ft2']} SQ FT", f"{g['b_spare']} IN SPARE"],
            "cost": ["A", "B", "C", "D"],
            "fit": ["1 BOTTOM", "2 MIDDLE RING", "3 CAP LAST"],
            "roll_on": [f"{g['coats']} COATS FROM 5 GAL", "ROLLER: NO MOTOR"],
            "bigger": [f"BARE: 72.0 IN", f"+4 IN: {g['t4_edge']} IN", f"STILL {g['t4_bottom']} BOTTOM WHOLE"],
            "door": [f"DOOR HEAD: {g['zig_lo']}-{g['zig_hi']} IN", f"{g['b_open']} OPEN BELOW THE GUTTER"],
            "challenge": ["7 LAYERS", "1 SUIT", "BEAT IT"],
        },
    }


def web_equations() -> dict[str, list[str]]:
    return {c.slug: list(c.equations) for c in CHAPTERS if c.equations}


SHEET_TITLES = {"width": "THE ROLL SAYS NO", "patterns": "FOUR WAYS TO CUT THE ROLL", "cost": "THE NUMBER THAT DOES NOT HELP",
                "roll_on": "THE COAT"}

BANNED = ("figure of speech", "rhetorical", "just an expression")


def validate_cabin_pumpkin_suit() -> None:
    slugs = [c.slug for c in CHAPTERS]
    assert len(set(slugs)) == len(slugs) == 12
    assert [c.number for c in CHAPTERS] == [f"{i:02}" for i in range(1, 13)]
    for c in CHAPTERS:
        text = " ".join(c.narration).lower()
        assert not any(b in text for b in BANNED), c.slug
        for word in (" he ", " his ", " him ", " she ", " her "):
            assert word not in f" {text} ", (c.slug, word)
        assert c.motion and c.motion.get("does") and c.motion.get("camera"), c.slug
        for line in c.equations:
            assert len(line) <= 66, (c.slug, line)
    assert B["pieces"] < DD["pieces"] < CC["pieces"] and CC["covered_ft2"] > B["covered_ft2"], \
        "the film says separate triangles cover more, at more pieces"
    assert float(g["cap_w"]) > float(g["roll_w"]), "the cap is wider than the roll"
    stage = web_stage()
    assert len(stage["bottom"]) == B["bottom_full"] and set(stage["bottom"]) <= set(stage["tiers"]["skirt"])
    old = set(stage["door"]["faces"])
    assert old & set(stage["tiers"]["middle"]), "the last film's hexagon door reached into the middle ring"
    assert set(stage["labels"]) <= set(slugs)
    assert len(stage["laid"]) == B["pieces"]
    print(f"cabin_pumpkin_suit OK: {len(CHAPTERS)} chapters; pattern B {g['b_pieces']} pieces, {g['b_ft2']} sq ft")


def report() -> str:
    return "\n".join(f"{c.number} {c.slug:10s} {c.motion['does']:8s} {c.motion['camera']:6s} "
                     f"{'+'.join(c.motion['also']):14s} {c.title}" for c in CHAPTERS)


CABIN_PUMPKIN_SUIT_LESSON = Lesson(
    key="cabin_pumpkin_suit", brand="DOMESIM",
    title="The Pumpkin Suit: One Removable Jacket for the Wedge Dome",
    chapters=CHAPTERS, selftest=validate_cabin_pumpkin_suit, report=report,
    snapshot_prefix="cabin_pumpkin_suit", ground="off", engine="web",
    audio_bed="beds/cabin-explained", audio_bed_gain=0.12,
)


if __name__ == "__main__":
    validate_cabin_pumpkin_suit()
    print(report())
