"""Marking the jacket out on the cloth: lengths, not angles, and the tape checks that certify it.

The owner's question (2026-12-23): what is the most accurate way to lay the pieces of
:mod:`dome_cover.jacket_cut72` (the bare-frame cut, inside the 72 in roll) out on the cloth, should
angles be used instead of a tape, and how is the layout checked before it is cut, when the tape
does not seem to line up on a cloth that may be warped or stretched from being wet.

The answer, computed here from the cut itself so the film (``two_v_demo.lesson_mark_out``) and the
sheets read the same numbers:

* **Lengths, not angles.** A one-degree error off a long edge moves its far end
  :func:`degree_error_in` inches; two lengths swung from two known points have no error that grows
  with distance. Every triangle is fixed by its three edges.
* **Centre first.** Each piece is marked from its middle triangle's outside edge outwards
  (:func:`steps`): the two points of that edge from the sheet's coordinates, every other corner where
  two arcs cross. Two arcs cross twice; the other crossing is the mirror of the corner
  (:func:`wrong_crossing`), and a check diagonal catches it.
* **Check, then cut.** The check diagonals (:func:`dome_cover.jacket.checks`) are tape lengths
  across the piece, hub to hub. They catch a corner taken from the wrong crossing, cloth that crept
  between marks, and small errors in several struts adding up.

Run ``py -3.12 -m dome_cover.marking`` for the numbers. The film reads :func:`facts`.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from . import jacket as J
from . import jacket_cut72 as K

OWNER, STANDARD, ESTIMATE, ASSUMPTION = "owner", "standard", "estimate", "assumption"

#: (name, value, unit, source, why). What the marking method takes as given.
CONSTANTS = (
    ("good_in", 1 / 8, "in", ASSUMPTION, "A strut or check within this of the sheet is good: ours, a tape's smallest easy mark."),
    ("ok_in", 1 / 4, "in", ASSUMPTION, "Within this is acceptable: ours, a quarter of the 1 in hem that takes it up."),
    ("degree", 1.0, "deg", STANDARD, "One degree: about as close as a protractor reads on cloth."),
)
C = {k: v for k, v, *_ in CONSTANTS}


def degree_error_in(length: float | None = None, deg: float | None = None) -> float:
    """How far the far end of a line ``length`` long moves when it is laid off ``deg`` degrees."""
    length = K.C["edge_in"] if length is None else length
    deg = C["degree"] if deg is None else deg
    return 2 * length * math.sin(math.radians(deg) / 2)


def _by_name(name: str) -> dict:
    return next(q for q in K.layout()["pieces"] if q["name"] == name)


def _hub_index(net, p) -> int:
    return int(np.argmin([np.linalg.norm(np.asarray(h) - np.asarray(p)) for h in net]))


def triangles(q: dict) -> list[tuple[int, int, int]]:
    """A piece's triangles as hub indices (H1 = 0) round its outline."""
    net = q["geo"]["net"]
    return [tuple(_hub_index(net, p) for p in t["P"]) for t in q["geo"]["tris"]]


def steps(q: dict) -> dict:
    """The marking order for a piece, centre first: the middle triangle (the one with the most folds)
    gives the first edge, its outside edge; then each triangle that shares an edge with what is
    marked gives one more corner, where two arcs cross: (corner, [(from hub, radius), (from hub,
    radius)]). Returns {"first": (i, j), "then": [...]}."""
    net = [np.asarray(p, float) for p in q["geo"]["net"]]
    n = len(net)
    tris = triangles(q)
    outside = {tuple(sorted((i, (i + 1) % n))) for i in range(n)}
    folds = lambda t: sum(tuple(sorted(e)) not in outside for e in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2])))
    t0 = max(tris, key=folds)
    edge = max((tuple(sorted(e)) for e in ((t0[0], t0[1]), (t0[1], t0[2]), (t0[0], t0[2])) if tuple(sorted(e)) in outside),
               key=lambda e: np.linalg.norm(net[e[0]] - net[e[1]]))
    known, then, left = set(edge), [], list(tris)
    while left:
        t = next(t for t in left if len(known & set(t)) == 2)
        left.remove(t)
        k = next(v for v in t if v not in known)
        a, b = sorted(v for v in t if v != k)
        then.append((k, [(a, float(np.linalg.norm(net[k] - net[a]))), (b, float(np.linalg.norm(net[k] - net[b])))]))
        known.add(k)
    return {"first": edge, "then": then}


def wrong_crossing(q: dict, k: int, a: int, b: int) -> np.ndarray:
    """The other place the two arcs for corner ``k`` (from hubs a and b) cross: its mirror in line ab."""
    net = [np.asarray(p, float) for p in q["geo"]["net"]]
    A, B, P = net[a], net[b], net[k]
    u = (B - A) / np.linalg.norm(B - A)
    foot = A + u * ((P - A) @ u)
    return 2 * foot - P


def sagitta(q: dict, i: int, j: int, k: int) -> float:
    """How far hub k stands off the straight line from hub i to hub j."""
    net = [np.asarray(p, float) for p in q["geo"]["net"]]
    A, B, P = net[i], net[j], net[k]
    d = B - A
    return float(abs(d[0] * (P - A)[1] - d[1] * (P - A)[0]) / np.linalg.norm(d))


def _piece_facts(q: dict) -> dict:
    g = q["geo"]
    net = [np.asarray(p, float) for p in g["net"]]
    n = len(net)
    ch = J.checks(net, g["folds"])
    st = steps(q)
    # the first corner taken from arcs that a check runs to: what its wrong crossing does to that check
    k, ((a, _), (b, _)) = next((k_, arcs) for k_, arcs in st["then"] if any(k_ in (i, j) for i, j, _ in ch))
    w = wrong_crossing(q, k, a, b)
    wrong = []
    for i, j, L in ch:
        if k in (i, j):
            other = net[j if i == k else i]
            wrong.append((i, j, L, float(np.linalg.norm(w - other))))
    # a check whose path runs past one hub on the outline: how far that hub stands off its line
    bends = [(i, j, (i + 1) % n, sagitta(q, i, j, (i + 1) % n)) for i, j, _ in ch if (j - i) % n == 2] + \
            [(i, j, (j + 1) % n, sagitta(q, i, j, (j + 1) % n)) for i, j, _ in ch if (i - j) % n == 2]
    return {"name": q["name"], "section": q["section"], "count": q["count"], "lap": q["lap"], "short": q["short_lap"],
            "length": q["length"], "height": q["height"], "margin": q["margin_x"],
            "net": [p.tolist() for p in net], "cut": [np.asarray(p, float).tolist() for p in g["cut"]],
            "folds": [[np.asarray(a_, float).tolist(), np.asarray(b_, float).tolist()] for a_, b_ in g["folds"]],
            "tab": list(g["tab"]), "sec_x0": q["sec_x0"], "sec_len": q["sec_len"],
            "checks": ch, "steps": st, "wrong": wrong, "wrong_at": w.tolist(), "bends": bends,
            "alt": [t["alt"] for t in g["tris"]], "angles": [t["angles"] for t in g["tris"]]}


@lru_cache(maxsize=1)
def facts() -> dict:
    lay = K.layout()
    mid, cap_a, cap_b = (_piece_facts(_by_name(n)) for n in ("Middle band section 1", "Top cap piece A", "Top cap piece B"))
    long_, short = lay["edge_long"], lay["edge_short"]
    sec = [(q["name"], q["sec_x0"], q["sec_len"], q["length"], q["count"], q["section"]) for q in lay["pieces"]]
    return {"long": long_, "short": short, "deg_in": degree_error_in(long_), "roll_w": K.C["roll_w_in"],
            "roll_l": J.C["roll_l_in"], "margin": lay["margin_in"], "used": lay["used_in"], "lap": K.C["lap_in"],
            "hem": J.C["hem_in"], "mid": mid, "cap_a": cap_a, "cap_b": cap_b, "sections": sec,
            "pieces": [{"name": q["name"], "section": q["section"], "x0": q["sec_x0"],
                        "cut": [np.asarray(p, float).tolist() for p in q["geo"]["cut"]],
                        "net": [np.asarray(p, float).tolist() for p in q["geo"]["net"]]} for q in lay["pieces"]],
            "n_mid": sum(q["section"] == "middle" for q in lay["pieces"])}


def token_values() -> dict[str, str]:
    """``mk.*``: the marking method's numbers, as the film and the book print them."""
    f = facts()
    m, a, b = f["mid"], f["cap_a"], f["cap_b"]
    mch = sorted(m["checks"], key=lambda c: c[2])
    ach = sorted(a["checks"], key=lambda c: c[2])
    span = mch[-1]                                    # the bottom corners: the check past the middle hub
    bend = next(r for r in m["bends"] if (r[0], r[1]) == (span[0], span[1]))
    w = max(m["wrong"], key=lambda r: abs(r[3] - r[2]))
    val = {
        "long": f"{f['long']:.2f}", "short": f"{f['short']:.2f}", "long_t": J.tape(f["long"]), "short_t": J.tape(f["short"]),
        "deg": f"{f['deg_in']:.2f}", "deg_t": J.tape(f["deg_in"]),
        "roll_w": f"{f['roll_w']:.0f}", "roll_l": f"{f['roll_l']:.0f}", "roll_yd": f"{f['roll_l'] / 36:.0f}",
        "margin": f"{f['margin']:.2f}", "margin_t": J.tape(f["margin"]), "used": f"{f['used']:.0f}",
        "pieces": str(len(f["sections"])), "n_mid": str(f["n_mid"]),
        "mid_len": f"{m['length']:.2f}", "mid_h": f"{m['height']:.2f}",
        "mid_diag": f"{mch[0][2]:.2f}", "mid_diag_t": J.tape(mch[0][2]),
        "mid_span": f"{mch[-1][2]:.2f}", "mid_span_t": J.tape(mch[-1][2]),
        "mid_twice": f"{2 * f['short']:.2f}", "bend": f"{bend[3]:.1f}", "bend_t": J.tape(bend[3]),
        "wrong": f"{w[3]:.1f}", "wrong_t": J.tape(w[3]), "wrong_right": f"{w[2]:.2f}",
        "cap_diag": f"{ach[0][2]:.2f}", "cap_diag_t": J.tape(ach[0][2]),
        "cap_span": f"{ach[-1][2]:.2f}", "cap_span_t": J.tape(ach[-1][2]),
        "capb_diag": f"{b['checks'][0][2]:.2f}", "capb_diag_t": J.tape(b["checks"][0][2]),
        "cap_lap": f"{a['lap']:g}", "lap": f"{f['lap']:g}", "hem": f"{f['hem']:g}",
        "tab_low": f"{f['hem'] + f['lap']:g}", "cap_tab_low": f"{f['hem'] + a['lap']:g}",
        "alt_narrow": f"{min(m['alt']):.2f}", "alt_eq": f"{max(m['alt']):.2f}",
        "ang_apex": f"{max(m['angles'][0]):.1f}", "ang_base": f"{min(m['angles'][0]):.1f}",
        "good": J.tape(C["good_in"]), "ok": J.tape(C["ok_in"]),
    }
    return {f"mk.{k}": v for k, v in val.items()}


def validate_marking() -> None:
    f = facts()
    t = {k.split(".", 1)[1]: v for k, v in token_values().items()}
    assert abs(f["deg_in"] - f["long"] * math.radians(1)) < 1e-3
    for p in (f["mid"], f["cap_a"], f["cap_b"]):
        st = p["steps"]
        assert len(st["then"]) == len(p["net"]) - 2, p["name"]          # every corner but the first two, from arcs
        marked = set(st["first"]) | {k for k, _ in st["then"]}
        assert marked == set(range(len(p["net"]))), p["name"]
        for k, arcs in st["then"]:
            for h, r in arcs:
                assert any(abs(r - L) < 1e-6 for L in (f["long"], f["short"])), (p["name"], k, h, r)
    assert float(t["mid_span"]) < float(t["mid_twice"]), "the middle ring's bottom edge is not one straight line"
    assert 1.0 < float(t["bend"]) < 12.0, t["bend"]
    assert abs(float(t["wrong"]) - float(t["wrong_right"])) > 1.0, "a corner from the wrong crossing shows in a check"
    assert f["cap_a"]["short"] and float(t["cap_lap"]) < float(t["lap"])
    assert abs(f["used"] - f["roll_l"]) < 1e-6, "the margins share out the whole roll"
    print(f"marking OK: 1 deg = {t['deg']} in at {t['long']}; middle checks {t['mid_diag']} / {t['mid_span']}; "
          f"cap {t['cap_diag']} / {t['cap_span']}; wrong crossing reads {t['wrong']}")


def report() -> str:
    t = {k.split(".", 1)[1]: v for k, v in token_values().items()}
    return "\n".join(f"  mk.{k:13s} {v}" for k, v in t.items())


if __name__ == "__main__":
    validate_marking()
    print(report())
