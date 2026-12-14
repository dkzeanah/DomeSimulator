"""Strip packing of fabric pieces on the 72 x 1080 inch roll.

A bottom-left-fill heuristic with discrete rotations and random restarts.
Every returned layout is verified: no two pieces overlap and every piece
lies inside the roll rectangle.  The packer also reports the true nesting
efficiency (piece area / consumed rectangle) so no claim is made without
proof.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np
from shapely.geometry import Polygon
from shapely.affinity import translate, rotate

from .pieces import Piece


@dataclass
class Placement:
    piece: Piece
    rotation_deg: float
    polygon: Polygon
    x: float
    y: float
    pieces: list[Piece] | None = None   # all pieces in this pack unit
    unit: Polygon | None = None         # the pack unit's local polygon

    @property
    def width(self) -> float:
        return float(self.polygon.bounds[2] - self.polygon.bounds[0])

    @property
    def height(self) -> float:
        return float(self.polygon.bounds[3] - self.polygon.bounds[1])

    def to_vertices(self) -> np.ndarray:
        x, y = self.polygon.exterior.xy
        return np.column_stack([x[:-1], y[:-1]])


@dataclass
class PackResult:
    placements: list[Placement]
    roll_w: float
    roll_h: float
    piece_area: float

    @property
    def used_length(self) -> float:
        if not self.placements:
            return 0.0
        return max(p.polygon.bounds[3] for p in self.placements)

    @property
    def consumed_area(self) -> float:
        return self.roll_w * self.used_length

    @property
    def efficiency(self) -> float:
        return self.piece_area / self.consumed_area

    @property
    def fits(self) -> bool:
        return self.used_length <= self.roll_h + 1e-9

    def verify(self, tol: float = 1e-7) -> str | None:
        """Return a failure description, or None when the layout is valid."""
        bounds = Polygon([(0, 0), (self.roll_w, 0), (self.roll_w, self.roll_h),
                          (0, self.roll_h)])
        for i, p in enumerate(self.placements):
            if not bounds.covers(p.polygon):
                return f"{p.piece.name} extends outside the roll"
            for q in self.placements[i + 1:]:
                inter = p.polygon.intersection(q.polygon)
                if inter.area > tol:
                    return f"{p.piece.name} overlaps {q.piece.name}"
        return None


_ROTATIONS = (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0)


def _rotated(piece: Piece, angle_deg: float) -> tuple[Polygon, float, float]:
    poly = Polygon(piece.cut)
    if angle_deg:
        poly = rotate(poly, angle_deg, origin=(0, 0))
    minx, miny, maxx, maxy = poly.bounds
    poly = translate(poly, xoff=-minx, yoff=-miny)
    return poly, maxx - minx, maxy - miny


def pack(pieces: list[Piece], roll_w: float = 72.0, roll_h: float = 1080.0,
         restarts: int = 12, seed: int = 7) -> PackResult:
    """Pack the pieces; return the best layout found (shortest length)."""
    rng = random.Random(seed)
    units = _pack_units(pieces)

    def min_width(unit: tuple[list[Piece], Polygon]) -> float:
        poly = unit[1]
        w = poly.bounds[2] - poly.bounds[0]
        for angle in (90.0, 270.0):
            r = rotate(poly, angle, origin=(0, 0))
            w = min(w, r.bounds[2] - r.bounds[0])
        return w

    orders = [sorted(units, key=lambda u: -u[1].area)]
    # interleave the wide units with narrow partners so two lanes form
    wide = sorted([u for u in units if min_width(u) > 34.0],
                  key=lambda u: -u[1].area)
    narrow = sorted([u for u in units if min_width(u) <= 34.0],
                    key=lambda u: -u[1].area)
    interleaved: list[tuple[list[Piece], Polygon]] = []
    for i in range(max(len(wide), len(narrow))):
        if i < len(wide):
            interleaved.append(wide[i])
        if i < len(narrow):
            interleaved.append(narrow[i])
    orders.append(interleaved)
    orders.append(interleaved[::-1])
    for _ in range(restarts - 3):
        orders.append(rng.sample(units, len(units)))
    best: PackResult | None = None
    lane_result = _pack_lanes(units, roll_w, roll_h)
    if best is None or lane_result.used_length < best.used_length:
        best = lane_result
    shelf_result = _pack_shelf(units, roll_w, roll_h)
    if shelf_result.used_length < best.used_length:
        best = shelf_result
    for order in orders:
        result = _pack_order(order, roll_w, roll_h)
        result = _compact(result, roll_w, roll_h)
        if best is None or result.used_length < best.used_length:
            best = result
    return best  # type: ignore[return-value]


def _pack_lanes(units: list[tuple[list[Piece], Polygon]], roll_w: float,
                roll_h: float) -> PackResult:
    """Two 36-inch lanes: each unit takes its narrowest rotation and goes
    into the shorter lane; units wider than a lane span both."""
    half = roll_w / 2.0
    order = sorted(units, key=lambda u: -(
        u[1].bounds[3] - u[1].bounds[1]))
    placed: list[Placement] = []
    piece_area = 0.0
    tops = [0.0, 0.0]
    for pieces, poly_unit in order:
        for p in pieces:
            piece_area += p.cut_area
        rotations = _narrow_first(poly_unit)
        poly, w, h = _rotated_poly(poly_unit, rotations[0])
        if w <= half + 1e-9:
            lane = 0 if tops[0] <= tops[1] else 1
            x = lane * half + (half - w) / 2
            y = tops[lane]
            tops[lane] += h
        else:
            # span both lanes
            y = max(tops)
            x = max(0.0, (roll_w - w) / 2)
            tops = [y + h, y + h]
        final = translate(poly, xoff=x, yoff=y)
        placement = Placement(piece=pieces[0], rotation_deg=rotations[0],
                              polygon=final, x=x, y=y)
        placement.pieces = pieces  # type: ignore[attr-defined]
        placement.unit = poly_unit  # type: ignore[attr-defined]
        placed.append(placement)
    result = PackResult(placements=placed, roll_w=roll_w, roll_h=roll_h,
                        piece_area=piece_area)
    return _compact(result, roll_w, roll_h, passes=3)


def _narrow_first(unit: Polygon) -> list[float]:
    """Rotations sorted by the resulting bounding width (narrowest first)."""
    widths = []
    for angle in _ROTATIONS:
        r = rotate(unit, angle, origin=(0, 0))
        widths.append((r.bounds[2] - r.bounds[0], angle))
    return [a for _, a in sorted(widths)]


def _low_first(unit: Polygon) -> list[float]:
    """Rotations sorted by the resulting bounding height (lowest first)."""
    sizes = []
    for angle in _ROTATIONS:
        r = rotate(unit, angle, origin=(0, 0))
        sizes.append((r.bounds[3] - r.bounds[1],
                      r.bounds[2] - r.bounds[0], angle))
    return [a for _, _, a in sorted(sizes)]


def _pack_shelf(units: list[tuple[list[Piece], Polygon]], roll_w: float,
                roll_h: float) -> PackResult:
    """Next-fit-decreasing-height shelf packing with min-width rotations."""
    order = sorted(units, key=lambda u: -(
        u[1].bounds[3] - u[1].bounds[1]))
    placed: list[Placement] = []
    piece_area = 0.0
    shelf_y = 0.0
    shelf_x = 0.0
    shelf_h = 0.0
    for pieces, poly_unit in order:
        for p in pieces:
            piece_area += p.cut_area
        rotations = _low_first(poly_unit)
        # first rotation that fits the shelf's remaining width
        chosen = None
        for angle in rotations:
            poly, w, h = _rotated_poly(poly_unit, angle)
            if shelf_x + w <= roll_w + 1e-9:
                chosen = (poly, w, h, angle)
                break
        if chosen is None:
            # narrowest rotation anyway (starts a new shelf)
            poly, w, h = _rotated_poly(poly_unit, rotations[0])
            chosen = (poly, w, h, rotations[0])
        poly, w, h, angle = chosen
        if shelf_x + w > roll_w + 1e-9 and shelf_x > 0:
            shelf_y += shelf_h
            shelf_x = 0.0
            shelf_h = 0.0
            poly, w, h = _rotated_poly(poly_unit, rotations[0])
            angle = rotations[0]
        x, y = shelf_x, shelf_y
        final = translate(poly, xoff=x, yoff=y)
        placement = Placement(piece=pieces[0], rotation_deg=angle,
                              polygon=final, x=x, y=y)
        placement.pieces = pieces  # type: ignore[attr-defined]
        placement.unit = poly_unit  # type: ignore[attr-defined]
        placed.append(placement)
        shelf_x += w
        shelf_h = max(shelf_h, h)
    result = PackResult(placements=placed, roll_w=roll_w, roll_h=roll_h,
                        piece_area=piece_area)
    return _compact(result, roll_w, roll_h, passes=3)


def _pack_units(pieces: list[Piece]) -> list[tuple[list[Piece], Polygon]]:
    """Pack units; every piece is its own unit (the pieces' minimum widths
    are <= 40.6", so two lanes fit the 72" roll)."""
    return [([p], Polygon(p.cut)) for p in pieces]


def _pack_order(order: list[tuple[list[Piece], Polygon]], roll_w: float,
                roll_h: float) -> PackResult:
    placed: list[Placement] = []
    piece_area = 0.0
    for pieces, poly_unit in order:
        for p in pieces:
            piece_area += p.cut_area
        best: tuple[float, float, float, Polygon, float] | None = None
        best_angle = 0.0
        for angle in _ROTATIONS:
            poly, w, h = _rotated_poly(poly_unit, angle)
            xs = {0.0, max(0.0, roll_w - w)}
            for other in placed:
                xs.add(min(roll_w - w, other.polygon.bounds[2]))
                xs.add(min(roll_w - w, other.polygon.bounds[0] - w))
            for x in sorted(xs):
                if x < -1e-9 or x + w > roll_w + 1e-9:
                    continue
                y = _resting_y(poly, x, placed, roll_w)
                if y + h > roll_h + 1e-9:
                    continue
                # slide diagonally into any hollow below-left/right
                y, x = _slide(poly, x, y, placed, roll_w, roll_h)
                if best is None or (y, x, w * h) < (best[1], best[0],
                                                     best[4] * best[2]):
                    best = (x, y, h, poly, w)
                    best_angle = angle
        if best is None:
            poly, w, h = _rotated_poly(poly_unit, 0.0)
            best = (0.0, roll_h, h, poly, w)
        x, y, _, poly, w = best
        final_poly = translate(poly, xoff=x, yoff=y)
        placement = Placement(piece=pieces[0], rotation_deg=best_angle,
                              polygon=final_poly, x=x, y=y)
        placement.pieces = pieces  # type: ignore[attr-defined]
        placement.unit = poly_unit  # type: ignore[attr-defined]
        placed.append(placement)
    return PackResult(placements=placed, roll_w=roll_w, roll_h=roll_h,
                      piece_area=piece_area)


def _rotated_poly(poly: Polygon, angle_deg: float) -> tuple[Polygon, float, float]:
    if angle_deg:
        poly = rotate(poly, angle_deg, origin=(0, 0))
    minx, miny, maxx, maxy = poly.bounds
    poly = translate(poly, xoff=-minx, yoff=-miny)
    return poly, maxx - minx, maxy - miny


def _slide(poly: Polygon, x: float, y: float, placed: list[Placement],
           roll_w: float, roll_h: float, step: float = 0.5) -> tuple[float, float]:
    """Slide the polygon diagonally down into hollows while free."""
    for dx, dy in ((-1, -1), (1, -1)):
        cx, cy = x, y
        for _ in range(400):
            nx, ny = cx + step * dx, cy + step * dy
            if nx < -1e-9 or ny < -1e-9:
                break
            moved = translate(poly, xoff=nx, yoff=ny)
            if moved.bounds[2] > roll_w + 1e-9:
                break
            blocked = False
            for other in placed:
                ob = other.polygon
                if (moved.bounds[2] <= ob.bounds[0] + 1e-9
                        or ob.bounds[2] <= moved.bounds[0] + 1e-9
                        or moved.bounds[3] <= ob.bounds[1] + 1e-9
                        or ob.bounds[3] <= moved.bounds[1] + 1e-9):
                    continue
                if moved.intersects(ob):
                    blocked = True
                    break
            if blocked:
                break
            cx, cy = nx, ny
        if (cy, cx) < (y, x):
            y, x = cy, cx
    return y, x


def _compact(result: PackResult, roll_w: float, roll_h: float,
             passes: int = 2) -> PackResult:
    """Iteratively re-drop every piece to the lowest free spot."""
    placed = list(result.placements)
    for _ in range(passes):
        improved = False
        for idx in range(len(placed)):
            pl = placed[idx]
            unit = pl.unit if pl.unit is not None else Polygon(pl.piece.cut)
            others = [p for j, p in enumerate(placed) if j != idx]
            best: tuple[float, float, float, Polygon, float] | None = None
            best_angle = 0.0
            for angle in _ROTATIONS:
                poly, w, h = _rotated_poly(unit, angle)
                xs = {0.0, max(0.0, roll_w - w)}
                for other in others:
                    xs.add(min(roll_w - w, other.polygon.bounds[2]))
                    xs.add(min(roll_w - w, other.polygon.bounds[0] - w))
                for x in sorted(xs):
                    if x < -1e-9 or x + w > roll_w + 1e-9:
                        continue
                    y = _resting_y(poly, x, others, roll_w)
                    if y + h > roll_h + 1e-9:
                        continue
                    y, x = _slide(poly, x, y, others, roll_w, roll_h)
                    if best is None or (y, x, w * h) < (best[1], best[0],
                                                         best[4] * best[2]):
                        best = (x, y, h, poly, w)
                        best_angle = angle
            if best is None:
                continue
            x, y, _, poly, w = best
            if (y, x, w) < (pl.y, pl.x, pl.width) \
                    or abs(y - pl.y) > 1e-9 or abs(x - pl.x) > 1e-9:
                final = translate(poly, xoff=x, yoff=y)
                pl.polygon = final
                pl.x, pl.y = x, y
                pl.rotation_deg = best_angle
                improved = True
        if not improved:
            break
    return PackResult(placements=placed, roll_w=roll_w, roll_h=roll_h,
                      piece_area=result.piece_area)


def _resting_y(poly: Polygon, x: float, placed: list[Placement],
               roll_w: float) -> float:
    """The y offset at which *poly* (at x) rests on the placed pieces."""
    minx, miny, maxx, _ = poly.bounds
    band = (x, x + (maxx - minx))
    y = 0.0
    for other in placed:
        ob = other.polygon
        if ob.bounds[2] <= x + 1e-9 or ob.bounds[0] >= band[1] - 1e-9:
            continue
        top = _band_max_y(other, band)
        if top is not None:
            y = max(y, top)
    return y


def _band_max_y(placement: Placement, band: tuple[float, float]) -> float | None:
    """Maximum y of the piece's polygon inside the x band [x1, x2]."""
    verts = np.asarray(placement.to_vertices())
    xs, ys = verts[:, 0], verts[:, 1]
    best: float | None = None
    inside = (xs >= band[0] - 1e-9) & (xs <= band[1] + 1e-9)
    if inside.any():
        best = float(ys[inside].max())
    # edges crossing the band boundaries
    n = len(verts)
    for i in range(n):
        a, b = verts[i], verts[(i + 1) % n]
        xa, ya, xb, yb = a[0], a[1], b[0], b[1]
        for xbnd in band:
            if min(xa, xb) <= xbnd <= max(xa, xb) and abs(xb - xa) > 1e-12:
                t = (xbnd - xa) / (xb - xa)
                yy = ya + t * (yb - ya)
                best = yy if best is None else max(best, yy)
    return best


def pack_and_verify(pieces: list[Piece], roll_w: float = 72.0,
                    roll_h: float = 1080.0, restarts: int = 12,
                    seed: int = 7) -> PackResult:
    result = pack(pieces, roll_w, roll_h, restarts=restarts, seed=seed)
    failure = result.verify()
    if failure is not None:
        raise AssertionError(f"packing verification failed: {failure}")
    return result
