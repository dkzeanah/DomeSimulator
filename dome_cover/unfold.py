"""Exact planar unfolding of connected dome faces.

Every face is a planar triangle, so any simply-connected set of faces
develops into the plane without distortion: rotate each face about its
shared edge into the plane of the face already placed.  A BFS over the
face adjacency graph does this with exact 3x3 rotations; there is no
approximation (this is the exact faceted pattern, not a spherical gore).

Where the dome's surface has positive Gaussian curvature (the cone
deficit at a vertex), the flat net cannot close: the development opens a
wedge and the affected vertex must be *duplicated* along the cut.  The
returned :class:`UnfoldResult` carries per-face vertex ids, which may
include duplicates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .mesh import Mesh


@dataclass
class UnfoldResult:
    """Flat positions (inches) for vertex ids, possibly duplicated at cuts."""

    flat: dict[int, np.ndarray]
    face_ids: list[tuple[int, int, int]]  # ids used by each face (may be dupes)
    dup_of: dict[int, int] = field(default_factory=dict)  # dupe id -> original

    def position_of_original(self, vid: int) -> np.ndarray | None:
        return self.flat.get(vid)


def face_adjacency(faces: np.ndarray) -> dict[int, list[int]]:
    """Face index -> neighbouring face indices (share an edge)."""
    edge_to_faces: dict[tuple[int, int], list[int]] = {}
    for fi, face in enumerate(faces):
        for k in range(3):
            e = tuple(sorted((int(face[k]), int(face[(k + 1) % 3]))))
            edge_to_faces.setdefault(e, []).append(fi)
    adjacency = {fi: [] for fi in range(len(faces))}
    for owners in edge_to_faces.values():
        if len(owners) == 2:
            adjacency[owners[0]].append(owners[1])
            adjacency[owners[1]].append(owners[0])
    return adjacency


def _rotate_about_axis(
    points: np.ndarray, origin: np.ndarray, axis: np.ndarray, angle: float
) -> np.ndarray:
    axis = axis / np.linalg.norm(axis)
    kx, ky, kz = axis
    c, s = np.cos(angle), np.sin(angle)
    r = np.array([
        [c + kx * kx * (1 - c), kx * ky * (1 - c) - kz * s,
         kx * kz * (1 - c) + ky * s],
        [ky * kx * (1 - c) + kz * s, c + ky * ky * (1 - c),
         ky * kz * (1 - c) - kx * s],
        [kz * kx * (1 - c) - ky * s, kz * ky * (1 - c) + kx * s,
         c + kz * kz * (1 - c)],
    ])
    return (points - origin) @ r.T + origin


def _perp2(v: np.ndarray) -> np.ndarray:
    return np.array([-v[1], v[0]], dtype=np.float64)


def _cross2(u: np.ndarray, v: np.ndarray) -> float:
    return float(u[0] * v[1] - u[1] * v[0])


def unfold(faces: np.ndarray, vertices3d: np.ndarray) -> UnfoldResult:
    """Return the exact flat development of the given faces.

    The first face lies in the z=0 plane; each following face is rotated
    about its shared edge into the plane of the already-placed neighbour,
    on the far side of that edge.  Vertices that cannot be re-used because
    the net has opened a cut are duplicated (see :class:`UnfoldResult`).
    """
    adjacency = face_adjacency(faces)
    order: list[int] = []
    seen: set[int] = {0}
    queue = [0]
    while queue:
        fi = queue.pop(0)
        order.append(fi)
        for nfi in adjacency[fi]:
            if nfi not in seen:
                seen.add(nfi)
                queue.append(nfi)

    flat: dict[int, np.ndarray] = {}
    face_ids: list[tuple[int, int, int]] = [()] * len(faces)  # type: ignore
    dup_of: dict[int, int] = {}
    next_id = int(faces.max()) + 1

    # first face: drop to z = 0, preserving its own metric
    first = vertices3d[faces[0]]
    n0 = np.cross(first[1] - first[0], first[2] - first[0])
    n0 = n0 / np.linalg.norm(n0)
    z_axis = np.array([0.0, 0.0, 1.0])
    axis = np.cross(n0, z_axis)
    sn = np.linalg.norm(axis)
    if sn > 1e-12:
        axis = axis / sn
        angle = float(np.arctan2(sn, float(np.dot(n0, z_axis))))
        first = _rotate_about_axis(first, np.zeros(3), axis, angle)
    for local, vid in enumerate(faces[0]):
        flat[int(vid)] = first[local][:2].copy()
    face_ids[0] = tuple(int(v) for v in faces[0])

    flat_ids_set: set[int] = {0}
    for fi in order[1:]:
        # choose a placed neighbour whose fold re-uses the shared edge's
        # existing flat positions (keeps one coherent frame when two BFS
        # fronts meet); otherwise any placed neighbour.
        chosen: tuple[int, tuple[int, int], np.ndarray] | None = None
        for pfi in adjacency[fi]:
            if pfi not in flat_ids_set:
                continue
            shared = tuple(int(i) for i in faces[fi] if int(i) in faces[pfi])
            if len(shared) != 2:
                continue
            folded = _fold_face(faces, vertices3d, flat, face_ids, fi, pfi,
                                shared)
            if folded is not None:
                chosen = (pfi, shared, folded)
                break
        if chosen is None:
            for pfi in adjacency[fi]:
                if pfi not in flat_ids_set:
                    continue
                shared = tuple(int(i) for i in faces[fi] if int(i) in faces[pfi])
                if len(shared) == 2:
                    folded = _fold_face(faces, vertices3d, flat, face_ids,
                                        fi, pfi, shared, strict=False)
                    if folded is not None:
                        chosen = (pfi, shared, folded)
                        break
        if chosen is None:
            raise RuntimeError("unfold: face not adjacent to placed faces")

        pfi, shared, f3 = chosen
        a_id, b_id = shared
        p_ids = face_ids[pfi]
        p_locals = {int(v): k for k, v in enumerate(faces[pfi])}
        a_flat = flat[p_ids[p_locals[a_id]]]
        b_flat = flat[p_ids[p_locals[b_id]]]
        wa = vertices3d[a_id]
        wb = vertices3d[b_id]
        wx = wb - wa
        wx = wx / np.linalg.norm(wx)
        pn = np.cross(
            vertices3d[faces[pfi][1]] - vertices3d[faces[pfi][0]],
            vertices3d[faces[pfi][2]] - vertices3d[faces[pfi][0]],
        )
        pn = pn / np.linalg.norm(pn)
        wy = np.cross(pn, wx)
        fx = b_flat - a_flat
        fx = fx / np.linalg.norm(fx)
        fy = _perp2(fx)
        p_third = next(i for i in faces[pfi] if int(i) not in shared)
        p_flat = flat[p_ids[p_locals[p_third]]]
        if np.dot(p_flat - a_flat, fy) * np.dot(
                vertices3d[p_third] - wa, wy) < 0:
            fy = -fy

        def _flat_of(rotated: np.ndarray, local: int) -> np.ndarray:
            d = rotated[local] - wa
            return a_flat + float(np.dot(d, wx)) * fx + float(np.dot(d, wy)) * fy

        ids: list[int] = []
        for local, vid in enumerate(faces[fi]):
            vid = int(vid)
            pos = _flat_of(f3, local)
            if vid not in flat:
                flat[vid] = pos
                ids.append(vid)
            elif np.linalg.norm(flat[vid] - pos) <= 1e-6:
                ids.append(vid)
            else:
                # the net has opened a cut here: this vertex needs a copy
                new = next_id
                next_id += 1
                flat[new] = pos
                dup_of[new] = vid
                ids.append(new)
        face_ids[fi] = tuple(ids)
        flat_ids_set.add(fi)

    return UnfoldResult(flat=flat, face_ids=face_ids, dup_of=dup_of)


def _fold_face(
    faces: np.ndarray, vertices3d: np.ndarray, flat: dict[int, np.ndarray],
    face_ids: list[tuple[int, int, int]], fi: int, pfi: int,
    shared: tuple[int, int], strict: bool = True,
) -> np.ndarray | None:
    """Fold face *fi* into the plane of placed face *pfi* about *shared*.

    Returns the rotated 3D triangle, or None when the fold cannot reuse the
    shared edge's existing flat positions (strict) or cannot flatten.
    """
    a_id, b_id = shared
    p_ids = face_ids[pfi]
    p_locals = {int(v): k for k, v in enumerate(faces[pfi])}
    a_flat = flat[p_ids[p_locals[a_id]]]
    b_flat = flat[p_ids[p_locals[b_id]]]
    wa = vertices3d[a_id]
    wb = vertices3d[b_id]
    wx = wb - wa
    wx = wx / np.linalg.norm(wx)
    f3 = vertices3d[faces[fi]]
    pn = np.cross(
        vertices3d[faces[pfi][1]] - vertices3d[faces[pfi][0]],
        vertices3d[faces[pfi][2]] - vertices3d[faces[pfi][0]],
    )
    pn = pn / np.linalg.norm(pn)
    cn = np.cross(f3[1] - f3[0], f3[2] - f3[0])
    cn = cn / np.linalg.norm(cn)
    cos_dih = float(np.clip(abs(np.dot(pn, cn)), 0.0, 1.0))
    theta = math.acos(cos_dih)

    fx = b_flat - a_flat
    fx = fx / np.linalg.norm(fx)
    wy = np.cross(pn, wx)
    p_third = next(i for i in faces[pfi] if int(i) not in shared)
    c_third = next(i for i in faces[fi] if int(i) not in shared)
    c_local = list(faces[fi]).index(c_third)
    p_flat = flat[p_ids[p_locals[p_third]]]
    fy = _perp2(fx)
    if np.dot(p_flat - a_flat, fy) * np.dot(
            vertices3d[p_third] - wa, wy) < 0:
        fy = -fy

    def _flat_of(rotated: np.ndarray, local: int) -> np.ndarray:
        d = rotated[local] - wa
        return a_flat + float(np.dot(d, wx)) * fx + float(np.dot(d, wy)) * fy

    pside = _cross2(b_flat - a_flat, p_flat - a_flat)
    best: np.ndarray | None = None
    for sign in (1.0, -1.0):
        for offset in (0.0, math.pi):
            cand = _rotate_about_axis(f3, wa, wx, sign * theta + offset)
            n2 = np.cross(cand[1] - cand[0], cand[2] - cand[0])
            n2 = n2 / np.linalg.norm(n2)
            if abs(float(np.dot(n2, pn))) < 0.9999:
                continue  # not flattened into the parent's plane
            c_flat = _flat_of(cand, c_local)
            cside = _cross2(b_flat - a_flat, c_flat - a_flat)
            if abs(cside) < 1e-9:
                continue
            if best is None or cside * pside < 0:
                best = cand
                if cside * pside < 0:
                    break
        if best is not None:
            break
    if best is None:
        best = _rotate_about_axis(f3, wa, wx, theta)

    if strict:
        # the shared edge endpoints must land on the existing flat spots,
        # and the third vertex must not conflict with an existing placement
        # (a conflict means this neighbour's frame is the wrong one)
        for local, vid in enumerate(faces[fi]):
            if int(vid) not in flat:
                continue
            if np.linalg.norm(_flat_of(best, local) - flat[int(vid)]) > 1e-6:
                return None
    return best


def develop_polygon(mesh: Mesh, face_ids: list[int]) -> UnfoldResult:
    """Flat development of the given face indices."""
    faces = mesh.faces[face_ids]
    return unfold(faces, mesh.vertices)


def validate_unfold(
    faces: np.ndarray, vertices3d: np.ndarray, result: UnfoldResult,
    tol: float = 1e-6,
) -> float:
    """Return the largest edge-length error between 3D and flat placement."""
    worst = 0.0
    for fi, face in enumerate(faces):
        ids = result.face_ids[fi]
        for k in range(3):
            a, b = int(face[k]), int(face[(k + 1) % 3])
            l3 = float(np.linalg.norm(vertices3d[a] - vertices3d[b]))
            l2 = float(np.linalg.norm(result.flat[ids[k]] - result.flat[ids[(k + 1) % 3]]))
            worst = max(worst, abs(l3 - l2))
    return worst
