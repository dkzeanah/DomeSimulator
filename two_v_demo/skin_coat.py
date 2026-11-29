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


def facts() -> dict:
    return {"coat": coat(), "rain": rain(), "hem": hem()}


def validate_skin_coat() -> None:
    f = facts()
    c = f["coat"]
    assert c["tubes"] > 0 and c["usd"] < c["owner_skin_usd"], "the coating fits inside the owner's skin budget"
    assert c["flash_c"] < 20, "the solvent lights below room temperature: spray outdoors, the stove cold"
    r = f["rain"]
    assert r["gal_year"] > 1000
    h = f["hem"]
    assert h["per_ft"] > 10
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
    ])


if __name__ == "__main__":
    validate_skin_coat()
    print(report())
