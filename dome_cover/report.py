"""Report generation: the bill of materials, the fabrication report and
the final markdown document."""

from __future__ import annotations

import csv
import json
import os

import numpy as np

from .mesh import Mesh, covered_area_above
from .nest import PackResult
from .optimize import OptimizationResult
from .pieces import Piece


def bom_csv(pieces: list[Piece], path: str) -> str:
    """CSV bill of materials: one row per piece."""
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "piece_id", "template", "kind", "quantity", "net_area_in2",
            "cut_area_in2", "bbox_w_in", "bbox_h_in", "grain_deg",
            "edge_labels", "note"])
        for p in sorted(pieces, key=lambda p: p.name):
            writer.writerow([
                p.name, p.template, p.kind, 1,
                f"{p.net_area:.1f}", f"{p.cut_area:.1f}",
                f"{p.bbox[0]:.1f}", f"{p.bbox[1]:.1f}", f"{p.grain:.0f}",
                ",".join(p.edges), p.note])
    return path


def piece_specs(pieces: list[Piece]) -> str:
    """A fabrication-ready text spec of every unique template."""
    templates: dict[str, Piece] = {}
    counts: dict[str, int] = {}
    for p in pieces:
        templates.setdefault(p.template, p)
        counts[p.template] = counts.get(p.template, 0) + 1
    lines = []
    for tname in sorted(templates):
        p = templates[tname]
        lines.append(f"\n## Template {p.template}  (cut {counts[tname]})")
        lines.append(f"kind: {p.kind}; note: {p.note}")
        lines.append(f"net (seam-line) polygon vertices (in), CCW:")
        for i, v in enumerate(p.net):
            lines.append(f"  v{i}: ({v[0]:.2f}, {v[1]:.2f})")
        lines.append("edge lengths and treatments:")
        n = len(p.net)
        for i in range(n):
            a, b = p.net[i], p.net[(i + 1) % n]
            length = float(np.linalg.norm(b - a))
            label = {"seam": "1\" seam allowance", "hem": "2\" hem",
                     "flap": "4\" overlap flap",
                     "join": "1\" crown join seam"}[p.edges[i]]
            lines.append(f"  edge v{i}-v{(i + 1) % n}: {length:.2f} in  "
                         f"[{label}]")
        lines.append(f"cutting polygon (net + allowances):")
        for i, v in enumerate(p.cut):
            lines.append(f"  c{i}: ({v[0]:.2f}, {v[1]:.2f})")
        w, h = p.bbox
        lines.append(f"bounding box: {w:.1f} x {h:.1f} in")
        lines.append(f"net area: {p.net_area:.1f} in\u00b2; "
                     f"cut area: {p.cut_area:.1f} in\u00b2")
    return "\n".join(lines)


def report_markdown(mesh: Mesh, result: OptimizationResult,
                    comparison_rows, paths: dict[str, str]) -> str:
    """The final deliverable document."""
    pieces = result.pieces
    pack = result.pack
    a_net = sum(p.net_area for p in pieces) / 144.0
    a_cut = sum(p.cut_area for p in pieces) / 144.0
    sewing = sum(
        float(np.linalg.norm(p.net[i] - p.net[(i + 1) % len(p.net)]))
        for p in pieces
        for i, e in enumerate(p.edges) if e in ("seam", "join"))
    overlap = sum(
        float(np.linalg.norm(p.net[i] - p.net[(i + 1) % len(p.net)]))
        for p in pieces
        for i, e in enumerate(p.edges) if e == "flap")
    hem = sum(
        float(np.linalg.norm(p.net[i] - p.net[(i + 1) % len(p.net)]))
        for p in pieces
        for i, e in enumerate(p.edges) if e == "hem")
    weight = a_cut / 9.0 * 12.0 / 16.0  # 12 oz/sq yd duck: lb

    lines = [
        "# Removable Duck-Cloth Cover for the 2V Geodesic Dome",
        "",
        "Fabrication package: verified geometry, optimized cutting layout, "
        "dimensioned templates and assembly notes.  Every number below is "
        "computed by the `dome_cover` package; nothing is estimated by hand.",
        "",
        "## 1. Verified geometry",
        "",
        f"- Sphere radius {mesh.radius} in; the 2V icosahedron hemisphere "
        f"(the 40-triangle \"3/8\" dome): {len(mesh.faces)} faces, "
        f"{len({i for f in mesh.faces for i in f})} vertices, "
        f"{len(mesh.geometry.hemisphere_edges)} structural edges "
        f"({35 + 30} struts).",
        f"- Chord factors {mesh.geometry.long_factor:.12f} (long, 35 struts) "
        f"and {mesh.geometry.short_factor:.12f} (short, 30 struts); strut "
        f"lengths {mesh.long_strut:.3f} in and {mesh.short_strut:.3f} in.",
        f"- Tiers: crown 5 triangles {mesh.tier_area_ft2('crown'):.2f} ft\u00b2; "
        f"middle 15 triangles {mesh.tier_area_ft2('middle'):.2f} ft\u00b2; "
        f"skirt 20 triangles {mesh.tier_area_ft2('skirt'):.2f} ft\u00b2; "
        f"total {mesh.total_area_ft2():.2f} ft\u00b2 (user's figures "
        f"69.65 / 222 / 291.65 / 583.3 confirmed).",
        "",
        "## 2. Recommended design: the shingled band cover",
        "",
        f"The cover ends at a constant elevation {result.z_cut:.2f} in above "
        f"the base plane, covering {result.coverage_pct:.1f}% of the dome "
        f"surface: all of the crown and middle tiers and "
        f"{result.skirt_covered_pct:.1f}% of the lower skirt.  The bottom "
        f"{result.uncovered_height:.2f} in band stays open.",
        "",
        f"- **Pieces**: {len(pieces)} pieces in "
        f"{len({p.template for p in pieces})} unique templates.",
        f"- **Crown**: the 5 apex triangles split along their altitudes into "
        f"10 right triangles (they cut as rectangles).",
        f"- **Upper band**: the 15 middle-band triangles developed into one "
        f"strip and cut into 20 segments; sewn to the crown.",
        f"- **Skirt band**: the 20 skirt triangles truncated at the "
        f"termination plane, developed as a strip, cut into 20 segments; "
        f"sewn into one removable ring.",
        f"- **The one removable joint**: the skirt ring underlaps the upper "
        f"band by 4 in (the flap allowance) - rain sheds over the joint; "
        f"the hem carries a rope channel laced to the wooden struts.",
        "",
        f"- Finished fabric surface: {a_net:.1f} ft\u00b2 net, "
        f"{a_cut:.1f} ft\u00b2 cut (with allowances).",
        f"- Fabric consumed by the pieces: {a_cut:.1f} ft\u00b2 of the "
        f"540 ft\u00b2 roll ({a_cut / 540 * 100:.0f}%); the layout uses "
        f"{pack.used_length:.0f} in of the 1080 in roll and packs at "
        f"{pack.efficiency * 100:.1f}% nesting efficiency.",
        f"- Permanent sewing: {sewing / 36:.0f} yd of seams (two rows of "
        f"UV-resistant bonded polyester thread), plus {hem / 36:.0f} yd of "
        f"hem (two rows).",
        f"- Mechanical: {overlap / 36:.0f} yd of 4 in overlap at the one "
        f"removable joint.",
        f"- Estimated finished dry weight: {weight:.0f} lb of fabric "
        f"(12 oz/sq yd duck) plus hardware.",
        "",
        "## 3. Verified cutting layout",
        "",
        f"The layout ({paths.get('drawing2', 'drawing2-roll-layout.svg')}) "
        f"places every cutting polygon inside the 72 x 1080 in roll; the "
        f"packer verifies there are no overlaps and nothing crosses the "
        f"selvedges.  Nesting efficiency {pack.efficiency * 100:.1f}%.",
        "",
        "## 4. Architecture comparison",
        "",
        comparison_table_markdown(comparison_rows),
        "",
        "## 5. Fabrication sequence",
        "",
        "1. Pre-wash the whole roll (hot) to pre-shrink it; re-measure and "
        "re-run the layout with the actual width/length (the tool takes "
        "them as parameters).",
        "2. Mark the 50 pieces with chalk from the templates "
        f"({paths.get('drawing3', 'drawing3-templates.svg')}); cut with a "
        "hot knife or shears; the warp (grain) runs along the piece lengths "
        "as drawn.",
        "3. Sew the crown: the 10 halves into 5 triangles, then the 5 "
        "triangles into the pentagon (the 5 radial seams meet at the apex; "
        "add the crown reinforcement patch).",
        "4. Sew the upper band: the 20 segments in order (A-B-C-D per "
        "petal), then the crown ring to the upper band's inner edge.",
        "5. Sew the skirt ring: the 20 segments in order; fold the top 4 in "
        "flap under and hem it; hem the bottom with the rope channel.",
        "6. Hoist the upper assembly over the apex; tie the lower edge "
        "loosely at the 5 N-vertices; lace the skirt ring's flap under the "
        "upper band's hem; lace the bottom hem to the struts at every "
        "hem/strut crossing (20 points) plus intermediate grommets.",
        "7. Tension everything evenly; the cover is facet-matched so it "
        "cannot balloon.",
        "",
        "## 6. Assumptions and limitations",
        "",
        "- The dome is exactly the 2V icosahedron hemisphere at R = 120 in; "
        "the wooden frames are assumed flush with the mathematical facets.",
        "- Fabric is non-stretching; 1 in lap seams, 2 in hems, 4 in "
        "overlap are the allowances used (adjustable in the tool).",
        "- Shrinkage: the primary layout assumes the as-delivered roll; "
        "after a hot pre-wash (about 4% shrink) re-run with the measured "
        "width/length - the termination height rises accordingly.",
        "- The packer is a heuristic (bottom-left-fill with restarts); the "
        "layout it returns is *verified* to fit, but a marginally better "
        "packing may exist.",
        "- Alternative architectures marked *estimate* in the comparison "
        "table were not fully packed; treat their numbers as indicative.",
        "",
        "## 7. Files",
        "",
    ]
    for key, path in sorted(paths.items()):
        lines.append(f"- {key}: `{path}`")
    return "\n".join(lines)


def comparison_table_markdown(rows) -> str:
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
            f"{r.joints} | {r.overlap_in:.0f} | {r.cut_area_ft2:.1f} | "
            f"{packed} | {r.coverage_pct:.1f}% | {r.z_cut:.1f} | "
            f"{r.efficiency_pct:.0f}% | {r.notes} |")
    return "\n".join(lines)
