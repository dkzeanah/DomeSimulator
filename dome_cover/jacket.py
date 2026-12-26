"""The jacket: one removable, monolithic, shingled cloth cover cut from the owner's single roll.

The owner's design (2026-12-14), replacing a cover of separate triangles:

* the **top 20 triangles** are covered for certain: the 5-triangle **cap** and the 15-triangle
  **middle band**, cut as connected runs of triangles that fold over the struts rather than as
  loose triangles;
* the cap goes on **last** and laps 3-6 in down over the middle band, so its edge sheds water
  over the seam mechanically; the middle band laps the same way over the **bottom 20**, above
  the owner's gutter at the zigzag;
* how the bottom 20 are covered is what is optimised: either **(A) a skirt all round**, top down,
  as deep as the cloth allows, or **(B) most of them fully**, the rest left open (where a door
  can go);
* the cloth is fitted dry, pulled taut over the dome, then the silicone is **rolled** on; the
  jacket goes on over whatever insulation is added later, like a waterproof over layers.

The one fact the cut has to respect: the roll is 72 in wide. A connected piece of triangles is
a flat polygon, and it fits only if some rotation of it is no wider than the roll. Run as
``py -3.12 -m dome_cover.jacket`` (``--svg`` writes the cutting drawings into a new numbered
folder). Its numbers feed the book and the films; never retype them.
"""

from __future__ import annotations

import argparse
import math
from functools import lru_cache

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapely.prepared import prep

from . import roll_tiling as rt

OWNER, STANDARD, ESTIMATE = "owner", "standard", "estimate"

#: (name, value, unit, source, why). Measured or chosen by the owner, sewing practice, or ours.
CONSTANTS = (
    ("roll_w_in", 72.0, "in", OWNER, "12 oz duck, 6 ft wide (2026-12-14)."),
    ("roll_l_in", 1080.0, "in", OWNER, "30 yards."),
    ("lap_in", 4.5, "in", OWNER, "The cap over the middle band, the middle over the bottom: 3-6 in; the middle of it."),
    ("lap_lo_in", 3.0, "in", OWNER, "The least lap the owner named."),
    ("lap_hi_in", 6.0, "in", OWNER, "The most."),
    ("seam_in", 2.0, "in", STANDARD, "Where two pieces of one section join: a 2 in lapped seam (the 1 in hem of "
                                     "each), stitched twice and coated: a sailmaker's flat seam."),
    ("hem_in", 1.0, "in", STANDARD, "Every other edge: turned under once."),
    ("tuck_in", 2.0, "in", ESTIMATE, "Skirt A's top edge, tucked up under the middle band's lap."),
    ("stitch_spi", 6.0, "/in", STANDARD, "Stitches per inch on heavy duck, by hand with a palm and needle or by machine."),
)
C = {name: value for name, value, *_ in CONSTANTS}

#: What one more piece is worth avoiding, in square inches of roll: a seam to sew (one roll-width).
SEAM_COST = 72.0 * 6.0

#: Which band each named section is (the mesh's own tiers) and where its lower edge laps.
SECTIONS = ("crown", "middle", "skirt")


# ----------------------------------------------------------------------
# The dome's bands, unfolded
# ----------------------------------------------------------------------

@lru_cache(maxsize=8)
def _mesh(edge_in: float):
    m = rt.cloth_mesh(edge_in)
    return m, np.asarray(m.vertices, float), np.asarray(m.faces, int), tuple(m.face_tier)


def _shared(F, a, b) -> set:
    return set(map(int, F[a])) & set(map(int, F[b]))


@lru_cache(maxsize=32)
def ring(section: str, edge_in: float = 72.0) -> tuple[int, ...]:
    """The section's faces in order round the dome, each sharing an edge with the next."""
    _, _, F, tier = _mesh(edge_in)
    ids = [i for i, t in enumerate(tier) if t == section]
    order, left = [ids[0]], set(ids[1:])
    while left:
        nxt = sorted(j for j in left if len(_shared(F, order[-1], j)) == 2)
        order.append(nxt[0]); left.remove(nxt[0])
    assert len(_shared(F, order[-1], order[0])) == 2, "the band does not close"
    return tuple(order)


def _place_first(V, F, f):
    a, b, c = (V[i] for i in F[f])
    L = np.linalg.norm(b - a); ex = (b - a) / L
    x = (c - a) @ ex; y = np.linalg.norm((c - a) - x * ex)
    return {int(F[f][0]): np.array([0.0, 0.0]), int(F[f][1]): np.array([L, 0.0]), int(F[f][2]): np.array([x, y])}


def unfold_chain(chain: tuple[int, ...], edge_in: float = 72.0) -> list[tuple[list[int], list[np.ndarray]]]:
    """Each face of a connected run, flat: (its vertex ids, their 2-D points). Exact: every edge
    keeps its 3-D length, and each face folds over the strut it shares with the one before."""
    _, V, F, _ = _mesh(edge_in)
    pos = _place_first(V, F, chain[0])
    out = [([int(v) for v in F[chain[0]]], [pos[int(v)] for v in F[chain[0]]])]
    for prev, f in zip(chain, chain[1:]):
        s = _shared(F, prev, f); p, q = sorted(s)
        r = next(int(v) for v in F[f] if int(v) not in s)
        o = next(int(v) for v in F[prev] if int(v) not in s)
        P, Q, O = pos[p], pos[q], pos[o]
        dp, dq = np.linalg.norm(V[r] - V[p]), np.linalg.norm(V[r] - V[q])
        d = np.linalg.norm(Q - P); ex = (Q - P) / d; ny = np.array([-ex[1], ex[0]])
        x = (dp ** 2 - dq ** 2 + d ** 2) / (2 * d); y = math.sqrt(max(dp ** 2 - x ** 2, 0.0))
        R = P + x * ex - np.sign((O - P) @ ny) * y * ny
        pos = dict(pos); pos[r] = R
        out.append(([p, q, r], [P, Q, R]))
    return out


def tape(x: float) -> str:
    """A length as it reads on a tape measure: whole inches and the nearest sixteenth (114 7/8)."""
    s = round(abs(x) * 16)
    whole, f = divmod(s, 16)
    if not f:
        return f"{whole}"
    g = math.gcd(f, 16)
    return f"{whole} {f // g}/{16 // g}" if whole else f"{f // g}/{16 // g}"


def checks(net, folds) -> list[tuple[int, int, float]]:
    """The check diagonals of a marked-out piece: every pair of its hubs (``net``, in order round the
    piece) joined by neither an outside strut line nor a fold, as (i, j, length): the tape check that
    certifies a layout before the cloth is cut. It catches a corner taken from the wrong crossing of
    its two arcs, cloth that crept between marks, and small errors in several struts adding up."""
    net = [np.asarray(p, float) for p in net]
    n = len(net)
    near = lambda a, b: float(np.linalg.norm(a - b)) < 1e-3
    out = []
    for i in range(n):
        for j in range(i + 1, n):
            if j - i in (1, n - 1):
                continue
            if any((near(a, net[i]) and near(b, net[j])) or (near(a, net[j]) and near(b, net[i])) for a, b in folds):
                continue
            out.append((i, j, float(np.linalg.norm(net[j] - net[i]))))
    return out


def _clip_low(ids, pts, V, z_cut):
    """The part of a flat face whose 3-D height is at least z_cut (the face is planar, so height is
    linear across it): a Sutherland-Hodgman clip on height."""
    zs = [V[i][2] for i in ids]
    out = []
    for k in range(3):
        a, b = k, (k + 1) % 3
        za, zb = zs[a], zs[b]
        if za >= z_cut:
            out.append(pts[a])
        if (za >= z_cut) != (zb >= z_cut):
            t = (z_cut - za) / (zb - za)
            out.append(pts[a] + t * (pts[b] - pts[a]))
    return out


def piece(section: str, start: int, count: int, *, lap_in: float, z_cut: float = 0.0,
          edge_in: float = 72.0) -> dict:
    """A connected run of ``count`` faces of a section from ``start`` round the ring, as cut:
    its faces flat, a hem all round, the shingle lap down its lower edge (cap and middle), a
    sewn lap at each end where it meets the next piece of its section (only if the section is in
    more than one piece), and for a skirt cut short at ``z_cut``, the tuck at its top."""
    _, V, F, _ = _mesh(edge_in)
    order = ring(section, edge_in)
    n = len(order)
    chain = tuple(order[(start + k) % n] for k in range(count))
    flat = unfold_chain(chain, edge_in)
    top_z = max(float(V[i][2]) for f in chain for i in F[f])
    tris, lower_edges = [], []
    for ids, pts in flat:
        poly = _clip_low(ids, pts, V, z_cut) if section == "skirt" and z_cut > 0 else pts
        if len(poly) >= 3:
            tris.append(Polygon(poly).buffer(0))
        z = [float(V[i][2]) for i in ids]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            # the section's lower boundary: an edge with neither end on its top ring (or apex)
            if z[a] < top_z - 1e-6 and z[b] < top_z - 1e-6:
                lower_edges.append(LineString([pts[a], pts[b]]))
    net = unary_union(tris)
    cut = net.buffer(C["hem_in"], join_style=2, mitre_limit=3)
    if section in ("crown", "middle") and lower_edges:
        # the shingle lap hangs down past the lower edge: an outward band of lap_in
        cut = unary_union([cut] + [e.buffer(lap_in + C["hem_in"], cap_style=2, join_style=2) for e in lower_edges])
    cut = cut.buffer(0)
    return {"section": section, "start": start, "count": count, "faces": chain, "net": net, "cut": cut,
            "net_ft2": net.area / 144.0, "cut_ft2": cut.area / 144.0, "lap_in": lap_in, "z_cut": z_cut}


def fit(poly, width: float = None, step: float = 0.5):
    """The rotation that lays the piece along the roll in the least length: (angle, length, width),
    or None if no rotation is narrow enough."""
    width = C["roll_w_in"] if width is None else width
    best = None
    for a in np.arange(0.0, 180.0, step):
        x0, y0, x1, y1 = affinity.rotate(poly, a, origin=(0, 0)).bounds
        if y1 - y0 <= width and (best is None or x1 - x0 < best[1]):
            best = (float(a), float(x1 - x0), float(y1 - y0))
    return best


# ----------------------------------------------------------------------
# Splitting each section into the fewest pieces that fit the roll
# ----------------------------------------------------------------------

def split(section: str, *, lap_in: float, z_cut: float = 0.0, faces: int | None = None,
          edge_in: float = 72.0) -> dict:
    """Connected pieces covering ``faces`` consecutive faces of the section (all of them if None),
    each narrow enough for the roll, chosen for the least footprint on the roll (length x width, so
    two thin strips can lie side by side) plus ``SEAM_COST`` for every extra piece (a seam to sew)."""
    order = ring(section, edge_in)
    n = len(order)
    want = n if faces is None else faces
    closed = want == n
    cache: dict = {}

    def ok(s, k):
        key = (s % n, k)
        if key not in cache:
            p = piece(section, s % n, k, lap_in=lap_in, z_cut=z_cut, edge_in=edge_in)
            f = fit(p["cut"])
            cache[key] = (p, f)
        return cache[key]

    best = None
    for s0 in (range(n) if closed else range(n)):
        # dynamic programme along the run from s0: least (pieces, length)
        dp = {0: (0, 0.0, [])}
        for i in range(want):
            if i not in dp:
                continue
            c0, l0, parts = dp[i]
            for k in range(1, want - i + 1):
                p, f = ok(s0 + i, k)
                if f is None:
                    break
                cand = (c0 + 1, l0 + f[1] * f[2] + SEAM_COST, parts + [(p, f)])
                if i + k not in dp or (cand[1], cand[0]) < (dp[i + k][1], dp[i + k][0]):
                    dp[i + k] = cand
        if want in dp and (best is None or (dp[want][1], dp[want][0]) < (best[1], best[0])):
            best = (*dp[want], s0)
    count, _, parts, s0 = best
    return {"section": section, "pieces": [p for p, _ in parts], "fits": [f for _, f in parts],
            "count": count, "length_in": sum(f[1] for _, f in parts), "start": s0}


# ----------------------------------------------------------------------
# Laying the pieces on the roll
# ----------------------------------------------------------------------

def _variants(p, f):
    a = f[0]
    out = []
    for ang in (a, a + 180.0):
        g = affinity.rotate(p["cut"], ang, origin=(0, 0))
        for mirror in (False, True):
            h = affinity.scale(g, -1 if mirror else 1, 1, origin=(0, 0)) if mirror else g
            x0, y0, x1, y1 = h.bounds
            if y1 - y0 > C["roll_w_in"] + 1e-6:
                continue
            for yoff in (-y0, C["roll_w_in"] - y1):
                out.append(affinity.translate(h, -x0, yoff))
    return out


def lay(pieces_fits: list, step: float = 2.0) -> dict:
    """Greedy: each piece slid along the roll to the first place it touches nothing already cut,
    trying it turned end for end and face down (duck has no right side until it is coated)."""
    placed, union, used = [], None, 0.0
    for p, f in pieces_fits:
        best = None
        for g in _variants(p, f):
            length = g.bounds[2]
            x = 0.0
            pu = prep(union) if union is not None else None
            while True:
                h = affinity.translate(g, x, 0)
                if pu is None or not pu.intersects(h) or union.intersection(h).area < 0.5:
                    break
                x += step
            end = x + length
            if best is None or end < best[0] or (abs(end - best[0]) < 1e-6 and x < best[1]):
                best = (end, x, affinity.translate(g, x, 0))
        end, x, h = best
        placed.append({"piece": p, "poly": h, "x": x, "end": end})
        union = h if union is None else unary_union([union, h])
        used = max(used, end)
    return {"placed": placed, "used_in": used}


# ----------------------------------------------------------------------
# The patterns
# ----------------------------------------------------------------------

def _top(lap_in, edge_in):
    return [split("crown", lap_in=lap_in, edge_in=edge_in), split("middle", lap_in=lap_in, edge_in=edge_in)]


def _assemble(splits) -> list:
    out = []
    for s in splits:
        out += list(zip(s["pieces"], s["fits"]))
    # longest first lays the big runs down and lets the small ones fill the ends
    return sorted(out, key=lambda pf: -pf[1][1])


def _dome_area(edge_in):
    m, *_ = _mesh(edge_in)
    return m.total_area_ft2()


def pattern_skirt(lap_in: float = None, edge_in: float = 72.0, roll_l_in: float = None) -> dict:
    """Pattern A: the top 20 and a skirt all round, cut short at the lowest height the roll allows."""
    lap_in = C["lap_in"] if lap_in is None else lap_in
    roll_l_in = C["roll_l_in"] if roll_l_in is None else roll_l_in
    top = _top(lap_in, edge_in)
    _, V, F, tier = _mesh(edge_in)
    zig = min(float(V[i][2]) for f in ring("middle", edge_in) for i in F[f])   # lowest point of the zigzag
    def attempt(z):
        sk = split("skirt", lap_in=lap_in, z_cut=max(z, 0.01), edge_in=edge_in)
        laid = lay(_assemble(top + [sk]))
        return (z, sk, laid) if laid["used_in"] <= roll_l_in else None

    best = attempt(0.0)                       # the whole skirt, if it fits
    if best is None:
        lo, hi = 0.0, zig - 1.0
        best = attempt(hi)
        assert best is not None, "not even a one-inch skirt fits"
        for _ in range(6):                    # bisection on the skirt's bottom edge: lower is more cloth
            mid = (lo + hi) / 2
            got = attempt(mid)
            if got is None:
                lo = mid
            else:
                best, hi = got, mid
    z, sk, laid = best
    cover = sum(s["pieces"][i]["net_ft2"] for s in top for i in range(s["count"])) + \
        sum(p["net_ft2"] for p in sk["pieces"])
    return {"name": "A", "title": "Skirt all round", "lap_in": lap_in, "z_cut_in": z, "splits": top + [sk],
            "laid": laid, "used_in": laid["used_in"], "left_in": roll_l_in - laid["used_in"],
            "pieces": sum(s["count"] for s in top + [sk]), "covered_ft2": cover,
            "dome_ft2": _dome_area(edge_in), "bottom_full": 0, "bottom_open": 0}


def pattern_most(lap_in: float = None, edge_in: float = 72.0, roll_l_in: float = None) -> dict:
    """Pattern B: the top 20 and as many of the bottom 20 as the roll covers fully, in one run;
    the rest left open together (a doorway)."""
    lap_in = C["lap_in"] if lap_in is None else lap_in
    roll_l_in = C["roll_l_in"] if roll_l_in is None else roll_l_in
    top = _top(lap_in, edge_in)
    def attempt(k):
        sk = split("skirt", lap_in=lap_in, faces=k, edge_in=edge_in) if k else None
        laid = lay(_assemble(top + ([sk] if sk else [])))
        return (k, sk, laid) if laid["used_in"] <= roll_l_in else None

    best, lo, hi = attempt(0), 0, 21           # bisection: the most bottom triangles in one run that fit
    while hi - lo > 1:
        mid = (lo + hi) // 2
        got = attempt(mid)
        if got is None:
            hi = mid
        else:
            best, lo = got, mid
    k, sk, laid = best
    splits = top + ([sk] if sk else [])
    cover = sum(p["net_ft2"] for s in splits for p in s["pieces"])
    return {"name": "B", "title": "Most of the bottom, fully", "lap_in": lap_in, "z_cut_in": 0.0,
            "splits": splits, "laid": laid, "used_in": laid["used_in"], "left_in": roll_l_in - laid["used_in"],
            "pieces": sum(s["count"] for s in splits), "covered_ft2": cover, "dome_ft2": _dome_area(edge_in),
            "bottom_full": k, "bottom_open": 20 - k}


def pattern_rects(lap_in: float = None, edge_in: float = 72.0, roll_l_in: float = None) -> dict:
    """Pattern C, for comparison: the same shingled sections (cap over middle over bottom), but cut
    the zero-waste way (``roll_tiling``: rectangles across the roll, each one whole triangle and two
    halves), the triangles of each section then joined edge to edge with sewn tape before it goes on.
    The most cloth on the dome; the most pieces and seams. Every seam tape and every shingle lap is
    a strip cut straight across the roll, one roll-row each."""
    lap_in = C["lap_in"] if lap_in is None else lap_in
    roll_l_in = C["roll_l_in"] if roll_l_in is None else roll_l_in
    m, V, F, tier = _mesh(edge_in)
    tape = rt.C["min_strip_in"]                                          # the narrowest tape that takes stitches each side
    band = lap_in + 2 * C["hem_in"]                                      # a shingle lap, hemmed both edges
    top = [i for i, t in enumerate(tier) if t != "skirt"]
    skirt = ring("skirt", edge_in)

    def cost(k: int, s0: int = 0):
        faces = set(top) | {skirt[(s0 + j) % 20] for j in range(k)}
        kinds = {"AAA": 0, "BAB": 0}
        for i in faces:
            kinds[rt._face_kind(m, F[i])] += 1
        rect_in = sum(math.ceil(n / 2) * rt._height_on_long(m, kd) for kd, n in kinds.items())
        edges = {}
        for i in faces:
            for j in range(3):
                e = tuple(sorted((int(F[i][j]), int(F[i][(j + 1) % 3]))))
                edges.setdefault(e, []).append(i)
        tapes = laps = 0
        for e, fs in edges.items():
            if len(fs) == 2 and tier[fs[0]] == tier[fs[1]]:
                tapes += 1                                      # inside a section: taped and sewn
            elif len(fs) == 2 or (tier[fs[0]] != "skirt" and min(V[e[0]][2], V[e[1]][2]) > 1.0):
                laps += 1                                       # a section's lower edge: the shingle lap
        strips_in = tapes * tape + laps * band
        halves = sum(math.ceil(n / 2) for n in kinds.values())  # each rectangle's two halves, lapped at the selvage
        return {"faces": len(faces), "rects": sum(math.ceil(n / 2) for n in kinds.values()), "rect_in": rect_in,
                "tapes": tapes, "laps": laps, "strips_in": strips_in, "used_in": rect_in + strips_in,
                "pieces": len(faces) + halves, "covered_ft2": sum(m.face_area(F[i]) for i in faces) / 144.0}

    best = None
    for k in range(20, -1, -1):
        c = cost(k)
        if c["used_in"] <= roll_l_in:
            best = (k, c)
            break
    k, c = best
    return {"name": "C", "title": "Zero-waste triangles, taped into sections", "lap_in": lap_in, "z_cut_in": 0.0,
            "used_in": c["used_in"], "left_in": roll_l_in - c["used_in"], "pieces": c["pieces"],
            "covered_ft2": c["covered_ft2"], "dome_ft2": _dome_area(edge_in), "bottom_full": k, "bottom_open": 20 - k,
            "rects": c["rects"], "tapes": c["tapes"], "laps": c["laps"], "splits": [], "laid": None}


def pattern_hybrid(lap_in: float = None, edge_in: float = 72.0, roll_l_in: float = None) -> dict:
    """Pattern D: the top 20 exactly as in A and B (the owner's connected pieces), and the bottom,
    which sits below the gutter, cut the zero-waste way (rectangles, taped into one skirt): as many
    bottom triangles fully as what is left of the roll covers, in one run."""
    lap_in = C["lap_in"] if lap_in is None else lap_in
    roll_l_in = C["roll_l_in"] if roll_l_in is None else roll_l_in
    m, V, F, tier = _mesh(edge_in)
    top = _top(lap_in, edge_in)
    laid = lay(_assemble(top))
    left = roll_l_in - laid["used_in"]
    skirt = ring("skirt", edge_in)
    best = (0, 0.0, 0)
    for k in range(1, 21):
        faces = [skirt[j] for j in range(k)]
        kinds = {"AAA": 0, "BAB": 0}
        for i in faces:
            kinds[rt._face_kind(m, F[i])] += 1
        rect_in = sum(math.ceil(n / 2) * rt._height_on_long(m, kd) for kd, n in kinds.items())
        need = rect_in + (k - 1 + (0 if k == 20 else 0)) * rt.C["min_strip_in"]
        if need <= left:
            best = (k, need, sum(math.ceil(n / 2) for n in kinds.values()))
    k, need, rects = best
    covered = sum(p["net_ft2"] for s in top for p in s["pieces"]) + \
        sum(m.face_area(F[skirt[j]]) for j in range(k)) / 144.0
    return {"name": "D", "title": "Connected top, zero-waste bottom", "lap_in": lap_in, "z_cut_in": 0.0,
            "splits": top, "laid": laid, "used_in": laid["used_in"] + need, "left_in": left - need,
            "pieces": sum(s["count"] for s in top) + k + rects, "covered_ft2": covered,
            "dome_ft2": _dome_area(edge_in), "bottom_full": k, "bottom_open": 20 - k, "bottom_rects": rects,
            "bottom_from_in": laid["used_in"]}


def finish_length(lap_in: float = None, edge_in: float = 72.0) -> dict:
    """What it would take to cover all 40 the owner's way (pattern B with every bottom triangle):
    the roll length, and how many yards past this roll."""
    lap_in = C["lap_in"] if lap_in is None else lap_in
    top = _top(lap_in, edge_in)
    sk = split("skirt", lap_in=lap_in, edge_in=edge_in)
    laid = lay(_assemble(top + [sk]))
    extra = max(0.0, laid["used_in"] - C["roll_l_in"])
    return {"used_in": laid["used_in"], "extra_in": extra, "extra_yd": extra / 36.0,
            "pieces": sum(s["count"] for s in top) + sk["count"]}


# ----------------------------------------------------------------------
# Seams, the order of work, the comparison
# ----------------------------------------------------------------------

def joins(sp: dict, edge_in: float = 72.0) -> list[float]:
    """The sewn seams that join a section's pieces into one: the strut each pair of neighbouring
    pieces shares, in inches (a closed ring of pieces has as many seams as pieces)."""
    _, V, F, _ = _mesh(edge_in)
    out = []
    ps = sp["pieces"]
    closed = sum(p["count"] for p in ps) == len(ring(sp["section"], edge_in))
    pairs = list(zip(ps, ps[1:])) + ([(ps[-1], ps[0])] if closed and len(ps) > 1 else [])
    for a, b in pairs:
        e = _shared(F, a["faces"][-1], b["faces"][0])
        if len(e) == 2:
            p, q = sorted(e)
            out.append(float(np.linalg.norm(V[p] - V[q])))
    return out


SCHEMA = 4

#: Insulation the jacket may one day go over, in inches: it is cut for the dome it will be worn on.
INSULATION_IN = (2.0, 4.0)
SOLUTION = __import__("pathlib").Path(__file__).with_name("jacket_solution.json")


def _key(edge_in, lap_in) -> str:
    # what the solution depends on, and the shape of what is stored (bump SCHEMA when it changes)
    return repr((SCHEMA, edge_in, lap_in, C["roll_w_in"], C["roll_l_in"], C["hem_in"], C["lap_lo_in"],
                 C["lap_hi_in"], SEAM_COST))


def _summary(p: dict, edge_in: float) -> dict:
    out = {k: v for k, v in p.items() if k not in ("splits", "laid")}
    if p.get("splits"):
        out["sections"] = [{"section": sp["section"], "pieces": [pc["count"] for pc in sp["pieces"]],
                            "faces": [list(map(int, pc["faces"])) for pc in sp["pieces"]],
                            "lengths_in": [f[1] for f in sp["fits"]],
                            "seams_in": joins(sp, edge_in)} for sp in p["splits"]]
        out["cut_ft2"] = sum(pc["cut_ft2"] for sp in p["splits"] for pc in sp["pieces"])
    if p.get("laid"):
        # every piece as it lies on the roll (inches; x along the roll, y across), for the drawings and films
        laid = []
        for pl in p["laid"]["placed"]:
            g = pl["poly"]
            g = g if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area)
            laid.append({"section": pl["piece"]["section"], "count": pl["piece"]["count"],
                         "faces": list(map(int, pl["piece"]["faces"])),
                         "poly": [[round(x, 1), round(y, 1)] for x, y in g.simplify(0.2).exterior.coords]})
        out["laid"] = laid
        out["seams"] = sum(len(x["seams_in"]) for x in out["sections"])
        out["seam_in"] = sum(sum(x["seams_in"]) for x in out["sections"])
    return out


def solve(edge_in: float = 72.0, lap_in: float = None, cache: bool = True) -> dict:
    """Every pattern, summarised: read from ``jacket_solution.json`` when it was solved for these
    same inputs, otherwise solved (a few minutes) and written there."""
    import json
    lap_in = C["lap_in"] if lap_in is None else lap_in
    key = _key(edge_in, lap_in)
    if cache and SOLUTION.is_file():
        data = json.loads(SOLUTION.read_text(encoding="utf-8"))
        if data.get("key") == key:
            return data
    a, b = pattern_skirt(lap_in, edge_in), pattern_most(lap_in, edge_in)
    c, d = pattern_rects(lap_in, edge_in), pattern_hybrid(lap_in, edge_in)
    f = finish_length(lap_in, edge_in)
    lo, hi = pattern_most(C["lap_lo_in"], edge_in), pattern_most(C["lap_hi_in"], edge_in)
    # a jacket worn over insulation is a bigger dome: every edge grows by (R + t) / R
    over = {}
    for t in INSULATION_IN:
        e = edge_in * (1 + t / _mesh(edge_in)[0].radius)
        over[str(t)] = {"edge_in": e, **_summary(pattern_most(lap_in, e), e)}
    data = {"key": key, "edge_in": edge_in, "lap_in": lap_in,
            "B_lap_lo": _summary(lo, edge_in), "B_lap_hi": _summary(hi, edge_in), "B_over": over,
            "A": _summary(a, edge_in), "B": _summary(b, edge_in), "C": _summary(c, edge_in),
            "D": _summary(d, edge_in), "finish": f}
    if cache and edge_in == 72.0 and lap_in == C["lap_in"]:
        SOLUTION.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return data


def facts() -> dict:
    """The figures the films and the book quote (the owner's lap, a 72 in cloth edge)."""
    d = solve()
    B, A, Cc, D, f = d["B"], d["A"], d["C"], d["D"], d["finish"]
    yd_usd = 250.0 / 30.0                       # the owner's own price for this cloth
    return {"A": A, "B": B, "C": Cc, "D": D, "finish": f,
            "yd_usd": yd_usd, "finish_usd": math.ceil(f["extra_yd"]) * yd_usd,
            "dome_ft2": B["dome_ft2"], "top_ft2": sum(B["sections"][0]["lengths_in"]) and None}


ORDER = (
    "Hang the bottom pieces first, top edge tucked under where the middle band will lap.",
    "Sew the middle band's five pieces into one ring; drop it over the dome; its lap hangs over the bottom.",
    "Sew the cap's three pieces into one; it goes on last, lapping down over the middle band.",
    "Pull every section taut over the frame and pin it to the struts; fold, never cut, over the ridges.",
    "Roll the coat on, top down, while it is taut on the dome; a second coat after a day.",
    "Lift it off in its sections whenever a layer of insulation goes on underneath; refit over the top.",
)


def report(edge_in: float = 72.0) -> str:
    d = solve(edge_in)
    rows = []
    for k in ("A", "B", "C", "D"):
        p = d[k]
        what = (f"skirt down to {p['z_cut_in']:.1f} in off the base" if k == "A"
                else f"{p['bottom_full']} of the bottom 20 fully, {p['bottom_open']} open")
        rows.append(f"  {k}  {p['title']:42s} {p['pieces']:3d} pieces  {p['covered_ft2']:6.1f} sq ft "
                    f"({100 * p['covered_ft2'] / p['dome_ft2']:4.1f}%)  roll {p['used_in']:6.1f} in, "
                    f"{p['left_in']:5.1f} spare; {what}")
    B, f = d["B"], d["finish"]
    lines = [
        f"The jacket: top 20 covered, cap laps {d['lap_in']:.1f} in over the middle, middle over the bottom.",
        f"Dome {B['dome_ft2']:.1f} sq ft; roll {C['roll_w_in']:.0f} x {C['roll_l_in']:.0f} in.",
        "",
        *rows,
        "",
        "Pattern B, piece by piece (faces in each connected piece, length on the roll):",
    ]
    for sec in B["sections"]:
        lines.append(f"  {sec['section']:7s} {len(sec['pieces'])} pieces of {sec['pieces']} faces; "
                     f"lengths {[round(x) for x in sec['lengths_in']]} in; "
                     f"{len(sec['seams_in'])} sewn seams, {sum(sec['seams_in']):.0f} in")
    lines += ["",
              f"To cover all 40 this way: {f['used_in']:.0f} in of cloth, {f['extra_yd']:.1f} yd past this roll, "
              f"{f['pieces']} pieces.",
              *[f"Worn over {float(t):.0f} in of insulation (edge {o['edge_in']:.1f} in): pattern B covers "
                f"{o['bottom_full']} of the bottom fully, {o['covered_ft2']:.0f} sq ft, top 20 "
                + ("still covered." if o["pieces"] else "NOT covered.") for t, o in d["B_over"].items()],
              f"The owner's lap range on pattern B: {C['lap_lo_in']:.0f} in -> {d['B_lap_lo']['bottom_full']} bottom "
              f"triangles fully; {C['lap_hi_in']:.0f} in -> {d['B_lap_hi']['bottom_full']}.",
              "",
              "Order of work:"] + [f"  {i}. {s_}" for i, s_ in enumerate(ORDER, 1)]
    return "\n".join(lines)


def svg(p: dict, title: str, scale: float = 0.6) -> str:
    """A pattern laid on the roll: every piece outlined and named by section."""
    W, L = C["roll_w_in"], C["roll_l_in"]
    m = 30
    wpx, hpx = L * scale + 2 * m, W * scale + 2 * m + 60
    col = {"crown": "#d9a441", "middle": "#7fa86b", "skirt": "#6b8fb3"}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{wpx:.0f}" height="{hpx:.0f}" '
           f'viewBox="0 0 {wpx:.0f} {hpx:.0f}" font-family="sans-serif">',
           f'<text x="{m}" y="24" font-size="15">{title}</text>',
           f'<rect x="{m}" y="{m + 30}" width="{L * scale:.1f}" height="{W * scale:.1f}" fill="#f4ecd8" stroke="#555"/>']
    for k, pl in enumerate(p["laid"]["placed"]):
        g = pl["poly"]
        polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for gg in polys:
            pts = " ".join(f"{m + x * scale:.1f},{m + 30 + (W - y) * scale:.1f}" for x, y in gg.exterior.coords)
            out.append(f'<polygon points="{pts}" fill="{col[pl["piece"]["section"]]}" fill-opacity="0.55" '
                       f'stroke="#222" stroke-width="0.8"/>')
        cx, cy = g.centroid.x, g.centroid.y
        out.append(f'<text x="{m + cx * scale:.1f}" y="{m + 30 + (W - cy) * scale:.1f}" font-size="10" '
                   f'text-anchor="middle">{pl["piece"]["section"][0].upper()}{k + 1}:{pl["piece"]["count"]}</text>')
    y = m + 30 + W * scale + 22
    out.append(f'<text x="{m}" y="{y:.0f}" font-size="12">gold: cap; green: middle band; blue: bottom. '
               f'Label: piece number : triangles in it. Roll used {p["used_in"]:.0f} of {L:.0f} in.</text>')
    out.append("</svg>")
    return "\n".join(out)


def cap_width_in(edge_in: float = 72.0) -> float:
    """The narrowest the whole cap ever lies flat, over every rotation: why it cannot be one width."""
    net = piece("crown", 0, 5, lap_in=0.0, edge_in=edge_in)["net"]
    best = 1e9
    for a in np.arange(0.0, 180.0, 0.5):
        x0, y0, x1, y1 = affinity.rotate(net, a, origin=(0, 0)).bounds
        best = min(best, y1 - y0)
    return float(best)


def token_values() -> dict[str, str]:
    """``jk.*``: the jacket's figures as the book and films print them."""
    from two_v_demo import skin_coat as sk
    d = solve()
    A, B, Cc, D, f = d["A"], d["B"], d["C"], d["D"], d["finish"]
    co = sk.jacket_plan()
    _, V, F, _ = _mesh(72.0)
    zig = sorted({round(float(V[i][2]), 1) for fc in ring("middle") for i in F[fc] if V[i][2] < 90})
    from two_v_demo import ten_thousand_days as td
    yd_usd = td.C["cloth_usd"] / (C["roll_l_in"] / 36.0)       # the owner's price for this cloth, a yard
    secs = {x["section"]: x for x in B["sections"]}
    val = {
        "lap": f"{C['lap_in']:.1f}", "lap_lo": f"{C['lap_lo_in']:.0f}", "lap_hi": f"{C['lap_hi_in']:.0f}",
        "cap_w": f"{cap_width_in():.0f}", "roll_w": f"{C['roll_w_in']:.0f}",
        "b_pieces": B["pieces"], "b_ft2": f"{B['covered_ft2']:.0f}", "b_pct": f"{100 * B['covered_ft2'] / B['dome_ft2']:.0f}",
        "b_bottom": B["bottom_full"], "b_open": B["bottom_open"], "b_spare": f"{B['left_in']:.0f}",
        "b_lo_bottom": d["B_lap_lo"]["bottom_full"], "b_hi_bottom": d["B_lap_hi"]["bottom_full"],
        "cap_pieces": len(secs["crown"]["pieces"]), "mid_pieces": len(secs["middle"]["pieces"]),
        "mid_per": max(secs["middle"]["pieces"]), "skirt_pieces": len(secs["skirt"]["pieces"]),
        "skirt_per": max(secs["skirt"]["pieces"]), "cap_per": max(secs["crown"]["pieces"]),
        "seams": B["seams"], "seam_ft": f"{B['seam_in'] / 12:.0f}",
        "a_pieces": A["pieces"], "a_ft2": f"{A['covered_ft2']:.0f}", "a_pct": f"{100 * A['covered_ft2'] / A['dome_ft2']:.0f}",
        "a_z": f"{A['z_cut_in']:.0f}",
        "c_pieces": Cc["pieces"], "c_ft2": f"{Cc['covered_ft2']:.0f}", "c_pct": f"{100 * Cc['covered_ft2'] / Cc['dome_ft2']:.0f}",
        "c_bottom": Cc["bottom_full"],
        "d_pieces": D["pieces"], "d_ft2": f"{D['covered_ft2']:.0f}", "d_bottom": D["bottom_full"],
        "finish_yd": f"{f['extra_yd']:.0f}", "finish_usd": f"${math.ceil(f['extra_yd']) * yd_usd:,.0f}",
        "finish_pieces": f["pieces"],
        **{f"t{int(float(t))}_edge": f"{o['edge_in']:.1f}" for t, o in d["B_over"].items()},
        **{f"t{int(float(t))}_bottom": o["bottom_full"] for t, o in d["B_over"].items()},
        **{f"t{int(float(t))}_ft2": f"{o['covered_ft2']:.0f}" for t, o in d["B_over"].items()},
        "per_in": f"{72.0 / _mesh(72.0)[0].radius:.2f}",
        "zig_lo": f"{zig[0]:.0f}", "zig_hi": f"{zig[-1]:.0f}",
        "coat_ft2": f"{co['area_ft2']:.0f}", "coat_gal": f"{co['per_coat_gal']:.1f}", "coats": f"{co['first_coats']:.1f}",
        "coat_g": f"{co['g_m2_coat']:.0f}", "tubes_used": f"{sk.O['naphtha_gal'] * co['per_gal']:.1f}",
        "all_gal": f"{co['all_gal']:.1f}", "all_coats": f"{co['all_coats']:.1f}",
    }
    return {f"jk.{k}": str(v) for k, v in val.items()}


def validate_jacket() -> None:
    d = solve()
    A, B, Cc, D, f = d["A"], d["B"], d["C"], d["D"], d["finish"]
    for p in (A, B, Cc, D):
        assert p["used_in"] <= C["roll_l_in"] + 1e-6, p["name"]
    # the top 20 are covered in every pattern
    top = sum(1 for t in _mesh(72.0)[3] if t != "skirt")
    assert top == 20
    # the cap cannot be one piece from this roll: its flat net is wider than the roll every way round
    cap = piece("crown", 0, 5, lap_in=0.0)
    assert fit(cap["net"]) is None, "the cap fits in one width after all"
    # fewer pieces, less cover: the owner's connected pieces against the zero-waste cut
    assert B["pieces"] < D["pieces"] < Cc["pieces"]
    assert Cc["covered_ft2"] > D["covered_ft2"] >= B["covered_ft2"] > A["covered_ft2"] * 0.9
    assert f["extra_in"] > 0, "all 40 the owner's way should need more than this roll"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="dome_cover.jacket")
    ap.add_argument("--edge", type=float, default=72.0)
    ap.add_argument("--lap", type=float, default=None)
    ap.add_argument("--svg", action="store_true", help="write the cutting drawings into a new deliverables folder")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--resolve", action="store_true", help="solve again, ignoring the stored solution")
    a = ap.parse_args()
    if a.resolve and SOLUTION.is_file():
        SOLUTION.unlink()
    if a.selftest:
        validate_jacket()
        print("jacket OK")
    print(report(a.edge))
    if a.svg:
        import medialib
        lap = C["lap_in"] if a.lap is None else a.lap
        folder = medialib.new_folder("duck-cloth-jacket-patterns")
        for fn, title in ((pattern_most, "B: top 20 + most of the bottom fully (recommended)"),
                          (pattern_skirt, "A: top 20 + a skirt all round"),
                          (pattern_hybrid, "D: connected top, zero-waste bottom (bottom rectangles not drawn)")):
            p = fn(lap, a.edge)
            (folder / f"pattern-{p['name']}.svg").write_text(svg(p, title), encoding="utf-8")
        (folder / "README.txt").write_text(report(a.edge) + "\n", encoding="utf-8")
        print(f"wrote {folder}")
