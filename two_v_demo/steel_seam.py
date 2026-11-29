"""The steel seam: a liner that caps every seam's V, banded to both wedges, and what it can carry.

The owner's idea (2026-11-28). Every seam of the wedge dome is a V between two panels' wedges
(:mod:`two_v_demo.channel_facts`): the ridge outside where their bark corners meet, the V opening
toward the inside down to the wedges' points. Cap that V from the inside with a steel flat bar,
wide enough that its edges fold up as tabs round both wedges' points, and band the pair to it all
the way round at intervals. The capped V becomes a triangular duct the length of every seam; the
liner, set first, is the line each triangle is fitted to; and the steel is a tie across every joint.

What this module computes, from the solver's own seams:

* **where there is room** -- the V is the sector angle less the fold between the panels, so it is
  2-3 inches across with eighths and nearly closed with sixteenths (:func:`room`);
* **the steel and the bands** -- bar width, mass, cost, band count and length (:func:`liner`);
* **the tie** -- the bar's working tension against the most any edge of the frame is asked to
  pull, standing, under concrete, and the base ring (:func:`tie`);
* **the heat**, the question the owner settled with "by the time the heat passes through, the
  metal heat sink should have cooled it": the wood's steady temperature as a share of the gas's,
  with the V's faces bare and with the whole V lined in steel; the hottest gas that keeps the wood
  below its long-term limit; the creosote line; and how long the steel's own mass delays it all
  (:func:`heat`);
* **the safe version** -- a sealed steel chimney up the core, a jacket on it warming clean room
  air, and that air sent down the same steel-lined seams: flow, fan pressure (:func:`warm_air`).

Every figure that is not geometry is declared in :data:`CONSTANTS` with its kind and reason.

    py -3.12 -m two_v_demo.steel_seam
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import channel_facts as cf
from . import nested_frame as nf
from . import seam_climate as scl
from . import seam_vent as sv

IN = 0.0254
FT = 0.3048
LB = 0.45359237
KN_PER_LB = 0.00444822

# name, value, unit, kind, why
CONSTANTS: tuple[tuple[str, float, str, str, str], ...] = (
    # -- the liner and the bands -----------------------------------------
    ("bar_in", 0.125, "in", "assumption", "the liner: 1/8 in steel flat bar"),
    ("thin_in", 0.0598, "in", "standard", "16 gauge sheet steel, the thinner choice"),
    ("tab_in", 1.5, "in", "assumption", "how far each edge folds up round a wedge's point"),
    ("steel_kg_m3", 7850.0, "kg/m3", "standard", "steel's density"),
    ("steel_usd_lb", 1.10, "USD/lb", "estimate", "mild steel flat bar, bought by the length"),
    ("fy_mpa", 250.0, "MPa", "standard", "A36 steel's yield strength"),
    ("allow", 0.60, "-", "standard", "working tension as a share of yield (allowable stress design)"),
    ("band_every_in", 12.0, "in", "assumption", "one band all the way round the seam every foot"),
    ("band_lap_in", 3.0, "in", "assumption", "overlap at the band's seal"),
    ("band_break_lbf", 1400.0, "lbf", "estimate", "break strength of 3/4 in standard steel strapping"),
    ("band_usd_ft", 0.10, "USD/ft", "estimate", "steel strapping bought by the coil"),
    ("seal_usd", 0.08, "USD", "estimate", "one strapping seal"),
    # -- heat ------------------------------------------------------------
    ("h_gas", 10.0, "W/m2K", "estimate", "slow flue gas or warm air on a duct wall, convection and radiation"),
    ("h_room", 9.0, "W/m2K", "estimate", "a warm steel face giving heat to the room, convection and radiation"),
    ("k_steel", 50.0, "W/mK", "standard", "mild steel's conductivity"),
    ("k_wood", 0.12, "W/mK", "standard", "softwood across the grain"),
    ("steel_cp", 490.0, "J/kgK", "standard", "steel's specific heat"),
    ("room_c", 20.0, "C", "assumption", "the room"),
    ("wood_limit_c", 77.0, "C", "estimate",
     "wood held above about 77 C (170 F) for months chars slowly and ignites at a lower temperature"),
    ("creosote_c", 121.0, "C", "standard",
     "chimney guidance: flue gas below about 121 C (250 F) condenses creosote on the walls"),
    ("flue_kw", 2.0, "kW", "estimate", "heat a wood stove sends up its flue at a steady burn"),
    ("clear_single_in", 18.0, "in", "standard", "a single-wall stovepipe's clearance to anything combustible"),
    ("clear_listed_in", 2.0, "in", "standard", "a listed insulated (Class A) chimney's clearance"),
    # -- the safe version ------------------------------------------------
    ("jacket_kw", 1.5, "kW", "estimate", "heat a sheet-steel jacket on the flue gives to the air drawn through it"),
    ("jacket_out_c", 60.0, "C", "assumption", "the warm air leaving the jacket: well under the wood's limit"),
    ("return_c", 30.0, "C", "assumption", "the same air leaving the seams at the rim, into the room"),
    ("air_cp", 1005.0, "J/kgK", "standard", "air's specific heat"),
)
C = {name: value for name, value, _u, _k, _w in CONSTANTS}


# ----------------------------------------------------------------------
# Room: the V at each split
# ----------------------------------------------------------------------

def room(splits: int = 8) -> list[dict]:
    """Each seam profile's V for a frame of ``splits`` wedges: the sector angle less the fold."""
    out = []
    for t in cf.seam_types():
        gap = 360.0 / splits - t.fold_deg
        opening = 2 * t.depth_in * math.sin(math.radians(max(gap, 0.0)) / 2)
        v = cf.v_polygon(replace(t, gap_deg=max(gap, 0.0)))
        out.append({"edge_types": t.edge_types, "count": t.count, "length_in": t.length_in,
                    "fold_deg": t.fold_deg, "gap_deg": gap, "opening_in": opening,
                    "area_in2": cf.area(v), "depth_in": t.depth_in, "seam": t})
    return out


def seam_inches() -> float:
    return sum(r["count"] * r["length_in"] for r in room())


# ----------------------------------------------------------------------
# The liner and the bands
# ----------------------------------------------------------------------

def _hull_perimeter(points) -> float:
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in points))
    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    hull = half(pts)[:-1] + half(pts[::-1])[:-1]
    return sum(math.dist(a, b) for a, b in zip(hull, hull[1:] + hull[:1]))


def band_in(r: dict, splits: int = 8) -> float:
    """One band's length: round both wedges' bark and the liner's inside face, plus the lap."""
    d, h = r["depth_in"], math.radians(max(r["gap_deg"], 0.0)) / 2
    sector = math.radians(360.0 / splits)
    pts = []
    for side in (-1, 1):
        point = np.array([side * d * math.sin(h), -d * math.cos(h)])       # the wedge's point, at the V's bottom
        u = np.array([-side * math.sin(h), math.cos(h)])                   # from the point up the V's face
        for a in np.linspace(0, sector, 12):
            c, s = math.cos(side * a), math.sin(side * a)
            pts.append(tuple(point + d * np.array([c * u[0] - s * u[1], s * u[0] + c * u[1]])))
        pts.append(tuple(point))
    w = r["opening_in"] / 2 + C["tab_in"]
    y = -d * math.cos(h) - C["bar_in"]
    pts += [(-w, y), (w, y)]
    return _hull_perimeter(pts) + C["band_lap_in"]


def liner(bar_in: float | None = None) -> dict:
    bar_in = C["bar_in"] if bar_in is None else bar_in
    rs = room()
    bars = []
    for r in rs:
        width = r["opening_in"] + 2 * C["tab_in"]
        bars.append({**r, "width_in": width, "band_in": band_in(r)})
    length_in = sum(b["count"] * b["length_in"] for b in bars)
    volume_m3 = sum(b["count"] * b["length_in"] * b["width_in"] * bar_in for b in bars) * IN ** 3
    kg = volume_m3 * C["steel_kg_m3"]
    bands = sum(b["count"] * math.ceil(b["length_in"] / C["band_every_in"]) for b in bars)
    band_ft = sum(b["count"] * math.ceil(b["length_in"] / C["band_every_in"]) * b["band_in"] for b in bars) / 12
    steel_usd = kg / LB * C["steel_usd_lb"]
    band_usd = band_ft * C["band_usd_ft"] + bands * C["seal_usd"]
    return {"bars": bars, "seams": sum(b["count"] for b in bars), "length_ft": length_in / 12,
            "kg": kg, "lb": kg / LB, "steel_usd": steel_usd, "bands": bands, "band_ft": band_ft,
            "band_usd": band_usd, "usd": steel_usd + band_usd,
            "width_in": max(b["width_in"] for b in bars), "bar_in": bar_in}


# ----------------------------------------------------------------------
# The tie
# ----------------------------------------------------------------------

def tie(bar_in: float | None = None) -> dict:
    l = liner(bar_in)
    narrow = min(b["width_in"] for b in l["bars"])
    area_in2 = narrow * l["bar_in"]
    working_kn = area_in2 * IN ** 2 * C["fy_mpa"] * 1e6 * C["allow"] / 1000
    f = nf.facts()
    cases = {k: f[k] for k in ("stand16", "stand8", "conc16", "conc8")}
    worst = max(cases.values(), key=lambda d: d["max_tens_kn"])
    return {"area_in2": area_in2, "working_kn": working_kn, "working_lb": working_kn / KN_PER_LB,
            "worst_kn": worst["max_tens_kn"], "worst_case": worst["case"] + f" 1/{worst['splits']}",
            "worst_lb": worst["max_tens_kn"] / KN_PER_LB, "ratio": working_kn / worst["max_tens_kn"],
            "base_kn": f["stand8"]["base_ring_kn"], "base_lb": f["stand8"]["base_ring_kn"] / KN_PER_LB,
            "tension_edges": f["stand8"]["tension_members"], "edges": f["stand8"]["member_count"],
            "band_lb": C["band_break_lbf"]}


# ----------------------------------------------------------------------
# Heat
# ----------------------------------------------------------------------

def heat(r: dict | None = None) -> dict:
    """Steady temperatures per metre of a capped seam, as shares of the gas's rise over the room.

    Bare V: the gas touches the wood's two faces directly and the steel cap. Wood is an
    insulator, so its face settles close to the gas: share = R_wood / (R_wood + 1/h). The cap
    gives heat to the room from its inside face and tabs, so it settles lower.
    Lined V: the steel lines all three sides. Each side couples to the gas and, by conduction
    round the bar, to the cap; the cap couples to the gas and the room. Two nodes, solved.
    """
    r = r or max(room(), key=lambda x: x["opening_in"])
    d = r["depth_in"] * IN
    w_gas = r["opening_in"] * IN
    w_room = (r["opening_in"] + 2 * C["tab_in"]) * IN
    t = C["bar_in"] * IN
    r_wood = d / C["k_wood"]
    bare_wood = r_wood / (r_wood + 1 / C["h_gas"])
    bare_cap = C["h_gas"] * w_gas / (C["h_gas"] * w_gas + C["h_room"] * w_room)
    # lined: sides (s) and cap (c), per metre of seam; the wood behind the sides is taken as adiabatic
    g_side = C["h_gas"] * d                     # one side to the gas
    g_cond = C["k_steel"] * t / (d / 2)         # one side's mid-height to the cap, round the bar
    g_cap = C["h_gas"] * w_gas
    g_rm = C["h_room"] * w_room
    A = np.array([[g_side + g_cond, -g_cond], [-2 * g_cond, g_cap + g_rm + 2 * g_cond]])
    b = np.array([g_side, g_cap])
    lined_side, lined_cap = np.linalg.solve(A, b)
    rise = C["wood_limit_c"] - C["room_c"]
    out = {"bare_wood": bare_wood, "bare_cap": bare_cap, "lined_wood": float(lined_side),
           "lined_cap": float(lined_cap),
           "max_gas_bare_c": C["room_c"] + rise / bare_wood,
           "max_gas_lined_c": C["room_c"] + rise / float(lined_side),
           "creosote_c": C["creosote_c"], "wood_limit_c": C["wood_limit_c"]}
    # the band of gas temperatures that is unsafe both ways: too hot for the wood, too cool for a clean flue
    out["no_go_c"] = C["creosote_c"] - out["max_gas_lined_c"]
    # the heat sink: the flue's share of the stove's heat warming the steel of the ducts it reaches
    route = sv.descending_seams()
    duct_m = sv.C["paths"] * route.path_ft * FT
    per_m_kg = (2 * d + w_room) * t * C["steel_kg_m3"]
    kg = per_m_kg * duct_m
    out.update({"duct_m": duct_m, "duct_steel_kg": kg,
                "delay_min": kg * C["steel_cp"] * rise / (C["flue_kw"] * 1000) / 60})
    return out


def warm_air() -> dict:
    """The safe version: room air warmed by a jacket on a sealed steel flue, sent down the seams."""
    dt = C["jacket_out_c"] - C["return_c"]
    kg_s = C["jacket_kw"] * 1000 / (C["air_cp"] * dt)
    m3_s = kg_s / scl.C["air_density"]
    cfm = m3_s / sv.M3S_PER_CFM
    route = sv.descending_seams()
    mean_c = (C["jacket_out_c"] + C["return_c"]) / 2
    drive = sv.drive_pa(C["room_c"], mean_c)              # negative: warm air resists going down
    drop = sv._drop_pa(m3_s / sv.C["paths"], route.path_ft * FT, route.junctions)
    h = heat()
    return {"kg_s": kg_s, "cfm": cfm, "drive_pa": drive, "drop_pa": drop, "fan_pa": drop - drive,
            "wood_c": C["room_c"] + (C["jacket_out_c"] - C["room_c"]) * h["lined_wood"],
            "paths": int(sv.C["paths"]), "outlets": route.rim_outlets, "path_ft": route.path_ft}


def facts() -> dict:
    return {"room8": room(8), "room16": room(16), "liner": liner(), "tie": tie(), "heat": heat(),
            "warm": warm_air(), "thin": liner(C["thin_in"]), "thin_tie": tie(C["thin_in"])}


def validate_steel_seam() -> None:
    f = facts()
    r8, r16 = f["room8"], f["room16"]
    assert all(r["opening_in"] > 2.0 for r in r8), "eighths leave a duct-sized V"
    assert all(r["opening_in"] < 0.6 for r in r16), "sixteenths nearly close the V"
    l = f["liner"]
    assert l["seams"] == nf.facts()["seams"] == 55, (l["seams"], nf.facts()["seams"])
    assert l["bands"] > l["seams"] * 5
    t = f["tie"]
    assert t["ratio"] > 10, t
    h = f["heat"]
    assert 0.8 < h["bare_wood"] < 1.0 and h["lined_wood"] < h["bare_wood"] and h["lined_cap"] < h["lined_wood"]
    assert h["max_gas_lined_c"] < h["creosote_c"], "no gas temperature keeps the wood safe and the flue clean"
    w = f["warm"]
    assert w["wood_c"] < C["wood_limit_c"] and w["drive_pa"] < 0 < w["fan_pa"]
    print(f"steel_seam OK: V {min(x['opening_in'] for x in r8):.2f}-{max(x['opening_in'] for x in r8):.2f} in with eighths, "
          f"{max(x['opening_in'] for x in r16):.2f} in with sixteenths; liner x{t['ratio']:.0f} the worst tension; "
          f"wood at {h['lined_wood'] * 100:.0f}% of the gas's rise even lined; safe gas <= {h['max_gas_lined_c']:.0f} C "
          f"< creosote {h['creosote_c']:.0f} C")


def report() -> str:
    f = facts()
    lines = ["The steel seam", ""]
    for label, rs in (("eighths", f["room8"]), ("sixteenths", f["room16"])):
        for r in rs:
            lines.append(f"  {label:10s} {r['edge_types']} seams x{r['count']}: fold {r['fold_deg']:.2f}, V {r['gap_deg']:6.2f} deg, "
                         f"{r['opening_in']:.2f} in across, {r['area_in2']:.2f} sq in")
    l, t, h, w = f["liner"], f["tie"], f["heat"], f["warm"]
    lines.append(f"  liner: {l['length_ft']:.0f} ft of 1/8 in bar up to {l['width_in']:.2f} in wide, {l['lb']:.0f} lb, ${l['steel_usd']:.0f}; "
                 f"{l['bands']} bands, {l['band_ft']:.0f} ft, ${l['band_usd']:.0f}")
    th, tt = f["thin"], f["thin_tie"]
    lines.append(f"  16 gauge instead: {th['lb']:.0f} lb, ${th['usd']:.0f} with bands, tie x{tt['ratio']:.0f}")
    lines.append(f"  tie: {t['area_in2']:.3f} sq in works at {t['working_lb']:,.0f} lb vs the worst edge {t['worst_lb']:,.0f} lb ({t['worst_case']}): x{t['ratio']:.0f}; "
                 f"base ring {t['base_lb']:.0f} lb; {t['tension_edges']} of {t['edges']} edges pull")
    lines.append(f"  heat: bare V wood {h['bare_wood'] * 100:.0f}%, cap {h['bare_cap'] * 100:.0f}%; lined wood {h['lined_wood'] * 100:.0f}%, "
                 f"cap {h['lined_cap'] * 100:.0f}% of the gas's rise")
    lines.append(f"  hottest gas for wood <= {h['wood_limit_c']:.0f} C: bare {h['max_gas_bare_c']:.0f} C, lined {h['max_gas_lined_c']:.0f} C; "
                 f"creosote below {h['creosote_c']:.0f} C -> {h['no_go_c']:.0f} C with no safe setting")
    lines.append(f"  heat sink: {h['duct_m']:.1f} m of lined duct, {h['duct_steel_kg']:.0f} kg of steel, reaches the wood limit in {h['delay_min']:.0f} min")
    lines.append(f"  warm air: {w['cfm']:.0f} cfm at {C['jacket_out_c']:.0f} C, wood {w['wood_c']:.0f} C; buoyancy {w['drive_pa']:.2f} Pa, "
                 f"friction {w['drop_pa']:.2f} Pa -> fan {w['fan_pa']:.2f} Pa")
    return "\n".join(lines)


if __name__ == "__main__":
    validate_steel_seam()
    print(report())
