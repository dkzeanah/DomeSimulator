"""The whole skin from one roll, because the roll is as wide as the long strut.

The owner's cloth is 12 oz cotton duck, 72 in wide and 30 yards (1080 in) long: 540 sq ft.
The seed dome is a 2V hemisphere whose long edge is 72 in, so its forty triangles are
549.75 sq ft before a single seam. The owner's reading is right: the roll comes up short of the
whole dome. Leaving a bay door uncovered changes that, and one coincidence makes the cut simple.

**Every face of a 2V hemisphere has a long edge, and the long edge is the roll's width.** Lay any
face with that edge straight across the roll, selvage to selvage, and its apex sits on the
roll's centre line one triangle-height along. So cut the roll straight across into rectangles,
each 72 in wide and one triangle-height long. Cut from the two corners at one end to the middle
of the other end. That gives one whole triangle and two right-angled halves, and the two halves
are a second triangle split down its altitude: lap them along their selvages, which never fray,
and you have it. **Two triangles a rectangle, nothing left on the floor.** (A rectangle 62.35 in
long gives two all-long (AAA) faces; one 52.52 in long gives two long-short-short (BAB) faces.)

Nothing is trimmed off, so the cloth for the seams has to come from what is left over after the
last rectangle. With the whole dome there is nothing left over; the roll is short. With a door
there is, and the leftover becomes the seam tape: one strip per interior seam, bedded in silicone
over the strut, which is also the line where the skin is fastened down against the wind.

Everything here is measured off the dome_cover mesh (the repository's 2V geometry) at the size
the cloth actually lies at. **That size is a measurement, not a given.** The solver stands each
wedge's bark up to a log radius outside its reference triangle, so the cloth may lie on edges a
little longer than 72 in. ``edge_in`` is that measurement: a tape from hub to hub *over* the
frame, along a long strut, where the cloth will lie. At 72 in the panels meet on the seam lines.
Past 72 in the same cut still works, but each panel falls short of its seam lines and the
strips have to bridge a gap. :func:`plan` says how wide that gap is and whether the leftover
still covers it.

    py -3.12 -m dome_cover.roll_tiling                       # hexagon door, 72 in edge
    py -3.12 -m dome_cover.roll_tiling --door pentagon --edge 73.5
    py -3.12 -m dome_cover.roll_tiling --svg                 # the cutting drawing, new folder
"""

from __future__ import annotations

import argparse
import math
from collections import defaultdict

import numpy as np

from .mesh import LONG, SHORT, build_mesh

# name, value, unit, kind, why
CONSTANTS: tuple[tuple[str, float, str, str, str], ...] = (
    ("roll_w_in", 72.0, "in", "owner", "the roll as bought: 6 ft wide (measure the usable width, selvage to selvage)"),
    ("roll_l_in", 1080.0, "in", "owner", "the roll as bought: 30 yards"),
    ("cloth_usd", 250.0, "USD", "owner", "what the owner paid for the roll"),
    ("join_lap_in", 1.0, "in", "assumption", "how far the two selvages of a split triangle lap where they are joined"),
    ("strip_lap_in", 1.5, "in", "assumption", "how far a seam strip lies on each panel past the seam line"),
    ("min_strip_in", 3.0, "in", "assumption", "the narrowest seam strip worth cutting: a 1/4 in bead and a staple line"),
    ("batten_usd_ft", 0.35, "USD/ft", "estimate", "wood lath, 1/4 x 1-1/2 in, bought in bundles"),
)
C = {name: value for name, value, _u, _k, _w in CONSTANTS}

DOORS = ("hexagon", "pentagon", "none")


# ----------------------------------------------------------------------
# The dome at the size the cloth lies at
# ----------------------------------------------------------------------

def cloth_mesh(edge_in: float = 72.0):
    """The 2V hemisphere whose long edge is ``edge_in`` (what the cloth spans hub to hub)."""
    return build_mesh(edge_in / LONG)


def _fans(mesh) -> dict[int, list[int]]:
    fan: dict[int, list[int]] = defaultdict(list)
    for i, f in enumerate(mesh.faces):
        for v in f:
            fan[int(v)].append(i)
    return fan


def door_candidates(mesh, kind: str) -> list[int]:
    """Hub vertices whose whole fan can be left open as a door standing on the base ring.

    A side pentagon (five faces) or side hexagon (six) whose fan reaches the ground on one base
    edge: the door's sill is a base strut and it opens to the floor.
    """
    if kind == "none":
        return []
    want = {"pentagon": 5, "hexagon": 6}[kind]
    z = mesh.vertices[:, 2]
    eps = 1e-6 * mesh.radius
    out = []
    for v, fs in _fans(mesh).items():
        if z[v] <= eps or len(fs) != want:
            continue
        nb = {int(u) for i in fs for u in mesh.faces[i]} - {v}
        if sum(1 for u in nb if z[u] <= eps) == 2:
            out.append(v)
    return sorted(out)


def door_faces(mesh, kind: str, which: int = 0) -> list[int]:
    if kind == "none":
        return []
    return sorted(_fans(mesh)[door_candidates(mesh, kind)[which]])


def _edge_len(mesh, a: int, b: int) -> float:
    return float(np.linalg.norm(mesh.vertices[a] - mesh.vertices[b]))


def _face_kind(mesh, face) -> str:
    """AAA (every edge long) or BAB (one long edge, two short)."""
    lens = sorted(_edge_len(mesh, int(face[j]), int(face[(j + 1) % 3])) for j in range(3))
    return "AAA" if lens[0] > 0.5 * (LONG + SHORT) * mesh.radius else "BAB"


def _height_on_long(mesh, kind: str) -> float:
    long = LONG * mesh.radius
    side = long if kind == "AAA" else SHORT * mesh.radius
    return math.sqrt(side * side - (long / 2) ** 2)


def _inradius(mesh, kind: str) -> float:
    long = LONG * mesh.radius
    side = long if kind == "AAA" else SHORT * mesh.radius
    h = _height_on_long(mesh, kind)
    return (0.5 * long * h) / (0.5 * (long + 2 * side))


# ----------------------------------------------------------------------
# The plan
# ----------------------------------------------------------------------

def plan(door: str = "hexagon", edge_in: float = 72.0, roll_w_in: float | None = None,
         roll_l_in: float | None = None, shrink_pct: float = 0.0) -> dict:
    """The cutting plan for one door choice at one measured cloth edge.

    ``shrink_pct`` is what a wet-and-dry swatch test loses in each direction; it is applied to the
    roll, because the frame does not shrink.
    """
    assert door in DOORS, door
    mesh = cloth_mesh(edge_in)
    W = (roll_w_in or C["roll_w_in"]) * (1 - shrink_pct / 100)
    L = (roll_l_in or C["roll_l_in"]) * (1 - shrink_pct / 100)
    z = mesh.vertices[:, 2]
    eps = 1e-6 * mesh.radius
    open_faces = set(door_faces(mesh, door))
    covered = [i for i in range(len(mesh.faces)) if i not in open_faces]

    # faces by kind, and the rectangles that cut them: two faces a rectangle
    kinds = {k: [i for i in covered if _face_kind(mesh, mesh.faces[i]) == k] for k in ("AAA", "BAB")}
    scale = min(1.0, W / (LONG * mesh.radius))          # a panel cut at the roll's width
    runs = []
    x = 0.0
    for k in ("AAA", "BAB"):
        n = len(kinds[k])
        rects = math.ceil(n / 2)
        h = _height_on_long(mesh, k) * scale
        runs.append({"kind": k, "faces": n, "rects": rects, "spare": 2 * rects - n, "h_in": h,
                     "start_in": x, "length_in": rects * h})
        x += rects * h
    used = x
    left = L - used

    # seams: every edge of a covered face, by what is on its other side
    edges: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, f in enumerate(mesh.faces):
        for j in range(3):
            a, b = sorted((int(f[j]), int(f[(j + 1) % 3])))
            edges[(a, b)].append(i)
    interior, door_edge, base, sill = [], [], [], []
    for (a, b), fs in edges.items():
        cov = [i for i in fs if i not in open_faces]
        length = _edge_len(mesh, a, b)
        on_base = z[a] <= eps and z[b] <= eps
        if len(cov) == 2:
            interior.append(length)
        elif len(cov) == 1 and on_base:
            base.append(length)
        elif len(cov) == 1:
            door_edge.append(length)
        elif on_base:
            sill.append(length)
    seam_in = sum(interior)
    # what a panel cut at the roll's width misses of its own seam lines (zero when edge = width)
    gap = max(2 * (_inradius(mesh, k) - _inradius(mesh, k) * scale) for k in ("AAA", "BAB"))
    need_strip = gap + 2 * C["strip_lap_in"]
    strip = (left * W) / seam_in if (seam_in and left > 0) else 0.0
    perimeter_in = sum(base) + sum(door_edge)

    # the door: its opening measured on the cloth mesh
    door_dims = None
    if open_faces:
        vs = sorted({int(u) for i in open_faces for u in mesh.faces[i]})
        hub = door_candidates(mesh, door)[0]
        rim = [v for v in vs if v != hub]
        floor = [v for v in rim if z[v] <= eps]
        widest = max(_edge_len(mesh, a, b) for a in rim for b in rim)
        door_dims = {"sill_in": _edge_len(mesh, *floor), "widest_in": widest,
                     "height_in": float(max(z[v] for v in rim)), "hub_z_in": float(z[hub])}

    area = lambda fs: sum(mesh.face_area(mesh.faces[i]) for i in fs) / 144
    return {
        "door": door, "edge_in": edge_in, "radius_in": mesh.radius, "roll_w_in": W, "roll_l_in": L,
        "shrink_pct": shrink_pct, "dome_ft2": mesh.total_area_ft2(), "open_ft2": area(open_faces),
        "covered_ft2": area(covered), "roll_ft2": W * L / 144, "faces": len(covered),
        "open_faces": sorted(open_faces), "covered_faces": covered, "kinds": kinds,
        "runs": runs, "used_in": used, "left_in": left, "fits": left >= -1e-6,
        "left_ft2": max(0.0, left) * W / 144, "panel_scale": scale,
        "seams": len(interior), "seam_ft": seam_in / 12, "base_edges": len(base), "door_edges": len(door_edge),
        "sill_edges": len(sill), "perimeter_ft": perimeter_in / 12,
        "strip_in": strip, "gap_in": gap, "need_strip_in": need_strip,
        "strips_ok": strip >= max(C["min_strip_in"], need_strip),
        # more roll it would take for strips that close every seam
        "extra_in": max(0.0, (seam_in * max(C["min_strip_in"], need_strip) - max(0.0, left) * W) / W) if seam_in else 0.0,
        "batten_ft": perimeter_in / 12, "batten_usd": perimeter_in / 12 * C["batten_usd_ft"],
        "door_dims": door_dims, "usd_ft2": C["cloth_usd"] / (W * L / 144),
    }


def options(edge_in: float = 72.0, shrink_pct: float = 0.0) -> list[dict]:
    """No door, a pentagon door, a hexagon door: the same cut, side by side."""
    return [plan(d, edge_in, shrink_pct=shrink_pct) for d in ("none", "pentagon", "hexagon")]


def bark_edge_in(edge_in: float = 72.0) -> float:
    """The long edge measured over the bark: each wedge stands up to a log radius outside its triangle."""
    import seed_model
    from two_v_demo import nested_frame as nf
    sec = nf.section(nf.EIGHTH)
    r = seed_model.seed_geometry().radius_in
    return edge_in * (r + sec["depth_in"] * math.cos(math.radians(sec["face_deg"]))) / r


def edge_limit(door: str = "hexagon", lo: float = 72.0, hi: float = 80.0) -> float:
    """The longest measured cloth edge at which this door's leftover still makes wide-enough strips."""
    if not plan(door, lo)["strips_ok"]:
        return lo
    for _ in range(40):
        mid = (lo + hi) / 2
        if plan(door, mid)["strips_ok"]:
            lo = mid
        else:
            hi = mid
    return lo


# ----------------------------------------------------------------------
# The drawing: one rectangle after another down the roll
# ----------------------------------------------------------------------

def layout(p: dict) -> list[dict]:
    """Every cut piece on the roll: x along the roll from the cut end, y across from one selvage.

    Each rectangle holds a whole face (base on one short end, apex at the middle of the other)
    and two halves of a second face that lap along their selvage edges.
    """
    W = p["roll_w_in"]
    pieces = []
    tri = 0
    for run in p["runs"]:
        h = run["h_in"]
        for r in range(run["rects"]):
            a = run["start_in"] + r * h
            b = a + h
            flip = r % 2 == 1                    # alternate which end the base sits on
            base_x, tip_x = (b, a) if flip else (a, b)
            tag = f"{run['kind']}-{r + 1:02d}"
            pieces.append({"name": f"{tag}W", "kind": run["kind"], "rect": r, "role": "whole",
                           "pts": [(base_x, 0.0), (base_x, W), (tip_x, W / 2)]})
            pieces.append({"name": f"{tag}H1", "kind": run["kind"], "rect": r, "role": "half",
                           "pts": [(base_x, W), (tip_x, W), (tip_x, W / 2)]})
            pieces.append({"name": f"{tag}H2", "kind": run["kind"], "rect": r, "role": "half",
                           "pts": [(base_x, 0.0), (tip_x, 0.0), (tip_x, W / 2)]})
            tri += 2
    return pieces


def svg(p: dict, scale: float = 0.62) -> str:
    """The cutting drawing as SVG: the roll laid left to right, every cut line, every piece named."""
    W, L = p["roll_w_in"], p["roll_l_in"]
    m = 30
    wpx, hpx = L * scale + 2 * m, W * scale + 2 * m + 92
    X = lambda x: m + x * scale
    Y = lambda y: m + 60 + (W - y) * scale
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{wpx:.0f}" height="{hpx:.0f}" '
           f'viewBox="0 0 {wpx:.0f} {hpx:.0f}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="100%" height="100%" fill="#fbf7ee"/>',
           f'<text x="{m}" y="24" font-size="15" font-weight="bold">Duck cloth roll {W:.0f} x {L:.0f} in: '
           f'{p["door"]} door, cloth edge {p["edge_in"]:.1f} in -- {p["faces"]} faces from '
           f'{sum(r["rects"] for r in p["runs"])} rectangles</text>',
           f'<text x="{m}" y="44" font-size="12">Cut straight across at every tick; in each rectangle cut from the two corners '
           f'at one end to the middle of the other. Shaded: whole face. Light: two halves of one face, lapped '
           f'{C["join_lap_in"]:.0f} in along their selvages. Hatched: leftover for seam strips.</text>',
           f'<rect x="{X(0):.1f}" y="{Y(W):.1f}" width="{L * scale:.1f}" height="{W * scale:.1f}" '
           f'fill="#efe3c6" stroke="#6b5a3a" stroke-width="1.2"/>']
    for pc in layout(p):
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pc["pts"])
        fill = {"AAA": "#d9b77a", "BAB": "#c9a86a"}[pc["kind"]] if pc["role"] == "whole" else "#ead7ad"
        out.append(f'<polygon points="{pts}" fill="{fill}" stroke="#3b2f1e" stroke-width="0.9"/>')
        cx = sum(x for x, _ in pc["pts"]) / 3
        cy = sum(y for _, y in pc["pts"]) / 3
        out.append(f'<text x="{X(cx):.1f}" y="{Y(cy) + 3:.1f}" font-size="7.5" text-anchor="middle">{pc["name"]}</text>')
    if p["left_in"] > 0:
        x0 = p["used_in"]
        out.append(f'<defs><pattern id="h" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                   f'<line x1="0" y1="0" x2="0" y2="6" stroke="#8a7a5a" stroke-width="1"/></pattern></defs>')
        out.append(f'<rect x="{X(x0):.1f}" y="{Y(W):.1f}" width="{p["left_in"] * scale:.1f}" height="{W * scale:.1f}" '
                   f'fill="url(#h)" stroke="#6b5a3a"/>')
        out.append(f'<text x="{X(x0 + p["left_in"] / 2):.1f}" y="{Y(W / 2):.1f}" font-size="10" text-anchor="middle">'
                   f'{p["left_in"]:.0f} in left: {p["seams"]} strips {p["strip_in"]:.1f} in</text>')
    for run in p["runs"]:
        for r in range(run["rects"] + 1):
            x = run["start_in"] + r * run["h_in"]
            out.append(f'<text x="{X(x):.1f}" y="{Y(0) + 14:.1f}" font-size="8" text-anchor="middle">{x:.1f}</text>')
    y = Y(0) + 34
    for run in p["runs"]:
        out.append(f'<text x="{m}" y="{y:.0f}" font-size="11">{run["kind"]}: {run["faces"]} faces, {run["rects"]} rectangles '
                   f'x {run["h_in"]:.2f} in = {run["length_in"]:.1f} in'
                   + (f' ({run["spare"]} spare face for repairs)' if run["spare"] else "") + '</text>')
        y += 15
    out.append("</svg>")
    return "\n".join(out)


# ----------------------------------------------------------------------
# Proof and report
# ----------------------------------------------------------------------

def validate_roll_tiling() -> None:
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    none, pent, hexa = options()
    assert abs(none["dome_ft2"] - 549.75) < 0.05
    assert not none["fits"], "the whole dome does not come out of one roll: the owner's reading"
    assert pent["fits"] and hexa["fits"]
    assert len(door_candidates(cloth_mesh(), "pentagon")) == 5 and len(door_candidates(cloth_mesh(), "hexagon")) == 5
    assert pent["faces"] == 35 and hexa["faces"] == 34
    for p in (pent, hexa):
        pcs = layout(p)
        polys = [Polygon(pc["pts"]) for pc in pcs]
        # the pieces tile the rectangles exactly: no overlap, no gap
        assert abs(sum(q.area for q in polys) - unary_union(polys).area) < 1e-6
        assert abs(unary_union(polys).area - p["used_in"] * p["roll_w_in"]) < 1e-6
        assert all(-1e-9 <= y <= p["roll_w_in"] + 1e-9 and -1e-9 <= x <= p["used_in"] + 1e-9
                   for pc in pcs for x, y in pc["pts"])
        # a whole piece is the face; two halves are the face too
        for pc in pcs:
            if pc["role"] == "whole":
                h = next(r["h_in"] for r in p["runs"] if r["kind"] == pc["kind"])
                assert abs(Polygon(pc["pts"]).area - 0.5 * p["roll_w_in"] * h) < 1e-6
    assert hexa["left_in"] > pent["left_in"] > 0
    assert hexa["strips_ok"] and not pent["strips_ok"], "only the hexagon door leaves seam tape for every seam"
    assert plan("hexagon", 75.0)["gap_in"] > 1.5
    print(f"roll_tiling OK: whole dome {none['dome_ft2']:.1f} sq ft vs roll {none['roll_ft2']:.0f}; "
          f"short by {-none['left_in']:.1f} in; pentagon door leaves {pent['left_in']:.1f} in, "
          f"hexagon {hexa['left_in']:.1f} in ({hexa['strip_in']:.1f} in strips)")


def report(edge_in: float = 72.0, shrink_pct: float = 0.0) -> str:
    rows = []
    for p in options(edge_in, shrink_pct):
        rows.append(f"  {p['door']:8s} {p['faces']:2d} faces {p['covered_ft2']:6.1f} sq ft  roll used "
                    f"{p['used_in']:7.1f} in  left {p['left_in']:7.1f} in  "
                    + (f"strips {p['strip_in']:.1f} in for {p['seams']} seams" if p['fits'] else "DOES NOT FIT"))
    hexa = plan("hexagon", edge_in, shrink_pct=shrink_pct)
    d = hexa["door_dims"]
    return "\n".join([
        f"Duck cloth {hexa['roll_w_in']:.1f} x {hexa['roll_l_in']:.0f} in ({hexa['roll_ft2']:.0f} sq ft); "
        f"cloth edge {edge_in:.1f} in; dome {hexa['dome_ft2']:.1f} sq ft",
        *rows,
        "",
        "  hexagon door: sill {:.0f} in, widest {:.0f} in, {:.0f} in tall; {} rectangles".format(
            d["sill_in"], d["widest_in"], d["height_in"], sum(r["rects"] for r in hexa["runs"])),
        *(f"    {r['kind']}: {r['rects']} rectangles of 72 x {r['h_in']:.2f} in -> {r['faces']} faces"
          + (f" + {r['spare']} spare" if r["spare"] else "") for r in hexa["runs"]),
        f"  battens for the hem and door edges: {hexa['batten_ft']:.0f} ft, ${hexa['batten_usd']:.0f}",
        f"  longest cloth edge that still leaves wide-enough strips: {edge_limit('hexagon'):.2f} in",
    ])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dome_cover.roll_tiling")
    ap.add_argument("--door", default="hexagon", choices=DOORS)
    ap.add_argument("--edge", type=float, default=72.0, help="measured cloth edge, hub to hub over the frame (in)")
    ap.add_argument("--shrink", type=float, default=0.0, help="swatch-test shrinkage, percent")
    ap.add_argument("--svg", action="store_true", help="write the cutting drawing into a new deliverables folder")
    a = ap.parse_args(argv)
    validate_roll_tiling()
    print(report(a.edge, a.shrink))
    if a.svg:
        import medialib
        p = plan(a.door, a.edge, shrink_pct=a.shrink)
        folder = medialib.new_folder(f"duck-cloth-roll-cut-{a.door}")
        (folder / "roll-cut.svg").write_text(svg(p), encoding="utf-8")
        (folder / "README.txt").write_text(report(a.edge, a.shrink) + "\n", encoding="utf-8")
        print(f"wrote {folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
