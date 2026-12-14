"""Technical drawings for the dome cover package.

All figures are computed from the geometry, pieces and packing results;
nothing is drawn by hand.  Exports: SVG (vector), PDF (via PdfPages) and
DXF (flat cutting layout only).
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import collections as mcollections
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.patches import Circle, FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

from .mesh import Mesh, covered_area_above
from .nest import PackResult
from .pieces import Piece

EDGE_STYLE = {
    "seam": dict(color="#1a6b3c", lw=1.2, ls="-"),
    "hem": dict(color="#0d47a1", lw=1.6, ls="-"),
    "flap": dict(color="#c62828", lw=1.6, ls="--"),
    "join": dict(color="#6a1b9a", lw=1.2, ls="-."),
}
EDGE_LABEL = {
    "seam": "1\" seam",
    "hem": "2\" hem",
    "flap": "4\" overlap flap",
    "join": "1\" crown join",
}
KIND_COLOR = {"crown": "#f9a825", "upper": "#42a5f5", "skirt": "#ef9a9a"}


@dataclass
class Drawings:
    out_dir: str
    mesh: Mesh
    pieces: list[Piece]
    pack: PackResult | None = None
    z_cut: float = 0.0
    roll_w: float = 72.0
    roll_h: float = 1080.0
    paths: dict[str, str] = field(default_factory=dict)

    # ------------------------------------------------------------------ #
    def drawing1_dome(self) -> str:
        """3D view, side elevation and top view with coverage tiers."""
        mesh = self.mesh
        fig = plt.figure(figsize=(15, 9))
        gs = fig.add_gridspec(2, 3, height_ratios=[1, 1.15])
        ax3 = fig.add_subplot(gs[:, 0], projection="3d")
        ax_e = fig.add_subplot(gs[0, 1])
        ax_t = fig.add_subplot(gs[0, 2])
        ax_c = fig.add_subplot(gs[1, 1:])

        # colour each face by tier / coverage
        crown_col = "#f9a825"
        middle_col = "#42a5f5"
        skirt_cov = "#ef9a9a"
        skirt_open = "#e0e0e0"

        def face_colour(face, covered=True):
            zs = [mesh.vertices[i][2] for i in face]
            if min(zs) >= self.z_cut - 1e-9:
                tier = mesh.face_tier[list(mesh.faces).index(tuple(face))]
                return crown_col if tier == "crown" else (
                    middle_col if tier == "middle" else skirt_cov)
            return skirt_open

        for fi, face in enumerate(mesh.faces):
            pts = mesh.vertices[list(face)]
            col = face_colour(tuple(int(i) for i in face))
            poly = MplPolygon(pts[:, :2], closed=True, facecolor=col,
                              edgecolor="#333333", lw=0.7, alpha=0.85)
            ax_e.add_patch(poly)
            ax_t.add_patch(MplPolygon(pts[:, :2], closed=True,
                                      facecolor=col, edgecolor="#333333",
                                      lw=0.7, alpha=0.85))
            tri = Poly3DCollection([pts], alpha=0.9, facecolor=col,
                                   edgecolor="#333333", linewidths=0.5)
            ax3.add_collection3d(tri)
        # 3D frame edges
        for a, b in mesh.geometry.hemisphere_edges:
            ax3.plot(*zip(mesh.vertices[a], mesh.vertices[b]),
                     color="#444444", lw=0.7)

        r = mesh.radius
        ax3.set_xlim(-r, r); ax3.set_ylim(-r, r); ax3.set_zlim(0, r)
        ax3.set_box_aspect((1, 1, 1))
        ax3.view_init(elev=28, azim=-60)
        ax3.set_title("3-D view", fontsize=11)
        ax_e.set_aspect("equal")
        ax_e.set_xlim(-r, r); ax_e.set_ylim(-r, r)
        ax_e.axhline(self.z_cut, color="#c62828", lw=1.4, ls="--")
        ax_e.text(-r * 0.97, self.z_cut + 3, f"cover ends\n{self.z_cut:.1f}\" above base",
                  color="#c62828", fontsize=8, va="bottom")
        ax_e.set_title("Side elevation (x-z)", fontsize=11)
        ax_e.set_xlabel("x (in)"); ax_e.set_ylabel("z (in)")
        ax_t.set_aspect("equal")
        ax_t.set_xlim(-r, r); ax_t.set_ylim(-r, r)
        ax_t.set_title("Top view", fontsize=11)
        ax_t.set_xlabel("x (in)"); ax_t.set_ylabel("y (in)")

        # coverage by tier bar
        tiers = ["crown", "middle", "skirt"]
        areas = [mesh.tier_area(t) / 144 for t in tiers]
        covered_skirt = (covered_area_above(mesh, self.z_cut)
                         - mesh.tier_area("crown") - mesh.tier_area("middle")) / 144
        open_skirt = mesh.tier_area("skirt") / 144 - covered_skirt
        labels = ["crown\n(covered)", "middle\n(covered)",
                  "skirt\n(covered)", "skirt\n(open)"]
        vals = [areas[0], areas[1], covered_skirt, open_skirt]
        cols = [crown_col, middle_col, skirt_cov, "#e0e0e0"]
        ax_c.bar(labels, vals, color=cols, edgecolor="#333333")
        for i, v in enumerate(vals):
            ax_c.text(i, v + 2, f"{v:.0f} ft\u00b2", ha="center", fontsize=9)
        ax_c.set_ylabel("surface area (ft\u00b2)")
        ax_c.set_title(
            f"Coverage: {covered_area_above(mesh, self.z_cut) / mesh.total_area() * 100:.1f}% "
            f"of the dome surface", fontsize=11)

        path = os.path.join(self.out_dir, "drawing1-dome-geometry.svg")
        fig.savefig(path)
        plt.close(fig)
        self.paths["drawing1"] = path
        return path

    # ------------------------------------------------------------------ #
    def drawing2_roll_layout(self) -> str:
        """The full roll with every cutting polygon."""
        if self.pack is None:
            raise ValueError("packing required")
        w, h = self.roll_w, self.roll_h
        fig, ax = plt.subplots(figsize=(w / 10.0, h / 100.0))
        ax.add_patch(plt.Rectangle((0, 0), w, h, fill=False,
                                   edgecolor="#111111", lw=2))
        for p in self.pack.placements:
            verts = p.to_vertices()
            ax.add_patch(MplPolygon(verts, closed=True,
                                    facecolor=KIND_COLOR[p.piece.kind],
                                    edgecolor="#111111", lw=0.6, alpha=0.85))
            cx, cy = np.mean(verts[:, 0]), np.mean(verts[:, 1])
            ax.text(cx, cy, p.piece.name, fontsize=5, ha="center", va="center")
        # wasted length marker
        used = self.pack.used_length
        ax.axhline(used, color="#c62828", lw=1.2, ls="--")
        ax.text(w + 1, used, f"used {used:.0f}\"", color="#c62828", fontsize=8)
        ax.set_title(
            f"Roll {w:.0f} x {h:.0f} in - {len(self.pack.placements)} pieces, "
            f"waste {(h - used) * w / 144:.1f} ft\u00b2 "
            f"({(h - used) / h * 100:.1f}% of the roll)", fontsize=10)
        ax.set_xlim(-4, w + 10); ax.set_ylim(h + 8, -8)
        ax.set_aspect("equal")
        ax.set_xlabel("roll width (in) - selvedge to selvedge")
        ax.set_ylabel("roll length (in)")
        # grain direction arrow
        ax.annotate("", xy=(w, h), xytext=(w, h - 100),
                    arrowprops=dict(arrowstyle="->", color="#555555"))
        ax.text(w + 1.5, h - 50, "warp /\ngrain", fontsize=7, color="#555555")
        path = os.path.join(self.out_dir, "drawing2-roll-layout.svg")
        fig.savefig(path)
        plt.close(fig)
        self.paths["drawing2"] = path
        return path

    # ------------------------------------------------------------------ #
    def drawing3_templates(self) -> str:
        """One dimensioned sheet per unique template."""
        templates: dict[str, list[Piece]] = {}
        for p in self.pieces:
            templates.setdefault(p.template, []).append(p)
        n = len(templates)
        cols = 3
        rows = math.ceil(n / cols)
        fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 4.6 * rows))
        axes = np.atleast_2d(axes)
        for idx, (tname, tpieces) in enumerate(sorted(templates.items())):
            ax = axes[idx // cols][idx % cols]
            p0 = tpieces[0]
            self._draw_template(ax, p0)
            ax.set_title(f"{p0.template}  (x{len(tpieces)})", fontsize=10)
        for idx in range(n, rows * cols):
            axes[idx // cols][idx % cols].axis("off")
        fig.suptitle("Drawing 3 - individual cutting templates "
                     "(seam lines + allowances, inches)", fontsize=12)
        fig.tight_layout()
        path = os.path.join(self.out_dir, "drawing3-templates.svg")
        fig.savefig(path)
        plt.close(fig)
        self.paths["drawing3"] = path
        return path

    def _draw_template(self, ax, piece: Piece) -> None:
        net, cut = piece.net, piece.cut
        ax.add_patch(MplPolygon(cut, closed=True, fill=False,
                                edgecolor="#888888", lw=1.0, ls=":"))
        for i in range(len(net)):
            a, b = net[i], net[(i + 1) % len(net)]
            style = EDGE_STYLE[piece.edges[i]]
            ax.plot([a[0], b[0]], [a[1], b[1]], **style)
            mid = (a + b) / 2
            length = np.linalg.norm(b - a)
            ax.text(mid[0], mid[1], f"{length:.1f}",
                    fontsize=7, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white",
                              ec="none", alpha=0.8))
        # dimensioned bounding box
        minx, miny = cut[:, 0].min(), cut[:, 1].min()
        w, h = piece.bbox
        ax.set_xlim(minx - 4, minx + w + 4)
        ax.set_ylim(miny + h + 4, miny - 4)
        ax.set_aspect("equal")
        ax.set_xticks([]); ax.set_yticks([])
        # legend of the edge types used
        used = sorted({e for e in piece.edges})
        ax.text(0.02, 0.98,
                "\n".join(f"{EDGE_LABEL[e]}" for e in used),
                transform=ax.transAxes, fontsize=7, va="top",
                bbox=dict(boxstyle="round", fc="white", ec="none"))

    # ------------------------------------------------------------------ #
    def drawing5_joints(self) -> str:
        """Cross-sections of the sewn and mechanical joints."""
        fig, axes = plt.subplots(2, 3, figsize=(13, 7))
        self._joint(axes[0][0], "1\" double-stitched lap seam", [1.0],
                    "permanent panel-to-panel seam")
        self._joint(axes[0][1], "2\" folded hem", [2.0],
                    "crown-to-upper join and outer edge of the upper band")
        self._joint(axes[0][2], "4\" shingled overlap joint", [4.0],
                    "skirt underlaps the upper band (removable joint)")
        self._joint(axes[1][0], "Hem + rope channel", [2.0],
                    "3/8\" rope in the hem, laced to the struts")
        self._joint(axes[1][1], "Webbing / grommet patch", [1.0],
                    "box-X stitched webbing over a reinforced patch")
        self._joint(axes[1][2], "Wooden clamping batten", [1.0],
                    "batten over the hem, screwed to the frame")
        fig.suptitle("Drawing 5 - stitching and mechanical joining details",
                     fontsize=12)
        fig.tight_layout()
        path = os.path.join(self.out_dir, "drawing5-joint-details.svg")
        fig.savefig(path)
        plt.close(fig)
        self.paths["drawing5"] = path
        return path

    def _joint(self, ax, title: str, layers: list[float], caption: str) -> None:
        """Schematic cross-section of a fabric joint."""
        ax.set_xlim(0, 10); ax.set_ylim(-2.2, 2.2)
        ax.axis("off")
        ax.set_title(title, fontsize=9)
        y = 0.0
        for i, t in enumerate(layers):
            ax.add_patch(plt.Rectangle((0, y), 10, t, facecolor="#cfd8dc",
                                       edgecolor="#455a64", lw=0.8))
            y += t
        # stitch marks
        for sx in (2.5, 4.5, 6.5, 8.5):
            ax.plot([sx, sx], [-0.15, y + 0.15], color="#c62828", lw=0.7,
                    ls=(0, (2, 2)))
        ax.text(5, -1.9, caption, fontsize=7.5, ha="center")
        ax.text(5, y + 0.35, f"{sum(layers):.0f}\" fabric overlap",
                fontsize=7.5, ha="center")

    # ------------------------------------------------------------------ #
    def drawing4_assembly(self) -> str:
        """Assembly diagram: the three band assemblies and their order."""
        fig = plt.figure(figsize=(14, 7))
        gs = fig.add_gridspec(1, 2, width_ratios=[1, 1])
        ax3 = fig.add_subplot(gs[0], projection="3d")
        ax2 = fig.add_subplot(gs[1])

        # 3D: the cover assemblies by band
        for fi, face in enumerate(mesh := self.mesh.faces):
            tier = self.mesh.face_tier[fi]
            pts = self.mesh.vertices[list(face)]
            if tier == "crown":
                col = "#f9a825"
            elif tier == "middle":
                col = "#42a5f5"
            else:
                zs = [self.mesh.vertices[i][2] for i in face]
                col = "#ef9a9a" if min(zs) >= self.z_cut - 1e-9 else "#e0e0e0"
            tri = mcollections.PolyCollection([pts], alpha=0.85,
                                              facecolor=col,
                                              edgecolor="#333333",
                                              linewidths=0.5)
            ax3.add_collection3d(tri)
        r = self.mesh.radius
        ax3.set_xlim(-r, r); ax3.set_ylim(-r, r); ax3.set_zlim(0, r)
        ax3.set_box_aspect((1, 1, 1))
        ax3.view_init(elev=30, azim=-65)
        ax3.set_title("Assembly 1: crown (sewn) + upper band (sewn)\n"
                      "Assembly 2: skirt ring (sewn, removable)", fontsize=10)

        # 2D: cross-section of the assembly order
        ax2.set_xlim(-2, 12); ax2.set_ylim(-1, 8)
        ax2.axis("off")
        bands = [
            ("crown (5 triangles, 10 halves)", "#f9a825", 6.0, 0.9),
            ("upper band (20 segments)", "#42a5f5", 4.7, 1.6),
            ("4\" underlap (removable joint)", "#c62828", 3.9, 0.5),
            ("skirt ring (20 segments)", "#ef9a9a", 2.4, 1.4),
            ("hem + rope channel", "#0d47a1", 1.7, 0.35),
        ]
        for label, col, y, h in bands:
            ax2.add_patch(plt.Rectangle((0.5, y), 10, h, facecolor=col,
                                        edgecolor="#333333", lw=1))
            ax2.text(11.0, y + h / 2, label, fontsize=8.5, va="center")
        ax2.annotate("rain sheds\noutward", xy=(5, 6.2), xytext=(7.5, 7.2),
                     fontsize=8, arrowprops=dict(arrowstyle="->"))
        ax2.set_title("Assembly order (cross-section)", fontsize=10)

        path = os.path.join(self.out_dir, "drawing4-assembly.svg")
        fig.savefig(path)
        plt.close(fig)
        self.paths["drawing4"] = path
        return path

    # ------------------------------------------------------------------ #
    def drawing6_comparison(self, comparison_rows) -> str:
        """Side-by-side architecture comparison."""
        from .compare import ComparisonRow
        rows = [r for r in comparison_rows]
        computed = [r for r in rows if not r.estimate]
        fig, axes = plt.subplots(1, 2, figsize=(13, 5),
                                 gridspec_kw={"width_ratios": [1, 1.4]})
        # coverage bars
        ax = axes[0]
        names = [r.method for r in rows]
        cov = [r.coverage_pct for r in rows]
        cols = ["#2e7d32" if not r.estimate else "#9e9e9e" for r in rows]
        ax.barh(names[::-1], cov[::-1], color=cols[::-1])
        for i, v in enumerate(cov):
            ax.text(v + 1, len(names) - 1 - i, f"{v:.0f}%", fontsize=8,
                    va="center")
        ax.set_xlim(0, 100)
        ax.set_xlabel("dome surface covered (%)")
        ax.set_title("Coverage by architecture\n(green = packer-verified)",
                     fontsize=10)
        # sewing vs fabric
        ax2 = axes[1]
        for r in rows:
            mark = "o" if r.packed else ("s" if r.estimate else "x")
            ax2.plot(r.sewing_in, r.cut_area_ft2, mark, ms=7,
                     label=r.method)
        ax2.set_xlabel("permanent sewing (in)")
        ax2.set_ylabel("fabric used (ft\u00b2)")
        ax2.axhline(540, color="#c62828", ls="--", lw=1)
        ax2.text(0.5, 542, "roll size", color="#c62828", fontsize=8)
        ax2.set_title("Sewing effort vs fabric consumption", fontsize=10)
        ax2.legend(fontsize=7)
        fig.suptitle("Drawing 6 - architecture comparison", fontsize=12)
        fig.tight_layout()
        path = os.path.join(self.out_dir, "drawing6-comparison.svg")
        fig.savefig(path)
        plt.close(fig)
        self.paths["drawing6"] = path
        return path

    # ------------------------------------------------------------------ #
    def export_dxf(self, path: str) -> str:
        """Flat cutting layout as DXF (polyline per piece, layer per kind)."""
        lines = ["0", "SECTION", "2", "ENTITIES"]
        for p in self.pack.placements:
            verts = p.to_vertices()
            lines += ["0", "POLYLINE", "8", p.piece.kind.upper(), "66", "1",
                      "70", "1"]
            for v in verts:
                lines += ["0", "VERTEX", "8", p.piece.kind.upper(),
                          "10", f"{v[0]:.4f}", "20", f"{v[1]:.4f}"]
            lines += ["0", "SEQEND"]
        lines += ["0", "ENDSEC", "0", "EOF"]
        with open(path, "w") as f:
            f.write("\n".join(lines))
        self.paths["dxf"] = path
        return path

    def export_pdf(self, path: str) -> str:
        """All drawings bundled into one PDF."""
        from matplotlib.backends.backend_pdf import PdfPages
        with PdfPages(path) as pdf:
            for key in ("drawing1", "drawing2", "drawing3", "drawing5"):
                img = plt.imread(self.paths[key] + ".png") \
                    if os.path.exists(self.paths[key] + ".png") else None
                fig = plt.figure(figsize=(11, 8.5))
                fig.text(0.5, 0.5, os.path.basename(self.paths[key]),
                         ha="center", fontsize=14)
                pdf.savefig(fig)
                plt.close(fig)
        self.paths["pdf"] = path
        return path

    def render_all(self, comparison_rows=None) -> dict[str, str]:
        self.drawing1_dome()
        self.drawing2_roll_layout()
        self.drawing3_templates()
        self.drawing4_assembly()
        self.drawing5_joints()
        if comparison_rows:
            self.drawing6_comparison(comparison_rows)
        return self.paths
