"""The skin: duck cloth impregnated with silicone dissolved in naphtha -- a coat that comes off.

The owner's method (2026-11-28): 12 oz cotton duck, sprayed with 100% silicone dissolved in naphtha.
The solvent carries the silicone *into* the fibres and evaporates; the silicone cures in place. It
is an impregnation, not a film on top: every fibre is coated and water-repellent, but the cloth is
still cloth -- it bends, folds, breathes a little and does not glue itself to the frame. That is
what keeps the skin **removable**: it is tensioned over the laid-in panels, its slack tucked under
the base like the hem of a growing child's coat, and it can be unstrapped, lifted, re-treated, or
let out when the dome grows. Its second job is the roof's: every drop it sheds runs to the rim,
where it can be caught.

What this module computes:

* the coating -- solution, silicone tubes, naphtha, cost, cure, and the hazard of the solvent
  (:func:`coat`);
* the rain the skin catches and the tank it fills (:func:`rain`, the cell wall's own figure);
* the load the skin's hem carries in a gust, because the skin is what holds the panels down
  (:func:`hem`, from :mod:`two_v_demo.flip_seat`).

Every figure that is not geometry is declared in :data:`CONSTANTS` with its kind and reason.

    py -3.12 -m two_v_demo.skin_coat
"""

from __future__ import annotations

import math

from . import cell_wall as cw
from . import flip_seat as fs
from . import ten_thousand_days as td

FT2_PER_M2 = 10.7639
L_PER_GAL = 3.785411784

# name, value, unit, kind, why
CONSTANTS: tuple[tuple[str, float, str, str, str], ...] = (
    ("slack", 0.20, "-", "assumption", "extra cloth for the hem tucked under the base and the overlaps"),
    ("solution_l_m2", 0.20, "L/m2", "estimate", "what one sprayed coat of thin solution soaks into 12 oz duck"),
    ("coats", 2.0, "coats", "assumption", "two light coats, the second after the first has flashed off"),
    ("silicone_share", 0.25, "-", "assumption", "one part 100% silicone to three parts naphtha, by volume"),
    ("tube_ml", 300.0, "mL", "nominal", "one caulking-gun tube of 100% silicone"),
    ("tube_usd", 7.0, "USD", "estimate", "one tube of 100% silicone sealant"),
    ("naphtha_usd_gal", 18.0, "USD/gal", "estimate", "VM&P naphtha by the gallon"),
    ("flash_c", 10.0, "C", "estimate", "naphtha's flash point: its vapour will light below room temperature"),
    ("cure_h", 48.0, "h", "estimate", "until the silicone has cured and the solvent is gone"),
)
C = {name: value for name, value, _u, _k, _w in CONSTANTS}


def coat() -> dict:
    d = td.dome()
    skin_ft2 = d["shell_sqft"] * (1 + C["slack"])
    skin_m2 = skin_ft2 / FT2_PER_M2
    solution_l = skin_m2 * C["solution_l_m2"] * C["coats"]
    silicone_l = solution_l * C["silicone_share"]
    naphtha_l = solution_l - silicone_l
    tubes = math.ceil(silicone_l * 1000 / C["tube_ml"])
    naphtha_gal = naphtha_l / L_PER_GAL
    usd = tubes * C["tube_usd"] + math.ceil(naphtha_gal) * C["naphtha_usd_gal"]
    return {"skin_ft2": skin_ft2, "skin_m2": skin_m2, "solution_l": solution_l, "solution_gal": solution_l / L_PER_GAL,
            "silicone_l": silicone_l, "tubes": tubes, "naphtha_gal": naphtha_gal, "usd": usd,
            "owner_skin_usd": td.C["skin_usd"], "share_of_owner": usd / td.C["skin_usd"],
            "flash_c": C["flash_c"], "cure_h": C["cure_h"]}


def rain() -> dict:
    r = cw.rain()
    b = cw.borrowed()
    return {**r, "rain_in_year": b["rain_in_year"], "runoff": b["runoff"],
            "plan_ft2": cw.networks().plan_m2 * FT2_PER_M2}


def hem() -> dict:
    """A gust's lift on the whole dome, carried by the skin to its hem round the base."""
    w = fs.wind()
    d = td.dome()
    radius_ft = w["radius_m"] / 0.3048
    lift_lb = w["suction_psf"] * d["floor_sqft"]
    perimeter_ft = 2 * math.pi * radius_ft
    return {"lift_lb": lift_lb, "perimeter_ft": perimeter_ft, "per_ft": lift_lb / perimeter_ft,
            "skin_lb_per_in": w["skin_lb_per_in"], "gust_mph": w["gust_mph"], "suction_psf": w["suction_psf"]}


# ----------------------------------------------------------------------
# The owner's purchase (2026-12-14): what it covers, what it needs, and how to spray it safely
# ----------------------------------------------------------------------

# name, value, unit, kind, why
OWNER: tuple[tuple[str, float, str, str, str], ...] = (
    ("tubes", 24.0, "tubes", "owner", "100% silicone, bought"),
    ("tube_floz", 10.1, "fl oz", "owner", "one tube, as labelled"),
    ("naphtha_gal", 5.0, "gal", "owner", "naphtha, the first purchase"),
    ("per_gal_lo", 2.0, "tubes/gal", "owner", "silicone one gallon of naphtha dissolves: low end"),
    ("per_gal_hi", 3.0, "tubes/gal", "owner", "the same: high end"),
    ("coat_spend_usd", 500.0, "USD", "owner", "naphtha, silicone, sprayer and the rest"),
    ("bead_in", 0.25, "in", "assumption", "the silicone bead laid on the strut under each seam strip"),
    ("silicone_g_ml", 1.03, "g/mL", "estimate", "density of cured 100% silicone sealant"),
    ("spirits_flash_c", 40.0, "C", "estimate", "odorless mineral spirits' flash point (read the can's SDS)"),
    ("sprayer_min_flash_c", 21.0, "C", "estimate",
     "handheld electric sprayer manuals commonly forbid liquids that flash below about 21 C (70 F): check yours"),
    ("naphtha_lel_pct", 0.9, "% vol", "estimate", "the leanest naphtha vapour in air that burns"),
    ("recoat_h", 24.0, "h", "estimate", "until a coat is tack-free and no longer smells of solvent or vinegar"),
    ("min_temp_c", 5.0, "C", "estimate", "colder than this, the solvent hangs and the silicone cures slowly"),
)
O = {name: value for name, value, _u, _k, _w in OWNER}
ML_PER_FLOZ = 29.5735


def owner_plan(door: str = "hexagon") -> dict:
    """The owner's 24 tubes and 5 gallons against the skin the roll actually makes."""
    from dome_cover import roll_tiling as rt
    p = rt.plan(door)
    strips_ft2 = p["seam_ft"] * 12 * p["strip_in"] / 144
    area_ft2 = p["covered_ft2"] + strips_ft2
    area_m2 = area_ft2 / FT2_PER_M2
    tube_l = O["tube_floz"] * ML_PER_FLOZ / 1000
    per_coat_l = area_m2 * C["solution_l_m2"]
    # the seam strips are bedded in a bead the length of every seam
    bead_l = p["seam_ft"] * 12 * math.pi / 4 * O["bead_in"] ** 2 * 16.387064 / 1000
    bead_tubes = math.ceil(bead_l / tube_l)
    spray_tubes = O["tubes"] - bead_tubes
    rows = []
    for per_gal in (O["per_gal_lo"], (O["per_gal_lo"] + O["per_gal_hi"]) / 2, O["per_gal_hi"]):
        batch_l = L_PER_GAL + per_gal * tube_l                      # one gallon of naphtha and its tubes
        share = per_gal * tube_l / batch_l
        first = O["naphtha_gal"] * batch_l                            # what the 5 gallons make
        all_gal = spray_tubes / per_gal                               # naphtha to carry every spray tube
        all_l = all_gal * batch_l
        rows.append({"per_gal": per_gal, "share": share, "first_l": first, "first_gal": first / L_PER_GAL,
                     "first_tubes": O["naphtha_gal"] * per_gal, "first_coats": first / per_coat_l,
                     "g_m2_coat": per_coat_l * share * 1000 * O["silicone_g_ml"] / area_m2,
                     "all_gal": all_gal, "buy_more_gal": max(0.0, all_gal - O["naphtha_gal"]),
                     "all_coats": all_l / per_coat_l,
                     "all_g_m2": spray_tubes * tube_l * 1000 * O["silicone_g_ml"] / area_m2})
    mid = rows[1]
    return {"door": door, "area_ft2": area_ft2, "area_m2": area_m2, "panels_ft2": p["covered_ft2"], "strips_ft2": strips_ft2,
            "per_coat_l": per_coat_l, "per_coat_gal": per_coat_l / L_PER_GAL, "tube_l": tube_l,
            "silicone_l": O["tubes"] * tube_l, "bead_tubes": bead_tubes, "spray_tubes": spray_tubes,
            "seam_ft": p["seam_ft"], "rows": rows, "mid": mid}


def jacket_plan() -> dict:
    """The owner's revised method (2026-12-14): the jacket (``dome_cover.jacket``, pattern B) is fitted
    dry, pulled taut on the dome, and the coat is **rolled** on, no sprayer. Its seams are sewn, so no
    tube goes into a bead under a strip: all 24 go into the coat, over every square foot of cloth in
    the jacket, laps and hems included."""
    from dome_cover import jacket as J
    B = J.solve()["B"]
    area_ft2 = B["cut_ft2"]
    area_m2 = area_ft2 / FT2_PER_M2
    tube_l = O["tube_floz"] * ML_PER_FLOZ / 1000
    per_coat_l = area_m2 * C["solution_l_m2"]
    per_gal = (O["per_gal_lo"] + O["per_gal_hi"]) / 2
    batch_l = L_PER_GAL + per_gal * tube_l
    share = per_gal * tube_l / batch_l
    first = O["naphtha_gal"] * batch_l
    all_gal = O["tubes"] / per_gal
    return {"area_ft2": area_ft2, "covered_ft2": B["covered_ft2"], "per_coat_gal": per_coat_l / L_PER_GAL,
            "per_gal": per_gal, "first_gal": first / L_PER_GAL, "first_coats": first / per_coat_l,
            "g_m2_coat": per_coat_l * share * 1000 * O["silicone_g_ml"] / area_m2,
            "all_gal": all_gal, "buy_more_gal": max(0.0, all_gal - O["naphtha_gal"]),
            "all_coats": all_gal * batch_l / per_coat_l, "tubes": O["tubes"],
            "method": "rolled on, no motor and no switch: safe with naphtha outdoors, the stove cold"}


def spray_safety() -> dict:
    """Naphtha in an electric sprayer, against the safe ways to put the same coat on."""
    return {"naphtha_flash_c": C["flash_c"], "spirits_flash_c": O["spirits_flash_c"],
            "sprayer_min_c": O["sprayer_min_flash_c"], "lel_pct": O["naphtha_lel_pct"],
            "naphtha_in_electric": C["flash_c"] < O["sprayer_min_flash_c"],
            "spirits_in_electric": O["spirits_flash_c"] >= O["sprayer_min_flash_c"],
            "safe": ("odorless mineral spirits in the electric sprayer, outdoors",
                     "naphtha with a hand-pump sprayer (solvent seals) or a roller: no motor, no switch",
                     "stove cold, no lights or cords in the mist, never sprayed inside the dome",
                     "organic-vapour respirator, nitrile gloves, wind at your back")}


def recoat() -> dict:
    """Coats stack: fresh silicone bonds to cured silicone, which almost nothing else does."""
    return {"wait_h": O["recoat_h"], "min_temp_c": O["min_temp_c"],
            "rules": (f"wait at least {O['recoat_h']:.0f} h: tack-free, no solvent or vinegar smell",
                      "days or months later is fine: brush off dust and pollen, let the cloth dry",
                      "hose-test after the second coat; recoat only where the inside darkens",
                      f"above {O['min_temp_c']:.0f} C, dry for a day, out of hot midday sun",
                      "never paint or acrylic over it later: nothing but silicone sticks to silicone")}


def facts() -> dict:
    return {"coat": coat(), "rain": rain(), "hem": hem(), "owner": owner_plan(), "safety": spray_safety(),
            "recoat": recoat(), "jacket": jacket_plan()}


def validate_skin_coat() -> None:
    f = facts()
    c = f["coat"]
    assert c["tubes"] > 0 and c["usd"] < c["owner_skin_usd"], "the coating fits inside the owner's skin budget"
    assert c["flash_c"] < 20, "the solvent lights below room temperature: spray outdoors, the stove cold"
    r = f["rain"]
    assert r["gal_year"] > 1000
    h = f["hem"]
    assert h["per_ft"] > 10
    o, sf = f["owner"], f["safety"]
    assert o["mid"]["first_coats"] > 1.5, "the first five gallons give more than one coat"
    assert o["mid"]["buy_more_gal"] > 0, "carrying every tube takes more naphtha"
    assert sf["naphtha_in_electric"] and sf["spirits_in_electric"]
    print(f"skin_coat OK: {c['tubes']} tubes and {c['naphtha_gal']:.1f} gal of naphtha, ${c['usd']:.0f}; "
          f"{r['gal_year']:,.0f} gal of rain a year; hem {h['per_ft']:.0f} lb/ft in a {h['gust_mph']:.0f} mph gust")


def report() -> str:
    f = facts()
    c, r, h = f["coat"], f["rain"], f["hem"]
    return "\n".join([
        "The skin", "",
        f"  cloth {c['skin_ft2']:.0f} sq ft (shell plus {C['slack'] * 100:.0f}% for the hem)",
        f"  solution {c['solution_gal']:.1f} gal in {C['coats']:.0f} coats: {c['tubes']} tubes of silicone, "
        f"{c['naphtha_gal']:.1f} gal of naphtha, ${c['usd']:.0f} ({c['share_of_owner'] * 100:.0f}% of the owner's ${c['owner_skin_usd']:.0f})",
        f"  naphtha flashes at about {c['flash_c']:.0f} C: spray outdoors, stove cold; cure {c['cure_h']:.0f} h",
        f"  rain: {r['rain_in_year']:.0f} in a year on {r['plan_ft2']:.0f} sq ft at {r['runoff'] * 100:.0f}% runoff = "
        f"{r['gal_year']:,.0f} gal, {r['gal_day']:.1f} a day, a {r['tank_gal']:.0f} gal tank {r['tank_fills']:.0f} times",
        f"  hem: a {h['gust_mph']:.0f} mph gust lifts {h['lift_lb']:,.0f} lb; {h['per_ft']:.0f} lb per foot of hem; "
        f"skin tension {h['skin_lb_per_in']:.1f} lb per inch",
        "",
        "The owner's purchase: {:.0f} tubes ({:.1f} L of silicone), {:.0f} gal of naphtha".format(O["tubes"], f["owner"]["silicone_l"], O["naphtha_gal"]),
        f"  skin to coat {f['owner']['area_ft2']:.0f} sq ft (panels {f['owner']['panels_ft2']:.0f} + strips {f['owner']['strips_ft2']:.0f}); "
        f"one coat {f['owner']['per_coat_gal']:.1f} gal of solution",
        f"  seam beads: {f['owner']['bead_tubes']} tubes for {f['owner']['seam_ft']:.0f} ft; {f['owner']['spray_tubes']} tubes left to spray",
        *(f"  {r['per_gal']:.1f} tubes/gal: 5 gal -> {r['first_gal']:.1f} gal of solution = {r['first_coats']:.1f} coats at "
          f"{r['g_m2_coat']:.0f} g/m2; every tube needs {r['all_gal']:.1f} gal (buy {r['buy_more_gal']:.1f} more) = {r['all_coats']:.1f} coats"
          for r in f["owner"]["rows"]),
        f"  naphtha flashes ~{f['safety']['naphtha_flash_c']:.0f} C; electric sprayers want >= {f['safety']['sprayer_min_c']:.0f} C: UNSAFE in one",
        *(f"  safe: {x}" for x in f["safety"]["safe"]),
        *(f"  recoat: {x}" for x in f["recoat"]["rules"]),
    ])


if __name__ == "__main__":
    validate_skin_coat()
    print(report())
