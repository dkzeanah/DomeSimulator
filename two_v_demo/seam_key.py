"""The wooden key: every seam's V filled with a wedge instead of capped with steel.

The owner's version with no metal (2026-11-28): a wedge "key" or spline driven into each seam to
fit the difference. Because it is a wedge, it is variable: it takes up the slack and the error, so
a frame cut fast and freehand still closes tight, and the error is resolved by the key rather than
paid for in careful sawing.

Every seam of the eighth-log frame is a V (:func:`two_v_demo.steel_seam.room`): the sector angle
less the fold between the two panels, so 26.97 degrees at the 25 A seams and 22.54 at the 30 B
seams, six inches deep (the log's radius). A key sawn to the V's own angle fills it face to face,
and the B seams' key is a plain sixteenth of the same log to within a twentieth of a degree.

What this module computes, from the solver's own seams:

* **the key for each seam profile** -- its angle, how close a sixteenth comes, how far it sinks for
  each inch the seam is wider than drawn, and how much slack its extra length can swallow
  (:func:`keys`);
* **the error it absorbs** -- a freehand face's wander, both faces of a seam at once, and how much
  deeper the key goes for it (:func:`keys`);
* **whether it stays** -- its slope against the friction of wood on wood, and how hard a blow on it
  squeezes the two triangles apart against their bands, by the same wedge arithmetic as the flipped
  seat (:func:`two_v_demo.flip_seat.seat`);
* **the wood and the sawing** -- the keys' volume as feet of the same trunk, and the minutes to saw
  them at :func:`two_v_demo.ten_thousand_days.sawing`'s rates plus the one more pass that splits
  them out (:func:`wood`);
* **against the steel** -- what the key saves and what it does not do: no duct, no steel tie
  (:func:`versus`).

Every figure that is not geometry is declared in :data:`CONSTANTS` with its kind and reason.

    py -3.12 -m two_v_demo.seam_key
"""

from __future__ import annotations

import math

from . import flip_seat as fs
from . import steel_seam as ss
from . import ten_thousand_days as td

SPLITS = 8                 # the frame the seams belong to: eighths, whose Vs have room

# name, value, unit, kind, why
CONSTANTS: tuple[tuple[str, float, str, str, str], ...] = (
    ("extra_in", 2.0, "in", "assumption",
     "each key sawn this much longer than its V is deep, so it can sink further into a seam that came out wide"),
    ("wander_in", 0.25, "in", "estimate",
     "how far a freehand chainsaw face can wander from true along a member"),
)
C = {name: value for name, value, _u, _k, _w in CONSTANTS}


def keys(splits: int = SPLITS) -> list[dict]:
    """One key per seam profile: its angle, its fit, and the error it takes up."""
    mu = fs.C["mu_wood_wood"]
    sixteenth = 360.0 / 16
    out = []
    for r in ss.room(splits):
        v = r["gap_deg"]
        h = math.radians(v / 2)
        sink = 1.0 / (2 * math.tan(h))           # inches deeper per inch the seam is wider than drawn
        slack = 2 * C["wander_in"]               # both faces of the seam off at once
        out.append({"edge_types": r["edge_types"], "count": r["count"], "length_in": r["length_in"],
                    "v_deg": v, "opening_in": r["opening_in"], "depth_in": r["depth_in"],
                    "off16_deg": abs(v - sixteenth), "sink_per_in": sink,
                    "slack_in": slack, "sink_in": slack * sink, "covers_in": C["extra_in"] / sink,
                    "tan": math.tan(h), "mu": mu, "locks": math.tan(h) < mu, "squeeze": 1.0 / math.sin(h),
                    "area_in2": r["area_in2"], "volume_in3": r["count"] * r["length_in"] * r["area_in2"]})
    return out


def wood(splits: int = SPLITS) -> dict:
    """The keys' wood as feet of the same trunk, and the sawing to make them.

    Per foot of trunk, the frame's three passes take :func:`~two_v_demo.ten_thousand_days.sawing`'s
    ``min_per_trunk_ft``. A key is split out of an eighth by one more pass whose cuts run a radius
    deep, twice as many of them as the timed pass: twice its time per foot of trunk, at the timed
    (easiest) rate, because the pieces are small.
    """
    ks = keys(splits)
    saw = td.sawing()
    depth = ks[0]["depth_in"]                                        # the log's radius
    section_in2 = math.pi * depth ** 2
    volume = sum(k["volume_in3"] for k in ks)
    trunk_ft = volume / section_in2 / 12
    extra_per_ft = 2 * saw["session_min"] / saw["session_trunk_ft"]
    minutes = trunk_ft * (saw["min_per_trunk_ft"] + extra_per_ft)
    seam_ft = sum(k["count"] * k["length_in"] for k in ks) / 12
    return {"volume_ft3": volume / 1728, "trunk_ft": trunk_ft, "minutes": minutes, "hours": minutes / 60,
            "seam_ft": seam_ft, "seams": sum(k["count"] for k in ks),
            "share_of_frame": minutes / saw["frame_min"], "extra_per_ft": extra_per_ft}


def versus() -> dict:
    """The key beside the steel liner: what it costs, what it saves, what it does not do."""
    liner = ss.liner()
    w = wood()
    return {"steel_usd": liner["usd"], "steel_lb": liner["lb"], "thin_usd": ss.liner(ss.C["thin_in"])["usd"],
            "bands": liner["bands"], "band_usd": liner["band_usd"], "key_cash_usd": liner["band_usd"],
            "key_hours": w["hours"], "key_trunk_ft": w["trunk_ft"],
            "gives_up": ("no duct: the seam is solid wood, so nothing travels inside it",
                         "no steel tie: the joints carry the base ring's pull, as before the steel")}


def facts() -> dict:
    ks = keys()
    return {"keys": ks, "wood": wood(), "versus": versus(),
            "wide": max(ks, key=lambda k: k["v_deg"]), "tight": min(ks, key=lambda k: k["v_deg"])}


def validate_seam_key() -> None:
    f = facts()
    wide, tight = f["wide"], f["tight"]
    assert len(f["keys"]) == 2 and wide["v_deg"] > tight["v_deg"]
    assert tight["off16_deg"] < 0.1, "the B seams' key is a sixteenth of the log"
    for k in f["keys"]:
        assert k["locks"], "a key this slender stays where it is driven (wood on wood)"
        assert k["covers_in"] > k["slack_in"], "the extra length swallows a freehand cut's error"
        assert abs(k["sink_per_in"] * 2 * k["tan"] - 1) < 1e-12
        assert abs(2 * k["depth_in"] * math.sin(math.radians(k["v_deg"] / 2)) - k["opening_in"]) < 1e-9
    w = f["wood"]
    assert 0 < w["trunk_ft"] < td.dome()["log_ft"], "the keys take less wood than the frame"
    assert f["versus"]["key_cash_usd"] < f["versus"]["thin_usd"] < f["versus"]["steel_usd"]
    for _name, value, unit, kind, why in CONSTANTS:
        assert kind in ("assumption", "estimate", "standard") and why and unit and value > 0


def report() -> str:
    f = facts()
    out = []
    for name, value, unit, kind, why in CONSTANTS:
        out.append(f"  {kind:10s} {name:10s} {value:6g} {unit:4s} {why}")
    out.append("")
    for k in f["keys"]:
        out.append(f"  {k['edge_types']} seams x{k['count']}: V {k['v_deg']:.2f} deg ({k['off16_deg']:.2f} off a 1/16), "
                   f"opening {k['opening_in']:.2f} in; sinks {k['sink_per_in']:.2f} in per in of slack; "
                   f"slack {k['slack_in']:.2f} in -> {k['sink_in']:.2f} in deeper; covers {k['covers_in']:.2f} in; "
                   f"tan {k['tan']:.3f} vs mu {k['mu']:.1f}: {'locks' if k['locks'] else 'slides'}; squeeze x{k['squeeze']:.1f}")
    w, v = f["wood"], f["versus"]
    out.append(f"  keys: {w['volume_ft3']:.1f} ft3 = {w['trunk_ft']:.1f} ft of trunk; {w['seams']} seams, {w['seam_ft']:.0f} ft; "
               f"sawing {w['minutes']:.0f} min ({w['hours']:.1f} h, {w['share_of_frame']:.0%} of the first frame's)")
    out.append(f"  against the steel: ${v['steel_usd']:,.0f} ({v['steel_lb']:.0f} lb), 16 ga ${v['thin_usd']:,.0f}; "
               f"key: bands only, ${v['key_cash_usd']:,.0f} ({v['bands']} bands)")
    return "\n".join(out)


if __name__ == "__main__":
    validate_seam_key()
    print("seam_key OK")
    print(report())
