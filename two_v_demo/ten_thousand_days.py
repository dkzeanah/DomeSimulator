"""A thousand ways over ten thousand days: the project's problem statement, and its ledger.

The owner's line (2026-11-28), the theme of this film and of the productions after it:

    *Housing is sold to "slice a consumer a thousand ways over ten thousand days."*

This module is where that line meets numbers, so any film that uses it quotes the same
functions. It holds two ledgers and keeps them apart:

**The house as sold.** NAHB's 2024 cost survey (already in :mod:`house_economics`): the
price in seven parts and the building in 36 line items, and what has to be paid before a
single stick of framing goes up -- the lot, the site work and the foundation. Then the
loan: a thirty-year mortgage at the author's 6.5 percent (:mod:`why_build_economics`) on
the survey's average price with a declared twenty percent down, which is about 10,957
days of payments. "A thousand ways" is the slogan; the counts on screen are the counted
ones (the survey's line items, 360 payments), and the film says so.

**The dome as the owner is building it.** The owner's own receipts and plans -- hardware,
the duck-cloth skin, the lifting gear, forty foam panels -- labelled as the owner's, beside
what can be computed: the wood from the solver's dome and the methodology's blanks, the
ripping time and fuel scaled from the owner's one timed session, the linseed oil from
:mod:`linseed_oil`'s allowance, and the foundation, last, from :mod:`pad_deck`.

What it does not count, and the film says so on screen: land, the floor, a door and
windows, plumbing, wiring and the owner's labour. The comparison against the house is
therefore made twice: against the whole house per square foot (flattering, and unfair),
and against only the same jobs -- frame, sheathing, roof, siding, insulation -- at the
survey's rates for the dome's floor area (the fair one).

    py -3.12 -m two_v_demo.ten_thousand_days
"""

from __future__ import annotations

import math
from functools import lru_cache

SLOGAN = "Slice a consumer a thousand ways over ten thousand days."
SLOGAN_SHORT = "A thousand ways. Ten thousand days."
SLOGAN_SOURCE = "the owner, 2026-11-28"

OWNER, MEASURED, ESTIMATE, DECIDED = "owner", "measured", "estimate", "decided"

# name, value, unit, kind, reason. Owner figures are the owner's own words of 2026-11-28.
CONSTANTS = (
    ("hardware_usd", 100.0, "USD", OWNER, "Spent so far on hardware for the frame."),
    ("skin_usd", 750.0, "USD", OWNER,
     "Bought (2026-12-14): the duck cloth, $250, and the naphtha, silicone and sprayer, $500. "
     "Planned at $600 on 2026-11-28."),
    ("cloth_usd", 250.0, "USD", OWNER, "Bought (2026-12-14): 12 oz duck, 6 ft x 30 yd."),
    ("coat_usd", 500.0, "USD", OWNER, "Bought (2026-12-14): naphtha, 24 tubes of silicone, a cordless sprayer."),
    ("harvest_gas_gal", 3.0, "gal", OWNER, "Saw gas for every log harvested for the frame, at most (2026-12-14)."),
    ("harvest_gas_usd", 20.0, "USD", OWNER, "What that gas cost (2026-12-14)."),
    ("harvest_trees", 2.0, "trees", OWNER, "Pines felled for all 120 struts, 48 ft of trunk each (2026-12-14)."),
    ("lift_low_usd", 200.0, "USD", OWNER, "Cables and winches for hoisting triangles and the whole dome: low end."),
    ("lift_high_usd", 500.0, "USD", OWNER, "The same, high end, with every tool bought."),
    ("foam_usd", 440.0, "USD", OWNER, "Planned: 40 foam panels from Lowe's, one between each triangle's members."),
    ("liner_usd", 0.0, "USD", OWNER, "Liners quilted from recycled clothing, t-shirts and denim: no cash."),
    ("rip_minutes", 22.0, "min", MEASURED, "The owner's timed session: halving quarter logs into eighths."),
    ("rip_log_ft", 70.0, "ft of quarter log", MEASURED, "What that session ripped, by the owner's count."),
    ("rip_members", 28.0, "members", MEASURED, "Struts that session produced: seven quarter logs, halved, each half cut in two."),
    ("rip_tanks", 1.25, "tanks", MEASURED, "Fuel that session used: five quarters of the saw's tank."),
    ("halve_x", 2.0, "x the session", OWNER,
     "Halving whole trunks into half slabs: twice the timed session's time for the same wood. "
     "The owner's estimate (2026-11-28): the timed pass is the easiest part of the sawing."),
    ("quarter_x", 2.0, "x the session", OWNER,
     "Quartering the half slabs: the same time again as halving them. The owner's estimate (2026-11-28)."),
    ("saw_tank_l", 0.5, "litres", ESTIMATE, "A typical 50-60 cc saw's fuel tank; the owner's saw was not measured."),
    ("linseed_usd_gal", 30.0, "USD per US gal", ESTIMATE, "Boiled linseed oil by the gallon, a store-shelf estimate."),
    ("char_usd", 25.0, "USD", ESTIMATE, "Propane for charring the frame with a weed torch: one 20 lb cylinder."),
    ("down_share", 0.20, "of the price", DECIDED, "The down payment on the comparison house."),
)
C = {name: value for name, value, *_ in CONSTANTS}


# ----------------------------------------------------------------------
# The house as sold
# ----------------------------------------------------------------------

def _he():
    from . import house_economics as he
    return he


def loan_days(years: float | None = None) -> float:
    """Days in a loan's term, on the Gregorian calendar's average year."""
    from . import why_build_economics as wb
    years = wb.value("why_mortgage_years") if years is None else years
    return years * 365.2425


def payment(principal: float, rate: float, years: float) -> float:
    """Level monthly payment of a fixed-rate loan."""
    i, n = rate / 12, round(years * 12)
    return principal * i / (1 - (1 + i) ** -n)


@lru_cache(maxsize=1)
def house() -> dict:
    """NAHB's average new house: its slices, its early buy-in, and the loan that buys it."""
    from . import why_build_economics as wb
    he = _he()
    price = he.price_total()
    parts = {k: d for k, _n, d in he.PRICE_PARTS}
    before_frame = parts["lot"] + he.STAGE_TOTALS["site"] + he.STAGE_TOTALS["foundations"]
    rate, years = wb.value("why_mortgage_rate"), wb.value("why_mortgage_years")
    down = price * C["down_share"]
    loan = price - down
    monthly = payment(loan, rate, years)
    paid = monthly * round(years * 12)
    days = loan_days(years)
    sqft = he.value("nahb_finished_sqft")
    shell_keys = ("frame", "trusses", "sheathing", "metal", "framing_other",
                  "wall_finish", "roofing", "insulation")
    shell = sum(he.ITEM_BY_KEY[k].dollars for k in shell_keys)
    return {"price": price, "sqft": sqft, "usd_sqft": price / sqft,
            "parts": len(he.PRICE_PARTS), "items": len(he.ITEMS),
            "slices": len(he.PRICE_PARTS) + len(he.ITEMS), "payments": round(years * 12),
            "lot": parts["lot"], "site": he.STAGE_TOTALS["site"],
            "foundations": he.STAGE_TOTALS["foundations"],
            "before_frame": before_frame, "before_frame_share": before_frame / price,
            "foundation_share": he.STAGE_TOTALS["foundations"] / price,
            "rate": rate, "years": years, "down": down, "loan": loan, "monthly": monthly,
            "paid": paid, "interest": paid - loan, "days": days, "per_day": paid / days,
            "shell_items": len(shell_keys), "shell_usd": shell, "shell_usd_sqft": shell / sqft,
            "mh_usd_sqft": he.value("mhs_2023_usd_per_sqft")}


# ----------------------------------------------------------------------
# The dome as it is being built
# ----------------------------------------------------------------------

def rip_share_of_last_cut(splits: int = 8) -> float:
    """What share of all the ripping is the last pass (quarters into eighths).

    Per foot of log: halving cuts a full diameter, 2R. Every later pass doubles the
    pieces and each new cut runs one radius, R: quarters add 2R, eighths 4R. The last
    pass is always half of everything sawn.
    """
    passes = int(round(math.log2(splits)))
    depth = [2.0] + [2.0 ** (k - 1) for k in range(2, passes + 1)]
    return depth[-1] / sum(depth)


#: The passes that turn a trunk into the timed session's eighths, in the order they are sawn.
PASSES = (("halve", "Halve the trunk", "halve_x"), ("quarter", "Quarter the halves", "quarter_x"),
          ("eighth", "Halve the quarters", None))


@lru_cache(maxsize=1)
def sawing() -> dict:
    """The sawing that makes the frame, pass by pass.

    The owner timed the last pass -- quarter logs halved into eighths: 22 minutes for 70 feet,
    28 struts, about a quarter of the first frame's members (the flipped inner ring is more again).
    That is the easiest part. The owner's estimates for the passes before it: halving a whole trunk
    into half slabs takes twice the session's time for the same wood, and quartering the slabs the
    same again. Cut area alone (:func:`rip_share_of_last_cut`) says those two passes together saw no
    more than the timed one; the estimate is four times that, because a full trunk is deep and heavy
    and pinches the bar. The film shows both, and builds the ledger on the estimate.
    """
    import seed_model as seed

    session = C["rip_minutes"]
    passes = [{"key": k, "label": name, "min": session * (C[x] if x else 1.0), "timed": x is None,
               "area_min": 0.0} for k, name, x in PASSES]
    # by cut area alone: per foot of trunk, halving saws 2R, quartering 2R, the timed pass 4R
    depth = [2.0, 2.0, 4.0]
    for p, d in zip(passes, depth):
        p["area_min"] = session * d / depth[-1]
    quarter = sum(p["min"] for p in passes)                 # what made the session's struts
    members = seed.seed_geometry().member_count
    share = C["rip_members"] / members                      # those struts' share of the first frame
    frame = quarter / share
    trunk_ft = C["rip_log_ft"] / 4                          # four quarter logs to a foot of trunk
    before = sum(p["min"] for p in passes[:-1])
    before_area = sum(p["area_min"] for p in passes[:-1])
    return {"passes": passes, "session_min": session, "quarter_min": quarter, "members": members,
            "share": share, "frame_min": frame, "inner_min": frame, "both_min": 2 * frame,
            "before_min": before, "before_area_min": before_area, "slow_x": before / before_area,
            "area_frame_min": sum(p["area_min"] for p in passes) / share,
            "session_trunk_ft": trunk_ft, "min_per_trunk_ft": quarter / trunk_ft,
            "tanks": C["rip_tanks"] * frame / session}


@lru_cache(maxsize=1)
def dome() -> dict:
    import pad_deck
    import seed_model as seed
    from infill import methodology as wm

    from . import linseed_oil

    he = _he()
    g = seed.seed_geometry()
    ref = wm.reference()
    log_ft = ref["frame_trunk_ft"]                       # trunk feet the frame's blanks take
    log_in = ref["log_in"]
    trees = log_ft / ref["trunk_ft"]                     # the frame alone, no infill
    log_ft3 = math.pi * (log_in / 24) ** 2 * log_ft
    tons = log_ft3 * he.value("green_pine_lb_per_ft3") / 2000
    stumpage = tons * he.value("stumpage_pine_usd_per_ton")
    saw = sawing()
    rip_min = saw["frame_min"]                           # every pass, the owner's estimates
    scale = rip_min / C["rip_minutes"]
    tanks = saw["tanks"]                                 # fuel goes with the saw's running time
    fuel_gal = tanks * C["saw_tank_l"] / 3.785411784
    fuel = fuel_gal * he.value("gas_usd_per_gallon")
    oil_gal = linseed_oil.facts()["allowance_gal"]
    oil = oil_gal * C["linseed_usd_gal"]
    pad = pad_deck.deck("blocks")
    lines = (
        ("Trees (your own)", 0.0, f"{trees:.1f} trees, {log_ft:.0f} ft of {log_in:.0f} in trunk"),
        ("Saw fuel, every rip", fuel, f"{tanks:.1f} tanks, {fuel_gal:.1f} gal"),
        ("Hardware", C["hardware_usd"], "spent"),
        ("Lifting gear", C["lift_high_usd"], f"cables and winches, ${C['lift_low_usd']:.0f}-{C['lift_high_usd']:.0f}"),
        ("Duck-cloth skin", C["skin_usd"], "12 oz, silicone in naphtha"),
        ("Foam panels", C["foam_usd"], f"{sum(f.count for f in g.faces)} panels"),
        ("Liners", C["liner_usd"], "quilted recycled clothing"),
        ("Linseed oil", oil, f"{oil_gal:.1f} gal"),
        ("Char (propane)", C["char_usd"], "weed torch"),
    )
    total = sum(v for _n, v, _w in lines)
    low = total - C["lift_high_usd"] + C["lift_low_usd"]
    floor = g.floor_circle_sqft
    h = house()
    return {"lines": lines, "total": total, "low": low, "floor_sqft": floor,
            "usd_sqft": total / floor, "panels": sum(f.count for f in g.faces),
            "members": g.member_count, "log_ft": log_ft, "log_in": log_in, "trees": trees, "trunk_ft": ref["trunk_ft"],
            "tons": tons, "stumpage": stumpage, "rip_scale": scale, "rip_min": rip_min,
            "rip_rate_ft_min": C["rip_log_ft"] / C["rip_minutes"], "tanks": tanks,
            "fuel_gal": fuel_gal, "fuel": fuel, "session_fuel": fuel * C["rip_minutes"] / rip_min,
            "saw": saw,
            "oil_gal": oil_gal, "oil": oil, "pad": pad.cost, "pad_label": pad.label,
            "shell_sqft": g.panel_sqft, "skin_usd_sqft": C["skin_usd"] / g.panel_sqft,
            "foam_each": C["foam_usd"] / sum(f.count for f in g.faces),
            # The comparisons, at the dome's floor area.
            "house_same_floor": h["usd_sqft"] * floor, "mh_same_floor": h["mh_usd_sqft"] * floor,
            "shell_same_floor": h["shell_usd_sqft"] * floor,
            "shell_ratio": h["shell_usd_sqft"] * floor / total,
            "loan_days_equal": total / h["per_day"],
            "with_pad": total + pad.cost, "with_pad_days": (total + pad.cost) / h["per_day"]}


#: The services the owner listed for the portable core (2026-11-28), as the snap-in modules
#: seed_model already prices: water and heat for a shower, a sink, the grey tank and its pump-out.
CORE_SERVICES = ("shower_module", "tankless_heater", "sink_module", "grey_tank")


@lru_cache(maxsize=1)
def core() -> dict:
    """The utility core: one robust, portable column carrying every service one person needs.
    Its own build (column_build via book_tokens.core_facts) plus the service modules that plug in,
    the cost of moving it to the next house, and how long it serves -- all already declared."""
    import seed_model as sm
    from . import book_tokens as bt

    cf = bt.core_facts()
    mods = {m.key: m for m in sm.MODULES}
    services = [(mods[k].label, mods[k].cost) for k in CORE_SERVICES]
    total = cf["parts_usd"] + sum(c for _l, c in services)
    life = sm.declared("core_service_life_years")
    return {"column_usd": cf["parts_usd"], "services": services, "total": total,
            "hours": cf["practised_hours"], "first_hours": cf["first_hours"], "steps": cf["steps"],
            "move_usd": cf["move_usd"], "life_years": life, "per_year": total / life,
            "per_day": total / (life * 365.25)}


@lru_cache(maxsize=1)
def facts() -> dict:
    return {"house": house(), "dome": dome(), "slogan": SLOGAN, "rip_last_share": rip_share_of_last_cut()}


def validate_ten_thousand_days() -> None:
    f = facts()
    h, d = f["house"], f["dome"]
    assert abs(payment(100_000, 0.065, 30) - 632.07) < 0.01, "the standard amortization"
    assert 10_950 < h["days"] < 10_960, "thirty years is about ten thousand nine hundred and fifty-seven days"
    assert h["slices"] == h["parts"] + h["items"] and h["payments"] == 360
    assert 0.2 < h["before_frame_share"] < 0.3 and h["foundation_share"] < 0.1
    assert abs(rip_share_of_last_cut(8) - 0.5) < 1e-12 and abs(rip_share_of_last_cut(16) - 0.5) < 1e-12
    assert d["panels"] == 40 and d["members"] == 120
    s = d["saw"]
    assert abs(s["quarter_min"] - 110.0) < 1e-9 and abs(s["slow_x"] - 4.0) < 1e-9, "the owner's estimates"
    assert abs(s["before_area_min"] - C["rip_minutes"]) < 1e-9, "by area, the earlier passes equal the last"
    assert s["frame_min"] > 4 * s["quarter_min"] > s["area_frame_min"], "28 struts are a little under a quarter"
    assert abs(d["session_fuel"] - C["rip_tanks"] * C["saw_tank_l"] / 3.785411784 * _he().value("gas_usd_per_gallon")) < 1e-9
    assert abs(sum(v for _n, v, _w in d["lines"]) - d["total"]) < 1e-9
    assert d["total"] < d["shell_same_floor"] < d["house_same_floor"], "the fair comparison is the smaller one"
    assert d["low"] < d["total"]
    for _name, value, unit, kind, why in CONSTANTS:
        assert kind in (OWNER, MEASURED, ESTIMATE, DECIDED) and why and unit
        assert math.isfinite(value) and value >= 0


def report() -> str:
    f = facts()
    h, d = f["house"], f["dome"]
    out = [f"\"{SLOGAN}\" -- {SLOGAN_SOURCE}", ""]
    for name, value, unit, kind, why in CONSTANTS:
        out.append(f"  {kind:9s} {name:16s} {value:9.4g} {unit:20s} {why}")
    out += ["", f"HOUSE  ${h['price']:,.0f}  {h['sqft']:,.0f} sq ft  ${h['usd_sqft']:.0f}/sq ft  "
                f"{h['slices']} line items  {h['payments']} payments",
            f"  before the first stick: ${h['before_frame']:,.0f} = {h['before_frame_share']:.1%} "
            f"(foundation alone {h['foundation_share']:.1%})",
            f"  loan ${h['loan']:,.0f} at {h['rate']:.1%}: ${h['monthly']:,.0f}/mo, paid ${h['paid']:,.0f}, "
            f"interest ${h['interest']:,.0f}, {h['days']:,.0f} days, ${h['per_day']:.0f}/day",
            f"  same-job shell: ${h['shell_usd']:,.0f} = ${h['shell_usd_sqft']:.0f}/sq ft", "",
            "DOME"]
    for name, value, what in d["lines"]:
        out.append(f"  {name:22s} ${value:8,.0f}  {what}")
    out += [f"  total ${d['total']:,.0f} (low ${d['low']:,.0f}) on {d['floor_sqft']:.0f} sq ft = "
            f"${d['usd_sqft']:.2f}/sq ft",
            f"  ripping {d['rip_min']:.0f} min ({d['rip_scale']:.2f} x the session), wood {d['tons']:.2f} t "
            f"worth ${d['stumpage']:.0f} standing",
            f"  same floor: house ${d['house_same_floor']:,.0f}, trailer ${d['mh_same_floor']:,.0f}, "
            f"same-job shell ${d['shell_same_floor']:,.0f} (x{d['shell_ratio']:.1f})",
            f"  = {d['loan_days_equal']:.1f} days of the loan; with the pad (${d['pad']:,.0f}) "
            f"{d['with_pad_days']:.1f} days"]
    return "\n".join(out)


if __name__ == "__main__":
    validate_ten_thousand_days()
    print(report())
