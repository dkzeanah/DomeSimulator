"""The cap cover: the biggest circle round the apex that the owner's 6 ft x 30 ft cloth covers.

The owner's brief (2026-12-20): the 6 x 60 ft piece is the second layer; the 6 x 30 ft piece is the
outer cover, centred on the apex, reaching as far down as it can, and sewn **the simplest way there
is**. Wrinkles and a loose fit are fine.

So every piece is a straight-sided trapezoid or a hexagon, marked with a tape and a chalk line:

* **6 gores** from the apex down, their points cut off (6 seams that would all meet at the top are
  the fussiest sewing on the cover and the likeliest leak);
* **one hexagon patch** over the cut-off points, sewn on top so it sheds over the gores;
* **a ring of 6 trapezoids** under the gores' lower edge, one under each gore, so every seam is a
  straight line on a straight line: gore seams meet ring seams end to end, and the gore-to-ring lap
  is six straight stitched lines.

Sizes come off the sphere through the frame's hubs (the dome_cover mesh, 72 in long strut): a circle
``s`` in down the surface from the apex is ``2 pi R sin(s/R)`` round, and each piece takes its sixth.
Straight sides where the true gore is slightly curved: that is the wrinkle the owner accepted.
Run ``py -3.12 -m dome_cover.cap_cover`` (``--draw`` files the cutting drawings in a new numbered
folder).
"""

from __future__ import annotations

import argparse
import math
from functools import lru_cache

import numpy as np

OWNER, STANDARD, ESTIMATE = "owner", "standard", "estimate"

#: (name, value, unit, source, why)
CONSTANTS = (
    ("roll_w_in", 72.0, "in", OWNER, "The outer-cover piece is 6 ft wide (2026-12-20)."),
    ("roll_l_in", 360.0, "in", OWNER, "And 30 ft long."),
    ("edge_in", 72.0, "in", OWNER, "Long strut, hub to hub; no growth for layers (the owner: overfit does not matter)."),
    ("lap_in", 3.0, "in", OWNER, "Patch over gores, gores over ring: the least lap the owner has named (3-6 in)."),
    ("seam_in", 1.0, "in", STANDARD, "Allowance on each side of a joining seam: two pieces lapped 2 in, stitched twice."),
    ("hem_in", 1.0, "in", STANDARD, "Every edge left showing is turned under once."),
    ("pieces", 6, "", OWNER, "Six gores, six ring pieces, one patch."),
    ("grid_in", 0.5, "in", ESTIMATE, "Resolution of the layout search; every piece is kept one cell clear of the next."),
)
C = {n: v for n, v, *_ in CONSTANTS}


@lru_cache(maxsize=4)
def sphere_r(edge_in: float = None) -> float:
    """Radius of the sphere through the frame's hubs (least squares over the mesh's vertices)."""
    from . import roll_tiling as rt
    V = np.asarray(rt.cloth_mesh(edge_in or C["edge_in"]).vertices, float)
    sol = np.linalg.lstsq(np.c_[2 * V, np.ones(len(V))], (V ** 2).sum(1), rcond=None)[0]
    return float(math.sqrt(sol[3] + sol[:3] @ sol[:3]))


def round_at(s: float, R: float) -> float:
    """How far round the dome is a circle ``s`` in down the surface from the apex."""
    return 2 * math.pi * R * math.sin(s / R)


def trapezoid(top: float, bottom: float, height: float) -> list[tuple[float, float]]:
    """Symmetric about x = 0, top edge at y = height."""
    return [(-bottom / 2, 0.0), (bottom / 2, 0.0), (top / 2, height), (-top / 2, height)]


def hexagon(apothem: float) -> list[tuple[float, float]]:
    """Flat side down; corners at apothem / cos 30."""
    rc = apothem / math.cos(math.pi / 6)
    return [(rc * math.cos(math.radians(a)), rc * math.sin(math.radians(a))) for a in range(-120, 240, 60)]


def pieces(p: float, r1: float, r2: float, R: float = None) -> list[dict]:
    """The cut pieces for points cut at ``p``, gores to ``r1``, ring to ``r2`` (in down the surface).

    Each piece carries its finished sizes and its cut outline (allowances added)."""
    R = R or sphere_r()
    n, lap, sm, hm = int(C["pieces"]), C["lap_in"], C["seam_in"], C["hem_in"]
    out = []
    # gore: finished from p (raw edge, under the patch) to r1 (hemmed, laps over the ring)
    gt, gb, gh = round_at(p, R) / n, round_at(r1, R) / n, r1 - p
    out += [dict(kind="gore", name=f"Gore {i + 1}", top=gt, bottom=gb, height=gh,
                 cut=trapezoid(gt + 2 * sm, gb + 2 * sm, gh + hm),
                 cut_top=gt + 2 * sm, cut_bottom=gb + 2 * sm, cut_height=gh + hm) for i in range(n)]
    # ring: finished from r1 - lap (raw, under the gores) to r2 (hemmed)
    ra = r1 - lap
    rt_, rb, rh = round_at(ra, R) / n, round_at(r2, R) / n, r2 - ra
    out += [dict(kind="ring", name=f"Ring {i + 1}", top=rt_, bottom=rb, height=rh,
                 cut=trapezoid(rt_ + 2 * sm, rb + 2 * sm, rh + hm),
                 cut_top=rt_ + 2 * sm, cut_bottom=rb + 2 * sm, cut_height=rh + hm) for i in range(n)]
    # patch: a hexagon whose flats reach lap past the gores' cut points, plus its hem
    ap = p + lap
    out.append(dict(kind="patch", name="Apex patch", apothem=ap, cut_apothem=ap + hm,
                    cut=hexagon(ap + hm), flat=2 * (ap + hm), corners=2 * (ap + hm) / math.cos(math.pi / 6)))
    return out


# ----------------------------------------------------------------------
# Laying the pieces on the cloth: bottom-left fill on a grid
# ----------------------------------------------------------------------

def _mask(poly, ang: float, g: float):
    from matplotlib.path import Path as MPath
    a = math.radians(ang)
    P = np.array([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in poly])
    P -= P.min(0)
    w, h = (np.ceil(P.max(0) / g).astype(int) + 3)
    xs, ys = np.meshgrid((np.arange(w) - 1) * g, (np.arange(h) - 1) * g, indexing="ij")
    pts = np.c_[xs.ravel(), ys.ravel()]
    m = MPath(P).contains_points(pts, radius=g * 1.5).reshape(w, h)   # grown a cell: the gap between pieces
    return m, P


#: How the pieces may be tried on the cloth: (order, placement rule). ``left`` puts each piece where
#: it ends nearest the start of the cloth; ``low`` fills along one edge first, so pieces run in lanes.
STRATEGIES = (("area", "left"), ("area", "low"), ("ring", "low"), ("gore", "low"), ("ring", "left"), ("gore", "left"))


def _order(cuts, how):
    big = sorted(range(len(cuts)), key=lambda i: -_area(cuts[i]["cut"]))
    if how == "area":
        return big
    rank = dict(ring={"ring": 0, "gore": 1, "patch": 2}, gore={"gore": 0, "ring": 1, "patch": 2})[how]
    return sorted(big, key=lambda i: rank[cuts[i]["kind"]])


def _lay_once(cuts, how, rule, W, L, g):
    from scipy.signal import fftconvolve
    nx, ny = int(L / g), int(W / g)
    occ = np.zeros((nx, ny))
    placed = []
    for i in _order(cuts, how):
        best = None
        for ang in (0, 180, 90, 270):
            m, P = _mask(cuts[i]["cut"], ang, g)
            mw, mh = m.shape
            if mw > nx or mh > ny:
                continue
            ov = fftconvolve(occ, m[::-1, ::-1].astype(float), mode="valid")
            free = np.argwhere(ov < 0.5)
            if not len(free):
                continue
            if rule == "left":
                key = np.c_[free[:, 0] + mw, free[:, 0], free[:, 1]]
            else:
                key = np.c_[free[:, 1], free[:, 0], free[:, 0]]
            k = np.lexsort(key.T[::-1])[0]
            x, y = free[k]
            if best is None or tuple(key[k]) < best[0]:
                best = (tuple(key[k]), ang, m, P, x, y)
        if best is None:
            return None
        _, ang, m, P, x, y = best
        occ[x:x + m.shape[0], y:y + m.shape[1]] += m
        placed.append(dict(piece=cuts[i], ang=ang, outline=P + np.array([(x + 1) * g, (y + 1) * g])))
    used = max(float(q["outline"][:, 0].max()) for q in placed)
    return dict(placed=placed, used_in=used, left_in=L - used, strategy=f"{how}/{rule}")


def lay(cuts: list[dict], W: float = None, L: float = None, g: float = None, shortest: bool = False) -> dict | None:
    """Every piece placed on the cloth, or None if no strategy fits them all. The first that fits,
    or with ``shortest`` the one that leaves the most cloth."""
    W, L, g = W or C["roll_w_in"], L or C["roll_l_in"], g or C["grid_in"]
    best = None
    for how, rule in STRATEGIES:
        r = _lay_once(cuts, how, rule, W, L, g)
        if r and not shortest:
            return r
        if r and (best is None or r["used_in"] < best["used_in"]):
            best = r
    return best


def _area(poly) -> float:
    P = np.asarray(poly)
    return 0.5 * abs(np.dot(P[:, 0], np.roll(P[:, 1], 1)) - np.dot(P[:, 1], np.roll(P[:, 0], 1)))


# ----------------------------------------------------------------------
# The search: the farthest r2, over where the points are cut and where the gores stop
# ----------------------------------------------------------------------

def _fits(p, r1, r2):
    return lay(pieces(p, r1, r2))


@lru_cache(maxsize=2)
def solve() -> dict:
    best = None
    for p in (6.0, 8.0, 10.0, 12.0):
        for r1 in np.arange(34.0, 70.0, 2.0):
            lo = r1 + 4.0
            if best and not _fits(p, r1, best["r2"] + 0.5):
                continue
            if not _fits(p, r1, lo):
                continue
            hi = lo + 60.0
            while hi - lo > 0.5:                       # bisect the reach
                mid = (lo + hi) / 2
                (lo, hi) = (mid, hi) if _fits(p, r1, mid) else (lo, mid)
            if best is None or lo > best["r2"]:
                best = dict(p=p, r1=float(r1), r2=float(lo))
    best["pieces"] = pieces(best["p"], best["r1"], best["r2"])
    best["layout"] = lay(best["pieces"], shortest=True)
    R = sphere_r()
    r2 = best["r2"]
    best.update(R=R, across_surface=2 * r2, across_plan=2 * R * math.sin(r2 / R),
                drop=R * (1 - math.cos(r2 / R)), area_ft2=2 * math.pi * R * R * (1 - math.cos(r2 / R)) / 144,
                corner_s=63.67 * C["edge_in"] / 72.0)
    return best


def report(d: dict = None) -> str:
    d = d or solve()
    P = d["pieces"]
    g, r, h = P[0], P[6], P[12]
    lines = [
        f"Cap cover from {C['roll_w_in']:.0f} x {C['roll_l_in']:.0f} in cloth (sphere through the hubs R = {d['R']:.1f} in)",
        f"  reaches {d['r2']:.1f} in down the surface from the apex all round: {d['across_surface']:.0f} in "
        f"({d['across_surface'] / 12:.1f} ft) across over the cloth, {d['across_plan']:.0f} in ({d['across_plan'] / 12:.1f} ft) "
        f"in plan, {d['drop']:.0f} in below the apex, {d['area_ft2']:.0f} sq ft",
        f"  pentagon corners are {d['corner_s']:.1f} in from the apex: covered with {d['r2'] - d['corner_s']:.0f} in to spare",
        f"  gores: points cut at {d['p']:.0f} in, down to {d['r1']:.0f} in; ring from {d['r1'] - C['lap_in']:.0f} to {d['r2']:.1f} in",
        "",
        "CUT SIZES (allowances included; all inches)",
        f"  6 gores      top {g['cut_top']:.1f}  bottom {g['cut_bottom']:.1f}  height {g['cut_height']:.1f}",
        f"  6 ring       top {r['cut_top']:.1f}  bottom {r['cut_bottom']:.1f}  height {r['cut_height']:.1f}",
        f"  1 patch      hexagon {h['flat']:.1f} across the flats ({h['flat'] / 2:.1f} centre to each flat), "
        f"{h['corners']:.1f} corner to corner",
        "",
        "FINISHED SIZES (what lies on the dome)",
        f"  gore         top {g['top']:.1f}  bottom {g['bottom']:.1f}  height {g['height']:.1f}",
        f"  ring piece   top {r['top']:.1f}  bottom {r['bottom']:.1f}  height {r['height']:.1f}",
        f"  allowances: {C['seam_in']:.0f} in each sloping side (2 in flat seams), {C['hem_in']:.0f} in hem on each bottom edge "
        f"and round the patch; tops of gores and ring left raw (they sit {C['lap_in']:.0f} in under a lap)",
        "",
        f"Cloth used {d['layout']['used_in']:.0f} of {C['roll_l_in']:.0f} in; {d['layout']['left_in']:.0f} in left "
        f"(laid {d['layout']['strategy']}).",
    ]
    return "\n".join(lines)


def points_md(d: dict = None) -> str:
    """Where to mark each piece: corner coordinates from the start end (x) and the near selvedge (y)."""
    d = d or solve()
    out = ["", "## Marking the cloth", "",
           "x = inches along the cloth from the start end; y = inches across from the near edge. "
           "Mark each corner, snap a chalk line between them.", ""]
    for q in sorted(d["layout"]["placed"], key=lambda q: q["outline"][:, 0].min()):
        pts = "  ".join(f"({x:.1f}, {y:.1f})" for x, y in q["outline"])
        out.append(f"* **{q['piece']['name']}**: {pts}")
    return "\n".join(out)


SEW = (
    "1. **Ring.** Lap the six ring pieces end to end, 2 in, and stitch each lap twice: a loop.",
    "2. **Gores.** Lap the six gores side by side, 2 in, stitch each twice: a cone with its point missing.",
    "3. **Hems.** Turn 1 in under along the bottom of the gores and the bottom of the ring; stitch.",
    "4. **Gores over ring.** Slide the cone's bottom edge 3 in down over the ring's top edge, gore seams "
    "on ring seams, and stitch along the hem: six straight lines.",
    "5. **Patch.** Hem the hexagon all round (1 in), centre it over the hole, flats square to the gores, "
    "and stitch round it 3 in in from the gores' cut points.",
    "6. **Coat.** Roll the silicone on over every seam first, then the whole cover.",
)


def draw_layout(d: dict, path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly, Rectangle
    col = dict(gore="#e0b040", ring="#6aa0d8", patch="#d9663a")
    fig, ax = plt.subplots(figsize=(22, 6.2))
    ax.add_patch(Rectangle((0, 0), C["roll_l_in"], C["roll_w_in"], fill=False, lw=1.6, ec="#333"))
    for q in d["layout"]["placed"]:
        P = q["outline"]
        ax.add_patch(MPoly(P, closed=True, fc=col[q["piece"]["kind"]], ec="#222", alpha=0.75, lw=1.0))
        cx, cy = P.mean(0)
        ax.text(cx, cy, q["piece"]["name"], ha="center", va="center", fontsize=10, weight="bold")
    for x in range(0, int(C["roll_l_in"]) + 1, 12):
        ax.plot([x, x], [-1.5, 0], color="#333", lw=0.8)
        ax.text(x, -4, f"{x // 12}'", ha="center", va="top", fontsize=8)
    ax.set_xlim(-6, C["roll_l_in"] + 6); ax.set_ylim(-10, C["roll_w_in"] + 6); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Cap cover on the {C['roll_w_in'] / 12:.0f} ft x {C['roll_l_in'] / 12:.0f} ft cloth: 6 gores, 6 ring pieces, "
                 f"1 apex patch. Reaches {d['r2']:.0f} in down from the apex ({d['across_surface'] / 12:.1f} ft circle). "
                 f"Used {d['layout']['used_in']:.0f} in, {d['layout']['left_in']:.0f} in spare.", fontsize=12)
    fig.savefig(path, bbox_inches="tight", dpi=110)
    plt.close(fig)


def _dim(ax, a, b, text, off, size=11):
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    n = np.array([-dy, dx]) / math.hypot(dx, dy) * off
    p0, p1 = np.array(a) + n, np.array(b) + n
    ax.annotate("", p0, p1, arrowprops=dict(arrowstyle="<->", lw=1.0))
    m = (p0 + p1) / 2 + n / abs(off) * 3.5
    ax.text(*m, text, ha="center", va="center", fontsize=size,
            rotation=math.degrees(math.atan2(dy, dx)) if abs(dx) < abs(dy) else 0)


def draw_pieces(d: dict, path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    P = d["pieces"]
    g, r, h = P[0], P[6], P[12]
    fig, axs = plt.subplots(1, 3, figsize=(22, 9), gridspec_kw=dict(width_ratios=[0.9, 1.4, 0.7]))
    for ax, q, col, title, n in ((axs[0], g, "#e0b040", "GORE: cut 6", 6), (axs[1], r, "#6aa0d8", "RING PIECE: cut 6", 6),
                                 (axs[2], h, "#d9663a", "APEX PATCH: cut 1", 1)):
        C_ = np.array(q["cut"])
        ax.add_patch(MPoly(C_, closed=True, fc=col, alpha=0.35, ec="#222", lw=1.6))
        if q["kind"] != "patch":
            fin = np.array(trapezoid(q["top"], q["bottom"], q["height"])) + [0, C["hem_in"]]
            ax.add_patch(MPoly(fin, closed=True, fill=False, ec="#222", lw=1.0, ls="--"))
            a, b, c2, d2 = C_
            _dim(ax, a, b, f"{q['cut_bottom']:.1f}", -7)
            _dim(ax, d2, c2, f"{q['cut_top']:.1f}", 7)
            hx = a[0] - 4
            ax.annotate("", (hx, 0), (hx, q["cut_height"]), arrowprops=dict(arrowstyle="<->", lw=1.0))
            ax.text(hx - 2, q["cut_height"] / 2, f"{q['cut_height']:.1f}", ha="right", va="center", fontsize=11)
            ax.text(0, q["cut_height"] * 0.45, f"dashed = finished\n{q['bottom']:.1f} / {q['top']:.1f} x {q['height']:.1f}\n"
                    f"1 in seam each side\n1 in hem at bottom\ntop edge raw", ha="center", fontsize=10)
        else:
            fin = np.array(hexagon(q["apothem"]))
            ax.add_patch(MPoly(fin, closed=True, fill=False, ec="#222", lw=1.0, ls="--"))
            ax.add_patch(MPoly(np.array(hexagon(d["p"])), closed=True, fill=False, ec="#a33", lw=1.0, ls=":"))
            ap = q["cut_apothem"]
            ax.annotate("", (0, -ap), (0, ap), arrowprops=dict(arrowstyle="<->", lw=1.0))
            ax.text(1.5, ap * 0.55, f"{q['flat']:.1f}\nflat to flat", ha="left", fontsize=10)
            rc = ap / math.cos(math.pi / 6)
            ax.plot([-rc, rc], [0, 0], color="#555", lw=0.8, ls="-.")
            ax.text(0, 2, f"{q['corners']:.1f} corner to corner", ha="center", fontsize=10)
            ax.text(0, -ap * 0.5, f"1 in hem all round\nred dotted: where the\ngores' points stop", ha="center", fontsize=9)
        ax.set_title(title, fontsize=15, weight="bold", pad=34)
        ax.set_aspect("equal"); ax.autoscale_view(); ax.margins(0.18); ax.axis("off")
    fig.suptitle("Cap cover pieces, cut sizes in inches (solid = cut line, allowances included)", fontsize=15)
    fig.savefig(path, bbox_inches="tight", dpi=110)
    plt.close(fig)


def draw_assembly(d: dict, path) -> None:
    """Plan from above: the ring, the gores over it, the patch over them; seams in line."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    R = d["R"]
    plan = lambda s: R * math.sin(s / R)       # radius seen from above
    fig, (ax, tx) = plt.subplots(1, 2, figsize=(18, 9), gridspec_kw=dict(width_ratios=[1, 0.9]))
    def ring_poly(s):
        return [(plan(s) * math.cos(math.radians(a)), plan(s) * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    for s, col, lab in ((d["r2"], "#6aa0d8", "ring"), (d["r1"], "#e0b040", "gores"), (d["p"] + C["lap_in"], "#d9663a", "patch")):
        poly = ring_poly(s)
        ax.add_patch(MPoly(poly, closed=True, fc=col, ec="#222", alpha=0.85, lw=1.2))
    for a in range(0, 360, 60):
        t = math.radians(a)
        ax.plot([plan(d["p"]) * math.cos(t), plan(d["r2"]) * math.cos(t)], [plan(d["p"]) * math.sin(t), plan(d["r2"]) * math.sin(t)],
                color="#222", lw=1.2)
    ax.add_patch(MPoly(ring_poly(d["r1"] - C["lap_in"]), closed=True, fill=False, ec="#222", ls="--", lw=0.9))
    ax.text(0, 0, "patch", ha="center", va="center", fontsize=11, weight="bold")
    ax.text(plan((d["p"] + d["r1"]) / 2) * math.cos(math.radians(30)), plan((d["p"] + d["r1"]) / 2) * math.sin(math.radians(30)),
            "gore", ha="center", fontsize=11, weight="bold")
    ax.text(plan((d["r1"] + d["r2"]) / 2) * math.cos(math.radians(30)), plan((d["r1"] + d["r2"]) / 2) * math.sin(math.radians(30)),
            "ring", ha="center", fontsize=11, weight="bold")
    ax.set_aspect("equal"); ax.autoscale_view(); ax.margins(0.05); ax.axis("off")
    ax.set_title("From above: every seam a straight line, gore seams on ring seams\n(dashed: top of the ring, under the gores' lap)", fontsize=12)
    tx.axis("off")
    tx.text(0, 1, "SEWING ORDER\n\n" + "\n\n".join(s.replace("**", "") for s in SEW), va="top", fontsize=12, wrap=True,
            transform=tx.transAxes)
    fig.savefig(path, bbox_inches="tight", dpi=110)
    plt.close(fig)


def validate_cap_cover() -> None:
    d = solve()
    P = d["pieces"]
    assert d["r2"] > d["corner_s"] + 6.0, "the cover must reach 6 in past the pentagon corners"
    assert d["layout"]["used_in"] <= C["roll_l_in"]
    for q in d["layout"]["placed"]:
        assert q["outline"][:, 1].min() >= -1e-6 and q["outline"][:, 1].max() <= C["roll_w_in"] + 1e-6, q["piece"]["name"]
    # the six gores' bottoms and six ring tops go once round their circles
    R = d["R"]
    assert abs(6 * P[0]["bottom"] - round_at(d["r1"], R)) < 1e-6
    assert abs(6 * P[6]["top"] - round_at(d["r1"] - C["lap_in"], R)) < 1e-6
    # no two pieces overlap on the cloth
    from shapely.geometry import Polygon
    polys = [Polygon(q["outline"]) for q in d["layout"]["placed"]]
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            assert polys[i].intersection(polys[j]).area < 1e-6, (i, j)
    print("cap_cover selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        validate_cap_cover()
    d = solve()
    print(report(d))
    if a.draw:
        import medialib
        out = medialib.new_folder("cap-cover-six-gores-patch-ring")
        for ext in ("png", "pdf", "svg"):
            draw_layout(d, out / f"00-cloth-layout.{ext}")
        for ext in ("png", "pdf"):
            draw_pieces(d, out / f"01-pieces.{ext}")
            draw_assembly(d, out / f"02-assembly-and-sewing.{ext}")
        (out / "README.md").write_text(
            "# Cap cover: 6 gores, apex patch, 6-piece ring\n\n```\n" + report(d) + "\n```\n\n## Sewing order\n\n"
            + "\n".join(SEW) + "\n" + points_md(d)
            + "\n\nMade by `py -3.12 -m dome_cover.cap_cover --draw`.\n", encoding="utf-8")
        print(out)


if __name__ == "__main__":
    main()
