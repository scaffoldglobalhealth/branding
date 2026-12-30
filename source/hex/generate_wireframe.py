#!/usr/bin/env python3
"""
Scaffold Global Health — `wireframe` Package Hex Logo Generator.

Generates the approved Swiss-minimalist full-hex 3D isometric box logo
(Lower Front Band floating wordmark) in both Light and Dark themes:
  - wireframe-light.svg / wireframe-light.png (1200x1386 RGBA)
  - wireframe-dark.svg  / wireframe-dark.png  (1200x1386 RGBA)

Brand colours are loaded directly from tokens/tokens.json (W3C DTCG) with
alias resolution so downstream token updates propagate cleanly on rebuild.

Usage:
  python3 source/hex/generate_wireframe.py [--tokens PATH] [--out-dir PATH]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_TOKENS = REPO_ROOT / "tokens" / "tokens.json"
DEFAULT_OUT_DIR = REPO_ROOT / "assets" / "hex"

ALIAS_RE = re.compile(r"^\{([a-zA-Z0-9_.-]+)\}$")

# ---------------------------------------------------------------------------
# Canvas & Full-Hex Isometric Cube Geometry
# ---------------------------------------------------------------------------

W = 1200
H = 1386
CX = W / 2.0  # 600.0
CY = H / 2.0  # 693.0
SQRT3 = math.sqrt(3.0)

S = 648.0
DX = S * SQRT3 / 2.0  # ~561.18
DY = S * 0.5          # 324.0

V_C = (CX, CY)
V_T = (CX, CY - S)
V_B = (CX, CY + S)
V_UL = (CX - DX, CY - DY)
V_UR = (CX + DX, CY - DY)
V_LL = (CX - DX, CY + DY)
V_LR = (CX + DX, CY + DY)
OUTER_VERTS = [V_T, V_UR, V_LR, V_B, V_LL, V_UL]

# ---------------------------------------------------------------------------
# Minimal W3C DTCG Token Reader (stdlib only)
# ---------------------------------------------------------------------------


def load_resolved_tokens(tokens_path: Path) -> dict[str, Any]:
    raw_tree = json.loads(tokens_path.read_text(encoding="utf-8"))
    flat_raw: dict[str, Any] = {}

    def walk(node: dict[str, Any], prefix: str = "") -> None:
        for key, val in node.items():
            if key.startswith("$"):
                continue
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(val, dict) and "$value" in val:
                flat_raw[path] = val["$value"]
            elif isinstance(val, dict):
                walk(val, path)

    walk(raw_tree)

    resolved: dict[str, Any] = {}

    def resolve(key: str, stack: list[str]) -> Any:
        if key in resolved:
            return resolved[key]
        if key not in flat_raw:
            raise KeyError(f"Unresolved token reference: {{{key}}}")
        if key in stack:
            raise ValueError(f"Circular token reference: {' -> '.join(stack + [key])}")
        val = flat_raw[key]
        if isinstance(val, str):
            m = ALIAS_RE.match(val.strip())
            if m:
                val = resolve(m.group(1), stack + [key])
        resolved[key] = val
        return val

    for k in flat_raw:
        resolve(k, [])
    return resolved


# ---------------------------------------------------------------------------
# Theme Definitions (from tokens.json — pure #FF0000 kept strictly for [ ])
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Theme:
    name: str
    top_bg: str
    left_bg: str
    right_bg: str
    top_rule: str
    left_rule: str
    right_rule: str
    hdr_tint: str
    hdr_tint_opacity: float
    zebra: str
    zebra_opacity: float
    grid_line: str
    grid_opacity: float
    tri_line: str
    tri_opacity: float
    node_dot: str
    node_dot_opacity: float
    hdr_tick: str
    hdr_tick_opacity: float
    data_line: str
    data_line_opacity: float
    data_accent_opacity: float
    index_dot: str
    index_dot_opacity: float
    cube_edge: str
    cube_node_fill: str
    cube_node_stroke: str
    center_node_fill: str
    ink: str
    scrim_lower: str
    knockout_lower: str


def build_themes(tokens: dict[str, Any]) -> tuple[Theme, Theme]:
    def tok(key: str, fallback: str) -> str:
        return str(tokens.get(key, fallback))

    crimson = tok("color.brand.crimson", "#C8102E")
    crimson_darker = tok("color.brand.crimson-darker", "#8A0B20")
    crimson_light = tok("color.brand.crimson-light", "#D92B47")
    coral = tok("color.brand.crimson-lightest", "#F25C71")
    silver = tok("color.brand.silver", "#AEAAA8")
    grey = tok("color.brand.grey", "#767171")
    charcoal = tok("color.brand.charcoal", "#111111")
    white = tok("color.brand.white", "#FFFFFF")
    n600 = tok("color.neutral.600", "#5E5A5A")
    n700 = tok("color.neutral.700", "#3B3838")
    n800 = tok("color.neutral.800", "#262525")
    n850 = tok("color.neutral.850", "#1C1B1B")
    dark_fg = tok("color.semantic.dark.foreground", "#F5F4F4")
    dark_muted = tok("color.semantic.dark.foreground-muted", "#B0ACAA")

    light_theme = Theme(
        name="light",
        top_bg=white,
        left_bg="#F2F0EF",
        right_bg="#E2DFDD",
        top_rule=crimson_light,
        left_rule=crimson,
        right_rule=crimson_darker,
        hdr_tint=charcoal,
        hdr_tint_opacity=0.042,
        zebra=charcoal,
        zebra_opacity=0.026,
        grid_line=grey,
        grid_opacity=0.38,
        tri_line=grey,
        tri_opacity=0.10,
        node_dot=grey,
        node_dot_opacity=0.52,
        hdr_tick=charcoal,
        hdr_tick_opacity=0.64,
        data_line=n600,
        data_line_opacity=0.40,
        data_accent_opacity=0.82,
        index_dot=n600,
        index_dot_opacity=0.55,
        cube_edge=n700,
        cube_node_fill=white,
        cube_node_stroke=n700,
        center_node_fill=crimson,
        ink=charcoal,
        scrim_lower="#EAE8E6",
        knockout_lower="#EAE8E6",
    )

    dark_theme = Theme(
        name="dark",
        top_bg=n800,
        left_bg=n850,
        right_bg=charcoal,
        top_rule=coral,
        left_rule=crimson,
        right_rule=crimson_darker,
        hdr_tint=white,
        hdr_tint_opacity=0.055,
        zebra=white,
        zebra_opacity=0.025,
        grid_line=silver,
        grid_opacity=0.34,
        tri_line=silver,
        tri_opacity=0.075,
        node_dot=silver,
        node_dot_opacity=0.52,
        hdr_tick=dark_fg,
        hdr_tick_opacity=0.68,
        data_line=dark_muted,
        data_line_opacity=0.40,
        data_accent_opacity=0.82,
        index_dot=silver,
        index_dot_opacity=0.55,
        cube_edge=silver,
        cube_node_fill=charcoal,
        cube_node_stroke=silver,
        center_node_fill=coral,
        ink=white,
        scrim_lower="#171616",
        knockout_lower="#171616",
    )
    return light_theme, dark_theme


# ---------------------------------------------------------------------------
# SVG Geometry Builders
# ---------------------------------------------------------------------------


def pts_str(pts: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def xform(
    origin: tuple[float, float],
    u_vec: tuple[float, float],
    v_vec: tuple[float, float],
    u: float,
    v: float,
) -> tuple[float, float]:
    return (
        origin[0] + u * u_vec[0] + v * v_vec[0],
        origin[1] + u * u_vec[1] + v * v_vec[1],
    )


def build_minimal_face(
    origin: tuple[float, float],
    u_vec: tuple[float, float],
    v_vec: tuple[float, float],
    face_bg: str,
    header_rule_color: str,
    theme: Theme,
    line_lengths: list[list[float]],
    accent_line: tuple[int, int],
    diag_flip: bool = False,
) -> list[str]:
    """Project a Swiss-minimalist 4-col × (header + 4 rows) wireframe dataframe."""
    lines: list[str] = []

    def poly_uv(u0: float, v0: float, u1: float, v1: float) -> str:
        return pts_str(
            [
                xform(origin, u_vec, v_vec, u0, v0),
                xform(origin, u_vec, v_vec, u1, v0),
                xform(origin, u_vec, v_vec, u1, v1),
                xform(origin, u_vec, v_vec, u0, v1),
            ]
        )

    def line_uv(
        u0: float, v0: float, u1: float, v1: float, stroke: str, sw: float, op: float = 1.0
    ) -> str:
        p0 = xform(origin, u_vec, v_vec, u0, v0)
        p1 = xform(origin, u_vec, v_vec, u1, v1)
        return (
            f'      <line x1="{p0[0]:.2f}" y1="{p0[1]:.2f}" x2="{p1[0]:.2f}" y2="{p1[1]:.2f}" '
            f'stroke="{stroke}" stroke-width="{sw:.2f}" opacity="{op:.2f}" stroke-linecap="butt" />'
        )

    col_stops = [0.0, 0.14, 0.44, 0.72, 1.0]
    hdr_v = 0.165
    n_rows = 4
    row_step = (1.0 - hdr_v) / n_rows
    row_stops = [hdr_v + r * row_step for r in range(n_rows + 1)]

    # 1. Flat tonal plane
    lines.append(f'      <polygon points="{poly_uv(0, 0, 1, 1)}" fill="{face_bg}" />')

    # 2. Subtle header tint & zebra wash
    lines.append(
        f'      <polygon points="{poly_uv(0, 0, 1, hdr_v)}" '
        f'fill="{theme.hdr_tint}" opacity="{theme.hdr_tint_opacity:.3f}" />'
    )
    for r in range(n_rows):
        if r % 2 == 1:
            lines.append(
                f'      <polygon points="{poly_uv(0, row_stops[r], 1, row_stops[r + 1])}" '
                f'fill="{theme.zebra}" opacity="{theme.zebra_opacity:.3f}" />'
            )

    # 3. Architectural wireframe diagonal construction lines
    tri_segs: list[str] = []
    for r in range(n_rows):
        v0, v1 = row_stops[r], row_stops[r + 1]
        for c in range(len(col_stops) - 1):
            u0, u1 = col_stops[c], col_stops[c + 1]
            if ((r + c) % 2 == 0) ^ diag_flip:
                p0 = xform(origin, u_vec, v_vec, u0, v0)
                p1 = xform(origin, u_vec, v_vec, u1, v1)
            else:
                p0 = xform(origin, u_vec, v_vec, u1, v0)
                p1 = xform(origin, u_vec, v_vec, u0, v1)
            tri_segs.append(f"M {p0[0]:.1f} {p0[1]:.1f} L {p1[0]:.1f} {p1[1]:.1f}")
    lines.append(
        f'      <path d="{" ".join(tri_segs)}" fill="none" stroke="{theme.tri_line}" '
        f'stroke-width="1.0" opacity="{theme.tri_opacity:.3f}" />'
    )

    # 4. Crisp hairline table gridlines
    for r in range(1, n_rows):
        lines.append(
            line_uv(0, row_stops[r], 1, row_stops[r], theme.grid_line, 1.8, theme.grid_opacity)
        )
    for ci in range(1, 4):
        lines.append(
            line_uv(col_stops[ci], 0.0, col_stops[ci], 1.0, theme.grid_line, 1.8, theme.grid_opacity)
        )

    # 5. Single restrained Swiss crimson header rule
    lines.append(line_uv(0, hdr_v, 1, hdr_v, header_rule_color, 4.6, 0.96))

    # 6. Delicate wireframe intersection dots
    for r in range(n_rows):
        v = row_stops[r]
        for ci in range(1, 4):
            p = xform(origin, u_vec, v_vec, col_stops[ci], v)
            lines.append(
                f'      <circle cx="{p[0]:.2f}" cy="{p[1]:.2f}" r="3.2" '
                f'fill="{theme.node_dot}" opacity="{theme.node_dot_opacity:.2f}" />'
            )

    # 7. Typographic-weight header ticks
    hdr_widths = [0.42, 0.56, 0.50, 0.46]
    hdr_half_t = 0.0085
    hdr_vc = hdr_v * 0.52
    for ci in range(4):
        u0, u1 = col_stops[ci], col_stops[ci + 1]
        cu = u1 - u0
        bw = cu * hdr_widths[ci]
        bu0 = u0 + (0.035 if ci > 0 else (cu - bw) / 2.0)
        bu1 = min(u1 - 0.025, bu0 + bw)
        lines.append(
            f'      <polygon points="{poly_uv(bu0, hdr_vc - hdr_half_t, bu1, hdr_vc + hdr_half_t)}" '
            f'fill="{theme.hdr_tick}" opacity="{theme.hdr_tick_opacity:.2f}" />'
        )

    # 8. Minimalist index dots (col 0) & data hairlines (cols 1..3)
    data_half_t = 0.0062
    for r in range(n_rows):
        v0 = row_stops[r]
        vc = v0 + row_step / 2.0
        p_idx = xform(origin, u_vec, v_vec, (col_stops[0] + col_stops[1]) / 2.0, vc)
        is_idx_acc = r == accent_line[0]
        lines.append(
            f'      <circle cx="{p_idx[0]:.2f}" cy="{p_idx[1]:.2f}" r="3.8" '
            f'fill="{header_rule_color if is_idx_acc else theme.index_dot}" '
            f'opacity="{0.92 if is_idx_acc else theme.index_dot_opacity:.2f}" />'
        )
        for ci in range(1, 4):
            u0, u1 = col_stops[ci], col_stops[ci + 1]
            cu = u1 - u0
            bw = cu * line_lengths[r][ci - 1]
            bu0 = u0 + 0.035
            bu1 = min(u1 - 0.030, bu0 + bw)
            is_acc = (r, ci) == accent_line
            fill = header_rule_color if is_acc else theme.data_line
            op = theme.data_accent_opacity if is_acc else theme.data_line_opacity
            lines.append(
                f'      <polygon points="{poly_uv(bu0, vc - data_half_t, bu1, vc + data_half_t)}" '
                f'fill="{fill}" opacity="{op:.2f}" />'
            )

    return lines


def build_svg(theme: Theme) -> str:
    uid = f"wf-{theme.name}"
    outer_hex = pts_str(OUTER_VERTS)

    top_face = build_minimal_face(
        origin=V_UL,
        u_vec=(DX, -DY),
        v_vec=(DX, DY),
        face_bg=theme.top_bg,
        header_rule_color=theme.top_rule,
        theme=theme,
        line_lengths=[
            [0.68, 0.48, 0.62],
            [0.44, 0.72, 0.48],
            [0.60, 0.54, 0.68],
            [0.50, 0.62, 0.42],
        ],
        accent_line=(0, 1),
        diag_flip=False,
    )
    left_face = build_minimal_face(
        origin=V_UL,
        u_vec=(DX, DY),
        v_vec=(0.0, S),
        face_bg=theme.left_bg,
        header_rule_color=theme.left_rule,
        theme=theme,
        line_lengths=[
            [0.58, 0.68, 0.46],
            [0.72, 0.44, 0.64],
            [0.46, 0.60, 0.54],
            [0.64, 0.48, 0.66],
        ],
        accent_line=(0, 2),
        diag_flip=True,
    )
    right_face = build_minimal_face(
        origin=V_C,
        u_vec=(DX, -DY),
        v_vec=(0.0, S),
        face_bg=theme.right_bg,
        header_rule_color=theme.right_rule,
        theme=theme,
        line_lengths=[
            [0.54, 0.64, 0.48],
            [0.68, 0.46, 0.60],
            [0.44, 0.70, 0.52],
            [0.62, 0.54, 0.44],
        ],
        accent_line=(2, 2),
        diag_flip=False,
    )

    edges_svg = "\n".join(
        [
            '  <g id="cube-wireframe-edges">',
            f'    <line x1="{V_UL[0]:.2f}" y1="{V_UL[1]:.2f}" x2="{V_C[0]:.2f}" y2="{V_C[1]:.2f}" '
            f'stroke="{theme.cube_edge}" stroke-width="3.6" stroke-linecap="round" />',
            f'    <line x1="{V_UR[0]:.2f}" y1="{V_UR[1]:.2f}" x2="{V_C[0]:.2f}" y2="{V_C[1]:.2f}" '
            f'stroke="{theme.cube_edge}" stroke-width="3.6" stroke-linecap="round" />',
            f'    <line x1="{V_B[0]:.2f}" y1="{V_B[1]:.2f}" x2="{V_C[0]:.2f}" y2="{V_C[1]:.2f}" '
            f'stroke="{theme.cube_edge}" stroke-width="3.6" stroke-linecap="round" />',
            f'    <polygon points="{outer_hex}" fill="none" stroke="{theme.cube_edge}" '
            f'stroke-width="4.6" stroke-linejoin="round" />',
            "  </g>",
        ]
    )

    nodes_svg = "\n".join(
        [
            '  <g id="cube-vertex-nodes">',
            *(
                f'    <circle cx="{vx:.2f}" cy="{vy:.2f}" r="6.8" '
                f'fill="{theme.cube_node_fill}" stroke="{theme.cube_node_stroke}" stroke-width="2.4" />'
                for vx, vy in OUTER_VERTS
            ),
            f'    <circle cx="{V_C[0]:.2f}" cy="{V_C[1]:.2f}" r="6.4" '
            f'fill="{theme.center_node_fill}" stroke="{theme.cube_node_fill}" stroke-width="2.2" />',
            "  </g>",
        ]
    )

    baseline_y = 1012.0
    scrim_cy = baseline_y - 58.0
    wordmark_svg = "\n".join(
        [
            '  <g id="wordmark-lower">',
            f'    <ellipse cx="{CX:.1f}" cy="{scrim_cy:.1f}" rx="465" ry="96" '
            f'fill="url(#scrim-lower-{uid})" clip-path="url(#hex-clip-{uid})" />',
            f'    <text x="{CX:.1f}" y="{baseline_y:.1f}" text-anchor="middle" '
            f'font-family="Ubuntu, sans-serif" font-weight="700" font-size="182" '
            f'letter-spacing="-4.0" fill="none" stroke="{theme.knockout_lower}" '
            f'stroke-width="8" stroke-linejoin="round" stroke-linecap="round">wireframe</text>',
            f'    <text x="{CX:.1f}" y="{baseline_y:.1f}" text-anchor="middle" '
            f'font-family="Ubuntu, sans-serif" font-weight="700" font-size="182" '
            f'letter-spacing="-4.0" fill="{theme.ink}">wireframe</text>',
            "  </g>",
        ]
    )

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <clipPath id="hex-clip-{uid}">
      <polygon points="{outer_hex}" />
    </clipPath>
    <radialGradient id="scrim-lower-{uid}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{theme.scrim_lower}" stop-opacity="0.54" />
      <stop offset="62%" stop-color="{theme.scrim_lower}" stop-opacity="0.22" />
      <stop offset="100%" stop-color="{theme.scrim_lower}" stop-opacity="0" />
    </radialGradient>
  </defs>
  <g id="cube-faces" clip-path="url(#hex-clip-{uid})">
    <g id="cube-top-face">
{chr(10).join(top_face)}
    </g>
    <g id="cube-left-face">
{chr(10).join(left_face)}
    </g>
    <g id="cube-right-face">
{chr(10).join(right_face)}
    </g>
  </g>
{edges_svg}
{nodes_svg}
{wordmark_svg}
</svg>
"""


# ---------------------------------------------------------------------------
# SVG -> PNG Rasterizer (GI Rsvg preferred, rsvg-convert CLI fallback)
# ---------------------------------------------------------------------------


def render_svg_to_png(svg_path: Path, png_path: Path) -> None:
    try:
        import gi

        gi.require_version("Rsvg", "2.0")
        from gi.repository import Rsvg

        handle = Rsvg.Handle.new_from_file(str(svg_path))
        pixbuf = handle.get_pixbuf()
        if pixbuf is None:
            raise RuntimeError(f"Rsvg failed to rasterize {svg_path}")
        pixbuf.savev(str(png_path), "png", [], [])
        return
    except ImportError:
        pass

    rsvg_bin = shutil.which("rsvg-convert")
    if rsvg_bin:
        subprocess.run(
            [rsvg_bin, "-w", str(W), "-h", str(H), "-o", str(png_path), str(svg_path)],
            check=True,
        )
        return

    raise RuntimeError(
        "No SVG rasterizer found. Install PyGObject + librsvg (gir1.2-rsvg-2.0) or rsvg-convert."
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate Scaffold Global Health wireframe hex logos (light & dark SVG/PNG)."
    )
    parser.add_argument("--tokens", type=Path, default=DEFAULT_TOKENS, help="Path to tokens/tokens.json")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory")
    args = parser.parse_args()

    if not args.tokens.is_file():
        print(f"Error: tokens file not found: {args.tokens}", file=sys.stderr)
        return 1

    tokens = load_resolved_tokens(args.tokens)
    light_theme, dark_theme = build_themes(tokens)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for theme in (light_theme, dark_theme):
        svg_path = args.out_dir / f"wireframe-{theme.name}.svg"
        png_path = args.out_dir / f"wireframe-{theme.name}.png"
        svg_path.write_text(build_svg(theme), encoding="utf-8")
        render_svg_to_png(svg_path, png_path)
        print(f"Generated {svg_path.name} and {png_path.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
