"""The owner's own cut of the jacket, overfitted for seven layers underneath.

The owner chose this layout on 2026-12-14, after :mod:`dome_cover.jacket` compared four. It covers
the top twenty triangles only and spends the rest of the roll on making the jacket bigger:

    Top cap piece A (3 cap triangles), Middle band sections 1 and 2 (3 triangles each),
    Top cap piece B (the other 2 cap triangles), Middle band sections 3, 4 and 5,
    and the remaining cloth, cut into strips.

The jacket goes on over the frame and over every layer of insulation added later -- the way a
waterproof suit went on over seven layers of cloth on Arctic lookout -- so it is cut **loose**: for
the outermost surface it will ever lie on, not for the bare frame. A layer of thickness ``t``
under the jacket pushes every face out from the dome's centre, so every edge grows by the factor
``(R + T) / R`` (``T`` the total thickness, ``R`` the frame's radius). The pieces then come out a
few inches wider than the 72 in roll, and the owner's answer is the one used here: cut strips from
the remaining cloth and sew one along the uphill edge of each piece's blank.

One limit decides how thick the layers under it can be: every piece grows longer too, eating the
remaining cloth, and the strips are cut *across* that cloth (as the owner drew them), each a
roll-width long and joined end to end until it is as long as its piece -- so the remaining cloth
must hold every strip. Each piece's cut line is its strut lines pushed out by a tab: a 1 in hem,
or hem and shingle lap together on a downhill edge (:func:`outline`).

:func:`max_layers_in` finds the most total thickness the roll allows; :func:`design_in` is that,
rounded down to a whole inch, and is what the cut is drawn at. Run ``py -3.12 -m
dome_cover.jacket_overfit`` (``--draw`` writes the dimensioned cutting drawings into a new numbered
folder). The book reads :func:`token_values` (``jo.*``); never retype them.
"""

from __future__ import annotations

import argparse
import math
from functools import lru_cache

import numpy as np
from shapely import affinity
from shapely.geometry import Point

from . import jacket as J

OWNER, STANDARD, ESTIMATE = J.OWNER, J.STANDARD, J.ESTIMATE

#: (name, value, unit, source, why)
CONSTANTS = (
    ("layers", 7, "", OWNER, "Seven layers between the jacket and the frame, as on Arctic lookout (2026-12-14)."),
    ("lap_in", J.C["lap_in"], "in", OWNER, "Every shingle lap: the cap over the middle band, the middle over the gutter."),
    ("seam_in", J.C["seam_in"], "in", STANDARD, "A strip sewn to a blank: the same 2 in flat lapped seam."),
    ("step_in", 0.25, "in", STANDARD, "The search for the most thickness the roll allows, in steps of this."),
)
C = {name: value for name, value, *_ in CONSTANTS}

#: A tab corner reaching more than this many tab widths from its hub is trimmed square across at one
#: tab width (a sailmaker's trimmed corner): the spike past that covers nothing.
CLIP = 1.5

#: What one layer under the jacket might be, thickness in inches, loosely laid (ours, not measured).
LAYER_KINDS = (
    ("12 oz duck, like the jacket", 0.03),
    ("wool blanket", 0.25),
    ("quilted moving blanket", 0.375),
    ("1/2 in wool felt", 0.5),
    ("1 in polyester batting, laid loose", 1.0),
)

#: The owner's layout, in the order it lies down the roll: (name, section, first face in the ring, faces).
PIECES = (
    ("Top cap piece A", "crown", 0, 3),
    ("Middle band section 1", "middle", 0, 3),
    ("Middle band section 2", "middle", 3, 3),
    ("Top cap piece B", "crown", 3, 2),
    ("Middle band section 3", "middle", 6, 3),
    ("Middle band section 4", "middle", 9, 3),
    ("Middle band section 5", "middle", 12, 3),
)


def frame_radius() -> float:
    _, V, _, _ = J._mesh(72.0)
    return float(np.linalg.norm(V, axis=1).max())


def scale(layers_in: float) -> float:
    """Every edge of the jacket, over ``layers_in`` of layers, against the bare frame's."""
    return (frame_radius() + layers_in) / frame_radius()


def outline(sec: str, start: int, count: int, edge: float, lap_in: float | None = None) -> dict:
    """A piece as it is marked out: its outside edges in order round it (hub to hub), the folds
    inside it, and the cut line -- every outside edge pushed out by its own tab, a 1 in hem, or the
    hem and the shingle lap together on a downhill edge -- one cut corner for each hub."""
    _, V, F, _ = J._mesh(edge)
    order = J.ring(sec, edge)
    chain = tuple(order[(start + k) % len(order)] for k in range(count))
    flat = J.unfold_chain(chain, edge)
    pos, uses = {}, {}
    for ids, pts in flat:
        for i, q in zip(ids, pts):
            pos.setdefault(int(i), np.asarray(q, float))
        for a, b in ((0, 1), (1, 2), (2, 0)):
            k = tuple(sorted((int(ids[a]), int(ids[b]))))
            uses[k] = uses.get(k, 0) + 1
    bnd = [k for k, n in uses.items() if n == 1]
    folds = [k for k, n in uses.items() if n > 1]
    adj = {}
    for a, b in bnd:
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    loop = [bnd[0][0], bnd[0][1]]
    while True:
        nxt = [v for v in adj[loop[-1]] if v != loop[-2]][0]
        if nxt == loop[0]:
            break
        loop.append(nxt)
    P = [pos[i] for i in loop]
    area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area < 0:
        loop.reverse(); P.reverse()
    top_z = max(float(V[i][2]) for f in chain for i in F[f])
    n = len(loop)
    tab, lines = [], []
    for i in range(n):
        a, b = loop[i], loop[(i + 1) % n]
        low = float(V[a][2]) < top_z - 1e-6 and float(V[b][2]) < top_z - 1e-6
        w = J.C["hem_in"] + ((C["lap_in"] if lap_in is None else lap_in) if low else 0.0)
        d = P[(i + 1) % n] - P[i]; nrm = np.array([d[1], -d[0]]) / np.linalg.norm(d)
        tab.append(w); lines.append((P[i] + nrm * w, d))
    corners, at_hub = [], []
    for i in range(n):                       # corner i: where the tab lines of the edges into and out of hub i meet
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        cr = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(cr) < 1e-9:
            corners.append(p2); at_hub.append(i); continue
        t = ((p2 - p1)[0] * d2[1] - (p2 - p1)[1] * d2[0]) / cr
        m = p1 + d1 * t
        reach = max(tab[i - 1], tab[i])
        if np.linalg.norm(m - P[i]) <= CLIP * reach:
            corners.append(m); at_hub.append(i); continue
        # a sharp corner: trim the spike square across, ``reach`` out from the hub
        u = (m - P[i]) / np.linalg.norm(m - P[i])
        for (pp, dd) in ((p1, d1), (p2, d2)):
            t = (reach - (pp - P[i]) @ u) / (dd @ u)
            corners.append(pp + dd * t); at_hub.append(i)
    from shapely.geometry import Polygon
    return {"hubs": loop, "net": P, "tab": tab, "cut": corners, "cut_hub": at_hub, "folds": [(pos[a], pos[b]) for a, b in folds],
            "poly": Polygon(corners), "net_poly": Polygon(P), "top_z": top_z,
            "uphill": [float(V[i][2]) >= top_z - 1e-6 for i in loop]}


def _place(pts, ang, dx, dy):
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [np.array([c * p[0] - s_ * p[1] + dx, s_ * p[0] + c * p[1] + dy]) for p in pts]


#: How much wider than the (grown) roll a piece may lie, tried in turn: wider means a wider strip but a
#: shorter piece, and so more cloth left for the strips.
EXTRA_IN = (0.75, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0)


@lru_cache(maxsize=128)
def layout(layers_in: float) -> dict:
    """The best of :func:`layout_at` over :data:`EXTRA_IN`: the one that fits with the most cloth to
    spare after the strips (or, if none fits, the nearest miss)."""
    tries = [layout_at(layers_in, e) for e in EXTRA_IN]
    return max(tries, key=lambda l: (l["fits"], l["spare_in"]))


@lru_cache(maxsize=512)
def layout_at(layers_in: float, extra_in: float) -> dict:
    """The owner's layout over ``layers_in`` of layers: each piece cut at the grown size, laid along
    the roll with its uphill edge at the top; how far it runs past the roll's 72 in; the strip that
    makes that up; and whether the remaining cloth holds every strip in one length.
    Coordinates are inches: x along the roll from its start, y up from its lower edge."""
    s = scale(layers_in)
    edge = 72.0 * s
    W, Lroll = J.C["roll_w_in"], J.C["roll_l_in"]
    x, pieces = 0.0, []
    for name, sec, start, count in PIECES:
        o = outline(sec, start, count, edge)
        # the least length along the roll among the rotations no wider than the grown roll width
        lim = W * s + extra_in
        f = J.fit(o["poly"], width=lim)
        while f is None:                 # wider than the grown roll at every turn: the least that lies lengthwise
            lim += 0.25
            f = J.fit(o["poly"], width=lim)
        ang = f[0] if np.mean([q[1] for q, u in zip(_place(o["net"], f[0], 0, 0), o["uphill"]) if u]) >= \
            np.mean([q[1] for q, u in zip(_place(o["net"], f[0], 0, 0), o["uphill"]) if not u]) else f[0] + 180.0
        cut0 = _place(o["cut"], ang, 0, 0)
        x0 = min(q[0] for q in cut0); y0 = min(q[1] for q in cut0)
        x1 = max(q[0] for q in cut0); y1 = max(q[1] for q in cut0)
        dx, dy = x - x0, -y0
        geo = {"net": _place(o["net"], ang, dx, dy), "cut": _place(o["cut"], ang, dx, dy),
               "folds": [tuple(_place(f_, ang, dx, dy)) for f_ in o["folds"]], "tab": o["tab"]}
        length, height = x1 - x0, y1 - y0
        over = max(0.0, height - W)
        pieces.append({"name": name, "section": sec, "start": start, "count": count, "angle": ang,
                       "x0": x, "length": length, "height": height, "over": over,
                       "strip_w": over + C["seam_in"] if over > 1e-6 else 0.0, "geo": geo,
                       "cut_ft2": o["poly"].area / 144.0, "net_ft2": o["net_poly"].area / 144.0})
        x += length
    left = Lroll - x
    # The owner's strips: cut ACROSS the remaining cloth, each a roll-width long, joined end to end
    # (a 2 in flat seam) until it is as long as its piece.
    unit = W - C["seam_in"]
    strips = [q for q in pieces if q["strip_w"] > 0]
    xs = x
    for q in sorted(strips, key=lambda q: -q["strip_w"]):
        q["strip_n"] = max(1, math.ceil((q["length"] - C["seam_in"]) / unit))
        q["strip_at"] = [xs + k * q["strip_w"] for k in range(q["strip_n"])]
        xs += q["strip_n"] * q["strip_w"]
    need = xs - x
    ok = need <= left + 1e-9
    strip_ft2 = sum(q["strip_w"] * q["length"] for q in strips) / 144.0
    cut_ft2 = sum(q["cut_ft2"] for q in pieces)
    return {"layers_in": layers_in, "extra_in": extra_in, "scale": s, "edge_long": edge, "edge_short": _short(edge),
            "pieces": pieces, "used_in": x, "left_in": left, "strips": len(strips),
            "strip_cuts": sum(q.get("strip_n", 0) for q in strips), "strip_need_in": need, "spare_in": left - need,
            "fits": ok, "cut_ft2": cut_ft2, "strip_ft2": strip_ft2,
            "covered_ft2": sum(q["net_ft2"] for q in pieces)}


def _short(edge: float) -> float:
    _, V, F, _ = J._mesh(edge)
    return float(min(np.linalg.norm(V[a] - V[b]) for f in F for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))))


@lru_cache(maxsize=1)
def max_layers_in() -> float:
    """The most total thickness of layers the owner's layout can be cut for from the one roll."""
    t, best = 0.0, 0.0
    while t <= 12.0:
        if layout(round(t, 2))["fits"]:
            best = round(t, 2)
        else:
            break
        t += C["step_in"]
    return best


def design_in() -> float:
    return float(math.floor(max_layers_in()))


def cap_slope_deg() -> float:
    """How steep the cap's triangles are: the flattest cloth on the dome, where slack would hold water."""
    _, V, F, tier = J._mesh(72.0)
    worst = 90.0
    for f, t in zip(F, tier):
        if t != "crown":
            continue
        a, b, c = (V[i] for i in f)
        n = np.cross(b - a, c - a); n /= np.linalg.norm(n)
        worst = min(worst, math.degrees(math.acos(abs(n[2]))))
    return worst


def coat(lay: dict) -> dict:
    """The rolled coat over this jacket, strips included, at the owner's mix (:mod:`two_v_demo.skin_coat`)."""
    from two_v_demo import skin_coat as sk
    area_ft2 = lay["cut_ft2"] + lay["strip_ft2"]
    area_m2 = area_ft2 / sk.FT2_PER_M2
    per_coat_l = area_m2 * sk.C["solution_l_m2"]
    per_gal = (sk.O["per_gal_lo"] + sk.O["per_gal_hi"]) / 2
    tube_l = sk.O["tube_floz"] * sk.ML_PER_FLOZ / 1000
    batch_l = sk.L_PER_GAL + per_gal * tube_l
    first_l = sk.O["naphtha_gal"] * batch_l
    return {"area_ft2": area_ft2, "per_coat_gal": per_coat_l / sk.L_PER_GAL, "coats": first_l / per_coat_l}


def facts() -> dict:
    bare, d = layout(0.0), layout(design_in())
    return {"bare": bare, "design": d, "max_in": max_layers_in(), "design_in": design_in(),
            "per_layer_in": design_in() / C["layers"], "cap_slope_deg": cap_slope_deg(),
            "coat": coat(d), "kinds": [(k, t, t * C["layers"], t * C["layers"] <= design_in()) for k, t in LAYER_KINDS]}


SCHEMA = 2
CACHE = __import__("pathlib").Path(__file__).with_name("jacket_overfit.json")


def _key() -> str:
    return repr((SCHEMA, C, CLIP, EXTRA_IN, PIECES, LAYER_KINDS, J.C))


def token_values() -> dict[str, str]:
    """``jo.*``: the owner's cut, overfitted, as the book prints it (stored, so a book build does not
    re-solve it; the key holds every constant it depends on)."""
    import json
    if CACHE.exists():
        d = json.loads(CACHE.read_text(encoding="utf-8"))
        if d.get("key") == _key():
            return d["tokens"]
    val = _token_values()
    CACHE.write_text(json.dumps({"key": _key(), "tokens": val}, indent=1), encoding="utf-8")
    return val


def _token_values() -> dict[str, str]:
    f = facts()
    b, d = f["bare"], f["design"]
    dn = {q["name"]: q for q in d["pieces"]}
    mid, ca, cb = dn["Middle band section 1"], dn["Top cap piece A"], dn["Top cap piece B"]
    val = {
        "layers": str(C["layers"]), "max_in": f"{f['max_in']:.2f}".rstrip("0").rstrip("."),
        "design_in": f"{f['design_in']:.0f}", "per_layer": f"{f['per_layer_in']:.2f}",
        "edge": f"{d['edge_long']:.2f}", "short": f"{d['edge_short']:.2f}", "bare_short": f"{b['edge_short']:.2f}",
        "grow_pct": f"{100 * (d['scale'] - 1):.1f}", "used": f"{d['used_in']:.0f}", "left": f"{d['left_in']:.0f}",
        "strip_cuts": str(d["strip_cuts"]), "strip_need": f"{d['strip_need_in']:.0f}", "spare": f"{d['spare_in']:.0f}",
        "strip_lo": f"{min(q['strip_w'] for q in d['pieces']):.1f}", "strip_hi": f"{max(q['strip_w'] for q in d['pieces']):.1f}",
        "cap_a_len": f"{ca['length']:.1f}", "cap_a_h": f"{ca['height']:.1f}", "cap_a_n": str(ca["strip_n"]),
        "cap_b_len": f"{cb['length']:.1f}", "cap_b_h": f"{cb['height']:.1f}",
        "mid_len": f"{mid['length']:.1f}", "mid_h": f"{mid['height']:.1f}", "mid_n": str(mid["strip_n"]),
        "hem": f"{J.C['hem_in']:.0f}", "tab_low": f"{J.C['hem_in'] + C['lap_in']:.1f}", "clip": f"{CLIP:g}",
        "ft2": f"{d['covered_ft2']:.0f}", "cap_slope": f"{f['cap_slope_deg']:.0f}",
        "coat_ft2": f"{f['coat']['area_ft2']:.0f}", "coat_gal": f"{f['coat']['per_coat_gal']:.1f}",
        "coats": f"{f['coat']['coats']:.1f}",
        # a middle section split one triangle over (equilateral at an end, not in the middle)
        "wrong_mid_len": f"{J.fit(J.piece('middle', 1, 3, lap_in=C['lap_in'])['cut'])[1]:.0f}",
        "right_mid_len": f"{J.fit(J.piece('middle', 0, 3, lap_in=C['lap_in'])['cut'])[1]:.0f}",
    }
    for key, (kind, t, tot, ok) in zip(("duck", "wool", "moving", "felt", "batting"), f["kinds"]):
        val[f"k_{key}"] = f"{t:g}"
        val[f"k_{key}_7"] = f"{tot:.2f}".rstrip("0").rstrip(".")
        val[f"k_{key}_ok"] = "fits" if ok else "too thick"
    return {f"jo.{k}": v for k, v in val.items()}


# ----------------------------------------------------------------------
# The cutting drawings
# ----------------------------------------------------------------------

COL = {"crown": "#e0b04f", "middle": "#8fb37a"}
TAB = "#1f5fa8"


def _txt(ax, p1, p2, text, color, size, off=0.0, side=None):
    """A length written along a segment, turned to read left to right, nudged ``off`` to one side."""
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    d = np.array(p2) - np.array(p1); L = np.linalg.norm(d)
    if off and L > 0:
        n = np.array([d[1], -d[0]]) / L * (side or 1)
        mx, my = mx + n[0] * off, my + n[1] * off
    rot = math.degrees(math.atan2(d[1], d[0]))
    rot = rot - 180 if rot > 90 else (rot + 180 if rot < -90 else rot)
    ax.text(mx, my, text, fontsize=size, ha="center", va="center", rotation=rot, color=color,
            bbox=dict(boxstyle="round,pad=0.08", fc="white", ec="none", alpha=0.85))


def _piece_marks(ax, q, edge, big=False):
    """One piece: the cut line (blue) with each of its edges' lengths, the tab width on every outside
    edge, the strut lines (black, long edges red) with their lengths, and the folds (brown, dashed)."""
    from matplotlib.patches import Polygon as MPoly
    g = q["geo"]
    net, cut, tab = g["net"], g["cut"], g["tab"]
    fs = 11 if big else 7.5
    ax.add_patch(MPoly([tuple(p) for p in cut], closed=True, facecolor=COL[q["section"]], alpha=0.3,
                       edgecolor=TAB, lw=1.6 if big else 1.1))
    ax.add_patch(MPoly([tuple(p) for p in net], closed=True, facecolor=COL[q["section"]], alpha=0.35, edgecolor="none"))
    n = len(net)
    for i in range(n):
        a, b = net[i], net[(i + 1) % n]
        L = float(np.linalg.norm(b - a))
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#111", lw=2.0 if big else 1.6)
        # inside the piece: the strut length, and the tab its cut line stands out by
        _txt(ax, a, b, f"{L:.2f}  | tab {tab[i]:g}", "#c0261c" if L > 0.95 * edge else "#111", fs,
             off=(2.6 if big else 3.4), side=-1)
    for a, b in g["folds"]:
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#7a5a2a", lw=1.0, ls=(0, (5, 3)))
        _txt(ax, a, b, f"{np.linalg.norm(b - a):.2f} fold", "#7a5a2a", fs * 0.85)
    check_marks(ax, net, g["folds"], fs, big, _txt)
    m = len(cut)
    for i in range(m):
        a, b = cut[i], cut[(i + 1) % m]
        L = float(np.linalg.norm(b - a))
        if L >= (0.8 if big else 3.0):
            _txt(ax, a, b, f"{L:.2f}", TAB, fs * 0.9, off=1.8 if big else 2.6, side=1)


CHECK = "#1b7f3a"


def check_marks(ax, net, folds, fs, big, txt, avoid=()) -> None:
    """The check diagonals (:func:`dome_cover.jacket.checks`), green dotted, each labelled at the
    point along it farthest from the other labels (strut and fold midpoints, hubs, earlier checks)."""
    net = [np.asarray(p, float) for p in net]
    n = len(net)
    taken = [(net[k] + net[(k + 1) % n]) / 2 for k in range(n)] + list(net)
    taken += [(np.asarray(a, float) + np.asarray(b, float)) / 2 for a, b in folds]
    others = [np.asarray(p, float) for p in avoid]          # other labels' centres
    labels = []
    for i, j, L in J.checks(net, folds):
        a, b = net[i], net[j]
        ax.plot([a[0], b[0]], [a[1], b[1]], color=CHECK, lw=1.3 if big else 0.8, ls=(0, (1, 2.2)))
        label = f"CHECK H{i + 1}-H{j + 1}: {L:.2f} ({J.tape(L)})" if big else f"check {L:.2f}"
        def room(t):                                 # a label is long: keep check labels a label-length apart
            q = a + (b - a) * t
            return min([np.linalg.norm(q - p) for p in taken] + [np.linalg.norm(q - p) - 9.0 for p in others]
                       + [np.linalg.norm(q - p) - 14.0 for p in labels])
        t = max((0.25, 0.32, 0.39, 0.46, 0.54, 0.61, 0.68, 0.75), key=room)
        at = a + (b - a) * t
        labels.append(at)
        half = (b - a) / np.linalg.norm(b - a)          # txt writes at the midpoint of the segment it is given
        txt(ax, at - half, at + half, label, CHECK, fs * 0.85)


def check_lines(net, folds) -> list[str]:
    return [f"H{i + 1} to H{j + 1}:  {L:7.2f}  ({J.tape(L)})" for i, j, L in J.checks(net, folds)]


def corner_table(q) -> list[tuple[str, float, float]]:
    """Every point to mark for a piece: hubs H1.. (strut corners) and cut corners C1.., as
    (name, inches along the roll from the piece's start line, inches up from the roll's lower edge)."""
    g = q["geo"]
    rows = [(f"H{i + 1}", float(p[0] - q["x0"]), float(p[1])) for i, p in enumerate(g["net"])]
    rows += [(f"C{i + 1}", float(p[0] - q["x0"]), float(p[1])) for i, p in enumerate(g["cut"])]
    return rows


def draw(lay: dict, path, title: str) -> None:
    """The whole roll: every piece, its tabs and their widths, every edge's length, and at every
    section's end line its distance from the start of the roll."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    W, L = J.C["roll_w_in"], J.C["roll_l_in"]
    edge = lay["edge_long"]
    fig, ax = plt.subplots(figsize=(44, 6.2), dpi=120)
    ax.add_patch(Rectangle((0, 0), L, W, facecolor="#f6efdc", edgecolor="#222", lw=1.6))
    top = max(q["height"] for q in lay["pieces"])
    for q in lay["pieces"]:
        _piece_marks(ax, q, edge)
        if q["over"] > 0:
            ax.add_patch(Rectangle((q["x0"], W - C["seam_in"]), q["length"], q["strip_w"], facecolor="#9cc3e6",
                                   alpha=0.45, edgecolor="#2b5d8a", lw=0.8, hatch="///"))
        ax.text(q["x0"] + q["length"] / 2, -12, f"{q['name']}\n{q['length']:.2f} long x {q['height']:.2f} high"
                + (f"\nstrip {q['strip_w']:.2f} wide on top ({q['strip_n']} joined)" if q["over"] > 0 else ""),
                ha="center", va="top", fontsize=10)
    # every end line, with its distance from the start of the roll
    ends = [0.0] + [q["x0"] + q["length"] for q in lay["pieces"]] + [lay["used_in"] + lay["strip_need_in"], L]
    for k, xe in enumerate(ends):
        ax.plot([xe, xe], [-4, top + 3], color="#222", lw=1.0)
        right = k in (0, len(ends) - 2)          # the roll's start, and the end of the strips: label to the right
        ax.text(xe + 0.8 if right else xe - 0.8, W * 0.5, f"{xe:.2f} in", rotation=90, fontsize=10.5,
                ha="left" if right else "right", va="center", color="#000", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="#fff8cc", ec="#999", lw=0.5))
    # the strips, cut across the remaining cloth
    for q in lay["pieces"]:
        for k, xs in enumerate(q.get("strip_at", [])):
            ax.add_patch(Rectangle((xs, 0), q["strip_w"], W, facecolor="#9cc3e6", alpha=0.7, edgecolor="#2b5d8a", lw=0.8))
            ax.text(xs + q["strip_w"] / 2, W / 2, f"{q['name'].replace('Middle band section ', 'Mid ').replace('Top cap piece ', 'Cap ')}"
                    f" {k + 1}/{q['strip_n']}: {q['strip_w']:.2f} x {W:.0f}", rotation=90, fontsize=8, ha="center", va="center")
    xr = lay["used_in"]
    ax.text(xr + lay["left_in"] / 2, -12, f"Remaining cloth, {lay['left_in']:.2f} long: {lay['strip_cuts']} strips cut across\n"
            f"({lay['strip_need_in']:.2f} in of it), {lay['spare_in']:.2f} in spare", ha="center", va="top", fontsize=10)
    for t in range(0, int(L) + 1, 24):
        ax.plot([t, t], [W, W + 1.5], color="#222", lw=0.8)
        ax.text(t, top + 7, f"{t}", ha="center", fontsize=8, color="#555")
    ax.text(-6, W / 2, f"{W:.0f} in", rotation=90, ha="right", va="center", fontsize=11)
    ax.set_title(title, fontsize=15, loc="left")
    ax.text(0, -40, f"Black: strut lines (red: the long edges), lengths in inches; brown dashed: folds over struts, never cut; "
            f"blue: the cut line, each of its edges' length in blue; 'tab' = how far the cut line stands out from the strut "
            f"line ({J.C['hem_in']:g} in hem; {J.C['hem_in'] + C['lap_in']:g} in = hem + shingle lap on the downhill edges); "
            f"yellow: each end line's distance from the start of the roll; hatch: the strip sewn on top, overlapping "
            f"{C['seam_in']:g} in; green dotted: check diagonals, hub to hub, to tape before cutting. "
            f"Per-piece sheets give every corner's position.", fontsize=10)
    ax.set_xlim(-14, L + 8); ax.set_ylim(-46, top + 12); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def draw_piece(lay: dict, q: dict, path) -> None:
    """One piece, full page: the same marks large, every corner named, and its position written out
    -- along the roll from the piece's own start line, up from the roll's lower edge."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    W = J.C["roll_w_in"]
    fig = plt.figure(figsize=(22, 12.5), dpi=120)
    ax = fig.add_axes([0.02, 0.2, 0.72, 0.74])
    x0, L = q["x0"], q["length"]
    ax.add_patch(Rectangle((x0, 0), L, W, facecolor="#f6efdc", edgecolor="#222", lw=1.4))
    if q["over"] > 0:
        ax.add_patch(Rectangle((x0, W - C["seam_in"]), L, q["strip_w"], facecolor="#9cc3e6", alpha=0.45,
                               edgecolor="#2b5d8a", lw=0.8, hatch="///"))
        ax.text(x0 + L / 2, W - C["seam_in"] + q["strip_w"] + 1.2, f"strip: {q['strip_w']:.2f} wide, sewn {C['seam_in']:g} in over the "
                f"top edge ({q['strip_n']} cut across, joined end to end)", ha="center", fontsize=11, color="#2b5d8a")
    _piece_marks(ax, q, lay["edge_long"], big=True)
    for i, p in enumerate(q["geo"]["net"]):
        ax.plot(*p, "o", color="#111", ms=5)
        ax.text(p[0], p[1] + 1.6, f"H{i + 1}", fontsize=12, fontweight="bold", ha="center", color="#111")
    for i, p in enumerate(q["geo"]["cut"]):
        ax.plot(*p, "s", color=TAB, ms=5)
        ax.text(p[0] + 1.2, p[1] - 2.0, f"C{i + 1}", fontsize=12, fontweight="bold", color=TAB)
    for xe in (x0, x0 + L):
        ax.plot([xe, xe], [-3, W + q["strip_w"] + 3], color="#222", lw=1.0)
        ax.text(xe + 0.6, W * 0.5, f"{xe:.2f} in from the roll's start", rotation=90, fontsize=11, va="center",
                fontweight="bold", bbox=dict(boxstyle="round,pad=0.15", fc="#fff8cc", ec="#999", lw=0.5))
    for t in range(0, int(math.ceil(L)) + 1, 12):
        ax.plot([x0 + t, x0 + t], [-1.5, 0], color="#222", lw=0.8)
        ax.text(x0 + t, -4, f"{t}", ha="center", fontsize=9, color="#555")
    ax.text(x0 - 2, W / 2, f"{W:.0f} in roll", rotation=90, ha="right", va="center", fontsize=11)
    ax.set_xlim(x0 - 6, x0 + L + 6); ax.set_ylim(-8, W + q["strip_w"] + 8); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{q['name']}: {q['count']} triangles, {L:.2f} long x {q['height']:.2f} high "
                 f"(edges {lay['edge_long']:.2f} / {lay['edge_short']:.2f}, cut for {lay['layers_in']:g} in of layers)",
                 fontsize=15, loc="left")
    tx = fig.add_axes([0.76, 0.2, 0.23, 0.74]); tx.axis("off")
    rows = corner_table(q)
    tx.text(0, 1.0, "Mark these points\nx: along the roll from this piece's start line\ny: up from the roll's lower edge",
            fontsize=11, va="top", fontweight="bold")
    for k, (n, x, y) in enumerate(rows):
        tx.text(0.0, 0.9 - k * 0.042, f"{n:>4}   x {x:7.2f}   y {y:6.2f}", fontsize=11.5, family="monospace", va="top",
                color=TAB if n.startswith("C") else "#111")
    k += 2
    tx.text(0.0, 0.9 - k * 0.042, "CHECK before cutting (tape, hub to hub)\nwithin 1/8 in good, 1/4 in acceptable",
            fontsize=11, va="top", fontweight="bold", color=CHECK)
    for line in check_lines(q["geo"]["net"], q["geo"]["folds"]):
        k += 1
        tx.text(0.0, 0.9 - (k + 1) * 0.042, line, fontsize=11.5, family="monospace", va="top", color=CHECK)
    fig.text(0.02, 0.06, "H: hubs, the strut corners (black). C: the cut line's corners (blue); join C to C in order to cut. "
             f"Black edges: strut lines, red the long ones. Brown dashed: folds, never cut. 'tab' = cut line's distance from the "
             f"strut line: {J.C['hem_in']:g} in hem, {J.C['hem_in'] + C['lap_in']:g} in on a downhill edge (hem + shingle lap). "
             f"Where a tab would run past {CLIP:g} tab widths beyond its hub it is trimmed square across (two C points). "
             "Green dotted: CHECK diagonals, hub to hub across the piece. A check that is off means a corner came from the "
             "wrong crossing of its two arcs, the cloth crept between marks, or small errors added up: re-swing the corners it runs to.",
             fontsize=11, wrap=True)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def report() -> str:
    f = facts(); d = f["design"]; b = f["bare"]
    lines = [f"The owner's cut: top 20 triangles in {len(PIECES)} pieces; the rest of the roll as strips cut across.",
             f"Bare frame (edge 72.00 / {b['edge_short']:.2f}): pieces {b['used_in']:.1f} in of roll, {b['left_in']:.1f} left.",
             f"Most thickness under it the roll allows: {f['max_in']} in. Cut for {f['design_in']:.0f} in "
             f"({C['layers']} layers averaging {f['per_layer_in']:.2f} in).",
             f"At {f['design_in']:.0f} in: edges {d['edge_long']:.2f} / {d['edge_short']:.2f} in (+{100 * (d['scale'] - 1):.1f}%); "
             f"pieces {d['used_in']:.2f} in, left {d['left_in']:.2f}; {d['strip_cuts']} strips take {d['strip_need_in']:.2f}, "
             f"{d['spare_in']:.2f} spare."]
    for q in d["pieces"]:
        lines.append(f"  {q['name']:24s} ends at {q['x0'] + q['length']:7.2f}; {q['length']:6.2f} long x {q['height']:5.2f} high; "
                     f"strip {q['strip_w']:4.2f} x {q.get('strip_n', 0)}")
    lines.append(f"Cap slope {f['cap_slope_deg']:.0f} deg: take the slack out of the cap. Coat: {f['coat']['area_ft2']:.0f} sq ft, "
                 f"{f['coat']['per_coat_gal']:.1f} gal a coat, {f['coat']['coats']:.1f} coats from 5 gal.")
    for k, t, tot, ok in f["kinds"]:
        lines.append(f"  7 x {k:36s} {t:5.3f} in = {tot:5.2f} in  {'fits' if ok else 'too thick'}")
    return "\n".join(lines)


def points_md(lay: dict) -> str:
    out = []
    for q in lay["pieces"]:
        out.append(f"\n## {q['name']} ({q['x0']:.2f} to {q['x0'] + q['length']:.2f} in along the roll)\n")
        out.append("| Point | x from its start line | y up from the lower edge |\n|---|---|---|")
        out += [f"| {n} | {x:.2f} | {y:.2f} |" for n, x, y in corner_table(q)]
        g = q["geo"]; n_ = len(g["net"])
        out.append("\n| Edge | strut length | tab |\n|---|---|---|")
        out += [f"| H{i + 1}-H{(i + 1) % n_ + 1} | {np.linalg.norm(g['net'][(i + 1) % n_] - g['net'][i]):.2f} | {g['tab'][i]:g} |"
                for i in range(n_)]
        out.append("\n| Check (hub to hub, before cutting) | length | on the tape |\n|---|---|---|")
        out += [f"| H{i + 1}-H{j + 1} | {L:.2f} | {J.tape(L)} |" for i, j, L in J.checks(g["net"], g["folds"])]
    return "\n".join(out)


def validate_overfit() -> None:
    f = facts()
    assert f["bare"]["fits"] and f["design"]["fits"]
    assert not layout(round(f["max_in"] + C["step_in"], 2))["fits"], "max_layers_in stops at the first that fails"
    assert f["design_in"] >= 1.0, "the roll allows at least an inch of layers"
    W = J.C["roll_w_in"]
    for q in f["design"]["pieces"]:
        assert q["height"] <= W + q["strip_w"] - C["seam_in"] + 1e-6
        g = q["geo"]
        assert min(p[1] for p in g["cut"]) >= -1e-6 and max(p[1] for p in g["cut"]) <= q["height"] + 1e-6
        assert q["strip_n"] * (W - C["seam_in"]) + C["seam_in"] >= q["length"] - 1e-6
        assert len(J.checks(g["net"], g["folds"])) == {3: 3, 2: 1}[q["count"]], q["name"]
    assert len(f["design"]["pieces"]) == 7 and sum(q["count"] for q in f["design"]["pieces"]) == 20
    print(f"jacket_overfit OK: cut for {f['design_in']:.0f} in of layers (most {f['max_in']} in)")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draw", action="store_true", help="write the cutting drawings into a new numbered folder")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        validate_overfit()
    print(report())
    if a.draw:
        import medialib
        out = medialib.new_folder("duck-cloth-jacket-owner-cut")
        f = facts(); d = f["design"]
        title = (f"The owner's cut, overfitted for {f['design_in']:.0f} in of layers under the jacket "
                 f"(edges {d['edge_long']:.2f} / {d['edge_short']:.2f} in)")
        draw(d, out / "00-whole-roll.png", title)
        draw(d, out / "00-whole-roll.svg", title)
        for k, q in enumerate(d["pieces"], 1):
            slug = q["name"].lower().replace(" ", "-")
            draw_piece(d, q, out / f"{k:02}-{slug}.png")
            draw_piece(d, q, out / f"{k:02}-{slug}.pdf")
        (out / "README.md").write_text(
            "# The owner's jacket cut, overfitted\n\n```\n" + report() + "\n```\n\n"
            "`00-whole-roll` is the layout; `01`-`07` are one sheet per piece, full size on the page, with every point "
            "to mark. Points: x along the roll from the piece's own start line, y up from the roll's lower edge "
            "(above 72 is on the strip).\n" + points_md(d) +
            "\n\nMade by `py -3.12 -m dome_cover.jacket_overfit --draw`.\n", encoding="utf-8")
        print(out)


if __name__ == "__main__":
    main()
