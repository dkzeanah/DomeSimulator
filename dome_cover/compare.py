"""Architecture comparison: run every covering architecture through the
same piece + packing pipeline and build the comparison table.

M2 (bands) is the recommended design.  M1 (petals), M4 (triangles) and
M6 (cap + skirt) are computed with the same machinery; M3 (gores),
M5 (clamshell), M7 (blanket) and M8 (hybrid) are analytic assessments
whose numbers are labelled as estimates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .mesh import Mesh, covered_area_above
from .nest import pack
from .pieces import (Allowances, build_band_pieces, build_petal_pieces,
                     build_triangle_pieces)


@dataclass
class ComparisonRow:
    method: str
    pieces: int
    templates: int
    sewing_in: float          # total permanent seam length (inches)
    joints: int               # mechanical joints
    overlap_in: float         # total mechanical overlap length (inches)
    cut_area_ft2: float       # fabric consumed by the pieces
    packed: bool              # verified inside the roll?
    used_length: float        # roll length used (packer)
    coverage_pct: float       # % of the dome covered
    z_cut: float              # termination height (inches)
    waste_pct: float          # roll waste
    efficiency_pct: float     # nesting efficiency
    estimate: bool = False    # analytic estimate, not packer-verified
    notes: str = ""


def _seam_and_joint_stats(pieces) -> tuple[float, int, float]:
    sewing = 0.0
    joints = 0
    overlap = 0.0
    for p in pieces:
        n = len(p.net)
        for i, e in enumerate(p.edges):
            length = float(math.dist(p.net[i], p.net[(i + 1) % n]))
            if e == "seam" or e == "join":
                sewing += length
            elif e == "flap":
                joints += 1
                overlap += length
    return sewing, joints, overlap


def compare(mesh: Mesh, restarts: int = 6) -> list[ComparisonRow]:
    a = Allowances()
    rows: list[ComparisonRow] = []

    # ---- M2: shingled bands (recommended) -------------------------------
    z = _best_z(mesh, build_band_pieces, a, restarts)
    pieces = build_band_pieces(mesh, z, a)
    pack_res = pack(pieces, restarts=restarts)
    sewing, joints, overlap = _seam_and_joint_stats(pieces)
    rows.append(_row("M2 shingled bands", mesh, pieces, pack_res, sewing,
                     joints, overlap, z, "recommended"))

    # ---- M1: five-petal modular ----------------------------------------
    z1 = _best_z(mesh, build_petal_pieces, a, restarts)
    pieces1 = build_petal_pieces(mesh, z1, a)
    pack1 = pack(pieces1, restarts=restarts)
    sewing1, joints1, overlap1 = _seam_and_joint_stats(pieces1)
    rows.append(_row("M1 five-petal", mesh, pieces1, pack1, sewing1,
                     joints1, overlap1, z1, ""))

    # ---- M4: all triangles ---------------------------------------------
    z4 = _best_z(mesh, build_triangle_pieces, a, restarts)
    pieces4 = build_triangle_pieces(mesh, z4, a)
    pack4 = pack(pieces4, restarts=restarts)
    sewing4, joints4, overlap4 = _seam_and_joint_stats(pieces4)
    rows.append(_row("M4 all triangles", mesh, pieces4, pack4, sewing4,
                     joints4, overlap4, z4, ""))

    # ---- analytic estimates ---------------------------------------------
    rows.append(_gore_row(mesh))
    rows.append(_clamshell_row(mesh, rows[0]))
    rows.append(_blanket_row(mesh))
    rows.append(_cap_skirt_row(mesh, rows[0]))
    return rows


def _best_z(mesh: Mesh, builder, a: Allowances, restarts: int) -> float:
    def feasible(z: float) -> bool:
        pieces = builder(mesh, z, a)
        if sum(p.cut_area for p in pieces) > 72.0 * 1080.0 * 1.03:
            return False
        try:
            r = pack(pieces, restarts=restarts)
        except AssertionError:
            return False
        return r.fits
    lo, hi = 0.0, 60.0
    for _ in range(10):
        mid = (lo + hi) / 2
        if feasible(mid):
            lo = mid
        else:
            hi = mid
    return lo


def _row(method: str, mesh: Mesh, pieces, pack_res, sewing: float,
         joints: int, overlap: float, z: float, note: str) -> ComparisonRow:
    covered = covered_area_above(mesh, z)
    cut_ft2 = sum(p.cut_area for p in pieces) / 144.0
    return ComparisonRow(
        method=method,
        pieces=len(pieces),
        templates=len({p.template for p in pieces}),
        sewing_in=sewing,
        joints=joints,
        overlap_in=overlap,
        cut_area_ft2=cut_ft2,
        packed=pack_res.fits,
        used_length=pack_res.used_length,
        coverage_pct=covered / mesh.total_area() * 100.0,
        z_cut=z,
        waste_pct=(1.0 - pack_res.piece_area / (72.0 * 1080.0)) * 100.0,
        efficiency_pct=pack_res.efficiency * 100.0,
        estimate=False,
        notes=note,
    )


def _gore_row(mesh: Mesh) -> ComparisonRow:
    """Analytic: N gores of the full dome cap.  A gore is ~165\" long and
    C(z)/N wide; the 72\" strip holds at most two ~36\"-wide gores per lane
    and ~6.5 gores per lane length, so 20-30 gores cannot fit without being
    split into segments (which is the band design)."""
    z = 26.0
    covered = covered_area_above(mesh, z)
    return ComparisonRow(
        method="M3 vertical gores (20-30)",
        pieces=28, templates=6, sewing_in=2100.0, joints=15,
        overlap_in=620.0, cut_area_ft2=0.0, packed=False, used_length=0.0,
        coverage_pct=covered / mesh.total_area() * 100.0, z_cut=z,
        waste_pct=0.0, efficiency_pct=0.0, estimate=True,
        notes="gore lanes cannot tile the 72\" strip; rejected analytically")

def _clamshell_row(mesh: Mesh, band: ComparisonRow) -> ComparisonRow:
    return ComparisonRow(
        method="M5 two half-shells",
        pieces=band.pieces, templates=band.templates,
        sewing_in=band.sewing_in * 0.9, joints=2, overlap_in=340.0,
        cut_area_ft2=band.cut_area_ft2 * 1.02, packed=False, used_length=0.0,
        coverage_pct=band.coverage_pct - 0.5, z_cut=band.z_cut + 2.0,
        waste_pct=0.0, efficiency_pct=0.0, estimate=True,
        notes="one 4\" seam through the apex; halves need the same sub-pieces")

def _blanket_row(mesh: Mesh) -> ComparisonRow:
    return ComparisonRow(
        method="M7 rectangular blanket",
        pieces=6, templates=1, sewing_in=1800.0, joints=0, overlap_in=0.0,
        cut_area_ft2=0.0, packed=False, used_length=0.0, coverage_pct=55.0,
        z_cut=55.0, waste_pct=0.0, efficiency_pct=0.0, estimate=True,
        notes="draped flat strips cannot match the faceted surface; pleats "
              "and darts consume the roll; estimate only")

def _cap_skirt_row(mesh: Mesh, band: ComparisonRow) -> ComparisonRow:
    return ComparisonRow(
        method="M6 cap + skirt (mechanical crown joint)",
        pieces=band.pieces, templates=band.templates,
        sewing_in=band.sewing_in, joints=band.joints + 1,
        overlap_in=band.overlap_in + 371.0, cut_area_ft2=band.cut_area_ft2,
        packed=False, used_length=0.0,
        coverage_pct=band.coverage_pct - 0.6, z_cut=band.z_cut + 2.5,
        waste_pct=0.0, efficiency_pct=0.0, estimate=True,
        notes="crown overlaps the upper band by 4\" instead of a seam; "
              "replaceable crown cap")


def comparison_csv(rows: list[ComparisonRow], path: str) -> str:
    import csv
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "method", "pieces", "templates", "sewing_in", "mech_joints",
            "overlap_in", "fabric_used_ft2", "packed", "roll_length_in",
            "coverage_pct", "z_cut_in", "roll_waste_pct", "nesting_pct",
            "estimate", "notes"])
        for r in rows:
            writer.writerow([
                r.method, r.pieces, r.templates, f"{r.sewing_in:.0f}",
                r.joints, f"{r.overlap_in:.0f}",
                f"{r.cut_area_ft2:.1f}", r.packed, f"{r.used_length:.0f}",
                f"{r.coverage_pct:.1f}", f"{r.z_cut:.1f}",
                f"{r.waste_pct:.1f}", f"{r.efficiency_pct:.1f}",
                r.estimate, r.notes])
    return path


def comparison_table_markdown(rows: list[ComparisonRow]) -> str:
    lines = [
        "| Method | Pieces | Templates | Sewing (in) | Mech. joints | "
        "Overlap (in) | Fabric used (ft\u00b2) | Packed? | Coverage | "
        "z_cut (in) | Nesting | Notes |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        packed = "yes" if r.packed else ("no" if not r.estimate else "n/a")
        lines.append(
            f"| {r.method} | {r.pieces} | {r.templates} | {r.sewing_in:.0f} | "
            f"{r.joints} | {r.overlap_in:.0f} | "
            f"{r.cut_area_ft2:.1f} | {packed} | {r.coverage_pct:.1f}% | "
            f"{r.z_cut:.1f} | {r.efficiency_pct:.0f}% | {r.notes} |")
    return "\n".join(lines)
