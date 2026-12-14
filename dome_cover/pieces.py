"""Fabric pieces: exact flat cutting polygons with allowances.

A :class:`Piece` carries its net (seam-line) polygon and its cut polygon
(the net polygon offset outward by each edge's allowance), together with
per-edge labels for the drawings and the bill of materials.

Recommended architecture - the *shingled band* design:

* crown - the 5 apex triangles split along the altitude to the crown ring
  into 10 right triangles (they cut as rectangles and pack near 100%)
* upper - the 15 middle-band triangles developed as one strip, cut into
  20 segments (four per 72-degree petal)
* skirt - the 20 skirt triangles truncated at the termination plane z_cut,
  developed as one strip, cut into 20 segments (four per petal)
* the crown is sewn to the upper band; the skirt underlaps the upper band
  by the flap allowance (4") and is mechanically tied - the only removable
  joint besides the perimeter hem.

Every polygon is exact (faceted development, no spherical approximation).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .mesh import Mesh, clip_face_by_plane
from .unfold import unfold


@dataclass
class Allowances:
    seam: float = 1.0   # permanent 1" lap-seam allowance
    hem: float = 2.0    # 2" folded hem
    flap: float = 4.0   # 4" weather underlap at the removable joint
    join: float = 1.0   # seam where the crown ring meets the upper band


@dataclass
class Piece:
    name: str                  # unique piece id, e.g. "SKIRT-A-1"
    template: str              # unique template id, e.g. "SKIRT-A"
    kind: str                  # crown | upper | skirt
    net: np.ndarray            # seam-line polygon (N,2), CCW
    cut: np.ndarray            # cutting polygon (M,2) incl. allowances
    edges: tuple[str, ...]     # per net edge: seam | hem | flap | join
    note: str = ""

    @property
    def net_area(self) -> float:
        return _area2(self.net)

    @property
    def cut_area(self) -> float:
        return _area2(self.cut)

    @property
    def bbox(self) -> tuple[float, float]:
        return (float(self.cut[:, 0].max() - self.cut[:, 0].min()),
                float(self.cut[:, 1].max() - self.cut[:, 1].min()))


def _area2(poly: np.ndarray) -> float:
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def _ccw(poly: np.ndarray) -> np.ndarray:
    x, y = poly[:, 0], poly[:, 1]
    if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) < 0:
        return poly[::-1]
    return poly


def _offset_polygon(net: np.ndarray, offsets: list[float]) -> np.ndarray:
    """Offset each edge outward (mitered corners, capped for acute angles)."""
    net = np.asarray(net, dtype=np.float64)
    n = len(net)
    cut = []
    for i in range(n):
        a, b = net[i], net[(i + 1) % n]
        c = net[(i + 2) % n]
        e = b - a
        el = np.linalg.norm(e)
        if el < 1e-9:
            cut.append(a.copy())
            continue
        e = e / el
        n1 = np.array([e[1], -e[0]])
        f = c - b
        fl = np.linalg.norm(f)
        if fl < 1e-9:
            cut.append(a + offsets[i] * n1)
            continue
        f = f / fl
        n2 = np.array([f[1], -f[0]])
        o1, o2 = offsets[i], offsets[(i + 1) % n]
        p1 = a + o1 * n1
        p2 = b + o2 * n2
        d2 = -f
        denom = e[0] * d2[1] - e[1] * d2[0]
        if abs(denom) < 1e-12:
            cut.append(p1)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / denom
        vertex = p1 + t * e
        if np.linalg.norm(vertex - b) > 3.0 * max(o1, o2, 1.0):
            vertex = b + (o1 * n1 + o2 * n2)
        cut.append(vertex)
    return np.asarray(cut, dtype=np.float64)


def _piece(name: str, template: str, kind: str, net: np.ndarray,
           offsets: list[float], edges: tuple[str, ...],
           note: str = "") -> Piece:
    net = np.asarray(net, dtype=np.float64)
    offsets = list(offsets)
    edges = tuple(edges)
    x, y = net[:, 0], net[:, 1]
    if np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)) < 0:
        net = net[::-1]
        offsets = offsets[::-1]
        # edge i of the reversed polygon is original edge n-2-i
        edges = edges[-2::-1] + (edges[-1],)
    cut = _offset_polygon(net, offsets)
    if cut.shape[0] < 3 or not np.isfinite(cut).all() \
            or _area2(cut) <= _area2(net) * 1e-6:
        # degenerate piece (very small truncation): fall back to a uniform
        # mitered offset
        cut = _uniform_offset(net, max(offsets))
    return Piece(name=name, template=template, kind=kind, net=net, cut=cut,
                 edges=edges, note=note)


def _uniform_offset(net: np.ndarray, amount: float) -> np.ndarray:
    """Uniform outward offset by *amount* (mitered, robust for tiny nets)."""
    n = len(net)
    out = []
    for i in range(n):
        a, b = net[i], net[(i + 1) % n]
        e = b - a
        el = np.linalg.norm(e)
        if el < 1e-9:
            out.append(a.copy())
            continue
        e = e / el
        n1 = np.array([e[1], -e[0]])
        f = net[(i + 2) % n] - b
        fl = np.linalg.norm(f)
        if fl < 1e-9:
            out.append(a + amount * n1)
            continue
        f = f / fl
        n2 = np.array([f[1], -f[0]])
        p1 = a + amount * n1
        p2 = b + amount * n2
        denom = e[0] * (-f[1]) - e[1] * (-f[0])
        if abs(denom) < 1e-12:
            out.append(p1)
            continue
        t = ((p2[0] - p1[0]) * (-f[1]) - (p2[1] - p1[1]) * (-f[0])) / denom
        vertex = p1 + t * e
        if np.linalg.norm(vertex - b) > 4.0 * amount:
            vertex = b + amount * (n1 + n2)
        out.append(vertex)
    return np.asarray(out, dtype=np.float64)


# ---------------------------------------------------------------------------
# vertex / face identification
# ---------------------------------------------------------------------------

def _ring(mesh: Mesh, z_level: float) -> list[int]:
    """Vertex ids at a z level (fraction of radius), CCW about +z."""
    target = z_level * mesh.radius
    ids = [i for i, v in enumerate(mesh.vertices)
           if abs(float(v[2]) - target) <= 1e-7 * mesh.radius]
    return sorted(ids, key=lambda i: math.atan2(float(mesh.vertices[i][1]),
                                                float(mesh.vertices[i][0])))


def _strut(mesh: Mesh, a: int, b: int) -> bool:
    for face in mesh.faces:
        if int(a) in face and int(b) in face:
            return True
    return False


def _face_with(mesh: Mesh, verts: tuple[int, ...]) -> int:
    wanted = set(verts)
    for fi, face in enumerate(mesh.faces):
        if wanted <= set(int(i) for i in face):
            return fi
    raise ValueError(f"no face with vertices {verts}")


def _rings(mesh: Mesh):
    apex = int(np.argmax(mesh.vertices[:, 2]))
    mtn = _ring(mesh, 0.85065080835204)    # m(T,N) ring: 5
    mnn = _ring(mesh, 0.52573111211913)    # m(N,N) ring: 5
    n_ring = _ring(mesh, 0.44721359549996)  # N ring: 5
    base = _ring(mesh, 0.0)                # base ring: 10 (P's and Q's)
    return apex, mtn, mnn, n_ring, base


def _skirt_vertices(mesh: Mesh):
    """Per-petal skirt vertex ids.

    petal k: corner-Nk (Nk, M', Pk); LLL (M', Q, Pk); corner-N1 (N1, M', Q);
    corner-b (N1, Q, P1) where M'=m(Nk,N1), Q=m(N1,Xk), Pk=m(Xk,Nk),
    P1=m(N1,X_{k+1}).
    """
    _, mtn, mnn, n_ring, base = _rings(mesh)
    out = []
    for k in range(5):
        nk, n1 = n_ring[k], n_ring[(k + 1) % 5]
        mk = next(i for i in mnn if _strut(mesh, i, nk)
                  and _strut(mesh, i, mtn[k])
                  and _strut(mesh, i, mtn[(k + 1) % 5]))
        q = next(i for i in base if _strut(mesh, i, n1)
                 and _strut(mesh, i, mk))
        pk = next(i for i in base if _strut(mesh, i, nk)
                  and _strut(mesh, i, mk))
        p1 = next(i for i in base if _strut(mesh, i, n1)
                  and _strut(mesh, i, q) and not _strut(mesh, i, mk))
        out.append({"nk": nk, "n1": n1, "mk": mk, "q": q, "pk": pk, "p1": p1,
                    "mtnk": mtn[k], "mtn1": mtn[(k + 1) % 5]})
    return out


# ---------------------------------------------------------------------------
# M1: the 5-petal modular design (for the comparison table)
# ---------------------------------------------------------------------------

def build_petal_pieces(mesh: Mesh, z_cut: float,
                       allowances: Allowances | None = None) -> list[Piece]:
    """Five petal assemblies: per petal a crown triangle, the middle LLL,
    a middle corner, a combined (middle corner + skirt corner), the skirt
    LLL+corner pair, and a skirt corner.  All petals sewn; the upper is
    joined to the skirt ring by the 4\" flap.
    """
    a = allowances or Allowances()
    apex = int(np.argmax(mesh.vertices[:, 2]))
    _, mtn, mnn, n_ring, _ = _rings(mesh)
    sv = _skirt_vertices(mesh)
    z_mk = 63.08773345 * mesh.radius / 120.0
    z_n = 53.66563146 * mesh.radius / 120.0
    pieces: list[Piece] = []

    for k in range(5):
        nk, n1 = n_ring[k], n_ring[(k + 1) % 5]
        mk = next(i for i in mnn if _strut(mesh, i, nk)
                  and _strut(mesh, i, mtn[k])
                  and _strut(mesh, i, mtn[(k + 1) % 5]))
        d = sv[k]

        # C0: crown triangle (T, m(T,Nk), m(T,N(k+1)))
        crown_face = _face_with(mesh, (apex, mtn[k], mtn[(k + 1) % 5]))
        c0 = _clip_piece_flat(mesh, crown_face, z_cut=None)
        p_apex = c0[apex]
        p_mtnk, p_mtn1 = c0[mtn[k]], c0[mtn[(k + 1) % 5]]
        pieces.append(_piece(
            f"PETA-C{k}", "PETAL-CROWN", "crown",
            np.array([p_apex, p_mtnk, p_mtn1]),
            [a.seam, a.join, a.seam], ("seam", "join", "seam"),
            "crown triangle"))

        # P1a: middle LLL (m(T,Nk), M', m(T,N(k+1)))
        lll_mid = _face_with(mesh, (mtn[k], mk, mtn[(k + 1) % 5]))
        lm = _clip_piece_flat(mesh, lll_mid, z_cut=None)
        pieces.append(_piece(
            f"PETA-A{k}", "PETAL-LLL", "upper",
            np.array([lm[mtn[k]], lm[mk], lm[mtn[(k + 1) % 5]]]),
            [a.join, a.seam, a.seam], ("join", "seam", "seam"),
            "middle LLL triangle"))

        # P1b: middle corner at Nk (Nk, m(T,Nk), M')
        corner_mid = _face_with(mesh, (nk, mtn[k], mk))
        cm = _clip_piece_flat(mesh, corner_mid, z_cut=None)
        pieces.append(_piece(
            f"PETA-B{k}", "PETAL-CORNER", "upper",
            np.array([cm[nk], cm[mtn[k]], cm[mk]]),
            [a.hem, a.seam, a.seam], ("hem", "seam", "seam"),
            "middle corner triangle"))

        # P2: middle corner at N(k+1) + skirt corner-a, truncated at z_cut
        corner_1 = _face_with(mesh, (n1, mtn[(k + 1) % 5], mk))
        corner_a = _face_with(mesh, (n1, mk, d["q"]))
        pair = _pair_piece_flat(mesh, corner_1, corner_a)
        qstar = pair[mk] + (z_cut - mesh.vertices[mk][2]) / (
            mesh.vertices[d["q"]][2] - mesh.vertices[mk][2]) * (
            pair[d["q"]] - pair[mk])
        q2 = pair[n1] + (z_cut - mesh.vertices[n1][2]) / (
            mesh.vertices[d["q"]][2] - mesh.vertices[n1][2]) * (
            pair[d["q"]] - pair[n1])
        pieces.append(_piece(
            f"PETA-P2{k}", "PETAL-P2", "upper",
            np.array([pair[mtn[(k + 1) % 5]], pair[mk], qstar, q2, pair[n1]]),
            [a.seam, a.seam, a.hem, a.seam, a.seam],
            ("seam", "seam", "hem", "seam", "seam"),
            "middle corner + skirt corner"))

        # P3: skirt LLL + skirt corner at Nk, truncated
        lll_s = _face_with(mesh, (mk, d["q"], d["pk"]))
        corner_k = _face_with(mesh, (nk, mk, d["pk"]))
        pair3 = _pair_piece_flat(mesh, corner_k, lll_s)
        qs = pair3[mk] + (z_cut - mesh.vertices[mk][2]) / (
            mesh.vertices[d["q"]][2] - mesh.vertices[mk][2]) * (
            pair3[d["q"]] - pair3[mk])
        ps = pair3[mk] + (z_cut - mesh.vertices[mk][2]) / (
            mesh.vertices[d["pk"]][2] - mesh.vertices[mk][2]) * (
            pair3[d["pk"]] - pair3[mk])
        nstar = pair3[nk] + (z_cut - mesh.vertices[nk][2]) / (
            mesh.vertices[d["pk"]][2] - mesh.vertices[nk][2]) * (
            pair3[d["pk"]] - pair3[nk])
        pieces.append(_piece(
            f"PETA-P3{k}", "PETAL-P3", "skirt",
            np.array([pair3[nk], pair3[mk], qs, ps, nstar]),
            [a.flap, a.seam, a.hem, a.hem, a.seam],
            ("flap", "seam", "hem", "hem", "seam"),
            "skirt LLL + corner"))

        # P4: skirt corner-b at N(k+1), truncated
        corner_b = _face_with(mesh, (n1, d["q"], d["p1"]))
        cb = _clip_piece_flat(mesh, corner_b, z_cut=z_cut)
        q2b = cb[n1] + (z_cut - mesh.vertices[n1][2]) / (
            mesh.vertices[d["q"]][2] - mesh.vertices[n1][2]) * (
            cb[d["q"]] - cb[n1])
        p2b = cb[n1] + (z_cut - mesh.vertices[n1][2]) / (
            mesh.vertices[d["p1"]][2] - mesh.vertices[n1][2]) * (
            cb[d["p1"]] - cb[n1])
        pieces.append(_piece(
            f"PETA-P4{k}", "PETAL-P4", "skirt",
            np.array([cb[n1], q2b, p2b]),
            [a.seam, a.hem, a.seam], ("seam", "hem", "seam"),
            "skirt corner"))
    return pieces


def _pair_piece_flat(mesh: Mesh, face_a: int, face_b: int) -> dict[int, np.ndarray]:
    """Flat positions of two adjacent faces' vertices in one frame."""
    result = unfold(mesh.faces[[face_a, face_b]], mesh.vertices)
    out: dict[int, np.ndarray] = {}
    for fi in range(2):
        face = mesh.faces[[face_a, face_b][fi]]
        for local, vid in enumerate(face):
            out[int(vid)] = result.flat[result.face_ids[fi][local]]
    return out


def _clip_piece_flat(mesh: Mesh, face_id: int,
                     z_cut: float | None) -> dict[int, np.ndarray]:
    """Flat positions of a face's vertices, truncated at z_cut if given."""
    face = mesh.faces[face_id]
    result = unfold(np.asarray([face]), mesh.vertices)
    ids = result.face_ids[0]
    out: dict[int, np.ndarray] = {}
    for local, vid in enumerate(face):
        out[int(vid)] = result.flat[ids[local]]
    if z_cut is not None:
        # insert the cut points implicitly: callers compute them; nothing
        # extra needed here
        pass
    return out


# ---------------------------------------------------------------------------
# M4: the all-triangles design (for the comparison table)
# ---------------------------------------------------------------------------

def build_triangle_pieces(mesh: Mesh, z_cut: float,
                          allowances: Allowances | None = None) -> list[Piece]:
    """Every dome face as its own piece (the maximum-sewing baseline)."""
    a = allowances or Allowances()
    pieces: list[Piece] = []
    for fi, face in enumerate(mesh.faces):
        tier = mesh.face_tier[fi]
        if tier in ("crown", "middle"):
            result = unfold(np.asarray([face]), mesh.vertices)
            ids = result.face_ids[0]
            net = np.array([result.flat[i] for i in ids])
            pieces.append(_piece(
                f"TRI-{fi}", f"TRI-{tier}", tier, net,
                [a.seam, a.seam, a.seam], ("seam", "seam", "seam"),
                f"{tier} triangle"))
        else:
            result = unfold(np.asarray([face]), mesh.vertices)
            ids = result.face_ids[0]
            flat_tri = np.array([result.flat[i] for i in ids])
            zs = [mesh.vertices[int(v)][2] for v in face]
            poly = []
            is_cut = []
            eps = 1e-9
            for j in range(3):
                p, q = flat_tri[j], flat_tri[(j + 1) % 3]
                za, zb = zs[j], zs[(j + 1) % 3]
                a_in = za >= z_cut - eps
                b_in = zb >= z_cut - eps
                if a_in:
                    poly.append(p)
                    is_cut.append(False)
                if a_in != b_in:
                    t = (z_cut - za) / (zb - za)
                    poly.append(p + t * (q - p))
                    is_cut.append(True)
            if len(poly) >= 3:
                n = len(poly)
                edges = tuple(
                    "hem" if is_cut[i] and is_cut[(i + 1) % n] else "seam"
                    for i in range(n)
                )
                offs = [a.hem if e == "hem" else a.seam for e in edges]
                pieces.append(_piece(
                    f"TRI-{fi}", "TRI-SKIRT", "skirt", np.asarray(poly),
                    offs, edges, "truncated skirt triangle"))
    return pieces

def build_band_pieces(mesh: Mesh, z_cut: float,
                      allowances: Allowances | None = None) -> list[Piece]:
    a = allowances or Allowances()
    pieces: list[Piece] = []
    pieces += _crown_halves(mesh, a)
    pieces += _upper_band(mesh, a)
    pieces += _skirt_band(mesh, z_cut, a)
    return pieces


def _crown_halves(mesh: Mesh, a: Allowances) -> list[Piece]:
    apex = int(np.argmax(mesh.vertices[:, 2]))
    pieces = []
    for k, face in enumerate(mesh.crown_faces):
        # unfold this one face so the halves are exact (not x-y projected)
        result = unfold(np.asarray([face]), mesh.vertices)
        ids = result.face_ids[0]
        local_apex = list(face).index(apex)
        p_apex = result.flat[ids[local_apex]]
        p_m1 = result.flat[ids[(local_apex + 1) % 3]]
        p_m2 = result.flat[ids[(local_apex + 2) % 3]]
        mid3 = (p_m1 + p_m2) / 2
        for side, p_m in enumerate((p_m1, p_m2)):
            net = np.array([p_apex, p_m, mid3])
            pieces.append(_piece(
                name=f"CROWN-{k}{'ab'[side]}", template="CROWN",
                kind="crown", net=net, offsets=[a.seam, a.seam, a.join],
                edges=("seam", "seam", "join"), note="half apex triangle"))
    return pieces


def _upper_band(mesh: Mesh, a: Allowances) -> list[Piece]:
    """The middle band as a 20-segment strip (4 pieces per petal).

    Each piece unfolds its own one or two faces, so the cone cuts never
    break a piece; seams match because shared 3D edges develop to equal
    lengths.
    """
    _, mtn, mnn, n_ring, _ = _rings(mesh)

    def mnn_between(k: int) -> int:
        nk, n1 = n_ring[k], n_ring[(k + 1) % 5]
        return next(i for i in mnn
                    if _strut(mesh, i, nk) and _strut(mesh, i, n1)
                    and _strut(mesh, i, mtn[k])
                    and _strut(mesh, i, mtn[(k + 1) % 5]))

    petals = []
    for k in range(5):
        nk = n_ring[k]
        mk_next = mnn_between(k)
        mk_prev = mnn_between((k - 1) % 5)
        corner_a = _face_with(mesh, (nk, mtn[k], mk_prev))
        corner_b = _face_with(mesh, (nk, mtn[k], mk_next))
        lll = _face_with(mesh, (mtn[k], mk_next, mtn[(k + 1) % 5]))
        petals.append({"a": corner_a, "b": corner_b, "lll": lll,
                       "nk": nk, "mk_next": mk_next, "mk_prev": mk_prev})

    pieces = []
    for k in range(5):
        p = petals[k]
        p1 = petals[(k + 1) % 5]
        nk, mk = p["nk"], p["mk_next"]
        n1 = p1["nk"]
        mtnk, mtn1 = mtn[k], mtn[(k + 1) % 5]
        bf, lf, af1 = p["b"], p["lll"], p1["a"]

        def pair_pos(face_a: int, face_b: int, vid: int) -> np.ndarray:
            result = unfold(mesh.faces[[face_a, face_b]], mesh.vertices)
            for fi in range(2):
                face = mesh.faces[[face_a, face_b][fi]]
                if vid in face:
                    local = list(face).index(vid)
                    return result.flat[result.face_ids[fi][local]]
            raise ValueError(f"vertex {vid} not in pair")

        # corner-b M'-half + LLL mtnk-half (two separate pieces, each
        # <= 33.4 in wide so everything packs two-up)
        posAB = lambda vid: pair_pos(bf, lf, vid)
        mid_b = (posAB(nk) + posAB(mk)) / 2
        midA = (posAB(mtnk) + posAB(mtn1)) / 2
        pieces.append(_piece(
            f"UPPER-A{k}", "UPPER-A", "upper",
            np.array([mid_b, posAB(mk), posAB(mtnk)]),
            [a.hem, a.seam, a.seam], ("hem", "seam", "seam"),
            "corner M'-half"))
        pieces.append(_piece(
            f"UPPER-B{k}", "UPPER-B", "upper",
            np.array([posAB(mk), midA, posAB(mtnk)]),
            [a.seam, a.join, a.seam], ("seam", "join", "seam"),
            "LLL half"))
        # LLL mtn1-half + corner-a M'-half
        posCD = lambda vid: pair_pos(lf, af1, vid)
        midA2 = (posCD(mtnk) + posCD(mtn1)) / 2
        mid_a1 = (posCD(n1) + posCD(mk)) / 2
        pieces.append(_piece(
            f"UPPER-C{k}", "UPPER-C", "upper",
            np.array([posCD(mk), midA2, posCD(mtn1)]),
            [a.seam, a.join, a.seam], ("seam", "join", "seam"),
            "LLL half"))
        pieces.append(_piece(
            f"UPPER-D{k}", "UPPER-D", "upper",
            np.array([mid_a1, posCD(mk), posCD(mtn1)]),
            [a.hem, a.seam, a.seam], ("hem", "seam", "seam"),
            "corner M'-half"))
        # corner-a N-side and corner-b N-side
        posE = lambda vid: _piece_flat(mesh, af1, vid)
        mid_a1e = (posE(n1) + posE(mk)) / 2
        pieces.append(_piece(
            f"UPPER-E{k}", "UPPER-E", "upper",
            np.array([posE(n1), mid_a1e, posE(mtn1)]),
            [a.hem, a.seam, a.seam], ("hem", "seam", "seam"), "corner N-side"))
        posF = lambda vid: _piece_flat(mesh, bf, vid)
        mid_bf = (posF(nk) + posF(mk)) / 2
        pieces.append(_piece(
            f"UPPER-F{k}", "UPPER-F", "upper",
            np.array([posF(nk), mid_bf, posF(mtnk)]),
            [a.hem, a.seam, a.seam], ("hem", "seam", "seam"), "corner N-side"))
    return pieces


def _piece_flat(mesh: Mesh, face_id: int, vid: int) -> np.ndarray:
    """Flat position of one mesh vertex within a single-face unfold."""
    face = mesh.faces[face_id]
    result = unfold(np.asarray([face]), mesh.vertices)
    local = list(face).index(vid)
    return result.flat[result.face_ids[0][local]]


def _skirt_band(mesh: Mesh, z_cut: float, a: Allowances) -> list[Piece]:
    """The truncated skirt band as a 20-segment strip (4 pieces per petal).

    Each piece unfolds its own one or two faces so the cone cuts never
    break a piece.  Cut points on the triangles' edges come from the
    z-levels: z(M') = 63.088", z(N) = 53.666", z(base) = 0".
    """
    sv = _skirt_vertices(mesh)
    petals = []
    for k in range(5):
        d = sv[k]
        corner_k = _face_with(mesh, (d["nk"], d["mk"], d["pk"]))
        lll = _face_with(mesh, (d["mk"], d["q"], d["pk"]))
        corner_1 = _face_with(mesh, (d["n1"], d["mk"], d["q"]))
        corner_b = _face_with(mesh, (d["n1"], d["q"], d["p1"]))
        petals.append([corner_k, lll, corner_1, corner_b])

    z_mk = 63.08773345 * mesh.radius / 120.0
    z_n = 53.66563146 * mesh.radius / 120.0

    def pair_pos(face_a: int, face_b: int, vid: int) -> np.ndarray:
        result = unfold(mesh.faces[[face_a, face_b]], mesh.vertices)
        for fi in range(2):
            face = mesh.faces[[face_a, face_b][fi]]
            if vid in face:
                local = list(face).index(vid)
                return result.flat[result.face_ids[fi][local]]
        raise ValueError(f"vertex {vid} not in pair")

    def cut_pos(face_id: int, hi: int, lo: int, pos) -> np.ndarray:
        zh = mesh.vertices[hi][2]
        zl = mesh.vertices[lo][2]
        t = (z_cut - zh) / (zl - zh)
        return pos(hi) + t * (pos(lo) - pos(hi))

    pieces = []
    for k in range(5):
        d = sv[k]
        d1 = sv[(k + 1) % 5]
        cf, lf, c1f, cbf = petals[k]
        ncf = petals[(k + 1) % 5][0]

        # ---- A: corner M'-side + LLL P-side (unfold [corner, LLL])
        posA = lambda vid: pair_pos(cf, lf, vid)
        midk = (posA(d["nk"]) + posA(d["mk"])) / 2
        pstar = cut_pos(lf, d["mk"], d["pk"], posA)
        qstar = cut_pos(lf, d["mk"], d["q"], posA)
        nstar = cut_pos(cf, d["nk"], d["pk"], posA)
        midh = (pstar + nstar) / 2
        midA = (qstar + pstar) / 2
        pieces.append(_piece(
            f"SKIRT-A{k}", "SKIRT-A", "skirt",
            np.array([midk, posA(d["mk"]), midA, pstar, midh]),
            [a.flap, a.seam, a.hem, a.hem, a.seam],
            ("flap", "seam", "hem", "hem", "seam"), "corner/LLL lower half"))

        # ---- B: LLL Q-side + corner-1 M'-side (unfold [LLL, corner_1])
        posB = lambda vid: pair_pos(lf, c1f, vid)
        qstar2 = cut_pos(lf, d["mk"], d["q"], posB)
        pstar2 = cut_pos(lf, d["mk"], d["pk"], posB)
        midA2 = (qstar2 + pstar2) / 2
        q2 = cut_pos(c1f, d["n1"], d["q"], posB)
        mid1 = (posB(d["n1"]) + posB(d["mk"])) / 2
        midh1 = (qstar2 + q2) / 2
        pieces.append(_piece(
            f"SKIRT-B{k}", "SKIRT-B", "skirt",
            np.array([posB(d["mk"]), midA2, qstar2, midh1, mid1]),
            [a.seam, a.hem, a.hem, a.seam, a.flap],
            ("seam", "hem", "hem", "seam", "flap"), "LLL/corner lower half"))

        # ---- C: corner-1 N-side + corner-b Q-side (unfold [corner_1, corner_b])
        posC = lambda vid: pair_pos(c1f, cbf, vid)
        q2c = cut_pos(c1f, d["n1"], d["q"], posC)
        qstarc = cut_pos(c1f, d["mk"], d["q"], posC)
        mid1c = (posC(d["n1"]) + posC(d["mk"])) / 2
        midh1c = (q2c + qstarc) / 2
        nstar1 = cut_pos(cbf, d["n1"], d["p1"], posC)
        midb = (q2c + nstar1) / 2
        pieces.append(_piece(
            f"SKIRT-C{k}", "SKIRT-C", "skirt",
            np.array([mid1c, posC(d["n1"]), midb, q2c, midh1c]),
            [a.flap, a.seam, a.hem, a.hem, a.seam],
            ("flap", "seam", "hem", "hem", "seam"), "corner/corner-b lower half"))

        # ---- D: corner-b P-side + next-corner N-side (unfold [corner_b, next])
        posD = lambda vid: pair_pos(cbf, ncf, vid)
        nstar1d = cut_pos(cbf, d["n1"], d["p1"], posD)
        q2d = cut_pos(cbf, d["n1"], d["q"], posD)
        midb_d = (q2d + nstar1d) / 2
        mid2 = (posD(d1["nk"]) + posD(d1["mk"])) / 2
        pstar_d = cut_pos(ncf, d1["mk"], d1["pk"], posD)
        nstar_d = cut_pos(ncf, d1["nk"], d1["pk"], posD)
        midh2 = (pstar_d + nstar_d) / 2
        pieces.append(_piece(
            f"SKIRT-D{k}", "SKIRT-D", "skirt",
            np.array([midb_d, posD(d["n1"]), mid2, midh2, nstar1d]),
            [a.seam, a.flap, a.seam, a.hem, a.hem],
            ("seam", "flap", "seam", "hem", "hem"), "corner-b/corner lower half"))
    return pieces


def _clip_flat(mesh: Mesh, face_id: int, z_cut: float,
               flat_tri: np.ndarray) -> np.ndarray:
    """Clip a face at z_cut using z-levels, in the flat triangle's frame."""
    face = tuple(int(i) for i in mesh.faces[face_id])
    zs = [mesh.vertices[v][2] for v in face]
    poly = list(flat_tri)
    out = []
    eps = 1e-9 * max(1.0, abs(z_cut))
    for j in range(3):
        a, b = poly[j], poly[(j + 1) % 3]
        za, zb = zs[j], zs[(j + 1) % 3]
        a_in = za >= z_cut - eps
        b_in = zb >= z_cut - eps
        if a_in:
            out.append(a)
        if a_in != b_in:
            t = (z_cut - za) / (zb - za)
            out.append(a + t * (b - a))
    return np.asarray(out)
