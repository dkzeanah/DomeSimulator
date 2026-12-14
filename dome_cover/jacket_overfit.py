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

Two limits decide how thick the layers under it can be:

* every piece grows longer too, eating the remaining cloth from which the strips come; and
* each strip must be one length of cloth as long as its piece (no joins across the slope), so
  the remaining cloth must stay longer than the longest piece.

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


def _uphill_up(sec: str, start: int, count: int, edge: float, net, angle: float) -> float:
    """``angle`` or ``angle + 180``: whichever puts the piece's top on the dome (the apex, or the
    middle band's edge against the cap) at the top of the blank, where the strip is sewn."""
    _, V, F, _ = J._mesh(edge)
    order = J.ring(sec, edge)
    chain = [order[(start + k) % len(order)] for k in range(count)]
    flat = J.unfold_chain(tuple(chain), edge)
    top_z = max(float(V[i][2]) for f in chain for i in F[f])
    tops = [p for ids, pts in flat for i, p in zip(ids, pts) if abs(float(V[i][2]) - top_z) < 1e-6]
    rest = [p for ids, pts in flat for i, p in zip(ids, pts) if abs(float(V[i][2]) - top_z) >= 1e-6]
    rot = lambda pts: [affinity.rotate(Point(*p), angle, origin=(0, 0)).y for p in pts]
    return angle if np.mean(rot(tops)) >= np.mean(rot(rest)) else angle + 180.0


@lru_cache(maxsize=128)
def layout(layers_in: float) -> dict:
    """The owner's layout over ``layers_in`` of layers: each piece cut at the grown size, laid along
    the roll with its uphill edge at the top; how far it runs past the roll's 72 in; the strip that
    makes that up; and whether the remaining cloth holds every strip in one length."""
    s = scale(layers_in)
    edge = 72.0 * s
    W, Lroll = J.C["roll_w_in"], J.C["roll_l_in"]
    x, pieces = 0.0, []
    for name, sec, start, count in PIECES:
        p = J.piece(sec, start, count, lap_in=C["lap_in"], edge_in=edge)
        # the least length along the roll among the rotations no wider than the grown roll width
        lim = W * s + 0.75
        f = J.fit(p["cut"], width=lim)
        while f is None:                 # wider than the grown roll at every turn: the least that lies lengthwise
            lim += 0.25
            f = J.fit(p["cut"], width=lim)
        ang = _uphill_up(sec, start, count, edge, p["net"], f[0])
        cut = affinity.rotate(p["cut"], ang, origin=(0, 0))
        net = affinity.rotate(p["net"], ang, origin=(0, 0))
        x0, y0, x1, y1 = cut.bounds
        dx, dy = x - x0, -y0
        cut = affinity.translate(cut, dx, dy); net = affinity.translate(net, dx, dy)
        length, height = x1 - x0, y1 - y0
        over = max(0.0, height - W)
        pieces.append({"name": name, "section": sec, "start": start, "count": count, "angle": ang, "shift": (dx, dy),
                       "x0": x, "length": length, "height": height, "over": over,
                       "strip_w": over + C["seam_in"] if over > 1e-6 else 0.0,
                       "cut": cut, "net": net, "cut_ft2": p["cut_ft2"], "net_ft2": p["net_ft2"]})
        x += length
    left = Lroll - x
    strips = [q for q in pieces if q["strip_w"] > 0]
    longest = max((q["length"] for q in strips), default=0.0)
    width_needed = sum(q["strip_w"] for q in strips)
    # the strips lie in rows down the remaining cloth, one strip to a row (none is short enough to pair)
    pair = any(a["length"] + b["length"] <= left for i, a in enumerate(strips) for b in strips[i + 1:])
    ok = left >= longest and width_needed <= W
    y = 0.0
    for q in sorted(strips, key=lambda q: -q["length"]):
        q["strip_at"] = (x, y); y += q["strip_w"]
    strip_ft2 = sum(q["strip_w"] * q["length"] for q in strips) / 144.0
    cut_ft2 = sum(q["cut_ft2"] for q in pieces)
    return {"layers_in": layers_in, "scale": s, "edge_long": edge, "edge_short": _short(edge), "pieces": pieces,
            "used_in": x, "left_in": left, "strips": len(strips), "strip_width_in": width_needed,
            "longest_in": longest, "spare_w_in": W - width_needed, "pairable": pair, "fits": ok,
            "cut_ft2": cut_ft2, "strip_ft2": strip_ft2,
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


def token_values() -> dict[str, str]:
    """``jo.*``: the owner's cut, overfitted, as the book prints it."""
    f = facts()
    b, d = f["bare"], f["design"]
    bn = {q["name"]: q for q in b["pieces"]}
    dn = {q["name"]: q for q in d["pieces"]}
    val = {
        "layers": str(C["layers"]), "max_in": f"{f['max_in']:.2f}".rstrip("0").rstrip("."), "design_in": f"{f['design_in']:.0f}",
        "per_layer": f"{f['per_layer_in']:.2f}", "edge": f"{d['edge_long']:.2f}", "short": f"{d['edge_short']:.2f}",
        "bare_short": f"{b['edge_short']:.2f}", "grow_long": f"{d['edge_long'] - 72.0:.2f}",
        "grow_pct": f"{100 * (d['scale'] - 1):.1f}", "used": f"{d['used_in']:.0f}", "left": f"{d['left_in']:.0f}",
        "strip_w_total": f"{d['strip_width_in']:.0f}", "spare_w": f"{d['spare_w_in']:.0f}",
        "longest": f"{d['longest_in']:.0f}", "strip_lo": f"{min(q['strip_w'] for q in d['pieces']):.1f}",
        "strip_hi": f"{max(q['strip_w'] for q in d['pieces']):.1f}",
        "bare_used": f"{b['used_in']:.0f}", "bare_left": f"{b['left_in']:.0f}",
        "cap_a_len": f"{dn['Top cap piece A']['length']:.1f}", "cap_a_h": f"{dn['Top cap piece A']['height']:.1f}",
        "cap_b_len": f"{dn['Top cap piece B']['length']:.1f}", "cap_b_h": f"{dn['Top cap piece B']['height']:.1f}",
        "mid_len": f"{dn['Middle band section 1']['length']:.1f}", "mid_h": f"{dn['Middle band section 1']['height']:.1f}",
        "bare_cap_a_h": f"{bn['Top cap piece A']['height']:.1f}", "bare_mid_h": f"{bn['Middle band section 1']['height']:.1f}",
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
# The cutting drawing
# ----------------------------------------------------------------------

def draw(lay: dict, path, title: str) -> None:
    """The layout on the roll, every piece drawn as it really unfolds, every edge dimensioned; the
    strip each piece needs drawn past the roll's edge, and the strips laid in the remaining cloth."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly, Rectangle

    W, L = J.C["roll_w_in"], J.C["roll_l_in"]
    s = lay["scale"]; edge = 72.0 * s
    fig, ax = plt.subplots(figsize=(40, 4.8), dpi=110)
    ax.add_patch(Rectangle((0, 0), L, W, facecolor="#f6efdc", edgecolor="#222", lw=1.6))
    col = {"crown": "#e0b04f", "middle": "#8fb37a"}
    _, V, F, _ = J._mesh(edge)
    for q in lay["pieces"]:
        order = J.ring(q["section"], edge)
        chain = tuple(order[(q["start"] + k) % len(order)] for k in range(q["count"]))
        flat = J.unfold_chain(chain, edge)
        def place(p):
            pt = affinity.rotate(Point(*p), q["angle"], origin=(0, 0))
            return (pt.x + q["shift"][0], pt.y + q["shift"][1])
        cut = q["cut"]
        ax.add_patch(MPoly(list(cut.exterior.coords), closed=True, facecolor=col[q["section"]], alpha=0.35,
                           edgecolor="#333", lw=1.0, ls="--"))
        seen = {}
        for ids, pts in flat:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                k = tuple(sorted((ids[a], ids[b])))
                seen.setdefault(k, []).append((place(pts[a]), place(pts[b])))
        for k, segs in seen.items():
            (p1, p2) = segs[0]
            inner = len(segs) > 1
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#7a5a2a" if inner else "#111", lw=0.9 if inner else 1.8,
                    ls=(0, (4, 3)) if inner else "-")
            ln = math.dist(p1, p2)
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            rot = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
            rot = rot - 180 if rot > 90 else (rot + 180 if rot < -90 else rot)
            ax.text(mx, my, f"{ln:.2f}", fontsize=8.5, ha="center", va="center", rotation=rot,
                    color="#c0261c" if ln > 0.95 * edge else "#111",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
        if q["over"] > 0:
            ax.add_patch(Rectangle((q["x0"], W - C["seam_in"]), q["length"], q["strip_w"], facecolor="#9cc3e6",
                                   alpha=0.5, edgecolor="#2b5d8a", lw=1.0, hatch="///"))
        ax.text(q["x0"] + q["length"] / 2, -9, f"{q['name']}\n{q['length']:.1f} in long, {q['height']:.1f} in high"
                + (f"\nstrip {q['strip_w']:.1f} in wide, sewn on top" if q["over"] > 0 else ""),
                ha="center", va="top", fontsize=9.5)
        ax.axvline(q["x0"], color="#222", lw=0.8)
    # the strips, in the remaining cloth
    for q in lay["pieces"]:
        if q["strip_w"] <= 0:
            continue
        x, y = q["strip_at"]
        ax.add_patch(Rectangle((x, y), q["length"], q["strip_w"], facecolor="#9cc3e6", alpha=0.75, edgecolor="#2b5d8a", lw=0.8))
        ax.text(x + q["length"] / 2, y + q["strip_w"] / 2, f"{q['name'].replace('Middle band section', 'Mid').replace('Top cap piece', 'Cap')}: "
                f"{q['length']:.1f} x {q['strip_w']:.1f}", fontsize=7, ha="center", va="center")
    ax.axvline(lay["used_in"], color="#222", lw=1.2)
    ax.text(lay["used_in"] + lay["left_in"] / 2, -9, f"Remaining cloth\n{lay['left_in']:.1f} in long: the strips, cut lengthwise\n"
            f"{lay['spare_w_in']:.0f} in of its width spare", ha="center", va="top", fontsize=9.5)
    for t in range(0, int(L) + 1, 24):
        ax.plot([t, t], [W, W + 1.5], color="#222", lw=0.8)
        ax.text(t, W + 9.5, f"{t}", ha="center", fontsize=8)
    ax.text(-6, W / 2, f"{W:.0f} in", rotation=90, ha="right", va="center", fontsize=11)
    ax.set_title(title, fontsize=14, loc="left")
    ax.text(0, -34, "Solid black: cut-to-cloth edges of the triangles (the strut lines); dashed brown: fold lines over "
            "struts inside a piece, never cut; dashed outline: the cut line (1 in hem all round, the shingle lap on the "
            "downhill edges); red numbers: the long edges; blue hatch: the strip sewn on the uphill edge, "
            f"overlapping {C['seam_in']:.0f} in. Lengths in inches, at the grown size.", fontsize=9)
    ax.set_xlim(-14, L + 6); ax.set_ylim(-40, W + 16); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def report() -> str:
    f = facts(); d = f["design"]; b = f["bare"]
    lines = [f"The owner's cut: top 20 triangles in {len(PIECES)} pieces; the rest of the roll as strips.",
             f"Bare frame (edge 72.00 / {b['edge_short']:.2f}): pieces {b['used_in']:.1f} in of roll, "
             f"{b['left_in']:.1f} left; widest piece {max(q['height'] for q in b['pieces']):.1f} in.",
             f"Most thickness under it the roll allows: {f['max_in']} in. Cut for {f['design_in']:.0f} in "
             f"({C["layers"]} layers averaging {f["per_layer_in"]:.2f} in).",
             f"At {f['design_in']:.0f} in: edges {d['edge_long']:.2f} / {d['edge_short']:.2f} in (+{100 * (d['scale'] - 1):.1f}%); "
             f"pieces {d['used_in']:.1f} in, left {d['left_in']:.1f}; strips {d['strip_width_in']:.1f} in of width "
             f"({d['spare_w_in']:.1f} spare); longest strip {d['longest_in']:.1f} in."]
    for q in d["pieces"]:
        lines.append(f"  {q['name']:24s} {q['length']:6.1f} long x {q['height']:5.1f} high; strip {q['strip_w']:4.1f} in")
    lines.append(f"Cap slope {f['cap_slope_deg']:.0f} deg: take the slack out of the cap. Coat: {f['coat']['area_ft2']:.0f} sq ft, "
                 f"{f['coat']['per_coat_gal']:.1f} gal a coat, {f['coat']['coats']:.1f} coats from 5 gal.")
    for k, t, tot, ok in f["kinds"]:
        lines.append(f"  7 x {k:36s} {t:5.3f} in = {tot:5.2f} in  {'fits' if ok else 'too thick'}")
    return "\n".join(lines)


def validate_overfit() -> None:
    f = facts()
    assert f["bare"]["fits"] and f["design"]["fits"]
    assert not layout(round(f["max_in"] + C["step_in"], 2))["fits"], "max_layers_in stops at the first that fails"
    assert f["design_in"] >= 1.0, "the roll allows at least an inch of layers"
    for q in f["design"]["pieces"]:
        assert q["height"] <= J.C["roll_w_in"] + q["strip_w"] - C["seam_in"] + 1e-6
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
        f = facts()
        draw(f["design"], out / "owner-cut-overfit.png",
             f"The owner's cut, overfitted for {f['design_in']:.0f} in of layers under the jacket "
             f"(edges {f['design']['edge_long']:.2f} / {f['design']['edge_short']:.2f} in)")
        draw(f["design"], out / "owner-cut-overfit.svg", "The owner's cut, overfitted")
        draw(f["bare"], out / "owner-cut-bare-frame.png", "The same cut on the bare frame, for comparison (do not cut this one)")
        (out / "README.md").write_text("# The owner's jacket cut, overfitted\n\n```\n" + report() + "\n```\n\n"
                                       "Made by `py -3.12 -m dome_cover.jacket_overfit --draw`.\n", encoding="utf-8")
        print(out)


if __name__ == "__main__":
    main()
