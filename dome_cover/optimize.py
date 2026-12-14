"""Coverage optimisation: find the lowest termination plane z_cut whose
pieces provably pack inside the 72 x 1080 inch roll.
"""

from __future__ import annotations

from dataclasses import dataclass

from .mesh import Mesh, covered_area_above
from .nest import PackResult, pack_and_verify
from .pieces import Allowances, Piece, build_band_pieces


@dataclass
class OptimizationResult:
    z_cut: float
    pieces: list[Piece]
    pack: PackResult
    covered_area: float        # in^2
    coverage_pct: float        # % of the whole dome
    skirt_covered_pct: float   # % of the skirt tier
    uncovered_height: float    # inches above the base

    def summary(self, mesh: Mesh) -> str:
        lines = [
            f"termination z_cut            {self.z_cut:.2f} in above base",
            f"uncovered band height        {self.uncovered_height:.2f} in",
            f"covered dome surface         {self.covered_area / 144:.1f} ft^2"
            f"  ({self.coverage_pct:.1f}%)",
            f"skirt tier covered           {self.skirt_covered_pct:.1f}%",
            f"fabric consumed (pieces)     {self.pack.piece_area / 144:.1f} ft^2",
            f"roll length used             {self.pack.used_length:.1f} in"
            f"  (roll 1080 in)",
            f"nesting efficiency           {self.pack.efficiency * 100:.1f}%",
        ]
        return "\n".join(lines)


def optimize_band(mesh: Mesh, allowances: Allowances | None = None,
                  z_min: float = 0.0, z_max: float = 60.0,
                  restarts: int = 8, seed: int = 7,
                  roll_w: float = 72.0, roll_h: float = 1080.0,
                  builder=build_band_pieces) -> OptimizationResult:
    """Bisect the termination height; verify each candidate packs."""
    a = allowances or Allowances()

    def feasible(z: float) -> bool:
        pieces = builder(mesh, z, a)
        if sum(p.cut_area for p in pieces) > roll_w * roll_h * 1.02:
            return False  # pieces alone exceed the roll
        try:
            result = pack_and_verify(pieces, roll_w=roll_w, roll_h=roll_h,
                                     restarts=restarts, seed=seed)
        except AssertionError:
            return False
        return result.fits

    lo, hi = z_min, z_max
    for _ in range(12):
        mid = (lo + hi) / 2
        if feasible(mid):
            lo = mid
        else:
            hi = mid
    z_cut = lo
    pieces = builder(mesh, z_cut, a)
    pack = pack_and_verify(pieces, roll_w=roll_w, roll_h=roll_h,
                           restarts=restarts, seed=seed)
    assert pack.fits, "optimised layout must fit the roll"
    covered = covered_area_above(mesh, z_cut)
    total = mesh.total_area()
    skirt_total = mesh.tier_area("skirt")
    skirt_covered = covered - mesh.tier_area("crown") - mesh.tier_area("middle")
    return OptimizationResult(
        z_cut=z_cut,
        pieces=pieces,
        pack=pack,
        covered_area=covered,
        coverage_pct=covered / total * 100.0,
        skirt_covered_pct=skirt_covered / skirt_total * 100.0,
        uncovered_height=z_cut,
    )
