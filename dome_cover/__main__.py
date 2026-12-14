"""Dome cover: the executable application.

    py -3.12 -m dome_cover [--out DIR] [--radius 120] [--roll WxL] ...
         [--z-cut IN] [--shrink PCT] [--restarts N] [--arch bands|petals|tri]

Builds the dome mesh, designs the cover pieces, optimizes the termination
height, verifies the packing on the roll, and exports the drawings (SVG),
the cutting layout (DXF), the bill of materials (CSV), the comparison table
(CSV/Markdown) and the fabrication report (Markdown).  Configurations are
stored in SQLite (dome_cover.sqlite) for re-runs.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import time


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dome_cover")
    parser.add_argument("--out", default=None,
                        help="output folder (default: ./dome_cover_output)")
    parser.add_argument("--radius", type=float, default=120.0,
                        help="sphere radius in inches (default 120)")
    parser.add_argument("--roll-w", type=float, default=72.0)
    parser.add_argument("--roll-l", type=float, default=1080.0)
    parser.add_argument("--seam", type=float, default=1.0)
    parser.add_argument("--hem", type=float, default=2.0)
    parser.add_argument("--flap", type=float, default=4.0)
    parser.add_argument("--z-cut", type=float, default=None,
                        help="fixed termination height (skip optimization)")
    parser.add_argument("--shrink", type=float, default=0.0,
                        help="shrinkage percent applied to the roll "
                             "(pre-washed fabric)")
    parser.add_argument("--restarts", type=int, default=8)
    parser.add_argument("--arch", default="bands",
                        choices=["bands", "petals", "triangles"],
                        help="covering architecture")
    args = parser.parse_args(argv)

    from .mesh import build_mesh
    from .pieces import Allowances, build_band_pieces, build_petal_pieces, \
        build_triangle_pieces
    from .nest import pack_and_verify
    from .optimize import optimize_band
    from .drawings import Drawings
    from .report import bom_csv, piece_specs, report_markdown
    from .compare import compare, comparison_csv

    out_dir = args.out or "dome_cover_output"
    os.makedirs(out_dir, exist_ok=True)

    roll_w = args.roll_w * (1.0 - args.shrink / 100.0)
    roll_l = args.roll_l * (1.0 - args.shrink / 100.0)
    allowances = Allowances(seam=args.seam, hem=args.hem, flap=args.flap)
    mesh = build_mesh(args.radius)

    builder = {"bands": build_band_pieces, "petals": build_petal_pieces,
               "triangles": build_triangle_pieces}[args.arch]

    t0 = time.time()
    if args.z_cut is not None:
        z_cut = args.z_cut
        pieces = builder(mesh, z_cut, allowances)
        pack = pack_and_verify(pieces, roll_w=roll_w, roll_h=roll_l,
                               restarts=args.restarts)
        from .optimize import OptimizationResult
        from .mesh import covered_area_above
        covered = covered_area_above(mesh, z_cut)
        result = OptimizationResult(
            z_cut=z_cut, pieces=pieces, pack=pack, covered_area=covered,
            coverage_pct=covered / mesh.total_area() * 100,
            skirt_covered_pct=(covered - mesh.tier_area("crown")
                               - mesh.tier_area("middle"))
            / mesh.tier_area("skirt") * 100,
            uncovered_height=z_cut)
    else:
        result = optimize_band(mesh, allowances, restarts=args.restarts,
                               roll_w=roll_w, roll_h=roll_l,
                               builder=builder)

    pieces = result.pieces
    pack = result.pack
    print(result.summary(mesh))
    print(f"optimization+packing took {time.time() - t0:.1f}s")

    drawings = Drawings(out_dir=out_dir, mesh=mesh, pieces=pieces,
                        pack=pack, z_cut=result.z_cut,
                        roll_w=roll_w, roll_h=roll_l)
    rows_compare = compare(mesh, restarts=max(4, args.restarts // 2))
    paths = drawings.render_all(comparison_rows=rows_compare)
    paths["dxf"] = drawings.export_dxf(os.path.join(out_dir, "cutting.dxf"))
    paths["bom"] = bom_csv(pieces, os.path.join(out_dir, "bom.csv"))
    paths["specs"] = os.path.join(out_dir, "templates.txt")
    with open(paths["specs"], "w") as f:
        f.write(piece_specs(pieces))

    paths["comparison"] = comparison_csv(rows_compare,
                                         os.path.join(out_dir, "comparison.csv"))

    report = report_markdown(mesh, result, rows_compare, paths)
    paths["report"] = os.path.join(out_dir, "report.md")
    with open(paths["report"], "w") as f:
        f.write(report)

    _save_config(args, result, paths, out_dir)
    print("outputs:")
    for key, path in sorted(paths.items()):
        print(f"  {key}: {path}")
    return 0


def _save_config(args, result, paths: dict[str, str], out_dir: str) -> None:
    import json
    db = os.path.join(out_dir, "configs.sqlite")
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE IF NOT EXISTS configs ("
                 "id INTEGER PRIMARY KEY AUTOINCREMENT,"
                 "created TEXT, arch TEXT, radius REAL, roll_w REAL,"
                 "roll_l REAL, seam REAL, hem REAL, flap REAL,"
                 "shrink REAL, z_cut REAL, coverage_pct REAL,"
                 "nesting_pct REAL, paths TEXT)")
    conn.execute(
        "INSERT INTO configs (created, arch, radius, roll_w, roll_l, seam,"
        " hem, flap, shrink, z_cut, coverage_pct, nesting_pct, paths)"
        " VALUES (datetime('now'), ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (args.arch, args.radius, args.roll_w, args.roll_l, args.seam,
         args.hem, args.flap, args.shrink, result.z_cut,
         result.coverage_pct, result.pack.efficiency * 100,
         json.dumps(paths)))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    sys.exit(main())
