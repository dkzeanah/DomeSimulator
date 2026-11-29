"""A Thousand Ways, Ten Thousand Days: the wedge dome as a house you can grow into (web engine).

The project's motto -- housing is sold to "slice a consumer a thousand ways over ten thousand days",
death by a thousand cuts applied to owning a home -- and the answer to it, in the Cabin World:
bare minimums that grow. A frame cut from two trees with a chainsaw; a flipped inner ring that
turns every triangle into a seat for a laid-in panel; a steel seam that is duct, jig and tie at
once; warm air, not smoke, in those seams; a skin that sheds rain, catches it and comes off; a
portable core that carries every service; and the foundation last. Where there is no steel, a
wooden key in every seam: a wedge, so it fits a range, and a rough frame still closes tight.

This is the film the owner directed on 2026-11-28 through the film charter (film_charter.json):
made on the web engine, a subject in motion in every chapter, the camera always moving, the
action the words describe performed on screen, and the hazard of any method shown with a number
and the safe way beside it. Every figure is computed by :mod:`two_v_demo.ten_thousand_days`,
:mod:`~two_v_demo.nested_frame`, :mod:`~two_v_demo.flip_seat`, :mod:`~two_v_demo.steel_seam` or
:mod:`~two_v_demo.skin_coat` or :mod:`~two_v_demo.seam_key`; owner's figures are labelled as the owner's, estimates as estimates.
The pictures are ``sketch_claude/static/stage_thousand.js`` on :func:`web_stage`'s data, moved by
the reusable process library ``sketch_claude/static/motion.js`` and the cast.

    py -3.12 -m film stills cabin_ten_thousand_days     # one still per chapter, both shapes
    py -3.12 -m film make cabin_ten_thousand_days       # the release
"""
from __future__ import annotations

import math

import numpy as np

from . import cabin_world as cw
from . import flip_seat as fs
from . import house_economics as he
from . import nested_frame as nf
from . import seam_key as kk
from . import skin_coat as sk
from . import steel_seam as ss
from . import ten_thousand_days as td
from .lessons import Chapter, Lesson

N, T = nf.facts(), td.facts()
H, D = T["house"], T["dome"]
F, S, K, CORE = fs.facts(), ss.facts(), sk.facts(), td.core()
KEY = kk.facts()
SAW = D["saw"]
M = cw.landmarks()
V, FACES, EDGES, WEDGES = nf.dome()
R = float(np.linalg.norm(V[0]))
LB = 1000 / nf.LBF                            # pounds in a kilonewton


def usd(x: float) -> str:
    return f"${x:,.0f}"


def lb(kn: float) -> str:
    return f"{kn * LB:,.0f}"


def pct(x: float) -> str:
    return f"{x * 100:.0f}"


# ----------------------------------------------------------------------
# What the voice and the sheets say: one table, read by both
# ----------------------------------------------------------------------

m16, m8 = N["m16"], N["m8"]
st16, st8, c16 = N["stand16"], N["stand8"], N["conc16"]
ap8, br8, lay = N["apex8"], N["bridle8"], N["layer"]
LINER, TIE, HEAT, WARM, THIN = S["liner"], S["tie"], S["heat"], S["warm"], S["thin"]
COAT, RAIN, HEM = K["coat"], K["rain"], K["hem"]
WIND, ROWS = F["wind"], F["rows"]
STEEL_SHELL = D["total"] + THIN["usd"]

G = {
    "slices": H["slices"], "parts": H["parts"], "items": H["items"], "payments": H["payments"],
    "days": f"{H['days']:,.0f}", "per_day": usd(H["per_day"]), "price": usd(H["price"]),
    "before": usd(H["before_frame"]), "before_pct": pct(H["before_frame_share"]),
    "found_pct": f"{H['foundation_share'] * 100:.1f}", "pad": usd(D["pad"]),
    "lot_pct": pct(dict((k, v) for k, _n, v in he.PRICE_PARTS)["lot"] / he.price_total()),
    "framing_pct": pct(he.STAGE_TOTALS["framing"] / he.price_total()),
    "profit_pct": pct(dict((k, v) for k, _n, v in he.PRICE_PARTS)["profit"] / he.price_total()),
    "hardware": usd(td.C["hardware_usd"]), "skin": usd(td.C["skin_usd"]),
    "lift_low": usd(td.C["lift_low_usd"]), "lift_high": usd(td.C["lift_high_usd"]),
    "foam": usd(td.C["foam_usd"]), "rip_ft": f"{td.C['rip_log_ft']:.0f}",
    "rip_min": f"{td.C['rip_minutes']:.0f}", "tanks": f"{td.C['rip_tanks']:g}",
    "rip_members": f"{td.C['rip_members']:.0f}", "oil_price": usd(td.C["linseed_usd_gal"]),
    "char": usd(td.C["char_usd"]), "floor": f"{D['floor_sqft']:.0f}",
    "rip_hours": f"{D['rip_min'] / 60:.1f}", "fuel_gal": f"{D['fuel_gal']:.1f}", "fuel": usd(D["fuel"]),
    "trees": f"{D['trees']:.1f}", "log_ft": f"{D['log_ft']:.0f}", "stumpage": usd(D["stumpage"]),
    "members": D["members"], "total": usd(D["total"]), "low": usd(D["low"]),
    "usd_sqft": f"${D['usd_sqft']:.2f}", "oil": usd(D["oil"]), "oil_gal": f"{D['oil_gal']:.1f}",
    "house_sqft": f"${H['usd_sqft']:.0f}", "house_same": usd(D["house_same_floor"]),
    "shell_same": usd(D["shell_same_floor"]), "shell_ratio": f"{D['shell_ratio']:.1f}",
    "loan_days": f"{D['loan_days_equal']:.0f}", "pad_days": f"{D['with_pad_days']:.0f}",
    "session_cents": f"{D['session_fuel'] * 100:.0f}",
    # every pass of the sawing: the timed one and the owner's estimates for the deeper ones
    "halve_min": f"{SAW['passes'][0]['min']:.0f}", "quarter_min": f"{SAW['passes'][1]['min']:.0f}",
    "per_quarter": f"{SAW['quarter_min']:.0f}", "slow_x": f"{SAW['slow_x']:.0f}",
    "share_pct": pct(SAW["share"]), "both_hours": f"{SAW['both_min'] / 60:.1f}",
    "area_hours": f"{SAW['area_frame_min'] / 60:.1f}",
    "w16": f"{m16['weight_lb']:.1f}", "w8": f"{m8['weight_lb']:.1f}",
    "tri16": f"{m16['triangle_lb']:.0f}", "tri8": f"{m8['triangle_lb']:.0f}",
    "b16": lb(m16["buckle_side_kn"]), "b8": lb(m8["buckle_side_kn"]),
    "side_ratio": f"{N['side_ratio']:.0f}", "c16": lb(st16["max_comp_kn"]), "margin16": f"{N['margin16']:.0f}",
    "conc_lb": f"{N['concrete_lb']:,.0f}", "conc_x": f"{N['concrete_lb'] / N['frame16_lb']:.0f}",
    "conc_margin": f"{N['conc_margin16']:.1f}", "axial": pct(st8["axial_share"]),
    "tension_edges": st8["tension_members"], "edges": N["edges"],
    "base8": lb(st8["base_ring_kn"]), "base16": lb(st16["base_ring_kn"]), "basec": lb(c16["base_ring_kn"]),
    # flipping the inner wedge
    "gap_in": f"{F['gaps'][(16, 16, False)]:.1f}", "gap_mixed_in": f"{F['gaps'][(16, 8, False)]:.2f}",
    "gap_flip": f"{F['gaps'][(16, 16, True)]:.0f}", "gap_mixed_flip": f"{F['gaps'][(16, 8, True)]:.2f}",
    "taper16": f"{F['taper_flip16']:.2f}", "taper8": f"{F['taper_flip8']:.1f}",
    "tan16": f"{F['seat16']['tan']:.2f}", "tan8": f"{F['seat8']['tan']:.2f}",
    "mu_foam": f"{fs.C['mu_foam_wood']:.1f}", "mu_wood": f"{fs.C['mu_wood_wood']:.1f}",
    "squeeze16": f"{F['seat16']['squeeze']:.0f}",
    "top_row": pct(ROWS[0]["into_seat"]), "base_row": pct(ROWS[-1]["into_seat"]),
    "gust": f"{WIND['gust_mph']:.0f}", "suction_psf": f"{WIND['suction_psf']:.0f}",
    "wind_ratio": f"{WIND['ratio']:.0f}", "panel_lb": f"{WIND['panel_lb']:.1f}",
    "panel_lift": f"{WIND['panel_suction_lb']:.0f}",
    "corners": lb(N["nest"]["corners_kn"]), "corners_x": f"{N['nest']['corners_kn'] / N['nest']['loose_kn']:.0f}",
    # room in the seams, and the steel seam
    "v8_lo": f"{min(r['opening_in'] for r in S['room8']):.2f}", "v8_hi": f"{max(r['opening_in'] for r in S['room8']):.2f}",
    "v16_hi": f"{max(r['opening_in'] for r in S['room16']):.2f}",
    "fold_a": f"{S['room8'][0]['fold_deg']:.1f}", "fold_b": f"{S['room8'][1]['fold_deg']:.1f}",
    "gap16_b": f"{min(r['gap_deg'] for r in S['room16']):.2f}",
    "liner_ft": f"{LINER['length_ft']:.0f}", "liner_w": f"{LINER['width_in']:.1f}", "liner_lb": f"{LINER['lb']:.0f}",
    "liner_usd": usd(LINER["usd"]), "bands": LINER["bands"], "band_ft": f"{LINER['band_ft']:.0f}",
    "thin_lb": f"{THIN['lb']:.0f}", "thin_usd": usd(THIN["usd"]), "thin_x": f"{S['thin_tie']['ratio']:.0f}",
    "tie_lb": f"{TIE['working_lb']:,.0f}", "worst_lb": f"{TIE['worst_lb']:,.0f}", "tie_x": f"{TIE['ratio']:.0f}",
    "base_lb": f"{TIE['base_lb']:.0f}",
    # heat
    "bare_wood": pct(HEAT["bare_wood"]), "lined_wood": pct(HEAT["lined_wood"]), "lined_cap": pct(HEAT["lined_cap"]),
    "max_gas": f"{HEAT['max_gas_lined_c']:.0f}", "creosote": f"{HEAT['creosote_c']:.0f}",
    "wood_limit": f"{HEAT['wood_limit_c']:.0f}", "no_go": f"{HEAT['no_go_c']:.0f}",
    "delay": f"{HEAT['delay_min']:.0f}", "duct_kg": f"{HEAT['duct_steel_kg']:.0f}",
    "cfm": f"{WARM['cfm']:.0f}", "jacket_c": f"{ss.C['jacket_out_c']:.0f}", "warm_wood": f"{WARM['wood_c']:.0f}",
    "fan_pa": f"{WARM['fan_pa']:.0f}", "clear_single": f"{ss.C['clear_single_in']:.0f}",
    "clear_listed": f"{ss.C['clear_listed_in']:.0f}",
    # skin
    "tubes": COAT["tubes"], "naphtha": f"{COAT['naphtha_gal']:.1f}", "coat_usd": usd(COAT["usd"]),
    "coat_share": pct(COAT["share_of_owner"]), "flash": f"{COAT['flash_c']:.0f}", "cure": f"{COAT['cure_h']:.0f}",
    "rain_gal": f"{RAIN['gal_year']:,.0f}", "rain_in": f"{RAIN['rain_in_year']:.0f}", "tank": f"{RAIN['tank_gal']:.0f}",
    "tank_fills": f"{RAIN['tank_fills']:.0f}", "hem_ft": f"{HEM['per_ft']:.0f}", "hem_lift": f"{HEM['lift_lb']:,.0f}",
    "skin_tension": f"{WIND['skin_lb_per_in']:.0f}",
    # the core
    "core_usd": usd(CORE["total"]), "column_usd": usd(CORE["column_usd"]), "core_move": usd(CORE["move_usd"]),
    "core_life": f"{CORE['life_years']:.0f}", "core_year": usd(CORE["per_year"]),
    "core_cents": f"{CORE['per_day'] * 100:.0f}", "core_hours": f"{CORE['hours']:.0f}",
    # the lift and the layers
    "depth": f"{lay['depth_in']:.0f}", "gain": f"{lay['gain']:.0f}",
    "inner_long": f"{int(lay['inner_long_in'] // 12)} feet {lay['inner_long_in'] % 12:.1f} inches",
    "hung8": f"{N['hung8_lb']:,.0f}", "hung16": f"{N['hung16_lb']:,.0f}",
    "apex_lb": lb(ap8["max_tens_kn"]), "bridle_lb": lb(br8["max_tens_kn"]),
    "lift_ratio": f"{N['lift_ratio']:.0f}", "leg_lb": lb(br8["cable_kn"][0]),
    "steel_shell": usd(STEEL_SHELL), "steel_ratio": f"{D['shell_same_floor'] / STEEL_SHELL:.1f}",
    "steel_days": f"{STEEL_SHELL / H['per_day']:.0f}",
    # the wooden key
    "kA": f"{KEY['wide']['v_deg']:.0f}", "kB": f"{KEY['tight']['v_deg']:.1f}",
    "kA2": f"{KEY['wide']['v_deg']:.2f}", "kB2": f"{KEY['tight']['v_deg']:.2f}",
    "nA": KEY["wide"]["count"], "nB": KEY["tight"]["count"],
    "k_off": f"{KEY['tight']['off16_deg']:.2f}",
    "wander": f"{kk.C['wander_in']:.2f}", "slack": f"{KEY['tight']['slack_in']:.2f}",
    "sinkA": f"{KEY['wide']['sink_in']:.1f}", "sinkB": f"{KEY['tight']['sink_in']:.2f}",
    "sinkA_per": f"{KEY['wide']['sink_per_in']:.2f}", "sinkB_per": f"{KEY['tight']['sink_per_in']:.2f}",
    "k_extra": f"{kk.C['extra_in']:.0f}",
    "coverB": f"{KEY['tight']['covers_in']:.2f}", "coverA": f"{KEY['wide']['covers_in']:.2f}",
    "k_tanB": f"{KEY['tight']['tan']:.2f}", "k_tanA": f"{KEY['wide']['tan']:.2f}",
    "sqA": f"{KEY['wide']['squeeze']:.1f}", "sqB": f"{KEY['tight']['squeeze']:.1f}",
    "key_ft": f"{KEY['wood']['trunk_ft']:.0f}", "key_h": f"{KEY['wood']['hours']:.0f}",
    "band_usd": usd(KEY["versus"]["band_usd"]),
}
g = G


def ch(number, slug, title, promise, narration, equations=(), motion=None, overlay=None):
    return Chapter(slug, f"{number:02}", title, promise, (narration,), tuple(equations),
                   max(8, len(narration.split()) / 2.5 + 1.5), (0.35, -0.9, 0.32), slug, overlay,
                   motion=motion)


def mv(does, camera, also=(), actor="builder", **more):
    return {"actor": actor, "does": does, "also": list(also), "camera": camera, **more}


CHAPTERS = (
    ch(1, "slices", "A thousand cuts, ten thousand days", "How a house is sold, and how to fight it.",
       "Everyone knows death by a thousand cuts. Owning a house is the slow version. "
       f"The builders' own survey slices an average new house into {g['slices']} slices: "
       f"the lot, {g['lot_pct']} percent of the price; the framing, {g['framing_pct']}; the profit, {g['profit_pct']}; "
       "and forty more. "
       f"Then a loan cuts what is left into {g['payments']} payments, one a month, for {g['days']} days. "
       "Slice a consumer a thousand ways over ten thousand days. This project exists to fight that, "
       "and the weapon is the opposite of a slice: bare minimums that grow. A frame you cut yourself, "
       "layers you add when you can, and parts that each do two or three jobs. Every number on screen is computed.",
       motion=mv("walk", "orbit", ("pie",))),
    ch(2, "inputs", "Declare the inputs", "What we took on trust, and from whom.",
       "Before any arithmetic, here is what this film takes on trust, and from whom. "
       f"From the owner's own receipts and plans: {g['hardware']} of hardware, {g['skin']} for the skin, "
       f"{g['lift_low']} to {g['lift_high']} for cables and lifting gear, {g['foam']} for forty foam panels, "
       f"one timed session: {g['rip_ft']} feet of quarter logs halved in {g['rip_min']} minutes on {g['tanks']} tanks of fuel, "
       "and the owner's estimate for the deeper cuts before it. "
       "Estimated by us, and labelled as estimates wherever they appear: fuel, oil, steel and silicone prices, "
       "the heat a stove sends up its chimney, and the friction of foam on wood. "
       "Published: the builders' cost survey, and the standards for steel, chimneys and wind. "
       f"The dome is the solver's: a 2V with a six-foot longest member and {g['floor']} square feet of floor.",
       (f"OWNER: hardware {g['hardware']}; skin {g['skin']}",
        f"OWNER: lifting gear {g['lift_low']}-{g['lift_high']}; foam {g['foam']}",
        f"MEASURED: {g['rip_ft']} ft halved in {g['rip_min']} min, {g['tanks']} tanks",
        f"OWNER: halve, then quarter the trunk: {td.C['halve_x']:g}x that each",
        f"ESTIMATE: steel ${ss.C['steel_usd_lb']:.2f}/lb; silicone ${sk.C['tube_usd']:.0f}/tube",
        f"ESTIMATE: flue {ss.C['flue_kw']:.0f} kW; foam on wood mu {g['mu_foam']}",
        f"SOLVER: 2V, 6 ft long member, R {R / 0.3048:.2f} ft, {g['floor']} sq ft"),
       mv("measure", "push"), "math"),
    ch(3, "order", "Foundation last", "The order is the trap.",
       "Every conventional house is built in one order, and the order is the trap. "
       f"The lot, the site work and the foundation come first: {g['before_pct']} percent of the price, "
       f"{g['before']} spent before the first stick of framing goes up. "
       "A dome turns that order upside down. It is light and it is one rigid piece, so it can be framed on the ground, "
       "hung from above while it grows, and set down on a foundation built last, when you can pay for it. "
       f"Here the foundation is a deck on piers, about {g['pad']}, and it comes at the end.",
       motion=mv("crank", "crane", ("rise",))),
    ch(4, "harvest", "The easy part", "Twenty-two minutes, timed. Then the rest.",
       f"Here is the part the owner timed. Seven quarter logs, {g['rip_ft']} feet of them, ripped in half with a chainsaw "
       f"in {g['rip_min']} minutes on {g['tanks']} tanks of fuel: {g['rip_members']} struts, about a quarter of the first frame's "
       f"{g['members']}, before the flipped inner ring. And that was the easy part. "
       f"Halving a whole trunk into half slabs takes about twice as long, {g['halve_min']} minutes for the same wood, "
       f"and quartering the slabs about as long again, {g['quarter_min']}. "
       "Cut area alone says those two passes are no more sawing than the timed one. "
       f"The owner's estimate is {g['slow_x']} times that, because a whole trunk is deep and heavy and pinches the bar. "
       f"So every quarter of the frame is {g['per_quarter']} minutes of sawing. "
       f"The first frame is about {g['rip_hours']} hours and {g['fuel_gal']} gallons of fuel, about {g['fuel']}, "
       f"and a flipped inner ring of the same wedges is as much again: {g['both_hours']} hours in all. "
       f"The wood is {g['trees']} trees, {g['log_ft']} feet of twelve-inch trunk, worth about {g['stumpage']} standing.",
       motion=mv("saw", "track", ("rip",))),
    ch(5, "forces", "Where the load goes", "Mostly an arch. Not entirely.",
       "Why wedges work comes down to where a dome sends its load. Load the solver's dome with its own wood, "
       f"a skin and {nf.C('snow_psf'):.0f} pounds of snow on every square foot of floor, and solve it as a frame: "
       f"{g['axial']} percent of the stress is plain push and pull along the members. That is the stone-arch idea, and it is mostly right. "
       f"Watch the load run down. Blue members are pushed. Amber ones are pulled: {g['tension_edges']} of the {g['edges']} edges, "
       "the whole base ring and a ring around the middle, holding the dome from spreading like a skirt. "
       f"The base ring pulls {g['base8']} pounds a wedge. Stone cannot do that. Wood and steel can.",
       motion=mv("point", "orbit", ("flow",))),
    ch(6, "sixteenth", "Half the weight", "The skinny first frame.",
       "Now the skinny first frame. Sixteenths of a log instead of eighths. "
       f"A sixteenth weighs {g['w16']} pounds at six feet, so a whole triangle is {g['tri16']} pounds against {g['tri8']}: "
       "one person carries it up a ladder. The price is sideways stiffness. A wedge is thin at its point, "
       f"and a sixteenth alone bends {g['side_ratio']} times more easily sideways. It buckles at about {g['b16']} pounds, "
       f"where an eighth holds {g['b8']}.",
       motion=mv("carry", "dolly", ("walk",))),
    ch(7, "demand", "What the dome actually asks", "Is the skinny frame the weak link?",
       "So is the skinny frame the weak link? Ask the dome. Built of sixteenths and loaded with the same snow, "
       f"its hardest-pushed member carries {g['c16']} pounds. A lone sixteenth fails at {g['b16']}: {g['margin16']} times what it is asked. "
       f"Cast two inches of concrete over the whole shell, {g['conc_lb']} pounds, and the margin is still {g['conc_margin']}. "
       "These are clear-wood values, and knots can halve them, which is why the margins must be big. "
       f"The members were never the problem. The joints are, and the base ring's pull, which concrete doubles to {g['basec']} pounds a wedge.",
       (f"1/16 dome, snow: hardest push {st16['max_comp_kn']:.2f} kN",
        f"Lone 1/16 fails at {m16['capacity_kn']:.1f} kN: x{N['margin16']:.1f}",
        f"+ {nf.C('concrete_in'):.0f} in concrete ({g['conc_lb']} lb): x{N['conc_margin16']:.1f}",
        f"Base ring: {st16['base_ring_kn']:.2f} -> {c16['base_ring_kn']:.2f} kN a wedge",
        "MODEL: clear green pine; joints not checked"),
       mv("hammer", "push"), "math"),
    ch(8, "flip", "Flip the inner wedge", "Turn the constraint inside out.",
       "Here is the owner's best idea. Nest a second ring of wedges inside each triangle, and flip it: point out, bark in. "
       f"Laid in with both points inward, two sixteenths meet at {g['gap_in']} degrees and touch along a single line. "
       f"Flip the inner one and its face lies flat against the first, {g['gap_flip']} degrees apart: full bearing, face to face. "
       "And the opening turns over. The first ring's wedges are wider outside than in, so the hole they leave narrows outward, "
       "and a panel can only lie on top of it. The flipped ring is wider inside, so its hole widens outward: a seat. "
       "Now a panel laid in from outside drops into it, and gravity holds it there.",
       (f"Both points in: faces {g['gap_in']} deg apart (line contact)",
        f"Inner ring flipped: {g['gap_flip']} deg (face to face)",
        f"1/8 in a 1/16 frame: {g['gap_mixed_in']} in, {g['gap_mixed_flip']} flipped",
        f"Hole: narrows outward; flipped, widens {g['taper16']} deg: a seat"),
       mv("lift", "orbit", ("flip", "drop_in"))),
    ch(9, "seat", "A seat that locks", "What gravity does, and what it cannot.",
       f"How well does the seat hold? Its sides lean {g['taper16']} degrees. A taper that shallow squeezes a panel "
       f"{g['squeeze16']} times harder than it is pushed, and because its slope, {g['tan16']}, is less than the friction of foam on wood, "
       f"{g['mu_foam']}, it locks: pushed in, it stays in. Flipped eighths make a steeper seat, {g['taper8']} degrees, "
       "that still locks foam but lets a wooden panel slide. "
       f"Gravity helps most at the top: a crown panel presses {g['top_row']} percent of its weight into its seat, a base panel {g['base_row']}. "
       f"And here is what no seat can do. A {g['gust']} mile-an-hour gust sucks on the crown at {g['suction_psf']} pounds a square foot, "
       f"{g['wind_ratio']} times a foam panel's weight. The skin goes on over the panels to hold them in.",
       motion=mv("lift", "crane", ("drop_in",))),
    ch(10, "room", "Sixteenths seal, eighths breathe", "Where the seams have room.",
       "Between two triangles is a seam, and its shape decides what it can carry. "
       "The gap in a seam is the wedge's angle less the fold between the two panels. "
       f"With eighths, the seams open into a V {g['v8_lo']} to {g['v8_hi']} inches across: room for a duct. "
       f"With sixteenths the fold nearly uses the whole angle, and the seam closes to {g['v16_hi']} of an inch or less: "
       "tight as a weather seal, with no room inside. So choose by job. Sixteenths for the tightest seams and the best seat. "
       "Eighths where the seams should breathe.",
       (f"Seam V = wedge angle - fold ({g['fold_a']}, {g['fold_b']} deg)",
        f"Eighths (45 deg): {g['v8_lo']}-{g['v8_hi']} in across",
        f"Sixteenths (22.5 deg): {g['v16_hi']} in or less",
        "Tight seams, or seams that breathe"),
       mv("measure", "push", ("flow",))),
    ch(11, "steel", "The steel seam", "One part, four jobs.",
       "Now cap every seam's V from the inside with a steel liner, wide enough that its edges fold up round both wedges' points, "
       f"and band the pair to it all the way round, every foot: {g['bands']} bands. The capped V becomes a duct the length of every seam. "
       "The liner goes up first, so it is the starting point and the line each triangle is fitted to. "
       f"And it is a tie: an eighth-inch bar works at {g['tie_lb']} pounds, {g['tie_x']} times the hardest pull any edge of the frame sees, "
       f"even under concrete. The base ring's {g['base_lb']} pounds is nothing to it. "
       f"The price: {g['liner_ft']} feet of bar, {g['liner_lb']} pounds, {g['liner_usd']} with the bands. "
       f"Sixteen-gauge sheet halves it, {g['thin_usd']}, and is still {g['thin_x']} times the pull.",
       (f"Liner: {g['liner_ft']} ft x {g['liner_w']} in x 1/8 in = {g['liner_lb']} lb",
        f"Bands: {g['bands']}, {g['band_ft']} ft; total {g['liner_usd']}",
        f"Works at {g['tie_lb']} lb vs worst edge {g['worst_lb']} lb: x{g['tie_x']}",
        f"16 gauge: {g['thin_lb']} lb, {g['thin_usd']}, x{g['thin_x']}"),
       mv("strap", "orbit", ("band", "flow"))),
    ch(12, "heat", "Warm air, not smoke", "Testing the heat sink.",
       "The owner's plan was to pipe the stove's smoke through those steel ducts, trusting the metal to soak up the heat before the wood felt it. "
       f"Here is the test. Wood is an insulator, so a duct's wooden walls settle near the gas: {g['bare_wood']} percent of its rise above the room. "
       f"Line the whole V in steel, and the steel spreads heat to the room, but the wood still sits at {g['lined_wood']} percent. "
       f"To keep wood under {g['wood_limit']} degrees, the gas must stay under {g['max_gas']}. Smoke below {g['creosote']} leaves creosote. "
       f"That leaves {g['no_go']} degrees with no safe setting, and the steel's mass only delays it {g['delay']} minutes. "
       f"So the smoke goes up a listed chimney through the core, {g['clear_listed']} inches clear of wood. "
       f"A jacket on that chimney warms clean air to {g['jacket_c']} degrees, and a small fan sends {g['cfm']} cubic feet a minute down the seams. "
       f"The wood stays near {g['warm_wood']}. The stove heats the room, the frame, and the pot on top.",
       (f"Bare V: wood at {g['bare_wood']}% of the gas's rise",
        f"Steel-lined: wood {g['lined_wood']}%, cap {g['lined_cap']}%",
        f"Wood <= {g['wood_limit']} C needs gas <= {g['max_gas']} C; creosote < {g['creosote']} C",
        f"No safe setting: {g['no_go']} C; heat sink buys {g['delay']} min",
        f"Warm air: {g['cfm']} cfm at {g['jacket_c']} C, wood {g['warm_wood']} C, fan {g['fan_pa']} Pa"),
       mv("stir", "crane", ("flow",))),
    ch(13, "key", "The wooden key", "No metal: a wedge that fits a range.",
       "Now the version with no metal. Fill each seam's V with a wooden key sawn to the V's own angle: "
       f"{g['kA']} degrees in the {g['nA']} wider seams, {g['kB']} in the other {g['nB']}, a plain sixteenth of the same log. "
       "A key is a wedge, so it fits a range, not a value: drive it in until it bites. "
       f"A freehand cut can wander {g['wander']} of an inch, so a seam can come out {g['slack']} of an inch wide. "
       f"The key just sinks {g['sinkA']} to {g['sinkB']} inches further, and the error is gone. "
       "Its slope is under the friction of wood on wood, so it stays where it is driven, pressing the triangles apart against their bands. "
       "So the frame can be cut fast and rough: the key, not the saw, makes the seam fit. "
       f"The price is {g['key_ft']} feet of trunk and about {g['key_h']} more hours of sawing, "
       f"and the only cash is the bands, {g['band_usd']}, against {g['liner_usd']} for the steel. "
       "What it gives up: a solid seam carries no air, and with no steel tie the joints take the base ring's pull, as they did before.",
       (f"Key = V: {g['kA2']} deg (x{g['nA']}), {g['kB2']} deg (x{g['nB']})",
        f"{g['kB2']} deg = a sixteenth + {g['k_off']} deg",
        f"Sinks 1/(2 tan V/2): {g['sinkA_per']}-{g['sinkB_per']} in per in",
        f"Freehand {g['wander']} in/face: seam +{g['slack']}, key +{g['sinkA']}-{g['sinkB']}",
        f"{g['k_extra']} in extra length: takes {g['coverB']}-{g['coverA']} in",
        f"Stays: tan {g['k_tanB']}-{g['k_tanA']} < mu {g['mu_wood']}; squeeze x{g['sqA']}-{g['sqB']}",
        f"Wood {g['key_ft']} ft of trunk, {g['key_h']} h; cash: bands {g['band_usd']}",
        f"Steel {g['liner_usd']} ({g['thin_usd']} 16 ga): also duct and tie"),
       mv("hammer", "push", ("drive", "band"))),
    ch(14, "layers", "A dome inside a dome", "Depth, not thickness.",
       "Here is where layers get their real power. "
       f"A second dome, set {g['depth']} inches inside the first and tied to it at every hub, is the same 2V scaled down: "
       f"its long member is {g['inner_long']}. Two thin layers a foot apart bend like the two flanges of a beam: "
       f"about {g['gain']} times stiffer than one. That is the cheapest strength there is: not thicker sticks, but depth. "
       "Wire, rebar, wood, concrete dams and a closing layer can each go inward or outward, in the order you can afford. "
       "One rule: concrete goes on after the lift, never before.",
       motion=mv("walk", "orbit", ("rise",))),
    ch(15, "lift", "Lift it from above", "Three trees and a hook.",
       f"Then the lift that makes foundation-last possible. The eighth-log dome with its skin weighs about {g['hung8']} pounds. "
       f"Hang it from the apex alone and each wedge up there is pulled with {g['apex_lb']} pounds. "
       f"Hang it by five legs to the ring of hubs below the apex, and the worst pull falls to {g['bridle_lb']}, "
       f"{g['lift_ratio']} times less, each leg carrying {g['leg_lb']}. Anchor the hook to three trees and winch it up. "
       "Size every cable, shackle and winch for the full weight with a safety factor, and keep everyone out from under it.",
       (f"Hung (1/8 + skin): {ap8['total_kn']:.1f} kN = {g['hung8']} lb",
        f"Apex only: {g['apex_lb']} lb a wedge",
        f"Five-leg bridle: {g['bridle_lb']} lb, x{N['lift_ratio']:.1f} less",
        f"Each leg: {g['leg_lb']} lb at {br8['cable_deg'][0]:.0f} deg"),
       mv("crank", "crane", ("rise",))),
    ch(16, "skin", "A skin that comes off", "It sheds rain, catches it, and lets go.",
       "Then the skin. Twelve-ounce cotton duck, sprayed with silicone dissolved in naphtha. "
       "The solvent carries the silicone into every fibre and evaporates, and the silicone cures in place. "
       "It is an impregnation, not a coating on top: the cloth turns darker, then stays cloth. It folds, it breathes, "
       "and it never glues itself to the frame, which is the point. It comes off, to re-treat, or to let out the hem when the house grows. "
       f"Two coats take about {g['tubes']} tubes of silicone and {g['naphtha']} gallons of naphtha, {g['coat_usd']}. "
       f"Naphtha lights below room temperature, about {g['flash']} degrees: spray outdoors, with the stove cold, and let it cure {g['cure']} hours. "
       f"Then rain beads and runs off, and {g['rain_in']} inches a year off this skin is {g['rain_gal']} gallons into the tank. "
       f"In a {g['gust']} mile-an-hour gust its hem holds {g['hem_ft']} pounds a foot, so tie it down well.",
       (f"Two coats: {g['tubes']} tubes + {g['naphtha']} gal naphtha = {g['coat_usd']}",
        f"Naphtha flash point ~{g['flash']} C: outdoors, stove cold",
        f"Rain: {g['rain_in']} in/yr -> {g['rain_gal']} gal, a {g['tank']} gal tank x{g['tank_fills']}",
        f"Gust: {g['hem_ft']} lb per foot of hem"),
       mv("spray", "track", ("spray", "rain"))),
    ch(17, "core", "The column in the middle", "Everything one person needs, and it moves.",
       "Inside stands the utility core: one robust column carrying every service one person needs. "
       f"Water in, filtered; a tankless heater; a shower; a sink; drains to a grey tank with its pump-out; and the power. "
       f"Built as this project's core and its modules, it is {g['core_usd']}, about {g['core_hours']} hours of work once practised. "
       f"It is the expensive part, so it is the part you keep. Unbolting it, capping the lines and setting it up in the next house costs about {g['core_move']}, "
       f"and it serves {g['core_life']} years: {g['core_year']} a year, {g['core_cents']} cents a day. "
       "The chimney rises through it, so in the owner's words: I don't come down the chimney, but I do shower in it.",
       (f"Column {g['column_usd']} + shower, heater, sink, grey tank = {g['core_usd']}",
        f"Move it: {g['core_move']}; life {g['core_life']} years",
        f"{g['core_year']} a year = {g['core_cents']} cents a day"),
       mv("lift", "orbit", ("flow",))),
    ch(18, "parts", "Every part, two jobs", "Fewer parts, each doing more.",
       "Step back and count the jobs. The wedge is the frame, and flipped, the seat. "
       "The steel seam is the duct, the jig, the tie, and the radiator; where there is no steel, the wooden key is the seal, the shim and the lock. "
       "The stove heats the room, the frame and the pot. The skin is the roof, the gutter and a coat you can let out. "
       "The core carries every service and moves with you. Each part bought once, doing two or three jobs, "
       "and every one of them can grow. That is how you fight a thousand cuts: fewer parts, each doing more.",
       motion=mv("walk", "orbit", ("glow", "flow"))),
    ch(19, "ledger", "The whole bill", "Every dollar, and what is not in it.",
       f"So here is the whole bill. Trees: your own. Saw fuel for the whole frame: about {g['fuel']}. Hardware, {g['hardware']}. "
       f"Lifting gear, up to {g['lift_high']}. Skin, {g['skin']}. Foam, {g['foam']}. Liners from old clothes. "
       f"Linseed oil, about {g['oil']}. Propane to char the frame, {g['char']}. "
       f"The owner's shell: about {g['total']}, {g['usd_sqft']} a square foot of floor. "
       f"With the steel seams in sixteen gauge, {g['steel_shell']}. Not in it: land, the floor, a door, windows, and the owner's hours. "
       f"The core is its own line, {g['core_usd']}, and the foundation comes last, about {g['pad']}.",
       tuple(f"{name}: {usd(v)}" for name, v, _what in D["lines"] if v > 0)
       + (f"SHELL {g['total']}; + steel seams (16 ga) = {g['steel_shell']}",
          f"CORE {g['core_usd']}; PAD {g['pad']} (last)",
          "NOT IN IT: land, floor, door, windows, labour"),
       mv("measure", "pull"), "math"),
    ch(20, "compare", "Against the house", "Shell against shell.",
       "Now the comparison, and a fair one: the same jobs against the same jobs. "
       "The survey's frame, sheathing, roof, siding and insulation, at its own rates, for this floor: "
       f"{g['shell_same']}. That is {g['shell_ratio']} times the owner's shell, and {g['steel_ratio']} times it with the steel seams. "
       f"Against the whole finished house at {g['house_sqft']} a square foot, {g['house_same']}, it is not a fair fight, so we do not count it. "
       f"And the loan: {g['per_day']} a day for {g['days']} days. The whole shell costs what that loan costs in {g['loan_days']} days. "
       f"With the steel, {g['steel_days']}.",
       (f"Same jobs: ${H['shell_usd_sqft']:.0f}/sq ft x {g['floor']} = {g['shell_same']}",
        f"Owner's shell {g['total']}: x{g['shell_ratio']}; with steel {g['steel_shell']}: x{g['steel_ratio']}",
        f"Whole house {g['house_same']}: not the same job",
        f"Loan: {g['per_day']} a day; shell = {g['loan_days']} days ({g['steel_days']} with steel)"),
       mv("think", "pull"), "math"),
    ch(21, "challenge", "Beat it", "Please do.",
       "That is the method. Two trees and a chainsaw. A skinny frame light enough to carry, a flipped ring that makes every triangle a seat, "
       "steel seams that warm the frame and hold it together, a skin that comes off, a core that moves with you, "
       "and the foundation last, when you can pay for it. The owner thinks it cannot be beaten for money, calories or time, "
       f"and says so plainly: if you think otherwise, prove it. Please do. Frame {g['floor']} square feet of shelter on "
       f"{g['fuel_gal']} gallons of fuel and {g['total']} of cash, and show us. "
       "Until then, they slice you a thousand ways over ten thousand days. Slice the log instead.",
       motion=mv("cheer", "crane", ("glow", "rip"))),
)


# ----------------------------------------------------------------------
# The web stage: everything stage_thousand.js draws, from the code above
# ----------------------------------------------------------------------

def _cue_fraction(slug: str, phrase: str) -> float:
    """Where a phrase falls in the chapter's spoken text (promise, then narration), 0..1."""
    c = next(c for c in CHAPTERS if c.slug == slug)
    spoken = f"{c.promise}\n\n{' '.join(c.narration)}"
    i = spoken.lower().find(phrase.lower())
    assert i >= 0, (slug, phrase)
    return i / len(spoken)


def _pie() -> dict:
    total = he.price_total()
    rows = []
    for key, name, dollars in he.PRICE_PARTS:
        if key == "construction":
            for stage, sname in he.STAGES:
                rows.append({"key": stage, "label": sname, "share": he.STAGE_TOTALS[stage] / total, "build": True})
        else:
            rows.append({"key": key, "label": name, "share": dollars / total, "build": False})
    cues = [{"key": k, "at": _cue_fraction("slices", phrase)} for k, phrase in
            (("lot", "the lot,"), ("framing", "the framing"), ("profit", "the profit"))]
    return {"slices": rows, "cues": cues, "payments_at": _cue_fraction("slices", "then a loan"),
            "fight_at": _cue_fraction("slices", "this project exists")}


def _cue(slug: str, phrase: str) -> list:
    """A cue for the stage: the phrase (found again in the chapter's own words when it plays) and
    where it falls in them, the fallback when it plays under other words (a teaser beat)."""
    return [phrase, _cue_fraction(slug, phrase)]


def _harvest() -> dict:
    """Every pass of the sawing as a bar that builds when it is said: the owner's minutes, and what
    cut area alone would give (the ghost bar), with the phrase that cues each."""
    def cue(phrase):
        return _cue("harvest", phrase)
    bars = []
    for p, phrase in zip(SAW["passes"], ("halving a whole trunk", "quartering the slabs", "ripped in half")):
        tag = {"halve": "HALVE", "quarter": "QUARTER", "eighth": "TIMED"}[p["key"]]
        bars.append({"key": p["key"], "label": f"{tag} {p['min']:.0f} MIN", "min": p["min"],
                     "area_min": p["area_min"], "timed": p["timed"], "cue": cue(phrase)})
    a = SAW["passes"]
    return {"bars": bars,
            "rips": {"eighth": [cue("seven quarter logs"), cue("and that was the easy part")],
                     "halve": [cue("halving a whole trunk"), cue("and quartering the slabs")],
                     "quarter": [cue("and quartering the slabs"), cue("cut area alone")]},
            "area": cue("cut area alone"), "area_label": f"CUT AREA ALONE: {a[0]['area_min']:.0f} + {a[1]['area_min']:.0f} MIN",
            "totals": [cue("so every quarter"), cue("the first frame is about"), cue("flipped inner ring of the same")]}


def _key() -> dict:
    """The key demonstration: one B seam drawn three times, as cut and then a quarter and a half inch
    wide, each with its key driven home; every offset is the module's own."""
    k = KEY["tight"]
    demo = [0.0, kk.C["wander_in"], k["slack_in"]]
    names = ("AS DRAWN", f"+{demo[1]:.2f} IN WIDE: KEY +{demo[1] * k['sink_per_in']:.2f}",
             f"+{demo[2]:.2f} IN WIDE: KEY +{demo[2] * k['sink_per_in']:.2f}")
    return {"v_deg": k["v_deg"], "depth_in": k["depth_in"], "extra_in": kk.C["extra_in"],
            "sink_per_in": k["sink_per_in"], "slack_in": demo, "labels": list(names),
            "drive": [_cue("key", "drive it in"), _cue("key", "a freehand cut"), _cue("key", "the key just sinks")],
            "bands": _cue("key", "against their bands"), "lock": _cue("key", "its slope"),
            "cash": _cue("key", "the only cash")}


def _v(a) -> list:
    return [round(float(x), 5) for x in a]


def web_stage() -> dict:
    """The film's stage data: the Cabin World's landmarks, the solver's dome in the world, and every
    scene's computed figures. Distances in metres, z up, the deck top at the landmarks' height."""
    pines = sorted((p for p in __import__("two_v_demo.cabin_stage", fromlist=["pines"]).pines()),
                   key=lambda t: math.hypot(t[0], t[1]))[:46]
    vw = V + M.dome_centre
    tension = {}
    res = nf.solve(8, "standing")
    for m in res["members"]:
        tension[(min(m["a"], m["b"]), max(m["a"], m["b"]))] = float(m["axial_n"]) / 1000.0
    base = [i for i, e in enumerate(EDGES) if abs(V[e[0], 2]) < 1e-6 and abs(V[e[1], 2]) < 1e-6]
    return {
        "module": "/static/stage_thousand.js",
        "lm": {k: (_v(v) if hasattr(v, "__len__") else float(v)) for k, v in vars(M).items()},
        "dome": {"verts": [_v(p) for p in vw], "edges": [list(map(int, e)) for e in EDGES],
                 "faces": [list(map(int, f)) for f in FACES], "radius": R,
                 "axial": [tension.get(tuple(e), 0.0) for e in EDGES], "base": base},
        "pines": [[round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[3]), 2)] for p in pines],
        "pie": _pie(),
        "wedges": {str(n): [[y * nf.IN, z * nf.IN] for y, z in nf.sector_outline(n, arcs=16)] for n in (16, 8, 4)},
        "rows": [{"z": r["height_m"], "into": r["into_seat"], "tilt": r["tilt_deg"]} for r in ROWS],
        "seam": {"v8": [list(p) for p in ss.cf.v_polygon(S["room8"][1]["seam"])],
                 "gap8": S["room8"][1]["gap_deg"], "gap16": S["room16"][1]["gap_deg"],
                 "opening8": S["room8"][1]["opening_in"], "tab_in": ss.C["tab_in"], "bar_in": ss.C["bar_in"],
                 "depth_in": S["room8"][1]["depth_in"]},
        "harvest": _harvest(),
        "key": _key(),
        "heat": {"bare": HEAT["bare_wood"], "lined": HEAT["lined_wood"], "cap": HEAT["lined_cap"],
                 "max_gas": HEAT["max_gas_lined_c"], "creosote": HEAT["creosote_c"], "wood": HEAT["wood_limit_c"]},
        "lift": {"height": 1.3, "legs": 5},
        "layer": {"depth_m": lay["depth_in"] * nf.IN},
        "compare": {"values": [D["total"], STEEL_SHELL, D["shell_same_floor"]],
                    "labels": [f"SHELL {g['total']}", f"+ STEEL {g['steel_shell']}", f"SAME JOB {g['shell_same']}"]},
        "labels": {
            "slices": [f"{g['slices']} SLICES", f"{g['payments']} PAYMENTS", f"{g['days']} DAYS"],
            "order": [f"{g['before_pct']}% OF THE PRICE BEFORE THE FIRST STICK", f"FOUNDATION LAST: {g['pad']}"],
            "harvest": [f"{g['per_quarter']} MIN = {g['rip_members']} STRUTS", f"FIRST FRAME {g['rip_hours']} H, {g['fuel_gal']} GAL",
                        f"WITH THE INNER RING {g['both_hours']} H"],
            "key": [f"LOCKS: TAN {g['k_tanA']} < {g['mu_wood']}", f"BANDS ONLY {g['band_usd']}  (STEEL {g['liner_usd']})"],
            "forces": [f"PUSHED", f"PULLED: {g['tension_edges']} OF {g['edges']}", f"BASE RING {g['base8']} LB"],
            "sixteenth": [f"1/16: {g['w16']} LB", f"1/8: {g['w8']} LB", f"TRIANGLE {g['tri16']} LB"],
            "flip": [f"BOTH IN: {g['gap_in']} DEG", f"FLIPPED: {g['gap_flip']} DEG", "A SEAT, OPEN OUTWARD"],
            "seat": [f"LOCKS: {g['tan16']} < {g['mu_foam']}", f"CROWN {g['top_row']}%  BASE {g['base_row']}%",
                     f"GUST: {g['wind_ratio']}x THE PANEL"],
            "room": [f"EIGHTHS: {g['v8_lo']}-{g['v8_hi']} IN", f"SIXTEENTHS: {g['v16_hi']} IN"],
            "steel": [f"{g['bands']} BANDS", f"TIE x{g['tie_x']}", f"{g['liner_usd']}  ({g['thin_usd']} IN 16 GA)"],
            "heat": [f"WOOD {g['lined_wood']}% OF THE GAS", f"NO SAFE SETTING: {g['no_go']} C",
                     f"WARM AIR {g['jacket_c']} C, WOOD {g['warm_wood']} C", "CHIMNEY UP THE CORE"],
            "layers": [f"{g['depth']} IN DEEP", f"x{g['gain']} STIFFER"],
            "lift": [f"{g['hung8']} LB", f"APEX ONLY {g['apex_lb']} LB", f"FIVE LEGS {g['bridle_lb']} LB"],
            "skin": [f"{g['tubes']} TUBES + {g['naphtha']} GAL", f"FLASH ~{g['flash']} C: OUTDOORS",
                     f"{g['rain_gal']} GAL A YEAR"],
            "core": [f"{g['core_usd']}", f"MOVE {g['core_move']}", f"{g['core_cents']} CENTS A DAY"],
            "parts": ["WEDGE: FRAME + SEAT", "STEEL SEAM: DUCT + JIG + TIE", "STOVE: ROOM + FRAME + POT",
                      "SKIN: ROOF + GUTTER + COAT", "CORE: EVERY SERVICE, MOVES"],
            "challenge": [f"{g['fuel_gal']} GAL", f"{g['total']} CASH", "BEAT IT"],
        },
    }


def web_equations() -> dict[str, list[str]]:
    """The sheets: each chapter's own lines (already computed above)."""
    return {c.slug: list(c.equations) for c in CHAPTERS if c.equations}


SHEET_TITLES = {"inputs": "WHAT WE TOOK ON TRUST", "demand": "WHAT THE DOME ASKS", "flip": "THE FACES",
                "room": "ROOM IN THE SEAMS", "steel": "THE STEEL SEAM", "heat": "THE HEAT TEST", "key": "THE WOODEN KEY",
                "lift": "THE LIFT", "skin": "THE SKIN", "core": "THE CORE", "ledger": "THE WHOLE BILL",
                "compare": "SHELL AGAINST SHELL"}


# ----------------------------------------------------------------------
# Proof
# ----------------------------------------------------------------------

BANNED = ("figure of speech", "rhetorical", "just an expression")


def validate_cabin_ten_thousand_days() -> None:
    slugs = [c.slug for c in CHAPTERS]
    assert len(set(slugs)) == len(slugs) == 21
    assert [c.number for c in CHAPTERS] == [f"{i:02}" for i in range(1, 22)]
    for c in CHAPTERS:
        text = " ".join(c.narration).lower()
        assert not any(b in text for b in BANNED), (c.slug, "the motto is not a figure of speech")
        for word in (" he ", " his ", " him ", " she ", " her "):
            assert word not in f" {text} ", (c.slug, word)
        assert c.motion and c.motion.get("does") and c.motion.get("camera"), c.slug
        for line in c.equations:
            assert len(line) <= 66, (c.slug, line)
    # the figures that carry the argument are the modules' own
    assert g["gap_flip"] == "0" and float(g["gap_in"]) == 22.5
    assert int(g["no_go"]) > 0 and int(g["warm_wood"]) < int(g["wood_limit"])
    assert float(g["v16_hi"]) < 1.0 < float(g["v8_lo"])
    assert STEEL_SHELL < D["shell_same_floor"]
    assert g["slow_x"] == "4" and g["per_quarter"] == "110", "the owner's sawing estimates"
    assert float(g["rip_hours"]) > float(g["area_hours"]), "the deep cuts are slower than cut area says"
    assert KEY["tight"]["off16_deg"] < 0.1 and all(k["locks"] for k in KEY["keys"])
    assert KEY["tight"]["covers_in"] > KEY["tight"]["slack_in"], "the key swallows a freehand cut's error"
    pie = _pie()
    assert abs(sum(s["share"] for s in pie["slices"]) - 1) < 1e-5     # the survey's stages add to $1 under its construction line
    assert [c["at"] for c in pie["cues"]] == sorted(c["at"] for c in pie["cues"])
    stage = web_stage()
    assert len(stage["dome"]["edges"]) == N["edges"] and len(stage["dome"]["base"]) == 10
    assert set(stage["labels"]) <= set(slugs)
    print(f"cabin_ten_thousand_days OK: {len(CHAPTERS)} chapters, every one with a motion and a camera move; "
          f"{sum(1 for c in CHAPTERS if c.equations)} sheets")


def report() -> str:
    return "\n".join(f"{c.number} {c.slug:10s} {c.motion['does']:8s} {c.motion['camera']:6s} "
                     f"{'+'.join(c.motion['also']):14s} {c.title}" for c in CHAPTERS)


CABIN_TEN_THOUSAND_DAYS_LESSON = Lesson(
    key="cabin_ten_thousand_days", brand="DOMESIM",
    title="A Thousand Ways, Ten Thousand Days: The House You Grow Into",
    chapters=CHAPTERS, selftest=validate_cabin_ten_thousand_days, report=report,
    snapshot_prefix="cabin_ten_thousand_days", ground="off", engine="web",
    audio_bed="beds/cabin-explained", audio_bed_gain=0.12,
)


if __name__ == "__main__":
    validate_cabin_ten_thousand_days()
    print(report())
