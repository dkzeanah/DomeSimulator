"""The user's dome as a scaled, tiered 2V mesh.

Reuses ``two_v_demo.geometry.build_demo_geometry`` (42-vertex class-I 2V
icosahedron sphere; its exact upper hemisphere is the user's 40-triangle
"3/8" dome: 26 vertices, 65 edges, 10 boundary struts at z = 0).

Tier assignment (verified against the user's area figures):
  crown   : the 5 LONG-SHORT-SHORT corner triangles at the apex vertex
  middle  : 5 LONG-LONG-LONG + 10 LONG-SHORT-SHORT triangles
  skirt   : 5 LONG-LONG-LONG + 15 LONG-SHORT-SHORT triangles

All coordinates are inches at the nominal sphere radius (default 120 in).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from two_v_demo.geometry import build_demo_geometry, DemoGeometry

LONG = 0.6180339887498949   # 1/phi
SHORT = 0.5465330578253433


@dataclass(frozen=True)
class Mesh:
    """Scaled, tiered dome mesh."""

    radius: float
    geometry: DemoGeometry = field(repr=False)
    vertices: np.ndarray = field(repr=False)       # (N, 3) inches
    faces: np.ndarray = field(repr=False)          # (40, 3) int, z >= 0 faces
    face_tier: tuple[str, ...] = field(repr=False)  # per face: crown/middle/skirt
    crown_faces: np.ndarray = field(repr=False)
    middle_faces: np.ndarray = field(repr=False)
    skirt_faces: np.ndarray = field(repr=False)
    base_ring: tuple[int, ...] = field(repr=False)  # 10 vertex ids at z = 0

    @property
    def long_strut(self) -> float:
        return LONG * self.radius

    @property
    def short_strut(self) -> float:
        return SHORT * self.radius

    def face_area(self, face: np.ndarray | tuple[int, int, int]) -> float:
        a, b, c = (self.vertices[i] for i in face)
        return 0.5 * float(np.linalg.norm(np.cross(b - a, c - a)))

    def tier_area(self, tier: str) -> float:
        """Tier surface area in square inches."""
        faces = {"crown": self.crown_faces, "middle": self.middle_faces,
                 "skirt": self.skirt_faces}[tier]
        return float(sum(self.face_area(f) for f in faces))

    def tier_area_ft2(self, tier: str) -> float:
        return self.tier_area(tier) / 144.0

    def total_area(self) -> float:
        """Total faceted surface area in square inches."""
        return float(sum(self.face_area(f) for f in self.faces))

    def total_area_ft2(self) -> float:
        return self.total_area() / 144.0


def build_mesh(radius: float = 120.0) -> Mesh:
    """Build the tiered 2V dome mesh at the given sphere radius (inches)."""
    geometry = build_demo_geometry()
    vertices = geometry.vertices * radius
    hemisphere = geometry.hemisphere_faces

    # --- tiers ------------------------------------------------------------
    z = vertices[:, 2]
    apex = int(np.argmax(z))
    base = [i for i in range(len(vertices)) if abs(z[i]) <= 1e-9 * radius]
    crown, middle, skirt = [], [], []
    for face in hemisphere:
        zs = z[list(face)]
        if apex in face:
            crown.append(tuple(int(i) for i in face))
        elif min(zs) <= 1e-9 * radius:
            skirt.append(tuple(int(i) for i in face))
        else:
            middle.append(tuple(int(i) for i in face))
    face_tier = []
    for face in hemisphere:
        f = tuple(int(i) for i in face)
        face_tier.append(
            "crown" if f in crown else "middle" if f in middle else "skirt"
        )
    return Mesh(
        radius=radius,
        geometry=geometry,
        vertices=vertices,
        faces=hemisphere,
        face_tier=tuple(face_tier),
        crown_faces=np.asarray(crown, dtype=np.int32),
        middle_faces=np.asarray(middle, dtype=np.int32),
        skirt_faces=np.asarray(skirt, dtype=np.int32),
        base_ring=tuple(base),
    )


# ---------------------------------------------------------------------------
# coverage above a horizontal cutting plane
# ---------------------------------------------------------------------------

def covered_area_above(mesh: Mesh, z_cut: float) -> float:
    """Faceted dome surface area strictly above a horizontal plane at z_cut.

    Skirt triangles are intersected exactly; crown/middle triangles are
    either fully included (their lowest vertex z exceeds z_cut) or excluded.
    """
    total = 0.0
    for face in mesh.faces:
        poly = clip_face_by_plane(mesh.vertices, face, z_cut)
        if poly is not None and len(poly) >= 3:
            total += polygon_area(poly)
    return total


def clip_face_by_plane(
    vertices: np.ndarray, face: tuple[int, int, int], z_cut: float
) -> list[np.ndarray] | None:
    """Sutherland-Hodgman clip of one triangle against z >= z_cut."""
    poly = [vertices[i] for i in face]
    out: list[np.ndarray] = []
    eps = 1e-9 * max(1.0, abs(z_cut)) + 1e-9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        a_in = a[2] >= z_cut - eps
        b_in = b[2] >= z_cut - eps
        if a_in:
            out.append(a)
        if a_in != b_in:
            t = (z_cut - a[2]) / (b[2] - a[2])
            out.append(a + t * (b - a))
    if len(out) < 3:
        return None
    return out


def polygon_area(poly: list[np.ndarray] | np.ndarray) -> float:
    """Planar polygon area (works for 3D points, any orientation)."""
    pts = np.asarray(poly, dtype=np.float64)
    if len(pts) < 3:
        return 0.0
    if pts.shape[1] == 2:
        cross = 0.0
        for a, b in zip(pts, np.roll(pts, -1, axis=0)):
            cross += a[0] * b[1] - a[1] * b[0]
        return 0.5 * abs(cross)
    total = np.zeros(3)
    for a, b in zip(pts, np.roll(pts, -1, axis=0)):
        total += np.cross(a, b)
    return 0.5 * float(np.linalg.norm(total))


# ---------------------------------------------------------------------------
# named vertices the pieces refer to
# ---------------------------------------------------------------------------

def ring_by_z(mesh: Mesh) -> dict[str, list[int]]:
    """Classify hemisphere vertices by z-level into named rings."""
    z = mesh.vertices[:, 2]
    apex = int(np.argmax(z))
    rings: dict[float, list[int]] = {}
    for i, zi in enumerate(z):
        key = round(float(zi), 4)
        rings.setdefault(key, []).append(i)
    return {"apex": [apex], "rings": rings}


def selftest() -> str:
    """Print the verification table against the user's published numbers."""
    mesh = build_mesh(120.0)
    lines = [
        "2V DOME COVER - GEOMETRY SELFTEST",
        f"radius                 {mesh.radius} in",
        f"long / short strut     {mesh.long_strut:.6f} / {mesh.short_strut:.6f} in",
        f"faces / verts / edges  {len(mesh.faces)} / "
        f"{len({i for f in mesh.faces for i in f})} / "
        f"{len(mesh.geometry.hemisphere_edges)}",
        f"crown faces            {len(mesh.crown_faces)}",
        f"middle faces           {len(mesh.middle_faces)}",
        f"skirt faces            {len(mesh.skirt_faces)}",
        f"crown area             {mesh.tier_area_ft2('crown'):.4f} ft^2  (user: 69.65)",
        f"middle area            {mesh.tier_area_ft2('middle'):.4f} ft^2 (user: 222)",
        f"skirt area             {mesh.tier_area_ft2('skirt'):.4f} ft^2 (user: 291.65)",
        f"total faceted area     {mesh.total_area_ft2():.4f} ft^2  (user: 583.3)",
    ]
    # independent chord-factor check
    g = mesh.geometry
    assert abs(g.long_factor - 0.61803398875) < 1e-9
    assert abs(g.short_factor - 0.546533057825) < 1e-9
    assert len(mesh.crown_faces) == 5
    assert len(mesh.middle_faces) == 15
    assert len(mesh.skirt_faces) == 20
    assert math.isclose(mesh.tier_area_ft2("crown"), 69.65, abs_tol=0.05)
    assert math.isclose(mesh.tier_area_ft2("middle"), 222.0, abs_tol=0.1)
    assert math.isclose(mesh.tier_area_ft2("skirt"), 291.65, abs_tol=0.1)
    assert math.isclose(mesh.total_area_ft2(), 583.31, abs_tol=0.1)
    # coverage function sanity: full coverage above z=0, none above apex
    assert math.isclose(covered_area_above(mesh, 0.0), mesh.total_area(),
                        rel_tol=1e-6)
    assert math.isclose(covered_area_above(mesh, 120.0), 0.0, abs_tol=1e-6)
    return "\n".join(lines)


if __name__ == "__main__":
    print(selftest())
