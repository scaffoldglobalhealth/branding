#!/usr/bin/env python3
"""
Scaffold Global Health — W3C DTCG Brand Token Compiler.

Reads:
  - tokens/tokens.json      (W3C DTCG v2025.10 single source of truth)
  - tokens/brand.meta.json  (organisation metadata, Google Fonts, asset registry)

Generates:
  - _brand.yml                                  (Posit/Quarto root brand.yml)
  - _extensions/scaffold-brand/_extension.yml   (Quarto >=1.8 Brand Extension)
  - _extensions/scaffold-brand/brand.yml        (Self-contained extension brand.yml)
  - _extensions/scaffold-brand/assets/*         (Synced logos, banners & hex logos)
  - dist/css/fonts.css                          (Google Fonts stylesheet)
  - dist/css/tokens.css                         (CSS custom properties, light + dark)
  - dist/scss/_tokens.scss                      (SCSS variables)
  - dist/docusaurus/custom.css                  (Docusaurus v3 Infima light + dark)
  - dist/docusaurus/brand-config.js             (Docusaurus navbar/favicon/colours helper)
  - dist/quarto/revealjs-scaffold.scss          (Optional RevealJS slide styling)
  - dist/json/tokens.flat.json                  (Resolved flat key -> value JSON)
  - assets/swatches/*.svg                       (Offline colour swatches for README.md)
  - Auto-synced sections in README.md           (between BEGIN/END markers)

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TOKENS_PATH = REPO_ROOT / "tokens" / "tokens.json"
META_PATH = REPO_ROOT / "tokens" / "brand.meta.json"
README_PATH = REPO_ROOT / "README.md"

ALIAS_RE = re.compile(r"^\{([a-zA-Z0-9_.-]+)\}$")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


# ---------------------------------------------------------------------------
# W3C DTCG Parser & Alias Resolver
# ---------------------------------------------------------------------------

def flatten_tokens(node: dict[str, Any], prefix: str = "", inherited_type: str | None = None) -> dict[str, dict[str, Any]]:
    """Flatten nested DTCG JSON into dot-separated token records with inherited $type."""
    out: dict[str, dict[str, Any]] = {}
    group_type = node.get("$type", inherited_type)

    for key, val in node.items():
        if key.startswith("$"):
            continue
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict) and "$value" in val:
            out[path] = {
                "value": val["$value"],
                "type": val.get("$type", group_type),
                "description": val.get("$description", ""),
            }
        elif isinstance(val, dict):
            out.update(flatten_tokens(val, path, group_type))
    return out


def resolve_all_tokens(raw_flat: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Recursively resolve DTCG {alias.path} references with cycle protection."""
    resolved: dict[str, dict[str, Any]] = {}

    def resolve_key(key: str, stack: list[str]) -> Any:
        if key in resolved:
            return resolved[key]["value"]
        if key not in raw_flat:
            raise KeyError(f"Unresolved token reference: {{{key}}} (chain: {' -> '.join(stack)})")
        if key in stack:
            raise ValueError(f"Circular token reference detected: {' -> '.join(stack + [key])}")

        val = raw_flat[key]["value"]
        if isinstance(val, str):
            m = ALIAS_RE.match(val.strip())
            if m:
                val = resolve_key(m.group(1), stack + [key])

        resolved[key] = {
            "value": val,
            "type": raw_flat[key]["type"],
            "description": raw_flat[key]["description"],
            "raw": raw_flat[key]["value"],
        }
        return val

    for k in raw_flat:
        resolve_key(k, [])
    return resolved


# ---------------------------------------------------------------------------
# WCAG 2.1 Contrast Verification
# ---------------------------------------------------------------------------

def relative_luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = relative_luminance(c1), relative_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def wcag_grade(ratio: float) -> str:
    if ratio >= 7.0:
        return "AAA"
    if ratio >= 4.5:
        return "AA"
    if ratio >= 3.0:
        return "AA Large"
    return "Fail"


def validate_tokens(tokens: dict[str, dict[str, Any]]) -> None:
    """Validate hex colour formats and enforce WCAG AA (>=4.5:1) on core semantic pairs."""
    for k, rec in tokens.items():
        if rec["type"] == "color":
            v = rec["value"]
            if not isinstance(v, str) or not HEX_RE.match(v):
                raise ValueError(f"Invalid hex colour for token '{k}': {v!r}")

    def val(k: str) -> str:
        return str(tokens[k]["value"])

    required_aa_pairs = [
        ("light foreground / background", val("color.semantic.light.foreground"), val("color.semantic.light.background")),
        ("light foreground-muted / background", val("color.semantic.light.foreground-muted"), val("color.semantic.light.background")),
        ("light primary / background", val("color.semantic.light.primary"), val("color.semantic.light.background")),
        ("light primary / surface-subtle", val("color.semantic.light.primary"), val("color.semantic.light.surface-subtle")),
        ("light primary-foreground / primary", val("color.semantic.light.primary-foreground"), val("color.semantic.light.primary")),
        ("light success / background", val("color.semantic.light.success"), val("color.semantic.light.background")),
        ("light warning / background", val("color.semantic.light.warning"), val("color.semantic.light.background")),
        ("light info / background", val("color.semantic.light.info"), val("color.semantic.light.background")),
        ("dark foreground / background", val("color.semantic.dark.foreground"), val("color.semantic.dark.background")),
        ("dark foreground-muted / background", val("color.semantic.dark.foreground-muted"), val("color.semantic.dark.background")),
        ("dark primary / background", val("color.semantic.dark.primary"), val("color.semantic.dark.background")),
        ("dark primary / surface", val("color.semantic.dark.primary"), val("color.semantic.dark.surface")),
        ("dark primary-foreground / primary", val("color.semantic.dark.primary-foreground"), val("color.semantic.dark.primary")),
    ]
    for label, fg, bg in required_aa_pairs:
        ratio = contrast_ratio(fg, bg)
        if ratio < 4.5:
            raise ValueError(f"WCAG AA failure for {label} ({fg} on {bg}): {ratio:.2f}:1 < 4.5:1")


# ---------------------------------------------------------------------------
# Formatting Helpers
# ---------------------------------------------------------------------------

def css_font_stack(fonts: list[str]) -> str:
    return ", ".join(f'"{f}"' if " " in f else f for f in fonts)


def google_fonts_url(meta: dict[str, Any]) -> str:
    parts = []
    for f in meta["googleFonts"]:
        fam = f["family"].replace(" ", "+")
        weights = ";".join(str(w) for w in f["weights"])
        parts.append(f"family={fam}:wght@{weights}")
    return "https://fonts.googleapis.com/css2?" + "&".join(parts) + "&display=swap"


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Derivative Generators
# ---------------------------------------------------------------------------

def generate_css(tokens: dict[str, dict[str, Any]], meta: dict[str, Any]) -> None:
    gf_url = google_fonts_url(meta)
    fonts_css = (
        "/* Auto-generated from tokens/tokens.json & tokens/brand.meta.json — DO NOT EDIT */\n"
        f"@import url('{gf_url}');\n"
    )
    write_text(REPO_ROOT / "dist" / "css" / "fonts.css", fonts_css)

    def v(k: str) -> Any:
        return tokens[k]["value"]

    lines: list[str] = [
        "/* ==========================================================================",
        " * Scaffold Global Health — Design System CSS Custom Properties",
        " * Auto-generated from tokens/tokens.json (W3C DTCG) — DO NOT EDIT DIRECTLY",
        " * ========================================================================== */",
        "",
        ":root {",
        "  /* Brand primitives */",
    ]
    for k, rec in tokens.items():
        if k.startswith("color.brand."):
            name = k.removeprefix("color.brand.")
            lines.append(f"  --sgh-brand-{name}: {rec['value']};")

    lines.append("")
    lines.append("  /* Neutral scale */")
    for k, rec in tokens.items():
        if k.startswith("color.neutral."):
            name = k.removeprefix("color.neutral.")
            lines.append(f"  --sgh-neutral-{name}: {rec['value']};")

    lines.append("")
    lines.append("  /* Semantic colours (Light Mode default) */")
    for k, rec in tokens.items():
        if k.startswith("color.semantic.light."):
            name = k.removeprefix("color.semantic.light.")
            lines.append(f"  --sgh-color-{name}: {rec['value']};")

    lines.append("")
    lines.append("  /* Typography */")
    lines.append(f"  --sgh-font-heading: {css_font_stack(v('typography.fontFamily.heading'))};")
    lines.append(f"  --sgh-font-body: {css_font_stack(v('typography.fontFamily.body'))};")
    lines.append(f"  --sgh-font-mono: {css_font_stack(v('typography.fontFamily.mono'))};")
    for k, rec in tokens.items():
        if k.startswith("typography.fontSize."):
            name = k.removeprefix("typography.fontSize.")
            lines.append(f"  --sgh-text-{name}: {rec['value']};")
    for k, rec in tokens.items():
        if k.startswith("typography.fontWeight."):
            name = k.removeprefix("typography.fontWeight.")
            lines.append(f"  --sgh-weight-{name}: {rec['value']};")
    for k, rec in tokens.items():
        if k.startswith("typography.lineHeight."):
            name = k.removeprefix("typography.lineHeight.")
            lines.append(f"  --sgh-leading-{name}: {rec['value']};")

    lines.append("")
    lines.append("  /* Spacing, radii & shadows */")
    for k, rec in tokens.items():
        if k.startswith("spacing."):
            name = k.removeprefix("spacing.")
            lines.append(f"  --sgh-space-{name}: {rec['value']};")
    for k, rec in tokens.items():
        if k.startswith("radius."):
            name = k.removeprefix("radius.")
            lines.append(f"  --sgh-radius-{name}: {rec['value']};")
    for k, rec in tokens.items():
        if k.startswith("shadow."):
            name = k.removeprefix("shadow.")
            lines.append(f"  --sgh-shadow-{name}: {rec['value']};")

    lines.append("}")
    lines.append("")

    dark_decls = [
        f"  --sgh-color-{k.removeprefix('color.semantic.dark.')}: {rec['value']};"
        for k, rec in tokens.items()
        if k.startswith("color.semantic.dark.")
    ]
    lines.append("/* Explicit Dark Mode */")
    lines.append('[data-theme="dark"],')
    lines.append(".theme-dark {")
    lines.extend(dark_decls)
    lines.append("}")
    lines.append("")
    lines.append("/* Automatic OS Dark Mode (unless explicitly locked to light) */")
    lines.append("@media (prefers-color-scheme: dark) {")
    lines.append('  :root:not([data-theme="light"]) {')
    for d in dark_decls:
        lines.append("  " + d)
    lines.append("  }")
    lines.append("}")
    lines.append("")

    write_text(REPO_ROOT / "dist" / "css" / "tokens.css", "\n".join(lines))


def generate_scss(tokens: dict[str, dict[str, Any]]) -> None:
    def v(k: str) -> Any:
        return tokens[k]["value"]

    lines = [
        "// ============================================================================",
        "// Scaffold Global Health — SCSS Design Tokens",
        "// Auto-generated from tokens/tokens.json (W3C DTCG) — DO NOT EDIT DIRECTLY",
        "// ============================================================================",
        "",
        "// Brand primitives",
    ]
    for k, rec in tokens.items():
        if k.startswith("color.brand."):
            name = k.removeprefix("color.brand.")
            lines.append(f"$sgh-brand-{name}: {rec['value']};")

    lines.append("")
    lines.append("// Semantic light tokens")
    for k, rec in tokens.items():
        if k.startswith("color.semantic.light."):
            name = k.removeprefix("color.semantic.light.")
            lines.append(f"$sgh-light-{name}: {rec['value']};")

    lines.append("")
    lines.append("// Semantic dark tokens")
    for k, rec in tokens.items():
        if k.startswith("color.semantic.dark."):
            name = k.removeprefix("color.semantic.dark.")
            lines.append(f"$sgh-dark-{name}: {rec['value']};")

    lines.append("")
    lines.append("// Typography")
    lines.append(f"$sgh-font-heading: {css_font_stack(v('typography.fontFamily.heading'))};")
    lines.append(f"$sgh-font-body: {css_font_stack(v('typography.fontFamily.body'))};")
    lines.append(f"$sgh-font-mono: {css_font_stack(v('typography.fontFamily.mono'))};")
    lines.append("")

    write_text(REPO_ROOT / "dist" / "scss" / "_tokens.scss", "\n".join(lines))


def generate_docusaurus(tokens: dict[str, dict[str, Any]], meta: dict[str, Any]) -> None:
    def v(k: str) -> Any:
        return tokens[k]["value"]

    custom_css = f"""/* ==========================================================================
 * Scaffold Global Health — Docusaurus v3 Infima Theme
 * Auto-generated from tokens/tokens.json (W3C DTCG) — DO NOT EDIT DIRECTLY
 * ========================================================================== */

@import '../css/fonts.css';
@import '../css/tokens.css';

:root {{
  --ifm-color-primary: {v('color.docusaurus.light.primary')};
  --ifm-color-primary-dark: {v('color.docusaurus.light.primary-dark')};
  --ifm-color-primary-darker: {v('color.docusaurus.light.primary-darker')};
  --ifm-color-primary-darkest: {v('color.docusaurus.light.primary-darkest')};
  --ifm-color-primary-light: {v('color.docusaurus.light.primary-light')};
  --ifm-color-primary-lighter: {v('color.docusaurus.light.primary-lighter')};
  --ifm-color-primary-lightest: {v('color.docusaurus.light.primary-lightest')};

  --ifm-background-color: {v('color.semantic.light.background')};
  --ifm-background-surface-color: {v('color.semantic.light.surface')};
  --ifm-font-color-base: {v('color.semantic.light.foreground')};
  --ifm-font-color-secondary: {v('color.semantic.light.foreground-muted')};
  --ifm-toc-border-color: {v('color.semantic.light.border')};
  --ifm-hr-border-color: {v('color.semantic.light.border')};

  --ifm-font-family-base: {css_font_stack(v('typography.fontFamily.body'))};
  --ifm-heading-font-family: {css_font_stack(v('typography.fontFamily.heading'))};
  --ifm-font-family-monospace: {css_font_stack(v('typography.fontFamily.mono'))};
  --ifm-heading-font-weight: {v('typography.fontWeight.bold')};
  --ifm-code-font-size: 92%;
  --docusaurus-highlighted-code-line-bg: rgba(200, 16, 46, 0.08);
}}

[data-theme='dark'] {{
  --ifm-color-primary: {v('color.docusaurus.dark.primary')};
  --ifm-color-primary-dark: {v('color.docusaurus.dark.primary-dark')};
  --ifm-color-primary-darker: {v('color.docusaurus.dark.primary-darker')};
  --ifm-color-primary-darkest: {v('color.docusaurus.dark.primary-darkest')};
  --ifm-color-primary-light: {v('color.docusaurus.dark.primary-light')};
  --ifm-color-primary-lighter: {v('color.docusaurus.dark.primary-lighter')};
  --ifm-color-primary-lightest: {v('color.docusaurus.dark.primary-lightest')};

  --ifm-background-color: {v('color.semantic.dark.background')};
  --ifm-background-surface-color: {v('color.semantic.dark.surface')};
  --ifm-font-color-base: {v('color.semantic.dark.foreground')};
  --ifm-font-color-secondary: {v('color.semantic.dark.foreground-muted')};
  --ifm-toc-border-color: {v('color.semantic.dark.border')};
  --ifm-hr-border-color: {v('color.semantic.dark.border')};
  --docusaurus-highlighted-code-line-bg: rgba(242, 92, 113, 0.16);
}}
"""
    write_text(REPO_ROOT / "dist" / "docusaurus" / "custom.css", custom_css)

    org = meta["organisation"]
    cdn = org["cdnBase"]
    hex_entries = []
    for pkg, paths in meta["assets"].get("hex", {}).items():
        hex_entries.append(
            f"    {pkg}: {{\n"
            f"      alt: '{pkg} hex logo',\n"
            f"      src: '{cdn}/{paths['lightPng']}',\n"
            f"      srcDark: '{cdn}/{paths['darkPng']}',\n"
            f"      svg: '{cdn}/{paths['lightSvg']}',\n"
            f"      svgDark: '{cdn}/{paths['darkSvg']}',\n"
            f"    }},"
        )
    hex_block = "\n".join(hex_entries)
    brand_config_js = f"""// Auto-generated from tokens/tokens.json & tokens/brand.meta.json — DO NOT EDIT
// Usage in docusaurus.config.js:
//   const brand = require('@scaffoldglobalhealth/branding/docusaurus/config');

const brand = {{
  organisation: {json.dumps(org, indent=2)},
  favicon: '{cdn}/{meta["assets"]["logos"]["faviconIco"]}',
  navbarLogo: {{
    alt: '{org["name"]} Logo',
    src: '{cdn}/{meta["assets"]["logos"]["horizontalLight"]}',
    srcDark: '{cdn}/{meta["assets"]["logos"]["horizontalDark"]}',
  }},
  banners: {{
    light: '{cdn}/{meta["assets"]["banners"]["light"]}',
    white: '{cdn}/{meta["assets"]["banners"]["white"]}',
    dark: '{cdn}/{meta["assets"]["banners"]["dark"]}',
    transparent: '{cdn}/{meta["assets"]["banners"]["transparent"]}',
  }},
  hex: {{
{hex_block}
  }},
  colorMode: {{
    defaultMode: 'light',
    respectPrefersColorScheme: true,
  }},
  colours: {{
    light: {{
      primary: '{v("color.semantic.light.primary")}',
      background: '{v("color.semantic.light.background")}',
      surface: '{v("color.semantic.light.surface")}',
      foreground: '{v("color.semantic.light.foreground")}',
      muted: '{v("color.semantic.light.foreground-muted")}',
    }},
    dark: {{
      primary: '{v("color.semantic.dark.primary")}',
      background: '{v("color.semantic.dark.background")}',
      surface: '{v("color.semantic.dark.surface")}',
      foreground: '{v("color.semantic.dark.foreground")}',
      muted: '{v("color.semantic.dark.foreground-muted")}',
    }},
  }},
}};

module.exports = brand;
"""
    write_text(REPO_ROOT / "dist" / "docusaurus" / "brand-config.js", brand_config_js)


def render_brand_yml(tokens: dict[str, dict[str, Any]], meta: dict[str, Any], asset_prefix: str) -> str:
    """Render a Posit / Quarto >=1.8 compliant brand.yml file with light/dark support."""
    def v(k: str) -> Any:
        return tokens[k]["value"]

    org = meta["organisation"]
    logos = meta["assets"]["logos"]

    def ap(rel_path: str) -> str:
        if asset_prefix == "assets/":
            return rel_path
        return rel_path.replace("assets/", asset_prefix, 1)

    hex_image_lines = []
    for pkg, paths in meta["assets"].get("hex", {}).items():
        hex_image_lines.extend(
            [
                f"    {pkg}-hex-light:",
                f"      path: {ap(paths['lightPng'])}",
                f"      alt: {pkg} hex logo",
                f"    {pkg}-hex-dark:",
                f"      path: {ap(paths['darkPng'])}",
                f"      alt: {pkg} hex logo (dark mode)",
            ]
        )
    hex_images_block = ("\n" + "\n".join(hex_image_lines)) if hex_image_lines else ""

    return f"""# ============================================================================
# {org['name']} — Posit / Quarto Brand Specification
# Auto-generated from tokens/tokens.json (W3C DTCG) — DO NOT EDIT DIRECTLY
# ============================================================================

meta:
  name:
    full: {org['name']}
    short: {org['shortName']}
  link:
    home: {org['url']}
    github: https://github.com/{org['githubOrg']}

logo:
  images:
    brackets:
      path: {ap(logos['brackets'])}
      alt: {org['name']} brackets mark
    horizontal-light:
      path: {ap(logos['horizontalLight'])}
      alt: {org['name']} logo
    horizontal-dark:
      path: {ap(logos['horizontalDark'])}
      alt: {org['name']} logo (dark mode)
    stacked-light:
      path: {ap(logos['stackedLight'])}
      alt: {org['name']} stacked logo
    stacked-dark:
      path: {ap(logos['stackedDark'])}
      alt: {org['name']} stacked logo (dark mode){hex_images_block}
  small: brackets
  medium:
    light: horizontal-light
    dark: horizontal-dark
  large:
    light: stacked-light
    dark: stacked-dark

color:
  palette:
    brand-red: "{v('color.brand.red')}"
    crimson: "{v('color.brand.crimson')}"
    crimson-dark: "{v('color.brand.crimson-dark')}"
    coral-crimson: "{v('color.brand.crimson-lightest')}"
    black: "{v('color.brand.black')}"
    charcoal: "{v('color.brand.charcoal')}"
    dark-surface: "{v('color.neutral.850')}"
    dark-subtle: "{v('color.neutral.800')}"
    brand-grey: "{v('color.brand.grey')}"
    muted-light: "{v('color.neutral.600')}"
    muted-dark: "{v('color.semantic.dark.foreground-muted')}"
    banner-grey: "{v('color.brand.silver')}"
    canvas-light: "{v('color.brand.canvas-light')}"
    surface-light: "{v('color.neutral.50')}"
    white: "{v('color.brand.white')}"
    off-white: "{v('color.semantic.dark.foreground')}"
    success-light: "{v('color.status.success-light')}"
    success-dark: "{v('color.status.success-dark')}"
    warning-light: "{v('color.status.warning-light')}"
    warning-dark: "{v('color.status.warning-dark')}"
    info-light: "{v('color.status.info-light')}"
    info-dark: "{v('color.status.info-dark')}"
  light: white
  dark: charcoal
  foreground:
    light: charcoal
    dark: off-white
  background:
    light: white
    dark: charcoal
  primary:
    light: crimson
    dark: coral-crimson
  secondary:
    light: brand-grey
    dark: muted-dark
  tertiary:
    light: surface-light
    dark: dark-surface
  success:
    light: success-light
    dark: success-dark
  warning:
    light: warning-light
    dark: warning-dark
  danger:
    light: crimson
    dark: coral-crimson
  info:
    light: info-light
    dark: info-dark

typography:
  fonts:
    - family: Ubuntu
      source: google
      weight: [400, 500, 700]
    - family: Inter
      source: google
      weight: [400, 500, 600, 700]
    - family: Ubuntu Mono
      source: google
      weight: [400, 700]
  base:
    family: Inter
    line-height: {v('typography.lineHeight.normal')}
  headings:
    family: Ubuntu
    weight: {v('typography.fontWeight.bold')}
    line-height: {v('typography.lineHeight.tight')}
  monospace:
    family: Ubuntu Mono
  link:
    color: primary
    decoration: underline
"""


def generate_quarto_outputs(tokens: dict[str, dict[str, Any]], meta: dict[str, Any]) -> None:
    org = meta["organisation"]

    # 1. Root _brand.yml
    write_text(REPO_ROOT / "_brand.yml", render_brand_yml(tokens, meta, "assets/"))

    # 2. Quarto >=1.8 Brand Extension (_extensions/scaffold-brand/)
    ext_dir = REPO_ROOT / "_extensions" / "scaffold-brand"
    ext_assets = ext_dir / "assets"
    ext_dir.mkdir(parents=True, exist_ok=True)

    ext_yml = f"""title: {org['name']} Brand
author: {org['name']}
version: {meta['version']}
quarto-required: ">=1.8.0"
contributes:
  metadata:
    project:
      brand: brand.yml
"""
    write_text(ext_dir / "_extension.yml", ext_yml)
    write_text(ext_dir / "brand.yml", render_brand_yml(tokens, meta, "assets/"))

    # Sync logos, banners & hex logos into extension so `quarto add scaffoldglobalhealth/branding` is self-contained
    for sub in ("logos", "banners", "hex"):
        src_sub = REPO_ROOT / "assets" / sub
        if not src_sub.is_dir():
            continue
        dst_sub = ext_assets / sub
        if dst_sub.exists():
            shutil.rmtree(dst_sub)
        shutil.copytree(src_sub, dst_sub)

    # 3. Optional RevealJS companion SCSS
    def v(k: str) -> Any:
        return tokens[k]["value"]

    revealjs_scss = f"""/*-- scss:defaults --*/
// Scaffold Global Health — RevealJS Companion Theme
// Auto-generated from tokens/tokens.json (W3C DTCG) — DO NOT EDIT DIRECTLY
// Pair with `_brand.yml` or `_extensions/scaffold-brand`.

$presentation-heading-font: {css_font_stack(v('typography.fontFamily.heading'))};
$font-family-sans-serif: {css_font_stack(v('typography.fontFamily.body'))};
$font-family-monospace: {css_font_stack(v('typography.fontFamily.mono'))};
$link-color: {v('color.semantic.light.primary')};
$presentation-heading-color: {v('color.semantic.light.foreground')};

/*-- scss:rules --*/
.reveal .slide-number {{
  font-family: {css_font_stack(v('typography.fontFamily.mono'))};
  color: {v('color.semantic.light.foreground-muted')};
}}

.reveal h1,
.reveal h2 {{
  letter-spacing: -0.01em;
}}

.reveal blockquote {{
  border-left: 4px solid {v('color.semantic.light.primary')};
  background: {v('color.semantic.light.surface')};
  padding: 0.75em 1.1em;
  border-radius: 0 {v('radius.md')} {v('radius.md')} 0;
  box-shadow: none;
}}

.reveal .accent-rule {{
  width: 64px;
  height: 4px;
  background: {v('color.brand.red')};
  margin: 0.6em 0 1em 0;
  border: 0;
}}
"""
    write_text(REPO_ROOT / "dist" / "quarto" / "revealjs-scaffold.scss", revealjs_scss)


def generate_flat_json(tokens: dict[str, dict[str, Any]]) -> None:
    flat = {k: rec["value"] for k, rec in tokens.items()}
    write_text(REPO_ROOT / "dist" / "json" / "tokens.flat.json", json.dumps(flat, indent=2) + "\n")


def generate_swatches(tokens: dict[str, dict[str, Any]]) -> None:
    swatch_dir = REPO_ROOT / "assets" / "swatches"
    swatch_dir.mkdir(parents=True, exist_ok=True)
    for old in swatch_dir.glob("*.svg"):
        old.unlink()

    def write_swatch(slug: str, hex_colour: str) -> None:
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 20 20">'
            f'<rect x="1" y="1" width="18" height="18" rx="4" fill="{hex_colour}" '
            f'stroke="#8E8989" stroke-opacity="0.45" stroke-width="1"/>'
            f"</svg>\n"
        )
        write_text(swatch_dir / f"{slug}.svg", svg)

    for k, rec in tokens.items():
        if rec["type"] == "color":
            slug = k.replace("color.", "").replace(".", "-")
            write_swatch(slug, rec["value"])


def sync_readme_markers(tokens: dict[str, dict[str, Any]], meta: dict[str, Any]) -> None:
    """Update auto-generated tables in README.md while preserving hand-written prose."""
    if not README_PATH.is_file():
        return

    def v(k: str) -> Any:
        return tokens[k]["value"]

    def swatch_img(token_key: str) -> str:
        slug = token_key.replace("color.", "").replace(".", "-")
        return f'![{v(token_key)}](assets/swatches/{slug}.svg)'

    # 1. Colours block
    brand_rows = [
        ("Brand Red *(Logo `[ ]` only)*", "color.brand.red", "#FFFFFF"),
        ("Primary Crimson *(Light UI)*", "color.brand.crimson", "#FFFFFF"),
        ("Crimson Dark *(Hover)*", "color.brand.crimson-dark", "#FFFFFF"),
        ("Coral Crimson *(Dark UI Primary)*", "color.brand.crimson-lightest", "#111111"),
        ("Brand Black *(Light Logo Wordmark)*", "color.brand.black", "#FFFFFF"),
        ("Charcoal *(Light Text / Dark BG)*", "color.brand.charcoal", "#FFFFFF"),
        ("Brand Warm Grey *(Secondary Accent)*", "color.brand.grey", "#FFFFFF"),
        ("Banner Globe Grey", "color.brand.silver", "#E8E7E7"),
        ("Banner Light Canvas", "color.brand.canvas-light", "#111111"),
        ("White", "color.brand.white", "#111111"),
    ]
    colour_lines = [
        "### Brand & Semantic Palette",
        "",
        "| Swatch | Role | Token | Hex | Contrast Benchmark |",
        "| :---: | :--- | :--- | :---: | :--- |",
    ]
    for label, key, ref_bg in brand_rows:
        hx = v(key)
        ratio = contrast_ratio(hx, ref_bg)
        grade = "Decorative" if key == "color.brand.silver" else wcag_grade(ratio)
        colour_lines.append(
            f"| {swatch_img(key)} | {label} | `{key}` | `{hx}` | `{ratio:.2f}:1` ({grade}) vs `{ref_bg}` |"
        )

    # 2. Typography block
    typo_lines = [
        "| Role | Typeface | Weights | Source | CSS Variable |",
        "| :--- | :--- | :--- | :--- | :--- |",
        "| **Headings** | **Ubuntu** | 400, 500, 700 | Google Fonts | `--sgh-font-heading` |",
        "| **Body / UI** | **Inter** | 400, 500, 600, 700 | Google Fonts | `--sgh-font-body` |",
        "| **Code / Monospace** | **Ubuntu Mono** | 400, 700 | Google Fonts | `--sgh-font-mono` |",
        "| **Logo Mark Only** | `Ubuntu` (`[ ]`), `Track` + `ViennaWorkshopW00-Regular` | — | `source/fonts/` | *(Never used in UI body)* |",
    ]

    # 3. Assets block
    cdn = meta["organisation"]["cdnBase"]
    asset_lines = [
        "| Asset | Repo Path | CDN URL (jsDelivr) |",
        "| :--- | :--- | :--- |",
    ]
    for group_label, group_dict in (("Logo", meta["assets"]["logos"]), ("Banner", meta["assets"]["banners"])):
        for name, rel in group_dict.items():
            asset_lines.append(f"| {group_label}: `{name}` | `{rel}` | `{cdn}/{rel}` |")
    for pkg, paths in meta["assets"].get("hex", {}).items():
        for name, rel in paths.items():
            asset_lines.append(f"| Hex (`{pkg}`): `{name}` | `{rel}` | `{cdn}/{rel}` |")

    def replace_block(text: str, marker: str, body: str) -> str:
        start = f"<!-- BEGIN:{marker} -->"
        end = f"<!-- END:{marker} -->"
        pattern = re.compile(re.escape(start) + r"[\s\S]*?" + re.escape(end))
        replacement = f"{start}\n{body}\n{end}"
        if not pattern.search(text):
            return text
        return pattern.sub(lambda _: replacement, text, count=1)

    readme = README_PATH.read_text(encoding="utf-8")
    readme = replace_block(readme, "AUTO-COLOURS", "\n".join(colour_lines))
    readme = replace_block(readme, "AUTO-TYPOGRAPHY", "\n".join(typo_lines))
    readme = replace_block(readme, "AUTO-ASSETS", "\n".join(asset_lines))
    README_PATH.write_text(readme, encoding="utf-8")


def main() -> int:
    raw_tokens = json.loads(TOKENS_PATH.read_text(encoding="utf-8"))
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))

    flat_raw = flatten_tokens(raw_tokens)
    tokens = resolve_all_tokens(flat_raw)
    validate_tokens(tokens)

    generate_css(tokens, meta)
    generate_scss(tokens)
    generate_docusaurus(tokens, meta)
    generate_quarto_outputs(tokens, meta)
    generate_flat_json(tokens)
    generate_swatches(tokens)
    sync_readme_markers(tokens, meta)

    print(
        f"Built {len(tokens)} W3C DTCG tokens -> CSS, SCSS, Docusaurus, "
        "Quarto (_brand.yml + extension, logos/banners/hex), JSON, and README swatches."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
