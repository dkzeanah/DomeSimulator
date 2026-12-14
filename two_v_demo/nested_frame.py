"""Skinny first, beefy later: what nesting heavier wedges inside a light wedge frame does.

The owner's thought experiment (2026-11-28). Frame the solver's 2V dome -- six-foot long
member, forty panels, 120 members -- with **sixteenth**-log wedges, light enough for one
person to carry a whole triangle. Later, to "spruce it up", nest **eighth**-log wedges inside
each triangle, against the first frame, and repeat a couple more times. Does the skinny
first frame become the weak link that makes everything added after it pointless?

What this module computes, all from the solver's own dome:

* **The wedge sections.** A raw log sector is narrow at its point, so it is weak *sideways*
  -- in the plane of its panel -- and stiff *radially*. Exact areas and second moments of the
  sector, for any split.
* **What each member can carry alone.** Euler buckling in each direction (pin-ended, the
  member's own length) and crushing along the grain, with green-pine values borrowed from
  :mod:`two_v_demo.sky_web`.
* **What the dome asks of its members.** A 3-D frame analysis of the 26 hubs and 65 edges
  (two wedges side by side at every seam, one at the base), standing on its base ring under
  its own weight, its skin and a declared snow load -- and hanging in the air, lifted from the
  apex alone or from a five-leg bridle on the ring below it, the way the owner means to lift
  it to put the foundation in last.
* **The three ways an inner frame can be attached**, because they give three different
  answers: laid in loose, fastened along the sides only, or bearing at the corners.
* **A second dome inside the first**, a declared depth in, tied at the hubs: why depth is
  what makes a layered dome stiff.

It is a model, said plainly on screen: members are prismatic sectors with no knots, checks
or taper; corners are treated as rigid; two wedges at a seam act together; green wood
values are low-end estimates; connections (bolts, screws, pinwheel butts) are *not* checked
here, because there is no tested joint in this repository to check them against.

    py -3.12 -m two_v_demo.nested_frame
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

IN = 0.0254
LBF = 4.448222
PSF = 47.880259          # N/m^2 in one pound per square foot

#: Splits the thought experiment uses: the skinny first frame, the beefier nest, the
#: dome as it is built today, and a quarter-log for a third layer.
SIXTEENTH, EIGHTH, QUARTER = 16, 8, 4


def _borrowed():
    """Values other modules already declared, re-exported with where they came from."""
    from . import house_economics as he
    from . import sky_web as sw
    from . import triangle_fill as tf
    return (
        ("log_in", tf.LOG_IN, "in", "borrowed",
         "The book's reference log diameter (triangle_fill.LOG_IN); the owner's trees vary."),
        ("green_e_gpa", sw.C["green_e_gpa"], "GPa", "borrowed",
         "Stiffness of green pine, low end (sky_web)."),
        ("green_crush_mpa", sw.C["green_crush_mpa"], "MPa", "borrowed",
         "Crushing strength of green pine along the grain (sky_web)."),
        ("green_mor_mpa", sw.C["green_mor_mpa"], "MPa", "borrowed",
         "Bending strength of green pine, low end (sky_web)."),
        ("green_lb_ft3", he.value("green_pine_lb_per_ft3"), "lb/ft3", "borrowed",
         "Weight of green pine (house_economics)."),
    )


DECLARED = (
    ("shell_psf", 2.0, "lb per sq ft of shell", "estimate",
     "12 oz duck cloth with its silicone, the 40 foam panels and quilted liners, together."),
    ("snow_psf", 20.0, "lb per sq ft of floor", "assumption",
     "A moderate ground snow load; use your county's design value, which may be far higher."),
    ("shear_ratio", 1 / 16, "of E", "estimate", "Wood's shear modulus as a share of its stiffness."),
    ("hook_above_m", 2.0, "m above the apex", "assumption", "Where the lifting hook hangs, for the bridle."),
    ("layer_depth_in", 12.0, "in", "assumption", "How far in a second dome sits: one log diameter."),
    ("concrete_in", 2.0, "in", "assumption", "A thin concrete layer cast in dams on the frame, the owner's later idea."),
    ("concrete_pcf", 145.0, "lb/ft3", "estimate", "Normal-weight concrete with its mesh."),
)


@lru_cache(maxsize=1)
def constants() -> tuple:
    return _borrowed() + DECLARED


def C(name: str) -> float:
    return {n: v for n, v, *_ in constants()}[name]


# ----------------------------------------------------------------------
# The wedge's cross-section
# ----------------------------------------------------------------------

@lru_cache(maxsize=None)
def section(splits: int, log_in: float | None = None, arcs: int = 96) -> dict:
    """A raw log sector, point at the origin, opening toward +z (out of the dome).

    ``y`` runs across the member in its panel's plane, ``z`` out of the dome. Exact polygon
    integrals of the sector (the arc sampled ``arcs`` times), in inches.
    ``i_side`` resists bending *sideways in the panel* (about z); ``i_radial`` resists bending
    in and out of the dome (about y, through the centroid).
    """
    r = (C("log_in") if log_in is None else log_in) / 2
    half = math.pi / splits
    angles = np.linspace(half, -half, arcs + 1)       # counter-clockwise in (y, z)
    pts = np.vstack([[0.0, 0.0], np.column_stack([r * np.sin(angles), r * np.cos(angles)])])
    y, z = pts[:, 0], pts[:, 1]
    y1, z1 = np.roll(y, -1), np.roll(z, -1)
    cross = y * z1 - y1 * z
    area = cross.sum() / 2
    zc = ((z + z1) * cross).sum() / (6 * area)
    iyy = ((y * y + y * y1 + y1 * y1) * cross).sum() / 12        # integral of y^2
    izz = ((z * z + z * z1 + z1 * z1) * cross).sum() / 12        # integral of z^2
    i_side, i_radial = iyy, izz - area * zc * zc
    chord = 2 * r * math.sin(half)
    return {"splits": splits, "log_in": 2 * r, "area_in2": area, "centroid_in": zc,
            "i_side_in4": i_side, "i_radial_in4": i_radial, "chord_in": chord,
            "depth_in": r, "c_side_in": chord / 2, "c_radial_in": max(zc, r - zc),
            "face_deg": 360 / splits / 2}


def sector_outline(splits: int, log_in: float | None = None, arcs: int = 24) -> list[tuple[float, float]]:
    """The sector's outline in inches as (y across, z out): point first, then the bark arc."""
    r = (C("log_in") if log_in is None else log_in) / 2
    half = math.pi / splits
    return [(0.0, 0.0)] + [(r * math.sin(a), r * math.cos(a)) for a in np.linspace(half, -half, arcs + 1)]


def _length_in() -> float:
    """The longest member's axis length, from the solver (the A member)."""
    import seed_model as seed
    g = seed.seed_geometry(seed.SEED_LONG_EDGE_IN, C("log_in"))
    return max(m.axis_length_in for m in g.members)


def euler_kn(i_in4: float, length_in: float) -> float:
    e_psi = C("green_e_gpa") * 1e9 / 6894.757
    return math.pi ** 2 * e_psi * i_in4 / length_in ** 2 * LBF / 1000


def crush_kn(area_in2: float) -> float:
    return C("green_crush_mpa") * 1e6 * area_in2 * IN * IN / 1000


@lru_cache(maxsize=None)
def member(splits: int) -> dict:
    """One wedge alone at the dome's longest member length: weight and what it can carry."""
    s = section(splits)
    length = _length_in()
    weight = s["area_in2"] * length / 1728 * C("green_lb_ft3")
    side, radial, crush = euler_kn(s["i_side_in4"], length), euler_kn(s["i_radial_in4"], length), crush_kn(s["area_in2"])
    return {**s, "length_in": length, "weight_lb": weight, "triangle_lb": 3 * weight,
            "buckle_side_kn": side, "buckle_radial_kn": radial, "crush_kn": crush,
            "capacity_kn": min(side, radial, crush)}


def pair_side_i(outer: int, inner: int, composite: bool) -> float:
    """Sideways second moment of two wedges lying side by side in a panel.

    Fastened so they cannot slide on each other (glued, or bolted close), they bend as one
    section about their shared centroid -- the upper bound. Merely touching, each bends on
    its own and the two moments only add -- the lower bound. A real bolted pair is between.
    """
    a, b = section(outer), section(inner)
    if not composite:
        return a["i_side_in4"] + b["i_side_in4"]
    gap = a["c_side_in"] + b["c_side_in"]           # centroid to centroid, across the panel
    da = gap * b["area_in2"] / (a["area_in2"] + b["area_in2"])
    db = gap - da
    return a["i_side_in4"] + b["i_side_in4"] + a["area_in2"] * da ** 2 + b["area_in2"] * db ** 2


# ----------------------------------------------------------------------
# The dome as a frame
# ----------------------------------------------------------------------

@lru_cache(maxsize=1)
def dome(open_faces: tuple = ()) -> tuple[np.ndarray, np.ndarray, list, list]:
    """The solver's hubs (metres, floor centre at the origin), faces, edges and wedges per edge.

    ``open_faces`` (face indices) are left out with their wedges: a door. An edge one of them
    shared keeps the other panel's wedge; an edge only they had is gone.
    """
    from . import irori
    v, faces = irori.dome()
    if open_faces:
        faces = np.array([f for i, f in enumerate(faces) if i not in set(open_faces)], dtype=int)
    count: dict[tuple, int] = {}
    for f in faces:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            key = (min(a, b), max(a, b))
            count[key] = count.get(key, 0) + 1
    edges = sorted(count)
    return v, faces, edges, [count[e] for e in edges]


def _edge_section(splits: int, wedges: int) -> dict:
    """An edge's section: one wedge at the base, two side by side (bolted) at a seam."""
    s = section(splits)
    a = s["area_in2"] * wedges * IN ** 2
    if wedges == 1:
        i_side = s["i_side_in4"]
    else:
        i_side = pair_side_i(splits, splits, composite=True)
    i_rad = s["i_radial_in4"] * wedges
    return {"A": a, "Iz": i_side * IN ** 4, "Iy": i_rad * IN ** 4,
            "J": a ** 4 / (40 * (i_side + i_rad) * IN ** 4)}


def _frame_k(xa, xb, sec, e, g, up):
    """12x12 global stiffness of a 3-D frame member and its transform."""
    d = xb - xa
    length = float(np.linalg.norm(d))
    ex = d / length
    ez = up - np.dot(up, ex) * ex
    ez /= np.linalg.norm(ez)
    ey = np.cross(ez, ex)
    a, iy, iz, j = sec["A"], sec["Iy"], sec["Iz"], sec["J"]
    k = np.zeros((12, 12))
    L = length
    ea, gj = e * a / L, g * j / L
    k[0, 0] = k[6, 6] = ea; k[0, 6] = k[6, 0] = -ea
    k[3, 3] = k[9, 9] = gj; k[3, 9] = k[9, 3] = -gj
    for (iv, ith, ii, sgn) in ((1, 5, iz, 1), (2, 4, iy, -1)):
        c1, c2, c3, c4 = 12 * e * ii / L ** 3, 6 * e * ii / L ** 2, 4 * e * ii / L, 2 * e * ii / L
        ia, ta, ib, tb = iv, ith, iv + 6, ith + 6
        k[ia, ia] = k[ib, ib] = c1; k[ia, ib] = k[ib, ia] = -c1
        k[ta, ta] = k[tb, tb] = c3; k[ta, tb] = k[tb, ta] = c4
        for (x, y_, val) in ((ia, ta, sgn * c2), (ia, tb, sgn * c2), (ib, ta, -sgn * c2), (ib, tb, -sgn * c2)):
            k[x, y_] = k[y_, x] = val
    r = np.vstack([ex, ey, ez])
    t = np.kron(np.eye(4), r)
    return t.T @ k @ t, t, k, length


def _nodal_loads(splits: int, case: str, open_faces: tuple = ()) -> tuple[np.ndarray, dict]:
    """Gravity on every hub: wedges (half to each end), shell per panel, snow on plan."""
    v, faces, edges, wedges = dome(open_faces)
    f = np.zeros((len(v), 3))
    s = section(splits)
    wood = shell = snow = 0.0
    density = C("green_lb_ft3") * LBF / (0.3048 ** 3)       # N per m^3
    for (a, b), n in zip(edges, wedges):
        w = s["area_in2"] * IN ** 2 * n * np.linalg.norm(v[a] - v[b]) * density
        f[a, 2] -= w / 2; f[b, 2] -= w / 2
        wood += w
    for tri in faces:
        p = v[tri]
        cross = np.cross(p[1] - p[0], p[2] - p[0])
        area, plan = np.linalg.norm(cross) / 2, abs(cross[2]) / 2
        psf = C("shell_psf") + (C("concrete_in") / 12 * C("concrete_pcf") if case == "concrete" else 0.0)
        load = area * psf * PSF
        if case in ("standing", "concrete", "anchored"):
            load_snow = plan * C("snow_psf") * PSF
        else:
            load_snow = 0.0
        for i in tri:
            f[i, 2] -= (load + load_snow) / 3
        shell += load; snow += load_snow
    return f, {"wood_n": wood, "shell_n": shell, "snow_n": snow, "total_n": wood + shell + snow}


@lru_cache(maxsize=None)
def solve(splits: int, case: str, open_faces: tuple = ()) -> dict:
    """Frame analysis of the solver's dome built of ``splits`` wedges.

    ``case``: ``standing`` (resting on the ten base hubs, snow on), ``concrete`` (the same,
    with a concrete layer on the shell), ``apex`` (hung by one
    cable from the apex hub), ``bridle`` (hung from a hook by five cables to the five
    hubs of the ring below the apex) or ``anchored`` (standing, snow on, its base hubs held
    in every direction by a foundation ring). ``open_faces`` leaves panels out (a door). A hung dome is held against spinning and swinging by
    feather-light springs, whose reactions are checked to be negligible.
    """
    v, faces, edges, wedges = dome(open_faces)
    n = len(v)
    e = C("green_e_gpa") * 1e9
    g = e * C("shear_ratio")
    loads, totals = _nodal_loads(splits, case, open_faces)
    centre = np.array([0.0, 0.0, 0.0])
    ndof = 6 * (n + 1)                       # one extra node: the hook
    hook = n
    K = np.zeros((ndof, ndof))
    members = []
    for (a, b), w in zip(edges, wedges):
        sec = _edge_section(splits, w)
        mid = (v[a] + v[b]) / 2
        up = mid - centre
        up /= np.linalg.norm(up)
        kg, t, kl, length = _frame_k(v[a], v[b], sec, e, g, up)
        dofs = list(range(6 * a, 6 * a + 6)) + list(range(6 * b, 6 * b + 6))
        K[np.ix_(dofs, dofs)] += kg
        members.append((a, b, w, sec, t, kl, dofs, length))
    apex = int(np.argmax(v[:, 2]))
    top = v[apex, 2]
    heights = sorted(set(np.round(v[:, 2], 4)))
    ring = [i for i in range(n) if abs(v[i, 2] - heights[-2]) < 1e-3]
    hook_at = v[apex] + [0, 0, C("hook_above_m")]
    cables = []
    if case in ("apex", "bridle"):
        steel = 100e9 * 50e-6                # EA of a 3/8 in wire rope, about 5 MN
        legs = [apex] if case == "apex" else ring
        for i in legs:
            d = hook_at - v[i]
            L = float(np.linalg.norm(d))
            u = d / L
            kk = steel / L * np.outer(u, u)
            ia, ib = list(range(6 * i, 6 * i + 3)), list(range(6 * hook, 6 * hook + 3))
            K[np.ix_(ia, ia)] += kk; K[np.ix_(ib, ib)] += kk
            K[np.ix_(ia, ib)] -= kk; K[np.ix_(ib, ia)] -= kk
            cables.append((i, u, steel / L, L))
    F = np.zeros(ndof)
    F[:6 * n].reshape(n, 6)[:, :3] += loads
    fixed = set()
    if case in ("standing", "concrete"):
        # Resting on its base hubs, held down but free to spread: nothing outside the
        # dome takes its outward thrust, so the base ring has to.
        for i in range(n):
            if abs(v[i, 2]) < 1e-6:
                fixed.add(6 * i + 2)
    if case == "anchored":
        for i in range(n):
            if abs(v[i, 2]) < 1e-6:
                fixed |= {6 * i, 6 * i + 1, 6 * i + 2}
    fixed |= set(range(6 * hook, 6 * hook + 6))
    # Feather springs: hold the dome against sliding, swinging and spinning; they carry
    # almost nothing, and the selftest checks that they do not.
    feather = 1e-7 * e * _edge_section(splits, 2)["A"] / 1.7
    springs = np.zeros(ndof)
    springs[[6 * i + k for i in range(n) for k in range(6)]] = feather
    K[np.diag_indices(ndof)] += springs
    free = [i for i in range(ndof) if i not in fixed]
    u = np.zeros(ndof)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    out = []
    for a, b, w, sec, t, kl, dofs, length in members:
        fl = kl @ (t @ u[dofs])
        axial = -fl[0]                      # + tension
        moment = max(abs(fl[4]), abs(fl[10])), max(abs(fl[5]), abs(fl[11]))
        out.append({"a": a, "b": b, "wedges": w, "length_m": length, "axial_n": axial,
                    "m_radial_nm": moment[0], "m_side_nm": moment[1],
                    "z_m": float((v[a, 2] + v[b, 2]) / 2)})
    spring_n = float(np.abs(springs * u).reshape(-1, 6)[:, :3].sum())
    cable_n = [k * float(np.dot(u[6 * i:6 * i + 3] - u[6 * hook:6 * hook + 3], -uu)) for i, uu, k, _L in cables]
    cable_up_n = sum(t * uu[2] for t, (_i, uu, _k, _L) in zip(cable_n, cables))
    cable_deg = [math.degrees(math.asin(uu[2])) for _i, uu, _k, _L in cables]
    return {"case": case, "splits": splits, "members": out, **totals,
            "spring_n": spring_n, "cable_n": cable_n, "cable_up_n": cable_up_n, "cable_deg": cable_deg,
            "apex": apex, "ring": ring,
            "max_drop_mm": float((u[2::6][:n].max() - u[2::6][:n].min()) * 1000)}


def demand(splits: int, case: str, open_faces: tuple = ()) -> dict:
    """The hardest-working members of one case, per wedge, in kN."""
    r = solve(splits, case, tuple(sorted(open_faces)))
    ms = r["members"]
    comp = min(ms, key=lambda m: m["axial_n"] / m["wedges"])
    tens = max(ms, key=lambda m: m["axial_n"] / m["wedges"])
    s = section(splits)
    stress = []
    for m in ms:
        sec = _edge_section(splits, m["wedges"])
        sig_axial = abs(m["axial_n"]) / sec["A"]
        sig_bend = (m["m_radial_nm"] * s["c_radial_in"] * IN / sec["Iy"]
                    + m["m_side_nm"] * s["c_side_in"] * IN / sec["Iz"])
        stress.append((sig_axial, sig_bend))
    axial_share = sum(a for a, _b in stress) / sum(a + b for a, b in stress)
    # The worst fibre anywhere, against bending strength (it counts the axial part too,
    # which is conservative for a member in tension and right for one in compression).
    worst = max(a + b for a, b in stress) / 1e6
    base = [m for m in ms if m["z_m"] < 1e-6]
    return {"case": case, "splits": splits,
            "max_comp_kn": -comp["axial_n"] / comp["wedges"] / 1000,
            "max_tens_kn": tens["axial_n"] / tens["wedges"] / 1000,
            "comp_z_m": comp["z_m"], "tens_z_m": tens["z_m"],
            "base_ring_kn": (sum(m["axial_n"] for m in base) / len(base) / 1000) if base else 0.0,
            "axial_share": axial_share, "total_kn": r["total_n"] / 1000,
            "worst_mpa": worst, "stress_margin": C("green_mor_mpa") / worst,
            "tension_z_max_m": max((m["z_m"] for m in ms if m["axial_n"] > 0), default=0.0),
            "wood_kn": r["wood_n"] / 1000, "spring_share": r["spring_n"] / r["total_n"],
            "cable_kn": [c / 1000 for c in r["cable_n"]], "cable_deg": r["cable_deg"], "move_mm": r["max_drop_mm"],
            "tension_members": sum(1 for m in ms if m["axial_n"] > 0), "member_count": len(ms)}


# ----------------------------------------------------------------------
# Nesting: three ways to attach a second frame inside the first
# ----------------------------------------------------------------------

def nest(outer: int = SIXTEENTH, inner: int = EIGHTH) -> dict:
    """One outer wedge with one inner wedge laid against it, in each attachment.

    ``loose``: laid in, not fastened -- adds weight, the outer member works alone.
    ``sides``: fastened along the length, stopping short of the corners -- the pair bends
    as one (between the two bounds of :func:`pair_side_i`), but every newton still enters
    and leaves through the *outer* member's ends, so its end grain at the corner caps it.
    ``corners``: the inner member reaches the corners and bears there too -- the two share
    the load by stiffness and the pair carries roughly the sum.
    """
    a, b = member(outer), member(inner)
    L = a["length_in"]
    side_lo = euler_kn(pair_side_i(outer, inner, composite=False), L)
    side_hi = euler_kn(pair_side_i(outer, inner, composite=True), L)
    radial = euler_kn(a["i_radial_in4"] + b["i_radial_in4"], L)
    share_outer = a["area_in2"] / (a["area_in2"] + b["area_in2"])
    loose = a["capacity_kn"]
    sides_lo = min(side_lo, radial, a["crush_kn"])
    sides_hi = min(side_hi, radial, a["crush_kn"])
    # Corners: both members carry axial load in proportion to their areas; the pair fails
    # when the first of them reaches its own limit (each braced sideways by the other).
    braced_a = min(a["crush_kn"], a["buckle_radial_kn"])
    braced_b = min(b["crush_kn"], b["buckle_radial_kn"])
    corners = min(braced_a / share_outer, braced_b / (1 - share_outer), side_hi, radial)
    return {"outer": outer, "inner": inner, "alone_kn": loose,
            "loose_kn": loose, "sides_lo_kn": sides_lo, "sides_hi_kn": sides_hi,
            "corners_kn": corners, "end_cap_kn": a["crush_kn"], "share_outer": share_outer,
            "weight_lb": a["weight_lb"] + b["weight_lb"], "face_mismatch_deg": abs(a["face_deg"] - b["face_deg"])}


def layered(depth_in: float | None = None) -> dict:
    """A second dome a declared depth inside the first, tied to it at every hub.

    Two layers of area A a depth h apart bend like the flanges of a beam: their second
    moment about the middle is A h^2 / 2, where each layer alone has only its own section.
    The inner dome is the same 2V scaled by (R - h)/R, so the solver gives its cut list.
    """
    import seed_model as seed
    h = C("layer_depth_in") if depth_in is None else depth_in
    outer = seed.seed_geometry(seed.SEED_LONG_EDGE_IN, C("log_in"))
    scale = (outer.radius_in - h) / outer.radius_in
    inner = seed.seed_geometry(seed.SEED_LONG_EDGE_IN * scale, C("log_in"))
    s = section(SIXTEENTH)
    two_layers = 2 * s["area_in2"] * (h / 2) ** 2
    return {"depth_in": h, "scale": scale, "inner_long_in": inner.long_edge_in,
            "inner_short_in": inner.short_edge_in, "inner_radius_in": inner.radius_in,
            "inner_floor_sqft": inner.floor_circle_sqft, "outer_floor_sqft": outer.floor_circle_sqft,
            "one_layer_in4": s["i_radial_in4"], "two_layer_in4": two_layers,
            "gain": two_layers / s["i_radial_in4"]}


# ----------------------------------------------------------------------
# Everything the film says
# ----------------------------------------------------------------------

@lru_cache(maxsize=1)
def facts() -> dict:
    m16, m8, m4 = member(SIXTEENTH), member(EIGHTH), member(QUARTER)
    stand16, stand8 = demand(SIXTEENTH, "standing"), demand(EIGHTH, "standing")
    apex8, bridle8 = demand(EIGHTH, "apex"), demand(EIGHTH, "bridle")
    apex16 = demand(SIXTEENTH, "apex")
    conc16, conc8 = demand(SIXTEENTH, "concrete"), demand(EIGHTH, "concrete")
    n = nest(SIXTEENTH, EIGHTH)
    same = nest(SIXTEENTH, SIXTEENTH)
    lay = layered()
    _v, faces, edges, wedges = dome()
    return {
        "m16": m16, "m8": m8, "m4": m4, "stand16": stand16, "stand8": stand8,
        "apex8": apex8, "bridle8": bridle8, "apex16": apex16, "conc16": conc16, "conc8": conc8, "nest": n, "same": same, "layer": lay,
        "edges": len(edges), "seams": sum(1 for w in wedges if w == 2), "panels": len(faces),
        "wedges": sum(wedges),
        "margin16": m16["capacity_kn"] / stand16["max_comp_kn"],
        "margin8": m8["capacity_kn"] / stand8["max_comp_kn"],
        "conc_margin16": m16["capacity_kn"] / conc16["max_comp_kn"],
        "conc_margin_nest": n["corners_kn"] / conc16["max_comp_kn"],
        "conc_margin_sides": n["sides_hi_kn"] / conc16["max_comp_kn"],
        "concrete_lb": (conc16["total_kn"] - stand16["total_kn"]) * 1000 / LBF,
        "frame16_lb": stand16["wood_kn"] * 1000 / LBF, "frame8_lb": stand8["wood_kn"] * 1000 / LBF,
        "hung8_lb": apex8["total_kn"] * 1000 / LBF, "hung16_lb": apex16["total_kn"] * 1000 / LBF,
        "side_ratio": m8["i_side_in4"] / m16["i_side_in4"],
        "weight_ratio": m8["weight_lb"] / m16["weight_lb"],
        "lift_ratio": apex8["max_tens_kn"] / bridle8["max_tens_kn"],
    }


def validate_nested_frame() -> None:
    # The sector integrals against their closed forms.
    for n in (4, 8, 16):
        s = section(n, 12.0, arcs=2000)
        r, a = 6.0, math.pi / n
        assert abs(s["area_in2"] - r * r * a) < 1e-3
        assert abs(s["i_side_in4"] - r ** 4 / 8 * (2 * a - math.sin(2 * a))) < 1e-3
        zc = 2 * r * math.sin(a) / (3 * a)
        i_rad = r ** 4 / 8 * (2 * a + math.sin(2 * a)) - r * r * a * zc * zc
        assert abs(s["centroid_in"] - zc) < 1e-4 and abs(s["i_radial_in4"] - i_rad) < 1e-2
    f = facts()
    assert f["panels"] == 40 and f["edges"] == 65 and f["wedges"] == 120 and f["seams"] == 55
    # The sixteenth is the weaker member sideways, by far, and half the weight.
    assert f["m16"]["buckle_side_kn"] < f["m16"]["crush_kn"], "a lone sixteenth buckles sideways first"
    assert 1.9 < f["weight_ratio"] < 2.1 and f["side_ratio"] > 6
    # Equilibrium: the standing dome's base carries what it weighs.
    r = solve(EIGHTH, "standing")
    assert r["spring_n"] < 1e-3 * r["total_n"], "the base ring, not the springs, holds the thrust"
    for case in ("apex", "bridle"):
        hung = solve(EIGHTH, case)
        assert hung["spring_n"] < 1e-3 * hung["total_n"], "the feather springs carry nothing"
        assert abs(hung["cable_up_n"] - hung["total_n"]) / hung["total_n"] < 0.002, "the cables hold it all up"
    assert r["snow_n"] > 0 and solve(EIGHTH, "apex")["snow_n"] == 0
    st = f["stand8"]
    assert st["max_comp_kn"] > 0 and st["axial_share"] > 0.5, "a standing dome works mostly in axial force"
    assert st["base_ring_kn"] > 0, "the base ring is in tension"
    assert f["apex8"]["max_tens_kn"] > f["bridle8"]["max_tens_kn"], "a bridle spreads the lift"
    n = f["nest"]
    assert n["loose_kn"] <= n["sides_lo_kn"] <= n["sides_hi_kn"] <= n["end_cap_kn"] + 1e-9
    assert n["corners_kn"] > n["end_cap_kn"], "bearing at the corners is the only way past the end cap"
    assert f["same"]["face_mismatch_deg"] == 0 and n["face_mismatch_deg"] > 10
    assert f["layer"]["gain"] > 10 and f["layer"]["inner_long_in"] < 72
    assert f["conc_margin16"] < f["margin16"], "a concrete layer eats the skinny frame's margin"
    assert f["conc_margin_nest"] > f["conc_margin16"]


def report() -> str:
    f = facts()
    out = ["NESTED FRAME -- the solver's 2V dome, 12 in reference log, green pine", ""]
    for name, v, unit, kind, why in constants():
        out.append(f"  {kind:10s} {name:16s} {v:10.4g} {unit:22s} {why}")
    out.append("")
    for key in ("m16", "m8", "m4"):
        m = f[key]
        out.append(f"  1/{m['splits']:<2d} A {m['area_in2']:5.2f} in2  side I {m['i_side_in4']:6.2f}  radial I "
                   f"{m['i_radial_in4']:6.2f} in4  {m['weight_lb']:4.1f} lb  buckle side {m['buckle_side_kn']:6.1f} "
                   f"radial {m['buckle_radial_kn']:6.1f}  crush {m['crush_kn']:6.1f} kN")
    for key in ("stand16", "stand8", "conc16", "conc8", "apex16", "apex8", "bridle8"):
        d = f[key]
        out.append(f"  {key:8s} load {d['total_kn']:5.1f} kN  max comp {d['max_comp_kn']:5.2f}  max tens "
                   f"{d['max_tens_kn']:5.2f} kN/wedge  base ring {d['base_ring_kn']:5.2f}  axial share "
                   f"{d['axial_share']:.2f}  worst {d['worst_mpa']:.2f} MPa (x{d['stress_margin']:.0f})  "
                   f"tension edges {d['tension_members']} up to z {d['tension_z_max_m']:.2f} m")
    n = f["nest"]
    out.append(f"  nest 1/16+1/8: loose {n['loose_kn']:.1f}  sides {n['sides_lo_kn']:.1f}-{n['sides_hi_kn']:.1f}  "
               f"corners {n['corners_kn']:.1f}  end cap {n['end_cap_kn']:.1f} kN")
    lay = f["layer"]
    out.append(f"  layer {lay['depth_in']:.0f} in in: inner long {lay['inner_long_in']:.2f} in, gain x{lay['gain']:.0f}")
    out.append(f"  margins standing: 1/16 x{f['margin16']:.1f}, 1/8 x{f['margin8']:.1f}; lift apex/bridle x{f['lift_ratio']:.2f}")
    out.append(f"  concrete {f['concrete_lb']:,.0f} lb: 1/16 alone x{f['conc_margin16']:.1f}, nested sides x{f['conc_margin_sides']:.1f}, "
               f"corners x{f['conc_margin_nest']:.1f}; frames {f['frame16_lb']:,.0f} / {f['frame8_lb']:,.0f} lb; hung "
               f"{f['hung16_lb']:,.0f} / {f['hung8_lb']:,.0f} lb")
    return "\n".join(out)


if __name__ == "__main__":
    validate_nested_frame()
    print(report())
