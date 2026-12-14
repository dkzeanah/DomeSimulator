"""One Roll, One Door, One Ring: the owner's skin and foundation, as built (web engine).

The owner's report of 2026-12-14: a roll of 12 oz duck, 6 ft by 30 yd, to cover the 2V wedge dome
with a bay door left open; silicone dissolved in naphtha, sprayed with a cordless electric sprayer,
coat on coat; a frame from two pines on three gallons of gas, $870 so far; and a foundation of the
same wedges laid as spokes round a centre, alternately point up and point down, with bands cut to
fit between them. This film answers each part with the numbers:

* the cloth (:mod:`dome_cover.roll_tiling`): the roll is 19.5 in short of the whole dome, and a
  door makes it fit, because the roll is as wide as the long strut and every face can be cut two
  to a rectangle with nothing wasted;
* the coat (:mod:`two_v_demo.skin_coat`, ``owner_plan``): what 24 tubes and 5 gallons cover, what
  more naphtha it takes, and why naphtha in an electric sprayer is unsafe, with the safe ways
  beside it; coats stack;
* the ground (:mod:`two_v_demo.wedge_foundation`): the door cuts the base ring, and the frame
  analysis shows what that costs; the owner's spokes measured; point-up keystone bands; the ring
  first, with anchors.

Owner figures are labelled as the owner's, estimates as estimates (each module's constants table).
The pictures are ``sketch_claude/static/stage_asbuilt.js`` on :func:`web_stage`'s data.

    py -3.12 -m film stills cabin_cloth_and_ground
    py -3.12 -m film make cabin_cloth_and_ground
"""
from __future__ import annotations

import math

import numpy as np

from dome_cover import roll_tiling as rt

from . import cabin_world as cw
from . import nested_frame as nf
from . import skin_coat as sk
from . import ten_thousand_days as td
from . import wedge_foundation as wf
from .lessons import Chapter, Lesson

NONE, PENT, HEXA = rt.options()
BARK = rt.bark_edge_in()
LIMIT = rt.edge_limit("hexagon")
WIDE = rt.plan("hexagon", 75.5)
K = sk.facts()
OWN, SAFE, RE, HEM = K["owner"], K["safety"], K["recoat"], K["hem"]
MID = OWN["mid"]
FND = wf.facts()
DOOR, UP, S10, S20, RING = FND["door"], FND["uplift"], FND["spokes10"], FND["spokes20"], FND["ring"]
M = cw.landmarks()
V, FACES, EDGES, WEDGES = nf.dome()
R = float(np.linalg.norm(V[0]))

RECEIPTS = (("Saw gas, every log", td.C["harvest_gas_usd"]), ("Hardware", td.C["hardware_usd"]),
            ("Duck cloth", td.C["cloth_usd"]), ("Naphtha, silicone, sprayer", td.C["coat_usd"]))
SHELL = sum(v for _n, v in RECEIPTS)
MORE_NAPHTHA = MID["buy_more_gal"] * sk.C["naphtha_usd_gal"]
FINISH = HEXA["batten_usd"] + MORE_NAPHTHA
ALL_IN = SHELL + FINISH + RING["cash_usd"]


def usd(x: float) -> str:
    return f"${x:,.0f}"


def ft_in(inches: float) -> str:
    return f"{int(inches // 12)} feet {inches % 12:.0f}"


dd = HEXA["door_dims"]
G = {
    # the roll
    "roll_ft2": f"{NONE['roll_ft2']:.0f}", "dome_ft2": f"{NONE['dome_ft2']:.1f}", "short_in": f"{-NONE['left_in']:.1f}",
    "pent_ft2": f"{PENT['open_ft2']:.1f}", "hex_ft2": f"{HEXA['open_ft2']:.1f}",
    "pent_left": f"{PENT['left_in']:.0f}", "hex_left": f"{HEXA['left_in']:.0f}", "hex_left_ft": f"{HEXA['left_in'] / 12:.0f}",
    "hex_strip": f"{HEXA['strip_in']:.1f}", "pent_strip": f"{PENT['strip_in']:.1f}", "seams": HEXA["seams"],
    "h_aaa": f"{HEXA['runs'][0]['h_in']:.2f}", "h_bab": f"{HEXA['runs'][1]['h_in']:.2f}",
    "n_aaa": HEXA["runs"][0]["faces"], "n_bab": HEXA["runs"][1]["faces"],
    "r_aaa": HEXA["runs"][0]["rects"], "r_bab": HEXA["runs"][1]["rects"],
    "rects": sum(r["rects"] for r in HEXA["runs"]), "faces": HEXA["faces"],
    "sill_ft": f"{dd['sill_in'] / 12:.0f}", "widest_ft": f"{dd['widest_in'] / 12:.1f}", "door_h": ft_in(dd["height_in"]),
    "pent_widest_ft": f"{PENT['door_dims']['widest_in'] / 12:.1f}",
    "min_strip": f"{rt.C['min_strip_in']:.0f}",
    # seams and the hem
    "bead_tubes": OWN["bead_tubes"], "seam_ft": f"{OWN['seam_ft']:.0f}", "bead_in": "a quarter-inch",
    "gust": f"{HEM['gust_mph']:.0f}", "lift": f"{HEM['lift_lb']:,.0f}", "hem_ft": f"{HEM['per_ft']:.0f}",
    "batten_ft": f"{HEXA['batten_ft']:.0f}", "batten_usd": usd(HEXA["batten_usd"]),
    # measure first
    "bark_edge": f"{BARK:.1f}", "limit": f"{LIMIT:.1f}", "wide_gap": f"{WIDE['gap_in']:.0f}",
    "wide_yd": f"{WIDE['extra_in'] / 36:.0f}", "shrink_limit": f"{(1 - 72 / LIMIT) * 100:.1f}",
    # the coat
    "per_gal": f"{MID['per_gal']:.1f}", "first_tubes": f"{MID['first_tubes']:.1f}", "first_gal": f"{MID['first_gal']:.1f}",
    "per_coat": f"{OWN['per_coat_gal']:.1f}", "first_coats": f"{MID['first_coats']:.1f}", "g_m2": f"{MID['g_m2_coat']:.0f}",
    "spray_tubes": f"{OWN['spray_tubes']:.0f}", "all_gal": f"{MID['all_gal']:.1f}", "buy_more": f"{MID['buy_more_gal']:.1f}",
    "all_coats": f"{MID['all_coats']:.1f}", "coat_ft2": f"{OWN['area_ft2']:.0f}",
    "lo_coats": f"{OWN['rows'][0]['first_coats']:.1f}", "hi_coats": f"{OWN['rows'][2]['first_coats']:.1f}",
    # the hazard
    "flash": f"{SAFE['naphtha_flash_c']:.0f}", "spirits": f"{SAFE['spirits_flash_c']:.0f}",
    "sprayer_min": f"{SAFE['sprayer_min_c']:.0f}", "lel": f"{SAFE['lel_pct']:.1f}",
    # recoat
    "recoat_h": f"{RE['wait_h']:.0f}", "min_temp": f"{RE['min_temp_c']:.0f}",
    # the door and the ring
    "ring_lb": f"{DOOR['whole']['ring_lb']:.0f}", "m_whole": f"{DOOR['whole']['margin']:.0f}",
    "m_door": f"{DOOR['door']['margin']:.1f}", "m_ring": f"{DOOR['door_ring']['margin']:.0f}",
    "move_x": f"{DOOR['move_x']:.0f}", "move_mm": f"{DOOR['door']['move_mm']:.1f}",
    # the spokes
    "touch": f"{S10['touch_r_in']:.0f}", "rim_gap": f"{S10['gap_rim_in']:.0f}", "crowd_in": f"{20 * S10['width_in']:.0f}",
    "hub_ft": f"{wf.C['hub_round_in'] / 12:.0f}", "span_ft": f"{S10['span_max_in'] / 12:.1f}",
    "over_x": f"{S10['full_span_x']:.1f}", "face_deg": f"{S10['face_deg']:.1f}", "spoke_ft": f"{wf.C['spoke_ft']:.0f}",
    # the ring
    "side_in": f"{RING['side_in']:.0f}", "per_hub": f"{UP['per_hub_lb']:.0f}", "wood_lb": f"{RING['weight_lb']:,.0f}",
    "rot_yr": f"{wf.C['rot_soil_yr']:.0f}", "ring_trees": f"{RING['trees']:.2f}", "ring_cash": usd(RING["cash_usd"]),
    "anchor_need": f"{UP['need_lb']:,.0f}",
    # money
    "gas": usd(td.C["harvest_gas_usd"]), "gas_gal": f"{td.C['harvest_gas_gal']:.0f}", "hardware": usd(td.C["hardware_usd"]),
    "cloth": usd(td.C["cloth_usd"]), "coat": usd(td.C["coat_usd"]), "shell": usd(SHELL),
    "members": __import__("seed_model").seed_geometry().member_count, "trees": f"{td.C['harvest_trees']:.0f}",
    "finish": usd(FINISH), "all_in": usd(ALL_IN), "more_naphtha": usd(MORE_NAPHTHA),
}
g = G


def ch(number, slug, title, promise, narration, equations=(), motion=None, overlay=None):
    return Chapter(slug, f"{number:02}", title, promise, (narration,), tuple(equations),
                   max(8, len(narration.split()) / 2.5 + 1.5), (0.35, -0.9, 0.32), slug, overlay,
                   motion=motion)


def mv(does, camera, also=(), actor="builder", **more):
    return {"actor": actor, "does": does, "also": list(also), "camera": camera, **more}


def _an(number: str) -> str:
    """'an' before a number said with a vowel sound (8, 11, 18, 80-89, 800...), else 'a'."""
    n = number.replace(",", "")
    return "an" if n.startswith("8") or n in ("11", "18") or (len(n) in (5, 6) and n[:2] in ("11", "18")) else "a"


CHAPTERS = (
    ch(1, "roll", "One roll, one door", "The roll is short. A door makes it fit.",
       f"Here is the owner's roll of twelve-ounce duck: six feet wide, thirty yards long, {g['roll_ft2']} square feet. "
       f"Here is the dome it has to cover: forty triangles, {g['dome_ft2']} square feet before a single seam. "
       f"Cut the best way there is, the roll comes up {g['short_in']} inches short. The owner guessed right. "
       "But the owner wants a big bay door, and a door is cloth you do not need. "
       f"Leave one hexagon open, and the same roll covers every other triangle with {g['hex_left']} inches to spare: "
       f"about {g['hex_left_ft']} feet of cloth for the seams.",
       motion=mv("walk", "push", ("glow",))),
    ch(2, "receipts", "Under a thousand dollars", "What we took on trust, and from whom.",
       f"Before any arithmetic, what this film takes on trust. From the owner's receipts: {g['trees']} pines, "
       f"forty-eight feet of trunk each, cut into all {g['members']} struts on at most {g['gas_gal']} gallons of saw gas, {g['gas']}. "
       f"{g['hardware']} of hardware. {g['cloth']} for the cloth. {g['coat']} for naphtha, silicone and the gun to put it on. "
       f"That is {g['shell']} for the shell so far. "
       "Estimated by us, and labelled wherever they appear: how much a coat soaks into duck, flash points, "
       "the friction of wood on wood, and the hold of an earth anchor. The dome and its frame analysis are the solver's.",
       tuple(f"OWNER: {name.lower()} {usd(v)}" for name, v in RECEIPTS)
       + (f"OWNER: {g['trees']} pines x 48 ft -> {g['members']} struts",
          f"SHELL SO FAR: {g['shell']}",
          f"ESTIMATE: {sk.C['solution_l_m2']:.2f} L of solution per m2 a coat",
          f"ESTIMATE: naphtha flash ~{g['flash']} C; anchor {wf.C['anchor_lb']:,.0f} lb",
          "SOLVER: 2V, 6 ft long strut, 40 faces"),
       mv("measure", "pull", ("glow",)), "math"),
    ch(3, "width", "As wide as the long strut", "Two triangles a rectangle, nothing on the floor.",
       "Now the coincidence that makes this easy. Every triangle in a two-frequency dome has a long edge, "
       "and the long edge is six feet. So is the roll. Lay any triangle with its long edge straight across the cloth, "
       "selvage to selvage, and its point lands on the roll's centre line. So cut straight across: "
       f"every {g['h_aaa']} inches for the {g['n_aaa']} all-long triangles, every {g['h_bab']} for the other {g['n_bab']}. "
       "In each rectangle, cut from the two corners at one end to the middle of the other. "
       "That gives one whole triangle and two halves of a second. Lap the halves along their selvages, which never fray. "
       f"Two triangles a rectangle, {g['rects']} rectangles, and nothing left on the floor.",
       motion=mv("measure", "track", ("drop_in",))),
    ch(4, "door", "Pentagon or hexagon", "The spare cloth decides it.",
       f"Which door? A pentagon leaves five triangles open, {g['pent_ft2']} square feet, and {g['pent_left']} inches of roll to spare. "
       f"A hexagon leaves six open, {g['hex_ft2']} square feet, and {g['hex_left']} inches to spare. "
       f"That spare cloth is the seam tape. The hexagon's makes a strip {g['hex_strip']} inches wide for every one of the "
       f"{g['seams']} seams. The pentagon's makes {g['pent_strip']}: too narrow to staple. "
       f"The hexagon is the bigger door too: {g['sill_ft']} feet at the sill, {g['widest_ft']} across, {g['door_h']} inches tall. "
       "So the hexagon. The cloth decides it.",
       motion=mv("walk", "orbit", ("glow",))),
    ch(5, "seams", "Every seam holds it down", "Bead, strip, staple: on the wood.",
       "Every edge of every triangle lands on a strut, so the panels butt there and the seam is made on the wood: "
       f"{g['bead_in']} bead of silicone along the strut, both edges pressed into it, the strip laid over, stapled through. "
       f"That is {g['bead_tubes']} tubes for {g['seam_ft']} feet of seams. And every seam is also a fastening line. "
       f"{_an(g['gust']).capitalize()} {g['gust']} mile-an-hour gust lifts this dome with {g['lift']} pounds; spread over every seam instead of only the hem, "
       "no one line carries it. Round the base and the door there is no neighbour to lap, so a wooden lath clamps the edge: "
       f"{g['batten_ft']} feet, about {g['batten_usd']}.",
       motion=mv("hammer", "push", ("drop_in", "drive"))),
    ch(6, "measure", "Measure before you cut", "One number decides whether it fits.",
       "One measurement decides whether this plan fits, so take it before the first cut. "
       "The cut assumes the cloth spans seventy-two inches from hub to hub. But each wedge stands its bark up to six inches "
       f"outside the triangle it frames, and over the bark the same edge is about {g['bark_edge']} inches. "
       "Measure along a long strut, over the frame, where the cloth will lie. "
       f"Up to {g['limit']} inches, the strips still close every seam. At seventy-five and a half, each seam opens "
       f"{g['wide_gap']} inches, and closing them takes about {g['wide_yd']} more yards of cloth. "
       f"Wet a swatch first, too. Duck that shrinks more than {g['shrink_limit']} percent does it on the dome, the first wet day.",
       (f"Cut assumes: cloth edge = roll width = 72 in",
        f"Over the bark: about {g['bark_edge']} in",
        f"Strips still close every seam up to {g['limit']} in",
        f"At 75.5 in: {g['wide_gap']} in gaps; about {g['wide_yd']} more yards",
        f"Swatch: shrink under {g['shrink_limit']}%"),
       mv("measure", "dolly", ("glow",))),
    ch(7, "coat", "What the tubes cover", "Twenty-four tubes, five gallons, how many coats.",
       f"Now the coat. The owner's batch is two to three tubes of silicone dissolved in each gallon of naphtha. "
       f"At {g['per_gal']}, five gallons carry {g['first_tubes']} tubes and make {g['first_gal']} gallons of solution. "
       f"One sprayed coat of this skin, {g['coat_ft2']} square feet with its strips, takes about {g['per_coat']} gallons, "
       f"so that is {g['first_coats']} coats, each leaving about {g['g_m2']} grams of silicone on every square metre. "
       f"{g['bead_tubes']} of the twenty-four tubes go under the seam strips. Spraying the other {g['spray_tubes']} "
       f"takes {g['all_gal']} gallons of naphtha: buy about {g['buy_more']} more, for {g['all_coats']} coats in all. "
       "Is it enough? Two good coats should shed rain. The hose test decides, not this arithmetic.",
       (f"Batch: 1 gal naphtha + {g['per_gal']} tubes (owner: 2-3)",
        f"5 gal -> {g['first_gal']} gal of solution",
        f"One coat, {g['coat_ft2']} sq ft: {g['per_coat']} gal (ESTIMATE)",
        f"= {g['first_coats']} coats ({g['lo_coats']}-{g['hi_coats']}), {g['g_m2']} g/m2 each",
        f"Seam beads {g['bead_tubes']} tubes; spray {g['spray_tubes']}",
        f"All of it: {g['all_gal']} gal naphtha, buy {g['buy_more']}; {g['all_coats']} coats"),
       mv("spray", "track", ("spray", "rain")), "math"),
    ch(8, "sprayer", "Naphtha and a motor", "Unsafe, and the safe way beside it.",
       f"Here is the number that does not help. Naphtha lights at about {g['flash']} degrees, below room temperature, "
       f"and its vapour burns at {g['lel']} percent in air. A cordless electric sprayer puts a sparking motor and a trigger switch "
       f"inches from the mist, and handheld sprayer manuals commonly forbid any liquid that flashes below about {g['sprayer_min']} degrees. "
       "Naphtha in that sprayer is unsafe. The safe ways, side by side: dissolve the silicone in odorless mineral spirits instead, "
       f"which flashes near {g['spirits']}, and use the electric sprayer outdoors. Or keep the naphtha and put it on with a "
       "hand-pump sprayer or a roller: no motor, no switch. Either way, the stove cold, outdoors, never inside the dome, "
       "a respirator for organic vapour, and the wind at your back.",
       (f"Naphtha flashes ~{g['flash']} C; burns at {g['lel']}% in air",
        f"Electric sprayers: commonly >= {g['sprayer_min']} C (check yours)",
        "NAPHTHA IN AN ELECTRIC SPRAYER: UNSAFE",
        f"SAFE: mineral spirits (~{g['spirits']} C) in the sprayer",
        "SAFE: naphtha by hand pump or roller",
        "Stove cold; outdoors; respirator; never inside"),
       mv("spray", "orbit", ("spray", "glow")), "math"),
    ch(9, "recoat", "Coats stack", "Days apart, months apart.",
       "Can you spray more on, days later? Yes. Fresh silicone bonds to cured silicone, which almost nothing else will. "
       f"Wait until a coat is tack-free and no longer smells of solvent or vinegar, about {g['recoat_h']} hours. "
       "After that, days or months apart is fine: brush off the dust and pollen and let the cloth dry first. "
       f"Coat above {g['min_temp']} degrees, on a dry day, out of the hot midday sun. Then hose it. "
       "Where the inside darkens, recoat there. And never paint over it later: nothing but silicone will stick.",
       motion=mv("spray", "crane", ("spray", "rain"))),
    ch(10, "cut_ring", "The door cuts the ring", "What the frame analysis says.",
       "Now the foundation, and the door is the reason it matters. The frame analysis loads this dome with its own wood, "
       f"its skin and snow. Whole, its base ring pulls {g['ring_lb']} pounds a wedge, and the worst fibre is {g['m_whole']} times "
       "inside its strength. Cut the hexagon door and the sill strut goes with it. The ring is broken: "
       f"the frame moves {g['move_x']} times more, and the margin falls to {g['m_door']}. Knots can halve green wood, "
       f"so that is too thin. Hold the ten base hubs in a foundation ring and the margin is back to {g['m_ring']}. "
       "The foundation is what makes the door safe.",
       (f"Whole: ring pulls {g['ring_lb']} lb a wedge; margin x{g['m_whole']}",
        f"Hexagon door: moves x{g['move_x']}; margin x{g['m_door']}",
        f"Door on a held ring: margin x{g['m_ring']}",
        "MODEL: clear green pine, snow on; joints not checked"),
       mv("point", "orbit", ("flow", "rise"))),
    ch(11, "spokes", "The owner's spoke wheel", "Where spokes touch, and where they do not.",
       f"The owner's foundation is a wheel: {g['spoke_ft']}-foot wedges round a centre like spokes, alternately point up and "
       "point down so they rest on each other. Here is what the geometry says. Spokes radiate, so they only touch near the hub, "
       f"inside {g['touch']} inches. At the dome's rim they stand {g['rim_gap']} inches apart. Twenty spokes would jam "
       f"{g['crowd_in']} inches of wedge round a {g['hub_ft']}-foot hub. Use ten, one under each of the ten base hubs. "
       f"And a wedge is a short joist: under a floor it spans about {g['span_ft']} feet, and hub to rim is {g['over_x']} "
       "times too much. The owner's rings of blocks between the spokes are what make it a floor, bearing on the ground.",
       motion=mv("carry", "crane", ("drop_in",))),
    ch(12, "bands", "Point up, and the blocks lock", "A parallelogram slides. A keystone sits.",
       "Now the blocks between the spokes, where the owner's alternating idea meets a better one. Between a point-up spoke and a point-down one, "
       "the gap is a parallelogram. Its two faces are parallel, so a block in it can slide straight out along them. "
       "Turn every spoke point up, and the gap between two is a V that narrows toward the ground. A block dropped in is a keystone: "
       f"the more weight on it, the tighter it sits, and it cannot fall through. Same wedges, same {g['face_deg']}-degree saw angle. "
       "Alternating does pay somewhere: bolt two wedges face to face, one up, one down, and the pair is a solid beam.",
       motion=mv("hammer", "push", ("drop_in", "drive"))),
    ch(13, "ring", "Ring first, spokes second", "Keep the spokes. Add the ring.",
       "So here is the foundation the numbers point to, and it keeps the owner's spokes. First a ring: "
       f"ten sides of paired wedges, {g['side_in']} inches each, on ten piers, one under each hub, carried right across the door as its sill. "
       "Then ten spokes from the hubs to a round in the middle, which tie the ring across as well as carry the floor. "
       "Then two rings of keystone blocks. At each hub an earth anchor: "
       f"{_an(g['gust'])} {g['gust']} mile-an-hour gust lifts {g['per_hub']} pounds a hub, and all this wood weighs only {g['wood_lb']}. "
       f"Keep it off the soil: pine on dirt lasts about {g['rot_yr']} years. It is {g['ring_trees']} of a tree, "
       f"and {g['ring_cash']} for piers, anchors and bolts.",
       (f"Ring: 10 x {g['side_in']} in, paired wedges, 10 piers",
        "10 spokes, hub to centre round; 2 keystone bands",
        f"Gust: {g['per_hub']} lb a hub; anchor for {g['anchor_need']} lb",
        f"Wood {g['wood_lb']} lb ({g['ring_trees']} tree); cash {g['ring_cash']}",
        f"Pine on soil: ~{g['rot_yr']} years (ESTIMATE): piers + gravel"),
       mv("strap", "orbit", ("rise", "drop_in"))),
    ch(14, "order", "The order of work", "Swatch to hose test.",
       "Put together, in order. Wet a swatch, and measure the cloth edge over the frame. Cut the rectangles. "
       "Roll the first coat onto the panels flat on the ground, where it soaks in and no one is up a ladder with a solvent. "
       "Fasten them, bead every seam, lay the strips, lath the hem and the door. Then the second coat on the dome, "
       "which seals the seams and every staple hole, and the hose test. The ring and its anchors go under it when you can pay for them. "
       f"The shell so far is {g['shell']}. With laths and naphtha, {g['finish']} more. With the ring, {g['all_in']} in all.",
       motion=mv("walk", "track", ("glow",))),
    ch(15, "challenge", "Beat it", "Please do.",
       f"One roll, one door, one ring. A frame from {g['trees']} trees on {g['gas_gal']} gallons of gas, a skin from one roll, "
       f"and a foundation from the same wedges: {g['all_in']}. Housing is death by a thousand cuts, over ten thousand days. "
       "This is the other way: bare minimums, every part doing two jobs, the seam that holds the skin down, "
       "the ring that seats the dome and closes the door's cut. If you can skin and seat a dome for less, show us. Please do.",
       motion=mv("cheer", "crane", ("glow", "rip"))),
)


# ----------------------------------------------------------------------
# The web stage
# ----------------------------------------------------------------------

def _v(a) -> list:
    return [round(float(x), 5) for x in a]


def _axial(case: str, faces: tuple) -> dict:
    res = nf.solve(8, case, tuple(sorted(faces)))
    return {(min(m["a"], m["b"]), max(m["a"], m["b"])): float(m["axial_n"]) / 1000.0 for m in res["members"]}


def web_stage() -> dict:
    pines = sorted((p for p in __import__("two_v_demo.cabin_stage", fromlist=["pines"]).pines()),
                   key=lambda t: math.hypot(t[0], t[1]))[:46]
    vw = V + M.dome_centre
    door_faces = wf.door_faces("hexagon")
    whole, door, held = _axial("standing", ()), _axial("standing", door_faces), _axial("anchored", door_faces)
    edges = [tuple(map(int, e)) for e in EDGES]
    base = [i for i, e in enumerate(edges) if abs(V[e[0], 2]) < 1e-6 and abs(V[e[1], 2]) < 1e-6]
    kept = set()
    for i, f in enumerate(FACES):
        if i not in door_faces:
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                kept.add((min(a, b), max(a, b)))
    gone = [i for i, e in enumerate(edges) if e not in kept]
    sec = nf.sector_outline(nf.EIGHTH, arcs=16)
    hubs = vw[np.abs(V[:, 2]) < 1e-6]
    order = np.argsort(np.arctan2(hubs[:, 1] - M.dome_centre[1], hubs[:, 0] - M.dome_centre[0]))
    rpt = HEXA["runs"]
    return {
        "module": "/static/stage_asbuilt.js",
        "lm": {k: (_v(v) if hasattr(v, "__len__") else float(v)) for k, v in vars(M).items()},
        "dome": {"verts": [_v(p) for p in vw], "edges": [list(e) for e in edges],
                 "faces": [list(map(int, f)) for f in FACES], "radius": R,
                 "axial": [whole.get(e, 0.0) for e in edges], "base": base},
        "pines": [[round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[3]), 2)] for p in pines],
        "door": {"faces": list(door_faces), "gone": gone,
                 "axial_door": [door.get(e, 0.0) for e in edges], "axial_held": [held.get(e, 0.0) for e in edges]},
        "roll": {"w": rt.C["roll_w_in"] * nf.IN, "rects": [{"kind": r["kind"], "h": r["h_in"] * nf.IN, "n": r["rects"]} for r in rpt],
                 "left": HEXA["left_in"] * nf.IN, "length": rt.C["roll_l_in"] * nf.IN},
        "wedge": [[y * nf.IN, z * nf.IN] for y, z in sec],
        "spokes": {"n": 10, "len": wf.C["spoke_ft"] * 12 * nf.IN, "ring": S10["ring_r_in"] * nf.IN,
                   "hub": wf.C["hub_round_in"] / 2 * nf.IN, "bands": [b["r_in"] * nf.IN for b in wf.spokes(10, RING["bands"], False)["blocks"]]},
        "ring": {"hubs": [_v(hubs[i]) for i in order]},
        "compare": {"values": [v for _n, v in RECEIPTS], "labels": [f"{n.upper()} {usd(v)}" for n, v in RECEIPTS]},
        "labels": {
            "roll": [f"ROLL {g['roll_ft2']} SQ FT", f"DOME {g['dome_ft2']} SQ FT", f"{g['short_in']} IN SHORT",
                     f"HEXAGON DOOR: {g['hex_left']} IN TO SPARE"],
            "receipts": [f"SHELL SO FAR {g['shell']}"],
            "width": ["72 IN = THE LONG STRUT", "ONE WHOLE + TWO HALVES", f"{g['rects']} RECTANGLES, NO WASTE"],
            "door": [f"PENTAGON: {g['pent_left']} IN SPARE, {g['pent_strip']} IN STRIPS",
                     f"HEXAGON: {g['hex_left']} IN SPARE, {g['hex_strip']} IN STRIPS",
                     f"{g['sill_ft']} FT SILL  {g['widest_ft']} FT WIDE"],
            "seams": [f"BEAD {g['bead_tubes']} TUBES / {g['seam_ft']} FT", f"STRIP {g['hex_strip']} IN",
                      f"GUST {g['lift']} LB ON EVERY SEAM"],
            "measure": ["72.0 IN: FITS", f"UP TO {g['limit']} IN", f"OVER THE BARK ~{g['bark_edge']} IN"],
            "skin": [f"5 GAL -> {g['first_coats']} COATS", f"BUY {g['buy_more']} GAL MORE", f"{g['all_coats']} COATS IN ALL"],
            "sprayer": [f"NAPHTHA ~{g['flash']} C + MOTOR: UNSAFE", f"MINERAL SPIRITS ~{g['spirits']} C: SAFE",
                        "OR A HAND PUMP / ROLLER"],
            "recoat": [f"WAIT {g['recoat_h']} H", "COAT 2 BONDS TO COAT 1", "HOSE TEST"],
            "cut_ring": [f"WHOLE x{g['m_whole']}", f"DOOR x{g['m_door']}", f"DOOR ON A RING x{g['m_ring']}"],
            "spokes": [f"TOUCH ONLY INSIDE {g['touch']} IN", f"{g['rim_gap']} IN APART AT THE RIM",
                       f"SPANS {g['span_ft']} FT: BANDS NEEDED"],
            "bands": ["ALTERNATE: PARALLELOGRAM, SLIDES", "ALL POINT UP: KEYSTONE, HOLDS"],
            "ring": ["RING OF PAIRED WEDGES", f"ANCHOR {g['per_hub']} LB A HUB", f"{g['ring_cash']} CASH"],
            "order": ["1 SWATCH + MEASURE", "2 CUT 17 RECTANGLES", "3 COAT FLAT, ROLLER", "4 FASTEN, BEAD, STRIP, LATH",
                      "5 COAT ON THE DOME", "6 HOSE TEST", "7 RING + ANCHORS"],
            "challenge": [f"{g['gas_gal']} GAL OF GAS", f"{g['all_in']} IN ALL", "BEAT IT"],
        },
    }


def web_equations() -> dict[str, list[str]]:
    return {c.slug: list(c.equations) for c in CHAPTERS if c.equations}


SHEET_TITLES = {"receipts": "WHAT WE TOOK ON TRUST", "measure": "MEASURE FIRST", "coat": "THE COAT",
                "sprayer": "THE HAZARD", "cut_ring": "THE DOOR AND THE RING", "ring": "THE FOUNDATION"}


BANNED = ("figure of speech", "rhetorical", "just an expression")


def validate_cabin_cloth_and_ground() -> None:
    slugs = [c.slug for c in CHAPTERS]
    assert len(set(slugs)) == len(slugs) == 15
    assert [c.number for c in CHAPTERS] == [f"{i:02}" for i in range(1, 16)]
    for c in CHAPTERS:
        text = " ".join(c.narration).lower()
        assert not any(b in text for b in BANNED), c.slug
        for word in (" he ", " his ", " him ", " she ", " her "):
            assert word not in f" {text} ", (c.slug, word)
        assert c.motion and c.motion.get("does") and c.motion.get("camera"), c.slug
        for line in c.equations:
            assert len(line) <= 66, (c.slug, line)
    assert not NONE["fits"] and HEXA["fits"] and PENT["fits"]
    assert HEXA["strips_ok"] and not PENT["strips_ok"]
    assert SAFE["naphtha_in_electric"], "the film calls naphtha in an electric sprayer unsafe"
    assert DOOR["door"]["margin"] < 5 < DOOR["door_ring"]["margin"]
    assert SHELL < 1000 < ALL_IN, "the shell is under a thousand; with the ring it is not, and the film says so"
    stage = web_stage()
    assert len(stage["dome"]["edges"]) == len(EDGES) and len(stage["dome"]["base"]) == 10
    assert len(stage["door"]["faces"]) == 6 and stage["door"]["gone"]
    assert set(stage["labels"]) <= set(slugs) | {"skin"}
    print(f"cabin_cloth_and_ground OK: {len(CHAPTERS)} chapters; shell {g['shell']}, all in {g['all_in']}")


def report() -> str:
    return "\n".join(f"{c.number} {c.slug:10s} {c.motion['does']:8s} {c.motion['camera']:6s} "
                     f"{'+'.join(c.motion['also']):14s} {c.title}" for c in CHAPTERS)


CABIN_CLOTH_AND_GROUND_LESSON = Lesson(
    key="cabin_cloth_and_ground", brand="DOMESIM",
    title="One Roll, One Door, One Ring: Skinning and Seating the Wedge Dome",
    chapters=CHAPTERS, selftest=validate_cabin_cloth_and_ground, report=report,
    snapshot_prefix="cabin_cloth_and_ground", ground="off", engine="web",
    audio_bed="beds/cabin-explained", audio_bed_gain=0.12,
)


if __name__ == "__main__":
    validate_cabin_cloth_and_ground()
    print(report())
