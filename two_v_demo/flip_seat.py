"""Flip the inner wedge: a second ring that turns each triangle into a seat that opens outward.

The owner's idea (2026-11-28). The first frame's wedges point in (``point_dome_in``): narrow at
the inside of the dome, bark outward. Each member is therefore *wider* outside than inside, and the
opening it leaves in the middle of its triangle is *narrower* outside than inside. A panel laid in
from the outside cannot drop into that opening -- it can only lie on top of it -- and a panel set
from the inside is held only against being pushed outward. The constraint is on the inside.

Nest a second ring inside each triangle with its wedges **flipped** (point out, bark in) and both
facts turn over:

* a flipped wedge's outer face is parallel to the first wedge's inner face when the splits match,
  so the two rings bear face to face; with both points inward they meet at an angle and touch
  along a line (:func:`face_gap_deg`, measured from the sectors' own outlines);
* the opening the flipped ring leaves is wider outside than inside: a **seat** that a panel laid
  in from outside drops into and is held by, gravity and pressure pushing it home
  (:func:`seat`); a taper shallower than the friction angle **self-locks**;
* how much of a panel's weight presses it into its seat depends on how steep its triangle is
  (:func:`rows`, from the solver's own faces);
* and what the seat cannot do: hold a panel against wind suction. That is the skin's job --
  which is why the skin goes on over the panels and comes off again (:func:`wind`).

Every figure that is not geometry is declared in :data:`CONSTANTS` with its kind and reason.

    py -3.12 -m two_v_demo.flip_seat
"""

from __future__ import annotations

import math

import numpy as np

from . import cell_wall as cw
from . import nested_frame as nf

IN = 0.0254
FT = 0.3048
LB = 0.45359237
G = 9.80665

# name, value, unit, kind, why
CONSTANTS: tuple[tuple[str, float, str, str, str], ...] = (
    ("mu_wood_wood", 0.40, "-", "estimate", "friction of sawn wood on sawn wood, dry"),
    ("mu_foam_wood", 0.50, "-", "estimate", "friction of rigid foam board on sawn wood"),
    ("panel_in", 1.0, "in", "assumption", "the laid-in panel's thickness: one foam board"),
    ("foam_lb_ft3", 2.0, "lb/ft3", "estimate", "rigid foam board's density"),
)
C = {name: value for name, value, _u, _k, _w in CONSTANTS}


# ----------------------------------------------------------------------
# The faces, measured from the sectors' outlines
# ----------------------------------------------------------------------

def _face(outline, side: int):
    """A sector's sawn face on one side, as (start, end) from its point to its bark corner."""
    point = np.array(outline[0])
    corner = np.array(outline[1] if side > 0 else outline[-1])
    return point, corner


def _placed(splits: int, flipped: bool, shift_y: float):
    """A sector's outline in the panel's section: y across the member, z out of the dome.
    Point in: the point at z = 0 (the dome's inside), bark outward. Flipped: turned end for end
    about the member's axis, so the point is at the outside and the bark faces in."""
    o = nf.sector_outline(splits, arcs=8)
    r = max(z for _y, z in o)
    if flipped:
        o = [(y, r - z) for y, z in o]              # point to the outside, bark to the inside
    return [(y + shift_y, z) for y, z in o]


def face_gap_deg(outer: int, inner: int, flipped: bool) -> float:
    """The angle between the outer wedge's inner face and the face of the inner wedge laid
    against it. Zero means the two bear face to face; anything else is a line contact."""
    o = _placed(outer, False, 0.0)
    i = _placed(inner, flipped, 3.0)
    a0, a1 = _face(o, +1)                            # the first wedge's face toward the opening
    b0, b1 = _face(i, -1)                            # the inner wedge's face toward the first wedge
    da, db = a1 - a0, b1 - b0
    if flipped:
        db = -db                                     # measured from the same end (inside to outside)
    cos = float(np.dot(da, db) / (np.linalg.norm(da) * np.linalg.norm(db)))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def opening_taper_deg(splits: int, flipped: bool) -> float:
    """How far a ring's face toward the panel leans off the panel's normal, signed: positive when
    the opening widens toward the outside (a seat), negative when it narrows (an overlay only)."""
    o = _placed(splits, flipped, 0.0)
    a0, a1 = _face(o, +1)                            # the face toward the opening (+y)
    d = a1 - a0
    if flipped:
        d = -d                                       # inside to outside
    # leaning toward the opening (+y) as it goes out narrows the opening
    return -math.degrees(math.atan2(d[0], d[1]))


# ----------------------------------------------------------------------
# The seat
# ----------------------------------------------------------------------

def seat(splits: int = 16, mu: float | None = None) -> dict:
    """A panel pressed into a flipped ring's seat: the wedge's amplification and whether it locks."""
    mu = C["mu_foam_wood"] if mu is None else mu
    taper = opening_taper_deg(splits, True)
    t = math.radians(taper)
    return {"splits": splits, "taper_deg": taper, "tan": math.tan(t), "mu": mu,
            "self_locks": math.tan(t) < mu,
            # a push F into a seat of half-angle t presses each face with F / (2 sin t): both together
            "squeeze": 1.0 / math.sin(t),
            "depth_per_in": 1.0 / (2 * math.tan(t))}    # how far it sinks per inch of width it is oversize


# ----------------------------------------------------------------------
# The dome's panels, row by row
# ----------------------------------------------------------------------

def rows() -> list[dict]:
    """Each band of triangles: how steep it is and how much of a panel's weight presses into its seat."""
    v, faces, _e, _w = nf.dome()
    centre = np.array([0.0, 0.0, 0.0])
    out: dict[float, list] = {}
    for f in faces:
        a, b, c = (v[i] for i in f)
        n = np.cross(b - a, c - a)
        n /= np.linalg.norm(n)
        mid = (a + b + c) / 3
        if np.dot(n, mid - centre) < 0:
            n = -n
        area = 0.5 * float(np.linalg.norm(np.cross(b - a, c - a)))
        out.setdefault(round(float(mid[2]), 2), []).append((float(n[2]), area))
    rows_ = []
    for z, items in sorted(out.items(), reverse=True):
        up = float(np.mean([u for u, _a in items]))
        rows_.append({"height_m": z, "panels": len(items), "tilt_deg": math.degrees(math.acos(up)),
                      "into_seat": up, "area_m2": float(np.mean([a for _u, a in items]))})
    return rows_


def panel_lb(area_m2: float) -> float:
    return area_m2 / FT ** 2 * C["panel_in"] / 12 * C["foam_lb_ft3"]


def wind() -> dict:
    """A gust's suction on a panel against its weight, and what the skin over it must carry."""
    q = 0.5 * cw.C["air_density"] * cw.C["wind_gust_m_s"] ** 2 * cw.C["wind_cp"]     # Pa
    biggest = max(rows(), key=lambda r: r["area_m2"])
    weight_pa = panel_lb(biggest["area_m2"]) * LB * G / biggest["area_m2"]
    _v, _f, _e, _w = nf.dome()
    radius = float(_v[:, 2].max())
    return {"suction_pa": q, "suction_psf": q / 47.880, "gust_mph": cw.C["wind_gust_m_s"] / 0.44704,
            "panel_weight_pa": weight_pa, "ratio": q / weight_pa,
            "panel_lb": panel_lb(biggest["area_m2"]),
            "panel_suction_lb": q * biggest["area_m2"] / (LB * G),
            # a spherical membrane under uniform pressure: tension p R / 2 per unit length
            "skin_n_per_m": q * radius / 2, "skin_lb_per_in": q * radius / 2 / (LB * G) * IN,
            "radius_m": radius}


def facts() -> dict:
    gaps = {(o, i, fl): face_gap_deg(o, i, fl) for o in (16, 8) for i in (16, 8) for fl in (False, True)}
    return {"gaps": gaps, "taper_in16": opening_taper_deg(16, False), "taper_flip16": opening_taper_deg(16, True),
            "taper_flip8": opening_taper_deg(8, True), "seat16": seat(16), "seat8": seat(8),
            "seat16_wood": seat(16, C["mu_wood_wood"]), "seat8_wood": seat(8, C["mu_wood_wood"]),
            "rows": rows(), "wind": wind()}


def validate_flip_seat() -> None:
    f = facts()
    g = f["gaps"]
    # same split, both pointing in: the faces meet at the whole sector angle
    assert abs(g[(16, 16, False)] - 22.5) < 0.01, g[(16, 16, False)]
    assert abs(g[(8, 8, False)] - 45.0) < 0.01
    assert abs(g[(16, 8, False)] - 33.75) < 0.01
    # flipped, the same split bears face to face; mixed splits leave the difference of half-angles
    assert g[(16, 16, True)] < 1e-6 and g[(8, 8, True)] < 1e-6
    assert abs(g[(16, 8, True)] - 11.25) < 0.01
    # the first ring's opening narrows outward; the flipped ring's widens: a seat
    assert f["taper_in16"] < 0 < f["taper_flip16"]
    assert abs(f["taper_flip16"] - 11.25) < 0.01 and abs(f["taper_flip8"] - 22.5) < 0.01
    # foam locks in either seat; a wooden panel locks only in the skinnier wedge's shallower taper
    assert f["seat16"]["self_locks"] and f["seat8"]["self_locks"]
    assert f["seat16_wood"]["self_locks"] and not f["seat8_wood"]["self_locks"]
    rs = f["rows"]
    assert sum(r["panels"] for r in rs) == 40
    assert rs[0]["into_seat"] > rs[-1]["into_seat"] > 0
    w = f["wind"]
    assert w["ratio"] > 20, "a gust lifts a laid-in panel many times its weight"
    print(f"flip_seat OK: same split both-in {g[(16, 16, False)]:.2f} deg, flipped {g[(16, 16, True)]:.2f} deg; "
          f"seat {f['taper_flip16']:.2f} deg self-locks; gust suction {w['ratio']:.0f}x a panel's weight")


def report() -> str:
    f = facts()
    g = f["gaps"]
    lines = ["Flipping the inner wedge", ""]
    for o in (16, 8):
        for i in (16, 8):
            lines.append(f"  1/{o} frame, 1/{i} inner: both in {g[(o, i, False)]:6.2f} deg; flipped {g[(o, i, True)]:6.2f} deg")
    lines.append(f"  first ring's opening taper {f['taper_in16']:+.2f} deg (narrows outward); flipped 1/16 {f['taper_flip16']:+.2f}, 1/8 {f['taper_flip8']:+.2f}")
    for s in (f["seat16"], f["seat8"], f["seat16_wood"], f["seat8_wood"]):
        lines.append(f"  seat 1/{s['splits']}: tan {s['tan']:.3f} vs friction {s['mu']:.2f} -> "
                     f"{'locks' if s['self_locks'] else 'slides'}; squeeze x{s['squeeze']:.1f}")
    for r in f["rows"]:
        lines.append(f"  row at {r['height_m']:.2f} m: {r['panels']} panels, tilt {r['tilt_deg']:.0f} deg, "
                     f"{r['into_seat'] * 100:.0f}% of the weight into the seat")
    w = f["wind"]
    lines.append(f"  {w['gust_mph']:.0f} mph gust: suction {w['suction_psf']:.1f} psf = {w['ratio']:.0f}x the panel's weight "
                 f"({w['panel_suction_lb']:.0f} lb on a {w['panel_lb']:.1f} lb panel); skin carries {w['skin_lb_per_in']:.1f} lb per inch")
    return "\n".join(lines)


if __name__ == "__main__":
    validate_flip_seat()
    print(report())
