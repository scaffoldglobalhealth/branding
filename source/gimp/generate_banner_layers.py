#!/usr/bin/env python3
"""
Scaffold Global Health — Banner Geometry & SVG Layer Generator.

Generates 8 cleanly separated, 3600x1200 SVG vector layers for assembly in
GIMP 2.10 via generate_banner.scm:
  - left_back_edges.svg   : Back-hemisphere / horizon-crossing chords
  - left_back_nodes.svg   : Back-hemisphere vertices
  - left_front_edges.svg  : Front-hemisphere vertex-to-vertex chords
  - left_front_nodes.svg  : Front-hemisphere vertices
  - left_rim.svg          : Left globe outer silhouette circle
  - right_dots.svg        : Natural Earth 1:50m tangent-foreshortened land dots
  - right_graticule.svg   : Horizon-clipped orthographic parallels & meridians
  - right_rim.svg         : Right globe outer silhouette circle

Dependencies: Python 3 stdlib, numpy, Pillow (PIL).
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Banner Geometry & Styling Design Tokens
# ---------------------------------------------------------------------------

CANVAS_W = 3600
CANVAS_H = 1200

# Base warm-gray ink color (layer opacities in GIMP fine-tune depth & contrast)
INK_HEX = "#AEAAA8"

# Symmetric globe framing leaving a clean 1090px open center [1255, 2345]
LEFT_CX = 230.0
LEFT_CY = 1120.0
LEFT_R = 1025.0

RIGHT_CX = 3080.0
RIGHT_CY = 835.0
RIGHT_R = 735.0

# Left globe (Organic spherical Delaunay network)
LEFT_NUM_NODES = 94
LEFT_SEED = 42
LEFT_JITTER_SCALE = 0.26
LEFT_RELAX_ITERS = 8
LEFT_ROT_DEG = (18.0, -24.0, 12.0)  # (rx, ry, rz) deterministic orientation
LEFT_FRONT_STROKE = 3.2
LEFT_BACK_STROKE = 2.2
LEFT_RIM_STROKE = 2.4
LEFT_FRONT_NODE_R_MIN = 8.0
LEFT_FRONT_NODE_R_MAX = 12.5
LEFT_BACK_NODE_R_MIN = 6.0
LEFT_BACK_NODE_R_MAX = 7.8

# Right globe (Natural Earth 1:50m dotted land + graticule)
RIGHT_LON0_DEG = 20.0     # Europe / Africa / Middle East / Western Asia
RIGHT_LAT0_DEG = 26.0     # Shows Arctic ring, Greenland, Scandinavia, Africa
RIGHT_ROLL_CW_DEG = 8.0   # Subtle clockwise axial tilt matching reference
DOT_LAT_STEP_DEG = 1.65   # Physical angular pitch between rows/columns
DOT_BASE_RADIUS = 6.5     # Dot radius at globe center (px)
DOT_MIN_Z = 0.055         # Horizon cutoff so edge dots don't collapse to hairlines
GRATICULE_STEP_DEG = 15   # Parallels & meridians spacing
GRATICULE_MAX_LAT = 75    # Meridians terminate cleanly at Arctic/Antarctic ring
GRATICULE_STROKE = 1.5
RIGHT_RIM_STROKE = 2.4

# Land mask resolution (0.05 deg per pixel)
MASK_W = 7200
MASK_H = 3600


# ---------------------------------------------------------------------------
# SVG Helpers
# ---------------------------------------------------------------------------

def write_svg(path: Path, body_lines: list[str]) -> None:
    """Write a clean standalone 3600x1200 SVG file."""
    header = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{CANVAS_W}" height="{CANVAS_H}" '
        f'viewBox="0 0 {CANVAS_W} {CANVAS_H}">\n'
    )
    footer = "</svg>\n"
    path.write_text(header + "\n".join(body_lines) + "\n" + footer, encoding="utf-8")


# ---------------------------------------------------------------------------
# Left Globe: Organic Spherical Delaunay Network
# ---------------------------------------------------------------------------

def rotation_matrix_xyz(rx_deg: float, ry_deg: float, rz_deg: float) -> np.ndarray:
    rx, ry, rz = np.radians([rx_deg, ry_deg, rz_deg])
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    return Rz @ Ry @ Rx


def generate_organic_sphere_points(n: int, seed: int) -> np.ndarray:
    """
    Generate N organically spaced points on the unit sphere S^2:
    Fibonacci lattice -> controlled tangential jitter -> gentle repulsion
    relaxation to eliminate crowding while retaining natural irregularity.
    """
    rng = np.random.default_rng(seed)
    idx = np.arange(n, dtype=np.float64) + 0.5
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    y = 1.0 - 2.0 * idx / n
    r = np.sqrt(np.maximum(0.0, 1.0 - y * y))
    theta = golden_angle * idx
    pts = np.stack([r * np.cos(theta), y, r * np.sin(theta)], axis=1)

    # Mean nearest-neighbor angular spacing on unit sphere
    mean_spacing = math.sqrt(4.0 * math.pi / n)

    # Apply organic tangential jitter
    noise = rng.normal(0.0, LEFT_JITTER_SCALE * mean_spacing, size=pts.shape)
    # Project noise onto tangent plane of each point
    radial = np.sum(noise * pts, axis=1, keepdims=True) * pts
    pts = pts + (noise - radial)
    pts /= np.linalg.norm(pts, axis=1, keepdims=True)

    # Gentle spherical repulsion to prevent overlapping nodes / sliver triangles
    min_sep = 0.68 * mean_spacing
    for _ in range(LEFT_RELAX_ITERS):
        diff = pts[:, None, :] - pts[None, :, :]  # (N, N, 3)
        dist = np.linalg.norm(diff, axis=2)
        np.fill_diagonal(dist, np.inf)
        close = dist < min_sep
        if not np.any(close):
            break
        # Repulsive force only for pairs closer than min_sep
        safe_dist = np.where(close, dist, 1.0)
        weight = np.where(close, (min_sep - safe_dist) / (safe_dist + 1e-9), 0.0)
        force = np.sum(diff * weight[:, :, None], axis=1)
        # Keep tangential component and step gently
        force -= np.sum(force * pts, axis=1, keepdims=True) * pts
        pts = pts + 0.25 * force
        pts /= np.linalg.norm(pts, axis=1, keepdims=True)

    # Apply deterministic 3D orientation
    rot = rotation_matrix_xyz(*LEFT_ROT_DEG)
    pts = pts @ rot.T
    pts /= np.linalg.norm(pts, axis=1, keepdims=True)
    return pts


def spherical_delaunay_edges(pts: np.ndarray) -> tuple[list[tuple[int, int]], list[tuple[int, int, int]]]:
    """
    Compute the exact 3D convex hull (= spherical Delaunay triangulation) for
    points on the unit sphere S^2 using pure numpy. Verifies Euler's formula
    V - E + F = 2 and 3F = 2E.
    """
    n = len(pts)
    dist_mat = np.linalg.norm(pts[:, None, :] - pts[None, :, :], axis=2)

    # Incrementally widen neighbor distance threshold if needed (usually succeeds on first pass)
    for d_thresh in (1.15, 1.45, 2.10):
        adj = [np.where((dist_mat[i] > 0) & (dist_mat[i] < d_thresh))[0] for i in range(n)]
        candidates = []
        for i in range(n):
            nbrs_i = adj[i]
            nbrs_i = nbrs_i[nbrs_i > i]
            if len(nbrs_i) < 2:
                continue
            for idx_a in range(len(nbrs_i)):
                j = int(nbrs_i[idx_a])
                for idx_b in range(idx_a + 1, len(nbrs_i)):
                    k = int(nbrs_i[idx_b])
                    if dist_mat[j, k] < d_thresh:
                        candidates.append((i, j, k))

        if not candidates:
            continue

        cand = np.array(candidates, dtype=np.int32)
        p_i = pts[cand[:, 0]]
        p_j = pts[cand[:, 1]]
        p_k = pts[cand[:, 2]]

        normals = np.cross(p_j - p_i, p_k - p_i)
        norm_len = np.linalg.norm(normals, axis=1)
        valid = norm_len > 1e-10
        cand = cand[valid]
        p_i = p_i[valid]
        normals = normals[valid] / norm_len[valid, None]

        # Orient outward (normal . p_i > 0)
        plane_d = np.sum(normals * p_i, axis=1)
        flip = plane_d < 0
        normals[flip] *= -1.0
        plane_d[flip] *= -1.0

        # Hull face criterion: every point lies on or behind the triangle plane
        dots = normals @ pts.T  # (M, N)
        is_face = np.all(dots <= plane_d[:, None] + 1e-8, axis=1)
        faces_arr = cand[is_face]

        edges_set: set[tuple[int, int]] = set()
        faces = [tuple(int(x) for x in f) for f in faces_arr]
        for a, b, c in faces:
            edges_set.add((min(a, b), max(a, b)))
            edges_set.add((min(b, c), max(b, c)))
            edges_set.add((min(a, c), max(a, c)))
        edges = sorted(edges_set)

        if len(faces) == 2 * n - 4 and len(edges) == 3 * n - 6 and (n - len(edges) + len(faces) == 2):
            return edges, faces

    raise RuntimeError(
        f"Spherical Delaunay verification failed for N={n}: "
        f"got E={len(edges)}, F={len(faces)} (expected E={3*n-6}, F={2*n-4})"
    )


def build_left_globe_svgs(out_dir: Path) -> dict[str, int]:
    """Generate the 5 SVG layers for the left spherical node-and-line globe."""
    pts = generate_organic_sphere_points(LEFT_NUM_NODES, LEFT_SEED)
    edges, faces = spherical_delaunay_edges(pts)

    # Orthographic projection onto banner canvas
    sx = LEFT_CX + LEFT_R * pts[:, 0]
    sy = LEFT_CY - LEFT_R * pts[:, 1]
    sz = pts[:, 2]

    # Margin for pruning completely off-canvas geometry (keeps GIMP vector paths crisp)
    margin = 160.0

    def in_view(x: float, y: float) -> bool:
        return (-margin <= x <= CANVAS_W + margin) and (-margin <= y <= CANVAS_H + margin)

    def seg_in_view(u: int, v: int) -> bool:
        # Keep edge if either endpoint is near/in viewport or segment bbox overlaps viewport
        x1, y1, x2, y2 = sx[u], sy[u], sx[v], sy[v]
        if max(x1, x2) < -margin or min(x1, x2) > CANVAS_W + margin:
            return False
        if max(y1, y2) < -margin or min(y1, y2) > CANVAS_H + margin:
            return False
        return True

    front_edge_paths: list[str] = []
    back_edge_paths: list[str] = []
    for u, v in edges:
        if not seg_in_view(u, v):
            continue
        seg = f"M {sx[u]:.2f} {sy[u]:.2f} L {sx[v]:.2f} {sy[v]:.2f}"
        if sz[u] >= 0.0 and sz[v] >= 0.0:
            front_edge_paths.append(seg)
        else:
            back_edge_paths.append(seg)

    front_nodes_svg: list[str] = []
    back_nodes_svg: list[str] = []
    for i in range(len(pts)):
        if not in_view(sx[i], sy[i]):
            continue
        if sz[i] >= 0.0:
            r = LEFT_FRONT_NODE_R_MIN + (LEFT_FRONT_NODE_R_MAX - LEFT_FRONT_NODE_R_MIN) * float(sz[i])
            front_nodes_svg.append(
                f'  <circle cx="{sx[i]:.2f}" cy="{sy[i]:.2f}" r="{r:.2f}" fill="{INK_HEX}" />'
            )
        else:
            depth = float(1.0 + sz[i])  # 0 at back pole, 1 at limb
            r = LEFT_BACK_NODE_R_MIN + (LEFT_BACK_NODE_R_MAX - LEFT_BACK_NODE_R_MIN) * depth
            back_nodes_svg.append(
                f'  <circle cx="{sx[i]:.2f}" cy="{sy[i]:.2f}" r="{r:.2f}" fill="{INK_HEX}" />'
            )

    # Write edge SVGs using clean <path> elements (also ideal for GIMP vector import)
    write_svg(
        out_dir / "left_front_edges.svg",
        [
            f'  <path d="{" ".join(front_edge_paths)}" fill="none" stroke="{INK_HEX}" '
            f'stroke-width="{LEFT_FRONT_STROKE:.2f}" stroke-linecap="round" stroke-linejoin="round" />'
        ],
    )
    write_svg(
        out_dir / "left_back_edges.svg",
        [
            f'  <path d="{" ".join(back_edge_paths)}" fill="none" stroke="{INK_HEX}" '
            f'stroke-width="{LEFT_BACK_STROKE:.2f}" stroke-linecap="round" stroke-linejoin="round" />'
        ],
    )
    write_svg(out_dir / "left_front_nodes.svg", front_nodes_svg)
    write_svg(out_dir / "left_back_nodes.svg", back_nodes_svg)
    write_svg(
        out_dir / "left_rim.svg",
        [
            f'  <circle cx="{LEFT_CX:.2f}" cy="{LEFT_CY:.2f}" r="{LEFT_R:.2f}" '
            f'fill="none" stroke="{INK_HEX}" stroke-width="{LEFT_RIM_STROKE:.2f}" />'
        ],
    )

    return {
        "nodes_total": len(pts),
        "edges_total": len(edges),
        "faces_total": len(faces),
        "front_edges_drawn": len(front_edge_paths),
        "back_edges_drawn": len(back_edge_paths),
        "front_nodes_drawn": len(front_nodes_svg),
        "back_nodes_drawn": len(back_nodes_svg),
    }


# ---------------------------------------------------------------------------
# Right Globe: Natural Earth 1:50m Dotted Landmass + Graticule + Rim
# ---------------------------------------------------------------------------

def build_land_mask(geojson_path: Path) -> np.ndarray:
    """Rasterize Natural Earth land polygons (with interior holes) to a boolean grid."""
    with geojson_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    img = Image.new("L", (MASK_W, MASK_H), 0)
    draw = ImageDraw.Draw(img)

    def ring_to_pixels(ring: list[list[float]]) -> list[tuple[float, float]]:
        return [
            ((lon + 180.0) / 360.0 * MASK_W, (90.0 - lat) / 180.0 * MASK_H)
            for lon, lat in ring
        ]

    def draw_polygon(rings: list[list[list[float]]]) -> None:
        if not rings:
            return
        outer = ring_to_pixels(rings[0])
        if len(outer) >= 3:
            draw.polygon(outer, fill=255)
        for hole in rings[1:]:
            hole_px = ring_to_pixels(hole)
            if len(hole_px) >= 3:
                draw.polygon(hole_px, fill=0)

    for feat in data["features"]:
        geom = feat.get("geometry")
        if not geom:
            continue
        gtype = geom["type"]
        coords = geom["coordinates"]
        if gtype == "Polygon":
            draw_polygon(coords)
        elif gtype == "MultiPolygon":
            for poly in coords:
                draw_polygon(poly)

    return np.array(img, dtype=np.uint8) > 127


def ortho_project(lat_deg: np.ndarray, lon_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Orthographic projection centered at (RIGHT_LAT0_DEG, RIGHT_LON0_DEG)
    with clockwise axial roll RIGHT_ROLL_CW_DEG.
    Returns (x, y, z) on the unit sphere where +x is right, +y is up, +z is toward viewer.
    """
    lat = np.radians(lat_deg)
    lon = np.radians(lon_deg)
    lat0 = math.radians(RIGHT_LAT0_DEG)
    lon0 = math.radians(RIGHT_LON0_DEG)
    dlon = lon - lon0

    cos_lat = np.cos(lat)
    sin_lat = np.sin(lat)
    cos_lat0 = math.cos(lat0)
    sin_lat0 = math.sin(lat0)
    cos_dlon = np.cos(dlon)

    x0 = cos_lat * np.sin(dlon)
    y0 = cos_lat0 * sin_lat - sin_lat0 * cos_lat * cos_dlon
    z = sin_lat0 * sin_lat + cos_lat0 * cos_lat * cos_dlon

    roll = math.radians(RIGHT_ROLL_CW_DEG)
    cr, sr = math.cos(roll), math.sin(roll)
    x = x0 * cr + y0 * sr
    y = -x0 * sr + y0 * cr
    return x, y, z


def project_clipped_polyline(lats: np.ndarray, lons: np.ndarray) -> list[str]:
    """
    Project a curve (parallel or meridian) and split into clean SVG path segments
    clipped accurately to the front hemisphere (z >= 0).
    """
    x, y, z = ortho_project(lats, lons)
    sx = RIGHT_CX + RIGHT_R * x
    sy = RIGHT_CY - RIGHT_R * y

    paths: list[str] = []
    current: list[tuple[float, float]] = []

    def flush() -> None:
        nonlocal current
        if len(current) >= 2:
            coords = " ".join(f"L {px:.2f} {py:.2f}" for px, py in current[1:])
            paths.append(f"M {current[0][0]:.2f} {current[0][1]:.2f} {coords}")
        current = []

    for i in range(len(z)):
        zi = float(z[i])
        if i > 0:
            zprev = float(z[i - 1])
            # Handle exact horizon crossing (z = 0)
            if (zprev < 0.0 <= zi) or (zprev >= 0.0 > zi):
                t = -zprev / (zi - zprev)
                hx = float(x[i - 1] + t * (x[i] - x[i - 1]))
                hy = float(y[i - 1] + t * (y[i] - y[i - 1]))
                hlen = math.hypot(hx, hy)
                if hlen > 1e-9:
                    hx /= hlen
                    hy /= hlen
                hsx = RIGHT_CX + RIGHT_R * hx
                hsy = RIGHT_CY - RIGHT_R * hy
                if zprev >= 0.0 > zi:
                    current.append((hsx, hsy))
                    flush()
                else:
                    current = [(hsx, hsy)]

        if zi >= 0.0:
            current.append((float(sx[i]), float(sy[i])))
        else:
            flush()

    flush()
    return paths


def build_right_globe_svgs(out_dir: Path, geojson_path: Path) -> dict[str, int]:
    """Generate the 3 SVG layers for the right dotted-land globe."""
    land_mask = build_land_mask(geojson_path)

    # 1. Sample land dots along equal-arc-spaced latitude rows
    dot_elements: list[str] = []
    lat_values = np.arange(-84.0, 84.5, DOT_LAT_STEP_DEG)

    for lat in lat_values:
        cos_lat = math.cos(math.radians(lat))
        n_lon = max(8, int(round(360.0 * cos_lat / DOT_LAT_STEP_DEG)))
        lons = np.linspace(-180.0, 180.0, n_lon, endpoint=False)
        lats = np.full_like(lons, lat)

        # Test against Natural Earth land mask
        px_idx = np.clip(((lons + 180.0) / 360.0 * MASK_W).astype(np.int32), 0, MASK_W - 1)
        py_idx = np.clip(((90.0 - lats) / 180.0 * MASK_H).astype(np.int32), 0, MASK_H - 1)
        on_land = land_mask[py_idx, px_idx]
        if not np.any(on_land):
            continue

        lats_land = lats[on_land]
        lons_land = lons[on_land]
        x, y, z = ortho_project(lats_land, lons_land)

        visible = z >= DOT_MIN_Z
        if not np.any(visible):
            continue

        xv, yv, zv = x[visible], y[visible], z[visible]
        sx = RIGHT_CX + RIGHT_R * xv
        sy = RIGHT_CY - RIGHT_R * yv

        for i in range(len(xv)):
            cx_i = float(sx[i])
            cy_i = float(sy[i])
            # Skip dots well outside canvas bounds
            if cx_i < -30.0 or cx_i > CANVAS_W + 30.0 or cy_i < -30.0 or cy_i > CANVAS_H + 30.0:
                continue
            zi = float(zv[i])
            rx = DOT_BASE_RADIUS * zi
            ry = DOT_BASE_RADIUS
            angle_deg = math.degrees(math.atan2(-float(yv[i]), float(xv[i])))
            dot_elements.append(
                f'  <ellipse cx="{cx_i:.2f}" cy="{cy_i:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" '
                f'transform="rotate({angle_deg:.2f} {cx_i:.2f} {cy_i:.2f})" fill="{INK_HEX}" />'
            )

    write_svg(out_dir / "right_dots.svg", dot_elements)

    # 2. Graticule (parallels + meridians clipped to front hemisphere)
    graticule_paths: list[str] = []
    # Parallels
    lon_dense = np.linspace(-180.0, 180.0, 721)
    for lat in range(-GRATICULE_MAX_LAT, GRATICULE_MAX_LAT + 1, GRATICULE_STEP_DEG):
        lat_dense = np.full_like(lon_dense, float(lat))
        graticule_paths.extend(project_clipped_polyline(lat_dense, lon_dense))

    # Meridians (terminating cleanly at +-GRATICULE_MAX_LAT)
    lat_dense = np.linspace(-float(GRATICULE_MAX_LAT), float(GRATICULE_MAX_LAT), 301)
    for lon in range(-180, 180, GRATICULE_STEP_DEG):
        lon_arr = np.full_like(lat_dense, float(lon))
        graticule_paths.extend(project_clipped_polyline(lat_dense, lon_arr))

    write_svg(
        out_dir / "right_graticule.svg",
        [
            f'  <path d="{" ".join(graticule_paths)}" fill="none" stroke="{INK_HEX}" '
            f'stroke-width="{GRATICULE_STROKE:.2f}" stroke-linecap="round" />'
        ],
    )

    # 3. Outer sphere silhouette rim
    write_svg(
        out_dir / "right_rim.svg",
        [
            f'  <circle cx="{RIGHT_CX:.2f}" cy="{RIGHT_CY:.2f}" r="{RIGHT_R:.2f}" '
            f'fill="none" stroke="{INK_HEX}" stroke-width="{RIGHT_RIM_STROKE:.2f}" />'
        ],
    )

    return {
        "land_dots_drawn": len(dot_elements),
        "graticule_segments": len(graticule_paths),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate SVG layers for the Scaffold Global Health banner.")
    parser.add_argument("--geojson", required=True, help="Path to ne_50m_land.geojson")
    parser.add_argument("--out-dir", required=True, help="Directory to write generated SVG layers")
    args = parser.parse_args()

    geojson_path = Path(args.geojson)
    if not geojson_path.is_file():
        print(f"Error: GeoJSON file not found: {geojson_path}", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    left_stats = build_left_globe_svgs(out_dir)
    right_stats = build_right_globe_svgs(out_dir, geojson_path)

    print(
        f"Left globe:  V={left_stats['nodes_total']} E={left_stats['edges_total']} "
        f"F={left_stats['faces_total']} (Euler V-E+F=2 verified) | "
        f"drawn: {left_stats['front_nodes_drawn']} front nodes, "
        f"{left_stats['front_edges_drawn']} front edges, "
        f"{left_stats['back_nodes_drawn']} back nodes, "
        f"{left_stats['back_edges_drawn']} back edges"
    )
    print(
        f"Right globe: {right_stats['land_dots_drawn']} land dots, "
        f"{right_stats['graticule_segments']} graticule segments"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
