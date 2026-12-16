"""The free calculators' tables, from the project's own solvers (zeanahlab.com /tools).

Every figure a calculator on the site shows is read from what this writes; the page only scales
it by the size the visitor types (a strut's length is its chord factor times the radius, an area
goes with the radius squared, a volume with its cube) or picks the row for the inputs chosen.

    geodesic.json   dome_model.build_geodesic -- the simulator's own class-I dome, any frequency,
                    cut at the ring nearest the equator with that ring flattened, as the simulator
                    builds it: strut classes, hubs, panels, height, floor, skin, volume, and the
                    angles a builder cuts (hub bend, panel corners, folds, and hubless compound
                    cuts by two_v_demo.hubless_geometry's own mitre and bevel rules).
    zome.json       two_v_demo.zome_geometry.polar_zonohedron / ZomeBuild, per unit strut.
    dome-box.json   domology.science.efficiency, one row per floor size, checked against the
                    book's own reference floor.
    cost.json       two_v_demo.dome_costing: the 2V cost study's shelf prices and its four builds,
                    each quantity in its price's own unit so a visitor's own prices re-total it.

Run alone to write just these:  py -3.12 scripts/tools_export.py  (--check to compare)
`npm run facts` writes them too (scripts/export_facts.py).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
ROOT = SITE.parent
sys.path.insert(0, str(ROOT))

OUT = SITE / "src" / "generated" / "tools"

FREQUENCIES = (1, 2, 3, 4, 5, 6)
ZOME_DIRECTIONS = tuple(range(5, 13))
ZOME_PITCHES = tuple(range(30, 71))
FLOORS_SQFT = tuple(range(100, 2001, 10))


def _r(x: float, places: int = 6) -> float:
    return round(float(x), places)


def _letters(i: int) -> str:
    return chr(ord("A") + i) if i < 26 else f"A{i - 25}"


def _deg(cosine: float) -> float:
    return math.degrees(math.acos(float(np.clip(cosine, -1.0, 1.0))))


def _unit(v: np.ndarray) -> np.ndarray:
    return v / float(np.linalg.norm(v))


def _class_of(value: float, classes: list[float], tol: float = 1e-6) -> int:
    for i, c in enumerate(classes):
        if abs(value - c) <= tol:
            return i
    classes.append(value)
    return len(classes) - 1


def geodesic_frequency(frequency: int) -> dict:
    """One frequency of the simulator's dome at unit radius, counted and measured."""
    from dome_model import build_geodesic
    from two_v_demo.hubless_geometry import HublessStrut, TYPICAL_MITRE_SAW_MAX_DEG

    g = build_geodesic(frequency)
    v, faces, edges = g.verts, [tuple(int(i) for i in f) for f in g.faces], [(int(a), int(b)) for a, b in g.edges]
    centre = np.zeros(3)                      # the sphere's centre: the simulator's unit sphere
    length = {e: float(np.linalg.norm(v[e[0]] - v[e[1]])) for e in edges}

    # strut classes, longest first (A, B, C ... as the simulator's own bill of materials names them)
    sizes: list[float] = []
    for e in edges:
        _class_of(length[e], sizes)
    sizes.sort(reverse=True)
    cls = {e: _class_of(length[e], sizes) for e in edges}

    # hubs, by how many struts meet there
    degree: dict[int, int] = {}
    for a, b in edges:
        degree[a] = degree.get(a, 0) + 1
        degree[b] = degree.get(b, 0) + 1

    # panels, by the struts round them
    panel_kinds: dict[tuple[str, ...], dict] = {}
    normal_of: dict[tuple[int, int, int], np.ndarray] = {}
    face_area = 0.0
    volume = 0.0
    base_point = np.array([0.0, 0.0, g.base_z])
    for f in faces:
        p = v[list(f)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        face_area += 0.5 * float(np.linalg.norm(n))
        n = _unit(n)
        if float(np.dot(n, p.mean(axis=0) - base_point)) < 0:
            n = -n
        normal_of[f] = n
        volume += abs(float(np.dot(p[0] - base_point, np.cross(p[1] - base_point, p[2] - base_point)))) / 6.0
        sides = tuple(sorted(_letters(cls[tuple(sorted((f[i], f[(i + 1) % 3])))]) for i in range(3)))
        corners = sorted(_deg(float(np.dot(_unit(p[(i + 1) % 3] - p[i]), _unit(p[(i + 2) % 3] - p[i])))) for i in range(3))
        k = panel_kinds.setdefault(sides, {"sides": list(sides), "count": 0, "area": 0.5 * float(np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))),
                                           "cornersDeg": [_r(c, 3) for c in corners]})
        k["count"] += 1

    # the floor: the flattened base ring as a polygon
    ring = sorted(g.base_ring, key=lambda i: math.atan2(v[i, 1], v[i, 0]))
    xy = v[ring][:, :2]
    floor_area = 0.5 * abs(float(np.sum(xy[:, 0] * np.roll(xy[:, 1], -1) - np.roll(xy[:, 0], -1) * xy[:, 1])))
    floor_radius = float(np.mean(np.linalg.norm(xy, axis=1)))

    # folds between neighbouring panels, per strut class
    faces_at: dict[tuple[int, int], list] = {}
    for f in faces:
        for i in range(3):
            faces_at.setdefault(tuple(sorted((f[i], f[(i + 1) % 3]))), []).append(f)
    fold: dict[tuple[int, int], float | None] = {}
    for e in edges:
        two = faces_at.get(e, [])
        fold[e] = 180.0 - _deg(float(np.dot(normal_of[two[0]], normal_of[two[1]]))) if len(two) == 2 else None

    # hub bend: how far each strut end tips below the plane square to the radius at its hub
    struts = []
    for i, size in enumerate(sizes):
        mine = [e for e in edges if cls[e] == i]
        bends = []
        for a, b in mine:
            for x, y in ((a, b), (b, a)):
                bends.append(math.degrees(math.asin(float(np.clip(np.dot(_unit(v[y] - v[x]), -_unit(v[x] - centre)), -1, 1)))))
        folds = [fold[e] for e in mine if fold[e] is not None]
        struts.append({"label": _letters(i), "factor": _r(size, 7), "count": len(mine),
                       "bendDeg": [_r(min(bends), 3), _r(max(bends), 3)],
                       "foldDeg": [_r(min(folds), 3), _r(max(folds), 3)] if folds else None,
                       "rim": sum(1 for e in mine if fold[e] is None)})

    # hubless: every panel its own closed triangle, each end a compound cut, by the rules
    # two_v_demo.hubless_geometry measures its 2V dome with
    setups: dict[tuple[int, int], int] = {}
    for f in faces:
        for i in range(3):
            a, b, o = f[i], f[(i + 1) % 3], f[(i + 2) % 3]
            key = tuple(sorted((a, b)))
            s = HublessStrut(face=f, edge=key, length_factor=length[key],
                             corner_a_deg=_deg(float(np.dot(_unit(v[b] - v[a]), _unit(v[o] - v[a])))),
                             corner_b_deg=_deg(float(np.dot(_unit(v[a] - v[b]), _unit(v[o] - v[b])))),
                             dihedral_deg=fold[key])
            for end in ("a", "b"):
                k2 = (int(round(s.mitre_deg(end) * 1e2)), int(round(s.bevel_deg * 1e2)))
                setups[k2] = setups.get(k2, 0) + 1
    hubless = sorted(({"mitreDeg": m / 1e2, "bevelDeg": b / 1e2, "ends": c} for (m, b), c in setups.items()),
                     key=lambda s: (-s["ends"], s["mitreDeg"]))

    height = float(v[:, 2].max() - g.base_z)
    return {
        "frequency": frequency,
        "struts": struts,
        "strutTotal": len(edges),
        "hubs": [{"struts": d, "count": sum(1 for x in degree.values() if x == d)} for d in sorted(set(degree.values()))],
        "hubTotal": len(degree),
        "panels": sorted(({**k, "area": _r(k["area"], 7)} for k in panel_kinds.values()), key=lambda k: -k["count"]),
        "panelTotal": len(faces),
        "baseRing": len(ring),
        "heightFactor": _r(height),
        "floorRadiusFactor": _r(floor_radius),
        "floorAreaFactor": _r(floor_area),
        "skinFactor": _r(face_area),
        "volumeFactor": _r(volume),
        "hemisphere": abs(g.base_z) < 1e-6,
        "hubless": hubless,
        "sawMaxDeg": TYPICAL_MITRE_SAW_MAX_DEG,
    }


def geodesic() -> dict:
    rows = [geodesic_frequency(f) for f in FREQUENCIES]
    # The 2V row must agree with the book's own 2V geometry (two_v_demo.geometry via domology).
    from domology.science import two_v
    t = two_v()
    two = next(r for r in rows if r["frequency"] == 2)
    factors = sorted(s["factor"] for s in two["struts"])
    assert abs(factors[0] - t["short_factor"]) < 1e-6 and abs(factors[-1] - t["long_factor"]) < 1e-6, (factors, t)
    assert two["strutTotal"] == t["hemi_edges"] and two["panelTotal"] == t["hemi_faces"], two
    return {
        "_generated_by": "website/scripts/tools_export.py from dome_model.build_geodesic and two_v_demo.hubless_geometry -- do not edit",
        "basis": "class I, cut at the vertex ring nearest the equator, that ring flattened onto one plane (the simulator's flat-base dome); every factor is at radius 1",
        "frequencies": rows,
    }


def zome() -> dict:
    from two_v_demo.zome_geometry import ZomeBuild, polar_zonohedron
    rows = []
    for n in ZOME_DIRECTIONS:
        for pitch in ZOME_PITCHES:
            z = polar_zonohedron(n, float(pitch))
            b = ZomeBuild(z, 1.0)
            struts = [{"label": name, "count": count, "factor": _r(centre)} for name, count, centre, _cut in b.strut_table()]
            panels = [{"label": name, "count": count, "acuteDeg": _r(acute, 3), "shortDiag": _r(short), "longDiag": _r(long), "area": _r(area)}
                      for name, count, acute, short, long, area in b.panel_table() if count]
            rows.append({"directions": n, "pitchDeg": pitch, "height": _r(b.height), "floorRadius": _r(b.floor_radius),
                         "floorArea": _r(b.floor_area), "widest": _r(b.widest_diameter),
                         "struts": struts, "strutTotal": sum(s["count"] for s in struts),
                         "panels": panels, "panelTotal": len(z.dome_faces),
                         "rimCorners": len(z.rim_vertices), "hubKinds": len(z.hub_classes)})
    return {"_generated_by": "website/scripts/tools_export.py from two_v_demo.zome_geometry -- do not edit",
            "basis": "a polar zonohedron's roof half, every figure at strut length 1",
            "directions": list(ZOME_DIRECTIONS), "pitches": list(ZOME_PITCHES), "rows": rows}


def _dome_vs_box(floor: float, wall: float, panel_factor: float) -> dict:
    """domology.science.efficiency at any floor: the same box (1.3-to-1 plan, flat roof, the
    comparison's wall height) against a hemisphere and its 2V flat panels on a round floor."""
    width = math.sqrt(floor / 1.3)
    length = floor / width
    box_skin = 2.0 * wall * (width + length) + width * length
    radius = math.sqrt(floor / math.pi)
    return {"floor": floor, "boxWidth": width, "boxLength": length, "boxSkin": box_skin,
            "radius": radius, "curvedSkin": 2.0 * math.pi * radius ** 2, "panelSkin": panel_factor * radius ** 2}


def dome_box(geo: dict) -> dict:
    from domology.science import efficiency, two_v
    t = two_v()
    e = efficiency()
    panel_factor = t["equi_area"] * t["equi_count"] + t["iso_area"] * t["iso_count"]
    check = _dome_vs_box(e["floor"], e["wall"], panel_factor)
    for mine, theirs in (("boxSkin", "box_skin"), ("curvedSkin", "curved_skin"), ("panelSkin", "panel_skin"), ("radius", "dome_radius_ft")):
        assert abs(check[mine] - e[theirs]) < 1e-9, (mine, check[mine], e[theirs])
    two = next(r for r in geo["frequencies"] if r["frequency"] == 2)
    rows = []
    for floor in FLOORS_SQFT:
        d = _dome_vs_box(float(floor), e["wall"], panel_factor)
        r = d["radius"]
        rows.append({k: _r(x, 3) for k, x in d.items()} | {
            "boxVolume": _r(floor * e["wall"], 1),
            # the 2V dome on that floor: its polyhedron's own volume and height, from geodesic.json's 2V row
            "domeVolume": _r(two["volumeFactor"] * r ** 3, 1), "domeHeight": _r(two["heightFactor"] * r, 3)})
    return {"_generated_by": "website/scripts/tools_export.py from domology.science.efficiency -- do not edit",
            "wallFt": e["wall"], "planRatio": 1.3, "referenceFloor": e["floor"],
            "sphereToCube": _r(e["sphere_to_cube"]), "rows": rows}


def cost() -> dict:
    from two_v_demo import dome_costing as DC
    prices = [{"key": p.key, "usd": p.value, "units": p.units, "note": p.note} for p in DC.PRICES]
    builds = []
    for b in DC.build_variants():
        board = "board_2x6x12_pt" if b.pressure_treated else "board_2x6x12"
        rows = [
            {"item": "Lumber: struts and floor framing", "qty": b.strut_boards + b.floor_boards, "unit": "boards", "price": board,
             "from": f"{b.strut_boards} boards for the struts (two struts a board), {b.floor_boards} for the floor"},
            {"item": "OSB sheathing, shell and floor", "qty": b.sheathing_panels, "unit": "sheets", "price": "osb_half_4x8",
             "from": f"{b.shell_panels} for the shell, {b.floor_panels} for the floor"},
            {"item": "Foam insulation board", "qty": b.sheathing_panels if b.insulated else 0, "unit": "sheets", "price": "foam_1in_4x8",
             "from": "one behind every sheathing sheet" if b.insulated else "left out of this build"},
            {"item": "Epoxy", "qty": _r(b.resin_gallons, 6), "unit": "gallons", "price": "epoxy_gallon",
             "from": f"{b.glass_sqft:.0f} sq ft laminated at {b.resin_oz_per_sqft:g} oz a sq ft"},
            {"item": "Fibreglass cloth", "qty": _r(b.cloth_sqyd, 6), "unit": "sq yd", "price": "cloth_sqyd",
             "from": f"{b.glass_sqft:.0f} sq ft laminated"},
            {"item": "Hardware", "qty": 1, "unit": "lot", "price": "hardware", "from": "screws, bolts, brackets"},
            {"item": "Fixtures", "qty": 1, "unit": "lot", "price": "fixtures", "from": "kitchen, bath, electrical, the hatch"},
        ]
        by = {p["key"]: p["usd"] for p in prices}
        total = sum(r["qty"] * by[r["price"]] for r in rows)
        assert abs(total - b.total) < 0.005, (b.name, total, b.total)
        builds.append({"name": b.name.title(), "pressureTreated": b.pressure_treated, "cowboyHat": b.cowboy_hat,
                       "resinRate": b.resin_rate, "insulated": b.insulated, "rows": rows,
                       "shellTotal": _r(b.shell_total, 2), "total": _r(b.total, 2), "perSqft": _r(b.per_sqft, 2)})
    first = DC.build_variants()[0]
    return {"_generated_by": "website/scripts/tools_export.py from two_v_demo.dome_costing -- do not edit",
            "floorSqft": DC.FLOOR_SQFT, "diameterFt": _r(first.diameter_ft, 2), "shellSqft": _r(first.shell_sqft, 1),
            "prices": prices, "builds": builds}


def outputs() -> dict[Path, str]:
    geo = geodesic()
    dump = lambda d: json.dumps(d, separators=(",", ":"), ensure_ascii=False) + "\n"  # noqa: E731
    return {OUT / "geodesic.json": dump(geo), OUT / "zome.json": dump(zome()),
            OUT / "dome-box.json": dump(dome_box(geo)), OUT / "cost.json": dump(cost())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = outputs()
    if a.check:
        stale = [p for p, text in out.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        for p in stale:
            print(f"{p} is stale: run py -3.12 scripts/tools_export.py")
        return 1 if stale else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for p, text in out.items():
        p.write_text(text, encoding="utf-8")
        print(f"wrote {p.relative_to(SITE)} ({len(text) // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
