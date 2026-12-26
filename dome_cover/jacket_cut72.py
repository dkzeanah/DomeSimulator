"""The owner's original jacket cut, within the 72 in roll: every piece centred in its own section.

The owner's layout (2026-12-14) as first drawn, for the bare frame, with nothing sewn on to widen
it: the top twenty triangles in seven pieces down the roll -- Top cap piece A (3), Middle band
sections 1 and 2, Top cap piece B (2), Middle band sections 3, 4 and 5 -- and the remaining cloth.
(The *modified* cut, grown for layers underneath with strips sewn on, is
:mod:`dome_cover.jacket_overfit`.)

Here nothing may be wider than the roll. Each piece is its strut lines pushed out by its tabs
(a 1 in hem; hem and shingle lap on a downhill edge, :func:`dome_cover.jacket_overfit.outline`),
turned to the shortest length that lies within 72 in. A piece whose full lap will not fit gets the
largest lap that does, in quarter inches, and the drawing says so. Each piece then sits centred in
a section of its own: the roll the pieces do not use shared out evenly as the margin at each end
(:func:`margin_in`, the owner's choice of 2026-12-23), and what is left of the 72 in split above
and below it.

    py -3.12 -m dome_cover.jacket_cut72 --draw     # whole roll + one sheet per piece, new numbered folder

Every number on the drawings is measured off this geometry; none is typed.
"""

from __future__ import annotations

import argparse
import math
from functools import lru_cache

import numpy as np

from . import jacket as J
from . import jacket_overfit as O

OWNER, STANDARD, ESTIMATE = J.OWNER, J.STANDARD, J.ESTIMATE

CONSTANTS = (
    ("roll_w_in", J.C["roll_w_in"], "in", OWNER, "The most any piece may be across: the roll, nothing sewn on."),
    ("lap_in", J.C["lap_in"], "in", OWNER, "The shingle lap wanted on every downhill edge."),
    ("lap_step_in", 0.25, "in", STANDARD, "A lap that must shrink to fit shrinks in quarter inches, to mark with a tape."),
    ("margin_in", 1.0, "in", STANDARD, "The least cloth at each end of a section; the spare roll, shared out, is usually more."),
    ("edge_in", 72.0, "in", OWNER, "The bare frame's long edge: the original cut, not grown for layers."),
)
C = {k: v for k, v, *_ in CONSTANTS}


def _lap_that_fits(sec, start, count):
    lap = C["lap_in"]
    while lap >= 0:
        o = O.outline(sec, start, count, C["edge_in"], lap)
        f = J.fit(o["poly"], width=C["roll_w_in"], step=0.25)
        if f:
            return lap, o, f
        lap = round(lap - C["lap_step_in"], 4)
    raise ValueError(f"{sec} {start} {count}: no lap fits the roll")


def _triangles(sec, start, count, ang, dx, dy):
    """Each triangle of the piece, placed: its three corners, side lengths, angles and the altitude
    onto its base (the long edge of a narrow triangle; the outside edge of an equilateral one)."""
    order = J.ring(sec, C["edge_in"])
    chain = tuple(order[(start + k) % len(order)] for k in range(count))
    flat = J.unfold_chain(chain, C["edge_in"])
    uses = {}
    for ids, _ in flat:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            k = tuple(sorted((int(ids[a]), int(ids[b])))); uses[k] = uses.get(k, 0) + 1
    out = []
    for ids, pts in flat:
        P = O._place(pts, ang, dx, dy)
        sides = [(i, (i + 1) % 3, float(np.linalg.norm(P[(i + 1) % 3] - P[i]))) for i in range(3)]
        Ls = [s[2] for s in sides]
        if max(Ls) - min(Ls) < 0.05:          # equilateral: its base is its outside edge
            base = next(s for s in sides if uses[tuple(sorted((int(ids[s[0]]), int(ids[s[1]]))))] == 1)
        else:
            base = max(sides, key=lambda s: s[2])
        a, b = P[base[0]], P[base[1]]
        apex = P[3 - base[0] - base[1]]
        u = (b - a) / np.linalg.norm(b - a)
        foot = a + u * ((apex - a) @ u)
        ang_ = []
        for i in range(3):
            v1, v2 = P[(i + 1) % 3] - P[i], P[(i + 2) % 3] - P[i]
            ang_.append(math.degrees(math.acos(np.clip(v1 @ v2 / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1))))
        out.append({"P": P, "angles": ang_, "apex": apex, "foot": foot, "alt": float(np.linalg.norm(apex - foot))})
    return out


def margin_in(lengths) -> float:
    """The end margin: every inch of roll the pieces do not use, shared out evenly, the same at both
    ends of every piece (the owner, 2026-12-23), but never less than :data:`C`'s ``margin_in``."""
    return max(C["margin_in"], (J.C["roll_l_in"] - sum(lengths)) / (2 * len(lengths)))


def _turned(sec, start, count):
    lap, o, f = _lap_that_fits(sec, start, count)
    a0 = f[0]
    up = [p for p, u in zip(O._place(o["net"], a0, 0, 0), o["uphill"]) if u]
    rest = [p for p, u in zip(O._place(o["net"], a0, 0, 0), o["uphill"]) if not u]
    ang = a0 if np.mean([p[1] for p in up]) >= np.mean([p[1] for p in rest]) else a0 + 180.0
    cut0 = O._place(o["cut"], ang, 0, 0)
    bx0, by0 = min(p[0] for p in cut0), min(p[1] for p in cut0)
    return lap, o, ang, bx0, by0, max(p[0] for p in cut0) - bx0, max(p[1] for p in cut0) - by0


@lru_cache(maxsize=1)
def layout() -> dict:
    W = C["roll_w_in"]
    turned = [(_turned(sec, start, count), (name, sec, start, count)) for name, sec, start, count in O.PIECES]
    m = margin_in([t[5] for t, _ in turned])
    x, pieces = 0.0, []
    for (lap, o, ang, bx0, by0, L, H), (name, sec, start, count) in turned:
        sec_len = L + 2 * m
        dx, dy = x + m - bx0, (W - H) / 2 - by0
        geo = {"net": O._place(o["net"], ang, dx, dy), "cut": O._place(o["cut"], ang, dx, dy),
               "folds": [tuple(O._place(fd, ang, dx, dy)) for fd in o["folds"]], "tab": o["tab"],
               "tris": _triangles(sec, start, count, ang, dx, dy)}
        pieces.append({"name": name, "section": sec, "count": count, "lap": lap, "short_lap": lap < C["lap_in"],
                       "sec_x0": x, "sec_len": sec_len, "x0": x + m, "length": L, "height": H, "margin_x": m,
                       "y0": (W - H) / 2, "margin_y": (W - H) / 2, "geo": geo,
                       "cut_ft2": o["poly"].area / 144.0, "net_ft2": o["net_poly"].area / 144.0})
        x += sec_len
    return {"pieces": pieces, "used_in": x, "left_in": J.C["roll_l_in"] - x, "fits": x <= J.C["roll_l_in"] + 1e-6,
            "margin_in": m,
            "edge_long": C["edge_in"], "edge_short": O._short(C["edge_in"])}


# ----------------------------------------------------------------------
# Drawing
# ----------------------------------------------------------------------

CUT = "#b3001b"          # the cut line: bold red
STRUT = "#111111"
FOLD = "#7a5a2a"
TABC = "#1f5fa8"
SECT = "#000000"
COL = {"crown": "#f0c96a", "middle": "#a9cc93"}


def _lab(ax, x, y, s, size, color="#111", rot=0.0, weight="normal", ha="center", va="center", box=True):
    ax.text(x, y, s, fontsize=size, color=color, rotation=rot, ha=ha, va=va, fontweight=weight,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85) if box else None)


def _rot(d):
    r = math.degrees(math.atan2(d[1], d[0]))
    return r - 180 if r > 90 else (r + 180 if r < -90 else r)


def _dim(ax, p1, p2, text, off, size, color="#333", lw=0.9):
    """A dimension line between p1 and p2, set ``off`` to one side, with extension lines and arrows."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    d = p2 - p1; L = np.linalg.norm(d)
    if L < 1e-6:
        return
    n = np.array([-d[1], d[0]]) / L
    a, b = p1 + n * off, p2 + n * off
    ax.plot([p1[0], a[0]], [p1[1], a[1]], color=color, lw=0.5)
    ax.plot([p2[0], b[0]], [p2[1], b[1]], color=color, lw=0.5)
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", color=color, lw=lw, shrinkA=0, shrinkB=0,
                                                    mutation_scale=7))
    m = (a + b) / 2
    _lab(ax, m[0], m[1], text, size, color, _rot(d))


def _piece(ax, q, big):
    from matplotlib.patches import Polygon as MPoly
    g = q["geo"]; net, cut, tab = g["net"], g["cut"], g["tab"]
    fs = 10.5 if big else 6.2
    # tab band, cloth, then lines on top
    ax.add_patch(MPoly([tuple(p) for p in cut], closed=True, facecolor="#cfe0f2", edgecolor="none", alpha=0.9))
    ax.add_patch(MPoly([tuple(p) for p in net], closed=True, facecolor=COL[q["section"]], edgecolor="none", alpha=0.85))
    ax.add_patch(MPoly([tuple(p) for p in cut], closed=True, facecolor="none", edgecolor=CUT, lw=3.4 if big else 2.2))
    n = len(net)
    for i in range(n):
        a, b = net[i], net[(i + 1) % n]
        L = float(np.linalg.norm(b - a))
        ax.plot([a[0], b[0]], [a[1], b[1]], color=STRUT, lw=1.6 if big else 1.1)
        d = b - a; inward = np.array([-d[1], d[0]]) / L          # CCW: left of the edge is inside
        m = (a + b) / 2
        _lab(ax, *(m + inward * (2.6 if big else 3.2)), f"{L:.2f}", fs, "#c0261c" if L > 70 else STRUT, _rot(d))
        # the tab: an arrow from the strut line out to the cut line, with its width
        out = -inward
        p_in, p_out = m + d / L * (L * 0.18), m + d / L * (L * 0.18) + out * tab[i]
        ax.annotate("", xy=p_out, xytext=p_in, arrowprops=dict(arrowstyle="<|-|>", color=TABC, lw=1.0,
                                                               mutation_scale=6, shrinkA=0, shrinkB=0))
        tp = p_out + out * (1.6 if big else 2.2) if tab[i] < 3 else (p_in + p_out) / 2
        _lab(ax, *tp, f"tab {tab[i]:g}", fs * 0.9, TABC, _rot(d))
    for a, b in g["folds"]:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=FOLD, lw=1.2, ls=(0, (6, 3)))
        d = b - a; m = (a + b) / 2
        _lab(ax, *(m + np.array([-d[1], d[0]]) / np.linalg.norm(d) * (2.0 if big else 2.6)),
             f"FOLD {np.linalg.norm(d):.2f}", fs * 0.85, FOLD, _rot(d))
    O.check_marks(ax, net, g["folds"], fs, big,
                  lambda ax_, a, b, s, c, size: _lab(ax_, *((np.asarray(a) + np.asarray(b)) / 2), s, size, c, _rot(np.asarray(b) - np.asarray(a))),
                  avoid=[(t["apex"] + t["foot"]) / 2 for t in g["tris"]])
    # every cut-line edge's length, outside it
    m_ = len(cut)
    for i in range(m_):
        a, b = cut[i], cut[(i + 1) % m_]
        L = float(np.linalg.norm(b - a))
        if L < (0.5 if big else 2.5):
            continue
        d = b - a; out = -np.array([-d[1], d[0]]) / L
        _lab(ax, *((a + b) / 2 + out * (2.0 if big else 2.4)), f"cut {L:.2f}", fs * 0.9, CUT, _rot(d), "bold")
    # each triangle's height (dotted, onto its base) and, on the sheets, its corner angles
    for t in g["tris"]:
        ax.plot([t["apex"][0], t["foot"][0]], [t["apex"][1], t["foot"][1]], color="#555", lw=0.8, ls=":")
        mid = (t["apex"] + t["foot"]) / 2
        _lab(ax, *mid, f"h {t['alt']:.2f}", fs * 0.85, "#444", _rot(t["foot"] - t["apex"]))
        if big:
            c = sum(t["P"]) / 3
            for p, a_ in zip(t["P"], t["angles"]):
                _lab(ax, *(p + (c - p) * 0.17), f"{a_:.1f}°", fs * 0.8, "#6a2c91", box=False)
    for i, p in enumerate(net):
        ax.plot(*p, "o", color=STRUT, ms=4 if big else 2.5)
    if big:
        for i, p in enumerate(net):
            _lab(ax, p[0], p[1] + 1.8, f"H{i + 1}", 11, STRUT, weight="bold", box=False)
        for i, p in enumerate(cut):
            ax.plot(*p, "s", color=CUT, ms=5)
            _lab(ax, p[0] + 1.4, p[1] - 1.6, f"C{i + 1}", 11, CUT, weight="bold", box=False)


def _section(ax, q, big, W):
    """The section's box (bold), its length, the piece's bounding box and the margins round it."""
    from matplotlib.patches import Rectangle
    fs = 10 if big else 7
    x0, L = q["sec_x0"], q["sec_len"]
    ax.add_patch(Rectangle((x0, 0), L, W, facecolor="none", edgecolor=SECT, lw=3.0 if big else 2.0))
    ax.add_patch(Rectangle((q["x0"], q["y0"]), q["length"], q["height"], facecolor="none", edgecolor="#666", lw=0.7, ls="--"))
    top = W + (4 if big else 5)
    _dim(ax, (x0, W), (x0 + L, W), f"SECTION {q['name']}: {L:.2f}", top - W, fs + 1, SECT, 1.2)
    _dim(ax, (q["x0"], q["y0"]), (q["x0"] + q["length"], q["y0"]), f"piece {q['length']:.2f} long",
         -(q["margin_y"] + (5.0 if big else 6.0)), fs, "#444")
    if big:
        xr = x0 + L + 3.5
        _dim(ax, (xr, q["y0"]), (xr, q["y0"] + q["height"]), f"piece {q['height']:.2f} high", 0, fs, "#444")
        _dim(ax, (x0, W * 0.5), (q["x0"], W * 0.5), f"margin {q['margin_x']:.2f}", 0, fs, "#444")
        _dim(ax, (q["x0"] + q["length"], W * 0.42), (x0 + L, W * 0.42), f"margin {q['margin_x']:.2f}", 0, fs, "#444")
        mx = q["x0"] + q["length"] * 0.5
        _lab(ax, mx, W - q["margin_y"] / 2 + 0.9, f"top margin {q['margin_y']:.2f}", fs * 0.9, "#444")
        _lab(ax, mx, q["margin_y"] / 2 - 0.9, f"bottom margin {q['margin_y']:.2f}", fs * 0.9, "#444")
    for xe in (x0, x0 + L):
        _lab(ax, xe, -2.2 if big else -3.0, f"{xe:.2f}", fs, SECT, weight="bold")


def corner_rows(q):
    g = q["geo"]
    rows = [(f"H{i + 1}", float(p[0] - q["sec_x0"]), float(p[1]), float(p[0])) for i, p in enumerate(g["net"])]
    rows += [(f"C{i + 1}", float(p[0] - q["sec_x0"]), float(p[1]), float(p[0])) for i, p in enumerate(g["cut"])]
    return rows


def _legend(fig, y, size):
    fig.text(0.01, y,
             "BOLD RED = CUT LINE (cut here). Bold black box = a section of the roll; each piece is cut inside its own section. "
             "Black = strut lines (red number: a long edge); brown dashed = FOLD over a strut inside a piece, never cut; "
             "blue band and arrows = the TAB between strut line and cut line (1 in hem; hem + shingle lap on downhill edges); "
             "dotted = a triangle's height (h); purple = corner angles; dashed grey box = the piece's extent, with its margins; "
             "green dotted = CHECK diagonals, hub to hub, to tape before cutting. "
             "All lengths in inches.", fontsize=size, wrap=True)


def draw_roll(lay, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    W, Lr = C["roll_w_in"], J.C["roll_l_in"]
    fig = plt.figure(figsize=(48, 7.2), dpi=120)
    ax = fig.add_axes([0.005, 0.2, 0.99, 0.7])
    ax.add_patch(Rectangle((0, 0), Lr, W, facecolor="#f6efdc", edgecolor=SECT, lw=3.5))
    for q in lay["pieces"]:
        _section(ax, q, False, W)
        _piece(ax, q, False)
        _lab(ax, q["sec_x0"] + q["sec_len"] / 2, -13, f"{q['name']}  ({q['count']} triangles)\n"
             f"tab on downhill edges {1 + q['lap']:g} (lap {q['lap']:g})" + ("  ← LAP CUT SHORT TO FIT 72" if q["short_lap"] else ""),
             8.5, CUT if q["short_lap"] else "#111", box=False)
    x = lay["used_in"]
    if lay["left_in"] > 0.5:
        ax.add_patch(Rectangle((x, 0), lay["left_in"], W, facecolor="#ece4cf", edgecolor=SECT, lw=2.0, hatch=".."))
        _lab(ax, x + lay["left_in"] / 2, W / 2, f"REMAINING CLOTH\n{lay['left_in']:.2f} x {W:.0f}", 11, SECT, weight="bold")
    _lab(ax, Lr, -3.0, f"{Lr:.2f}", 7, SECT, weight="bold")
    _dim(ax, (0, W), (0, 0), f"roll {W:.0f}", 6, 9, SECT)
    ax.set_xlim(-12, Lr + 4); ax.set_ylim(-22, W + 12); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=17, loc="left")
    _legend(fig, 0.06, 11)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def draw_sheet(lay, q, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    W = C["roll_w_in"]
    fig = plt.figure(figsize=(24, 14), dpi=120)
    ax = fig.add_axes([0.01, 0.13, 0.74, 0.8])
    x0, L = q["sec_x0"], q["sec_len"]
    ax.add_patch(Rectangle((x0 - 6, 0), L + 12, W, facecolor="#f6efdc", edgecolor="none"))
    ax.plot([x0 - 6, x0 + L + 6], [0, 0], color=SECT, lw=2.5); ax.plot([x0 - 6, x0 + L + 6], [W, W], color=SECT, lw=2.5)
    _section(ax, q, True, W)
    _piece(ax, q, True)
    for t in range(0, int(math.ceil(L)) + 1, 6):
        ax.plot([x0 + t, x0 + t], [-0.8, 0], color=SECT, lw=0.6)
    _dim(ax, (x0 - 7, 0), (x0 - 7, W), f"roll {W:.0f}", 0, 11, SECT)
    ax.set_xlim(x0 - 11, x0 + L + 9); ax.set_ylim(-14, W + 12); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{q['name']} -- {q['count']} triangles, strut edges {lay['edge_long']:.2f} / {lay['edge_short']:.2f}; "
                 f"section {L:.2f} long, from {x0:.2f} to {x0 + L:.2f} along the roll"
                 + ("  (LAP CUT SHORT TO FIT 72)" if q["short_lap"] else ""), fontsize=15, loc="left",
                 color=CUT if q["short_lap"] else "#111")
    tx = fig.add_axes([0.765, 0.13, 0.23, 0.8]); tx.axis("off")
    tx.text(0, 1.0, "MARK THESE POINTS\nx: from this section's left line\ny: up from the roll's lower edge\n(roll x: from the roll's start)",
            fontsize=11, va="top", fontweight="bold")
    for k, (n, xs, y, xr) in enumerate(corner_rows(q)):
        tx.text(0, 0.88 - k * 0.04, f"{n:>4}  x {xs:7.2f}  y {y:6.2f}   ({xr:7.2f})", fontsize=11, family="monospace",
                va="top", color=CUT if n.startswith("C") else STRUT)
    k += 2
    tx.text(0, 0.88 - k * 0.04, f"Tabs: hem {J.C['hem_in']:g}; downhill {J.C['hem_in'] + q['lap']:g} (lap {q['lap']:g})\n"
            f"Margins: ends {q['margin_x']:.2f}, top and bottom {q['margin_y']:.2f}", fontsize=11, va="top")
    k += 3
    tx.text(0, 0.88 - k * 0.04, "CHECK before cutting (tape, hub to hub)\nwithin 1/8 in good, 1/4 in acceptable",
            fontsize=11, va="top", fontweight="bold", color=O.CHECK)
    for line in O.check_lines(q["geo"]["net"], q["geo"]["folds"]):
        k += 1
        tx.text(0, 0.88 - (k + 1) * 0.04, line, fontsize=11, family="monospace", va="top", color=O.CHECK)
    _legend(fig, 0.03, 10.5)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def report(lay=None) -> str:
    lay = lay or layout()
    lines = [f"The owner's original cut within {C['roll_w_in']:.0f} in (bare frame, edges {lay['edge_long']:.2f} / "
             f"{lay['edge_short']:.2f}); each piece centred in its own section, {lay['margin_in']:.2f} in margins at the ends (the spare roll shared out evenly)."]
    for q in lay["pieces"]:
        lines.append(f"  {q['name']:24s} section {q['sec_x0']:7.2f}-{q['sec_x0'] + q['sec_len']:7.2f} ({q['sec_len']:6.2f}); "
                     f"piece {q['length']:6.2f} x {q['height']:5.2f}; lap {q['lap']:g}{' (SHORT)' if q['short_lap'] else ''}; "
                     f"top/bottom margin {q['margin_y']:.2f}")
    lines.append(f"Sections take {lay['used_in']:.2f} in; remaining cloth {lay['left_in']:.2f} in.")
    return "\n".join(lines)


def points_md(lay) -> str:
    out = []
    for q in lay["pieces"]:
        out.append(f"\n## {q['name']}: section {q['sec_x0']:.2f} to {q['sec_x0'] + q['sec_len']:.2f} in along the roll\n")
        out.append("| Point | x from the section's left line | y up from the lower edge | x from the roll's start |\n|---|---|---|---|")
        out += [f"| {n} | {xs:.2f} | {y:.2f} | {xr:.2f} |" for n, xs, y, xr in corner_rows(q)]
        g = q["geo"]
        out.append("\n| Check (hub to hub, before cutting) | length | on the tape |\n|---|---|---|")
        out += [f"| H{i + 1}-H{j + 1} | {L:.2f} | {J.tape(L)} |" for i, j, L in J.checks(g["net"], g["folds"])]
    return "\n".join(out)


def token_values() -> dict[str, str]:
    """``jc.*``: the original cut within the roll, as the book prints it."""
    lay = layout()
    by = {q["name"]: q for q in lay["pieces"]}
    ca, mid, cb = by["Top cap piece A"], by["Middle band section 1"], by["Top cap piece B"]
    val = {"cap_a_lap": f"{ca['lap']:g}", "cap_a_tab": f"{J.C['hem_in'] + ca['lap']:g}", "lap": f"{C['lap_in']:g}",
           "cap_a_len": f"{ca['length']:.2f}", "mid_len": f"{mid['length']:.2f}", "cap_b_len": f"{cb['length']:.2f}",
           "margin": f"{lay['margin_in']:.2f}", "used": f"{lay['used_in']:.2f}", "left": f"{lay['left_in']:.2f}",
           "short": str(sum(q["short_lap"] for q in lay["pieces"]))}
    return {f"jc.{k}": v for k, v in val.items()}


def validate_cut72() -> None:
    lay = layout()
    assert lay["fits"]
    for q in lay["pieces"]:
        ys = [p[1] for p in q["geo"]["cut"]]
        assert min(ys) >= -1e-6 and max(ys) <= C["roll_w_in"] + 1e-6, q["name"]
        xs = [p[0] for p in q["geo"]["cut"]]
        assert min(xs) >= q["sec_x0"] + q["margin_x"] - 1e-6 and max(xs) <= q["sec_x0"] + q["sec_len"] - q["margin_x"] + 1e-6
        assert abs(q["margin_y"] - (C["roll_w_in"] - q["height"]) / 2) < 1e-9
        ch = sorted(round(L, 2) for *_, L in J.checks(q["geo"]["net"], q["geo"]["folds"]))
        assert ch == {"crown": {3: [118.77, 118.77, 123.93], 2: [118.77]}, "middle": {3: [114.87, 114.87, 126.96]}}[
            q["section"]][q["count"]], (q["name"], ch)
    assert sum(q["count"] for q in lay["pieces"]) == 20
    print(f"jacket_cut72 OK: 7 pieces within {C['roll_w_in']:.0f} in, {lay['left_in']:.2f} in of roll left")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        validate_cut72()
    lay = layout()
    print(report(lay))
    if a.draw:
        import medialib
        out = medialib.new_folder("duck-cloth-jacket-original-cut-72")
        t = f"The owner's original jacket cut, within the {C['roll_w_in']:.0f} in roll (bare frame): every piece centred in its own section"
        draw_roll(lay, out / "00-whole-roll.png", t)
        draw_roll(lay, out / "00-whole-roll.svg", t)
        draw_roll(lay, out / "00-whole-roll.pdf", t)
        for k, q in enumerate(lay["pieces"], 1):
            slug = q["name"].lower().replace(" ", "-")
            draw_sheet(lay, q, out / f"{k:02}-{slug}.png")
            draw_sheet(lay, q, out / f"{k:02}-{slug}.pdf")
        (out / "README.md").write_text("# The owner's original jacket cut, within 72 in\n\n```\n" + report(lay) + "\n```\n"
                                       + points_md(lay) + "\n\nMade by `py -3.12 -m dome_cover.jacket_cut72 --draw`.\n",
                                       encoding="utf-8")
        print(out)


if __name__ == "__main__":
    main()
