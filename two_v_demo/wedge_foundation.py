"""The foundation, cut from the same wedges as the dome: the owner's spoke wheel, and what it needs.

The owner's idea (2026-12-14): ten to twenty ten-foot wedges laid round a centre like the spokes
of a wheel, alternately point up and point down so they rest on each other, with one to four
rings ("bands") of wedge cut to fit between neighbouring spokes.

This module takes that idea seriously and measures it against what a foundation has to do for
*this* dome. A foundation has four jobs, and the order matters:

1. **hold the base ring together.** The frame analysis (:mod:`nested_frame`) found the base ring
   in tension: the dome wants to spread like a skirt. A door through the base ring cuts that
   ring, so the foundation has to carry the pull across the door's sill;
2. **hold the dome down.** A gust lifts a light dome off the ground long before it crushes
   anything (:func:`skin_coat.hem` measures the lift). Wood alone is far too light to weigh it
   down, so the foundation is where the anchors go;
3. **carry the ten hubs to the ground** without settling, and keep them level;
4. **keep the wood dry.** Pine laid on soil rots in a few years. On a gravel bed with air under
   it, it does not.

What the numbers say about the spoke wheel, in short:

* Radiating spokes only touch near the centre. Ten wedges 4.6 in wide meet side by side for the
  first few inches, then part; at the dome's rim they stand six feet apart. "Resting on each
  other" happens only at the hub, where they crowd, so the hub wants a round of trunk for them
  to butt against.
* Alternating up and down leaves a **parallelogram** gap between neighbours: a band block there
  bears on one spoke and carries the other, but nothing stops it sliding out along the faces.
  Turn every spoke **point up** and the gap between two is a V that narrows downward: a band
  block dropped in is a keystone and cannot fall through. Same wedges, same saw angle.
* A wedge is a poor joist on its own over ten feet; it needs the bands under it, bearing on
  stones or gravel, at the spacing :func:`spokes` computes.
* **Ten** spokes, one under each base hub, put every hub on a spoke end. Twenty puts half the
  spokes where no load comes down.

The recommendation, which keeps the owner's spokes and adds the one thing they lack, is
:func:`ring_first`: a decagon ring beam of *paired* wedges (one up, one down, bolted face to
face, which is where alternating really pays: the pair is a solid beam) on ten piers, one under
each hub, with an anchor at each; the ten spokes run from the hubs to a centre round and tie the
ring across; the bands go in as keystones; the floor is laid last. The ring is the sill under
the door, so it also mends the cut the door makes.

    py -3.12 -m two_v_demo.wedge_foundation
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import nested_frame as nf
from . import skin_coat as sk

LBF = nf.LBF
IN = nf.IN

# name, value, unit, kind, why
CONSTANTS: tuple[tuple[str, float, str, str, str], ...] = (
    ("spoke_ft", 10.0, "ft", "owner", "the owner's spoke: a ten-foot wedge"),
    ("tree_trunk_ft", 48.0, "ft", "owner", "usable trunk per pine; two of them made the whole frame"),
    ("live_psf", 40.0, "lb/sq ft", "standard", "residential floor live load (IRC)"),
    ("dead_psf", 10.0, "lb/sq ft", "estimate", "the floor's own weight: wedge decking and the bands"),
    ("bend_sf", 2.5, "-", "assumption", "what bending strength is divided by: green wood with knots and checks"),
    ("mu_wood", 0.4, "-", "estimate", "friction of rough-sawn pine on pine"),
    ("hub_round_in", 24.0, "in", "assumption", "the centre round the spokes butt against: a slice of trunk"),
    ("pier_usd", 12.0, "USD each", "measured", "a precast deck block (pad_deck)"),
    ("anchor_lb", 1500.0, "lb", "estimate", "working hold of one earth-auger anchor in firm soil; test one"),
    ("anchor_usd", 15.0, "USD each", "estimate", "a 30 in earth-auger anchor"),
    ("anchor_sf", 2.0, "-", "assumption", "how many times the gust's lift an anchor should hold"),
    ("bolt_usd", 3.0, "USD each", "estimate", "a 1/2 in carriage bolt, nut and washer"),
    ("rot_soil_yr", 4.0, "years", "estimate", "untreated pine laid on soil, wet half the year"),
)
C = {name: value for name, value, _u, _k, _w in CONSTANTS}

FT = 12.0


def section() -> dict:
    """The dome's own member: an eighth of a twelve-inch log (nested_frame.section)."""
    return nf.section(nf.EIGHTH)


def _base_ring() -> tuple[np.ndarray, float]:
    """The ten base hubs (inches, plan) and the ring's radius."""
    v, _f, _e, _w = nf.dome()
    base = v[np.abs(v[:, 2]) < 1e-6][:, :2] / IN
    order = np.argsort(np.arctan2(base[:, 1], base[:, 0]))
    base = base[order]
    return base, float(np.mean(np.linalg.norm(base, axis=1)))


# ----------------------------------------------------------------------
# The door through the base ring
# ----------------------------------------------------------------------

@lru_cache(maxsize=None)
def door_faces(kind: str = "hexagon") -> tuple[int, ...]:
    """The solver's faces round one side hub whose fan reaches the floor: the bay door."""
    v, faces, _e, _w = nf.dome()
    want = {"pentagon": 5, "hexagon": 6}[kind]
    fan: dict[int, list[int]] = {}
    for i, f in enumerate(faces):
        for k in f:
            fan.setdefault(int(k), []).append(i)
    for hub in sorted(fan, key=lambda k: (-v[k, 1], k)):           # the one facing -y: the camera's side
        fs = fan[hub]
        if v[hub, 2] < 1e-6 or len(fs) != want:
            continue
        rim = {int(k) for i in fs for k in faces[i]} - {hub}
        if sum(1 for k in rim if abs(v[k, 2]) < 1e-6) == 2:
            return tuple(sorted(fs))
    raise ValueError(kind)


def door() -> dict:
    """The frame standing whole, with the door cut, and with the door cut on an anchored ring."""
    m8 = nf.member(nf.EIGHTH)
    out = {}
    for name, case, faces in (("whole", "standing", ()), ("door", "standing", door_faces("hexagon")),
                              ("door_ring", "anchored", door_faces("hexagon")),
                              ("pent", "standing", door_faces("pentagon"))):
        d = nf.demand(nf.EIGHTH, case, faces)
        out[name] = {"comp_lb": d["max_comp_kn"] * 1000 / LBF, "tens_lb": d["max_tens_kn"] * 1000 / LBF,
                     "margin": d["stress_margin"], "move_mm": d["move_mm"],
                     "ring_lb": d["base_ring_kn"] * 1000 / LBF, "buckle_x": m8["capacity_kn"] / d["max_comp_kn"]}
    out["move_x"] = out["door"]["move_mm"] / out["whole"]["move_mm"]
    out["margin_drop"] = out["whole"]["margin"] / out["door"]["margin"]
    out["ring_helps"] = out["door_ring"]["move_mm"] / out["door"]["move_mm"]
    return out


# ----------------------------------------------------------------------
# Holding it down
# ----------------------------------------------------------------------

def uplift() -> dict:
    h = sk.hem()
    per_hub = h["lift_lb"] / 10
    need = per_hub * C["anchor_sf"]
    return {"lift_lb": h["lift_lb"], "gust_mph": h["gust_mph"], "per_hub_lb": per_hub, "need_lb": need,
            "anchors_per_hub": math.ceil(need / C["anchor_lb"]), "anchor_usd": 10 * math.ceil(need / C["anchor_lb"]) * C["anchor_usd"]}


def _weight_lb(wedge_ft: float) -> float:
    return section()["area_in2"] * wedge_ft * FT / 1728 * nf.C("green_lb_ft3")


# ----------------------------------------------------------------------
# The owner's spoke wheel
# ----------------------------------------------------------------------

def spokes(n: int = 10, bands: int = 3, alternate: bool = True) -> dict:
    """``n`` radial spokes of the owner's length, with ``bands`` rings of blocks between them."""
    s = section()
    width = s["chord_in"]                         # across the bark face
    L = C["spoke_ft"] * FT
    _hubs, ring_r = _base_ring()
    touch_r = n * width / (2 * math.pi)           # inside this radius neighbours are side by side
    gap_rim = 2 * math.pi * ring_r / n - width    # clear gap between spokes at the dome's ring
    # one spoke as a joist: bending in the vertical plane (i_radial), worst fibre c_radial
    s_mod = s["i_radial_in4"] / s["c_radial_in"]
    mor_psi = nf.C("green_mor_mpa") * 1e6 / 6894.757
    m_allow = mor_psi / C["bend_sf"] * s_mod                     # lb-in
    q = (C["live_psf"] + C["dead_psf"]) / 144                    # lb per sq in
    trib_rim = 2 * math.pi * ring_r / n                          # widest strip a spoke carries
    w = q * trib_rim
    span_max = math.sqrt(8 * m_allow / w)                        # simple span at the rim's width
    span_free = math.sqrt(8 * m_allow / (q * 2 * math.pi * (L / 2) / n))   # whole spoke at mid-width
    bands_needed = max(0, math.ceil(ring_r / span_max) - 1)
    m_full = q * 2 * math.pi * (ring_r / 2) / n * ring_r ** 2 / 8   # one span hub to ring, mid width
    radii = [ring_r * (k + 1) / (bands + 1) for k in range(bands)]
    blocks = [{"r_in": r, "len_in": 2 * r * math.sin(math.pi / n) - width} for r in radii]
    block_ft = n * sum(max(0.0, b["len_in"]) for b in blocks) / FT
    wedge_ft = n * C["spoke_ft"] + block_ft
    hubs_on_spokes = 10 if n % 10 == 0 else math.gcd(n, 10)
    return {"n": n, "bands": bands, "alternate": alternate, "width_in": width, "touch_r_in": touch_r,
            "gap_rim_in": gap_rim, "ring_r_in": ring_r, "overhang_in": L - ring_r,
            "span_max_in": span_max, "span_free_in": span_free, "bands_needed": bands_needed,
            "full_span_x": m_full / m_allow, "blocks": blocks, "block_count": n * bands,
            "block_ft": block_ft, "wedge_ft": wedge_ft, "trunk_ft": wedge_ft / nf.EIGHTH,
            "trees": wedge_ft / nf.EIGHTH / C["tree_trunk_ft"], "weight_lb": _weight_lb(wedge_ft),
            "hubs_on_spokes": hubs_on_spokes, "face_deg": s["face_deg"], "miter_deg": 180 / n,
            "gap": "parallelogram" if alternate else "keystone",
            # a block between an up and a down spoke can slide along their parallel faces
            "slides": alternate, "slide_tan": math.tan(math.radians(90 - s["face_deg"])),
            "crowd": n * width > 2 * math.pi * C["hub_round_in"] / 2}


# ----------------------------------------------------------------------
# The recommendation: ring first, spokes as ties, bands as keystones
# ----------------------------------------------------------------------

def ring_first(bands: int = 2) -> dict:
    """A decagon ring of paired wedges on ten piers, ten spokes hub to centre, keystone bands."""
    hubs, ring_r = _base_ring()
    side_in = float(np.mean([np.linalg.norm(hubs[i] - hubs[(i + 1) % 10]) for i in range(10)]))
    ring_ft = 10 * 2 * side_in / FT                              # two wedges a side, one up one down
    spoke_ft = 10 * (ring_r - C["hub_round_in"] / 2) / FT
    sp = spokes(10, bands, alternate=False)
    wedge_ft = ring_ft + spoke_ft + sp["block_ft"]
    d = door()
    up = uplift()
    s = section()
    pair_area = 2 * s["area_in2"]
    # the ring's pull across the door sill, carried by one bolted pair: bolts in shear are the link
    ring_lb = max(d["whole"]["ring_lb"], d["door"]["ring_lb"])
    cash = 10 * C["pier_usd"] + up["anchor_usd"] + (10 * 2 + 10) * C["bolt_usd"]
    return {"side_in": side_in, "ring_r_in": ring_r, "ring_ft": ring_ft, "spoke_ft": spoke_ft,
            "block_ft": sp["block_ft"], "wedge_ft": wedge_ft, "trunk_ft": wedge_ft / nf.EIGHTH,
            "trees": wedge_ft / nf.EIGHTH / C["tree_trunk_ft"], "weight_lb": _weight_lb(wedge_ft),
            "pair_area_in2": pair_area, "pair_depth_in": s["depth_in"], "pair_width_in": 2 * s["chord_in"],
            "ring_lb": ring_lb, "piers": 10, "cash_usd": cash, "bands": bands,
            "keystone_slope": math.tan(math.radians(s["face_deg"]))}


def rot() -> dict:
    return {"soil_yr": C["rot_soil_yr"]}


def facts() -> dict:
    return {"door": door(), "uplift": uplift(), "spokes10": spokes(10, 3, True), "spokes20": spokes(20, 3, True),
            "keyed10": spokes(10, 3, False), "ring": ring_first(), "rot": rot(), "section": section()}


def validate_wedge_foundation() -> None:
    f = facts()
    d = f["door"]
    assert d["whole"]["ring_lb"] > 0, "the base ring pulls"
    assert d["door"]["move_mm"] > d["whole"]["move_mm"], "a door through the base ring softens the frame"
    assert d["door_ring"]["move_mm"] < d["door"]["move_mm"], "a ring held by the foundation stiffens it again"
    s10, s20, k10 = f["spokes10"], f["spokes20"], f["keyed10"]
    assert s10["touch_r_in"] < 12 and s10["gap_rim_in"] > 60, "spokes touch only at the hub"
    assert s10["hubs_on_spokes"] == 10 and s20["hubs_on_spokes"] == 10
    assert s10["full_span_x"] > 1, "one wedge cannot span hub to ring under a floor"
    assert s10["span_max_in"] < s10["ring_r_in"], "the bands are what make the spokes a floor"
    assert s10["slides"] and not k10["slides"]
    assert s20["crowd"] and not s10["crowd"]
    up = f["uplift"]
    assert up["lift_lb"] > 2 * f["ring"]["weight_lb"], "wood alone cannot hold the dome down"
    assert d["door"]["margin"] < 5 < d["door_ring"]["margin"], "the door needs the ring"
    print(f"wedge_foundation OK: door moves the frame x{d['move_x']:.1f}; spokes touch inside "
          f"{s10['touch_r_in']:.0f} in; one span hub to ring is x{s10['full_span_x']:.1f} over; "
          f"gust lift {up['lift_lb']:,.0f} lb vs {f['ring']['weight_lb']:.0f} lb of wood")


def report() -> str:
    f = facts()
    d, up, s10, s20, k10, r = f["door"], f["uplift"], f["spokes10"], f["spokes20"], f["keyed10"], f["ring"]
    w, dr, dg = d["whole"], d["door"], d["door_ring"]
    return "\n".join([
        "The door through the base ring (eighths, snow on)",
        f"  whole frame : hardest push {w['comp_lb']:.0f} lb, base ring pulls {w['ring_lb']:.0f} lb a wedge, "
        f"moves {w['move_mm']:.1f} mm, stress margin x{w['margin']:.1f}",
        f"  hexagon door: hardest push {dr['comp_lb']:.0f} lb, moves {dr['move_mm']:.1f} mm (x{d['move_x']:.1f}), "
        f"stress margin x{dr['margin']:.1f}",
        f"  door on an anchored ring: moves {dg['move_mm']:.1f} mm, stress margin x{dg['margin']:.1f}",
        f"  pentagon door: moves {d['pent']['move_mm']:.1f} mm, stress margin x{d['pent']['margin']:.1f}",
        "",
        f"Holding it down: a {up['gust_mph']:.0f} mph gust lifts {up['lift_lb']:,.0f} lb, {up['per_hub_lb']:.0f} lb a hub; "
        f"x{C['anchor_sf']:.0f} = {up['need_lb']:.0f} lb: {up['anchors_per_hub']} anchor a hub, ${up['anchor_usd']:.0f}",
        "",
        f"Owner's spoke wheel, 10 spokes x {C['spoke_ft']:.0f} ft, alternating:",
        f"  spokes side by side only inside {s10['touch_r_in']:.1f} in; {s10['gap_rim_in']:.0f} in apart at the ring",
        f"  one wedge carries a floor {s10['span_max_in'] / 12:.1f} ft between supports; hub to ring is "
        f"x{s10['full_span_x']:.1f} its strength -> {s10['bands_needed']} bands on the ground, at least",
        f"  alternating: parallelogram gap, block slides; all points up: keystone, block cannot fall through",
        f"  20 spokes: crowd a {C['hub_round_in']:.0f} in hub ({20 * s10['width_in']:.0f} in of wedge round "
        f"{math.pi * C['hub_round_in']:.0f} in), half carry no hub",
        f"  wood: {s10['wedge_ft']:.0f} ft of wedge ({s10['trunk_ft']:.0f} ft of trunk, {s10['trees']:.2f} trees), "
        f"{s10['weight_lb']:.0f} lb",
        "",
        f"Ring first: decagon of paired wedges, {r['side_in']:.1f} in sides, ten piers, ten spokes, {r['bands']} keystone bands",
        f"  wood {r['wedge_ft']:.0f} ft of wedge ({r['trunk_ft']:.0f} ft of trunk, {r['trees']:.2f} trees), {r['weight_lb']:.0f} lb",
        f"  cash: piers, anchors, bolts ${r['cash_usd']:.0f}",
        f"  pine on soil: about {C['rot_soil_yr']:.0f} years; on piers and gravel, kept dry: the life of the frame",
    ])


if __name__ == "__main__":
    validate_wedge_foundation()
    print(report())
