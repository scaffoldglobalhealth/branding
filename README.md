# Scaffold Global Health — Brand & Style Guide

This repository is the **single source of truth** for Scaffold Global Health's visual identity across websites (plain HTML & Docusaurus), Quarto websites, RevealJS slides, and Typst PDFs.

All colours, typography, spacing, and asset references are defined **once** in W3C DTCG format ([`tokens/tokens.json`](tokens/tokens.json)) and [`tokens/brand.meta.json`](tokens/brand.meta.json), then compiled into every downstream format via [`./scripts/build.sh`](scripts/build.sh).

---

## Logos & Brand Marks

| Variant | Light Mode | Dark Mode |
| :--- | :---: | :---: |
| **Horizontal** *(Primary)* | <img src="assets/logos/logo-horizontal.png" alt="Horizontal Light" width="320"> | <img src="assets/logos/logo-horizontal-dark.png" alt="Horizontal Dark" width="320"> |
| **Stacked** *(Square / Social)* | <img src="assets/logos/logo-stacked.png" alt="Stacked Light" width="180"> | <img src="assets/logos/logo-stacked-dark.png" alt="Stacked Dark" width="180"> |
| **Brackets Mark / Favicon** | <img src="assets/logos/brackets.png" alt="Brackets Mark" width="96"> | <img src="assets/logos/favicon.png" alt="Favicon" width="64"> |

**Logo usage notes:**
- Keep pure red (`#FF0000`) exclusively for the `[ ]` brackets mark; use accessible Crimson (`#C8102E` light / `#F25C71` dark) for UI links and buttons.
- Maintain clearspace around the logo equal to at least the width of one bracket.
- Editable GIMP 2.10 masters live in [`source/gimp/logo.xcf`](source/gimp/logo.xcf) and can be regenerated via [`source/gimp/generate_logos.sh`](source/gimp/generate_logos.sh).

---

## Banners (`3600 × 1200`, 300 DPI)

| Light Grey (`#E8E7E7`) | Dark Mode (`#111111`) |
| :---: | :---: |
| <img src="assets/banners/banner-light.png" alt="Banner Light" width="420"> | <img src="assets/banners/banner-dark.png" alt="Banner Dark" width="420"> |

Also available: [`assets/banners/banner-white.png`](assets/banners/banner-white.png) (`#FFFFFF`) and [`assets/banners/banner-transparent.png`](assets/banners/banner-transparent.png) (RGBA). The editable GIMP master ([`source/gimp/banner.xcf`](source/gimp/banner.xcf)) includes toggleable front/back network layers, graticule/rim layers, and a hidden centred logo group.

---

## Package Hex Logos (`1200 × 1386`, SVG & PNG)

| Package | Light Mode | Dark Mode |
| :--- | :---: | :---: |
| **`wireframe`** | <img src="assets/hex/wireframe-light.png" alt="wireframe Hex Light" width="180"> | <img src="assets/hex/wireframe-dark.png" alt="wireframe Hex Dark" width="180"> |

**Hex logo usage notes:**
- Regenerate all package hex logos (both SVG and PNG) from `tokens/tokens.json` via [`source/hex/generate_hex.sh`](source/hex/generate_hex.sh) (or `./scripts/build.sh --assets`).
- **GitHub READMEs** (automatic light/dark switching via jsDelivr CDN):
  ```html
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/hex/wireframe-dark.svg" />
    <img alt="wireframe hex logo" src="https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/hex/wireframe-light.svg" width="160" />
  </picture>
  ```
- **Quarto (`>= 1.8`)**: `quarto add scaffoldglobalhealth/branding` automatically bundles `_extensions/scaffold-brand/assets/hex/` and registers `wireframe-hex-light` / `wireframe-hex-dark` under `logo.images` in `brand.yml`.
- **Docusaurus v3**: `require('@scaffoldglobalhealth/branding/docusaurus/config').hex.wireframe` exposes `src`, `srcDark`, `svg`, and `svgDark` CDN URLs.

---

## Colour System

<!-- BEGIN:AUTO-COLOURS -->
### Brand & Semantic Palette

| Swatch | Role | Token | Hex | Contrast Benchmark |
| :---: | :--- | :--- | :---: | :--- |
| ![#FF0000](assets/swatches/brand-red.svg) | Brand Red *(Logo `[ ]` only)* | `color.brand.red` | `#FF0000` | `4.00:1` (AA Large) vs `#FFFFFF` |
| ![#C8102E](assets/swatches/brand-crimson.svg) | Primary Crimson *(Light UI)* | `color.brand.crimson` | `#C8102E` | `5.88:1` (AA) vs `#FFFFFF` |
| ![#A40D26](assets/swatches/brand-crimson-dark.svg) | Crimson Dark *(Hover)* | `color.brand.crimson-dark` | `#A40D26` | `7.88:1` (AAA) vs `#FFFFFF` |
| ![#F25C71](assets/swatches/brand-crimson-lightest.svg) | Coral Crimson *(Dark UI Primary)* | `color.brand.crimson-lightest` | `#F25C71` | `5.89:1` (AA) vs `#111111` |
| ![#000000](assets/swatches/brand-black.svg) | Brand Black *(Light Logo Wordmark)* | `color.brand.black` | `#000000` | `21.00:1` (AAA) vs `#FFFFFF` |
| ![#111111](assets/swatches/brand-charcoal.svg) | Charcoal *(Light Text / Dark BG)* | `color.brand.charcoal` | `#111111` | `18.88:1` (AAA) vs `#FFFFFF` |
| ![#767171](assets/swatches/brand-grey.svg) | Brand Warm Grey *(Secondary Accent)* | `color.brand.grey` | `#767171` | `4.80:1` (AA) vs `#FFFFFF` |
| ![#AEAAA8](assets/swatches/brand-silver.svg) | Banner Globe Grey | `color.brand.silver` | `#AEAAA8` | `1.87:1` (Decorative) vs `#E8E7E7` |
| ![#E8E7E7](assets/swatches/brand-canvas-light.svg) | Banner Light Canvas | `color.brand.canvas-light` | `#E8E7E7` | `15.30:1` (AAA) vs `#111111` |
| ![#FFFFFF](assets/swatches/brand-white.svg) | White | `color.brand.white` | `#FFFFFF` | `18.88:1` (AAA) vs `#111111` |
<!-- END:AUTO-COLOURS -->

---

## Typography

<!-- BEGIN:AUTO-TYPOGRAPHY -->
| Role | Typeface | Weights | Source | CSS Variable |
| :--- | :--- | :--- | :--- | :--- |
| **Headings** | **Ubuntu** | 400, 500, 700 | Google Fonts | `--sgh-font-heading` |
| **Body / UI** | **Inter** | 400, 500, 600, 700 | Google Fonts | `--sgh-font-body` |
| **Code / Monospace** | **Ubuntu Mono** | 400, 700 | Google Fonts | `--sgh-font-mono` |
| **Logo Mark Only** | `Ubuntu` (`[ ]`), `Track` + `ViennaWorkshopW00-Regular` | — | `source/fonts/` | *(Never used in UI body)* |
<!-- END:AUTO-TYPOGRAPHY -->

---

## Usage Across Company Resources

### 1. Plain HTML / CSS Websites (Zero Build via jsDelivr CDN)

```html
<link rel="icon" href="https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/favicon.ico" />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/dist/css/fonts.css" />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/dist/css/tokens.css" />
```

Then use the `--sgh-*` variables anywhere in your stylesheet (light & dark mode switch automatically via `prefers-color-scheme` or `data-theme="dark"`):

```css
body {
  font-family: var(--sgh-font-body);
  background: var(--sgh-color-background);
  color: var(--sgh-color-foreground);
}
h1, h2, h3 { font-family: var(--sgh-font-heading); }
a { color: var(--sgh-color-primary); }
code, pre { font-family: var(--sgh-font-mono); }
```

### 2. Docusaurus v3 Websites

Install directly from GitHub (the `scaffoldglobalhealth/branding` repository must remain **public** so jsDelivr CDN and unauthenticated CI / Cloudflare Pages / Docker `npm ci` builds can fetch it over HTTPS):

```bash
npm install github:scaffoldglobalhealth/branding
```

#### CommonJS (`docusaurus.config.js` with `module.exports`)

```js
const brand = require('@scaffoldglobalhealth/branding/docusaurus/config');

module.exports = {
  favicon: brand.favicon,
  presets: [
    [
      'classic',
      {
        theme: {
          customCss: [
            require.resolve('@scaffoldglobalhealth/branding/docusaurus/css'),
            './src/css/custom.css',
          ],
        },
      },
    ],
  ],
  themeConfig: {
    colorMode: brand.colorMode,
    navbar: {
      logo: brand.navbarLogo,
    },
  },
};
```

#### ESM (`docusaurus.config.js` with `import` / `export default`)

```js
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const brand = require('@scaffoldglobalhealth/branding/docusaurus/config');
const cdnBase = brand.organisation.cdnBase;

export default {
  favicon: brand.favicon,
  presets: [
    [
      'classic',
      {
        theme: {
          customCss: [
            require.resolve('@scaffoldglobalhealth/branding/docusaurus/css'),
            './src/css/custom.css',
          ],
        },
      },
    ],
  ],
  themeConfig: {
    colorMode: brand.colorMode,
    navbar: {
      title: 'My Manual',
      // Use `brand.navbarLogo` for the full horizontal logo, or `brackets.png`
      // for a compact product header paired with `brand.navbarLogo.srcDark` in a dark footer:
      logo: {
        alt: 'Scaffold Global Health',
        src: `${cdnBase}/assets/logos/brackets.png`,
      },
    },
    footer: {
      style: 'dark',
      logo: {
        alt: 'Scaffold Global Health',
        src: brand.navbarLogo.srcDark,
        href: brand.organisation.url,
        width: 180,
      },
    },
  },
};
```

#### Pulling Brand Updates in Downstream Docusaurus Sites

Because `package-lock.json` pins GitHub dependencies to a specific commit SHA, re-run the install command in any downstream Docusaurus repo after pushing updates to `branding`:

```bash
npm install github:scaffoldglobalhealth/branding
```

Then run `npm run build` and commit the updated `package-lock.json`.

- **Images via jsDelivr `@main`**: Refresh automatically once the CDN cache clears (you can purge immediately via `https://purge.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/...`).
- **CSS tokens & `brand-config.js`**: Pinned in `package-lock.json` and update when you re-run `npm install github:scaffoldglobalhealth/branding`.
- **Alpine Docker builds**: If your `Dockerfile` builds from `node:20-alpine`, add `RUN apk add --no-cache git` in the builder stage so `npm ci` always has `git` available alongside HTTPS tarball fetches.

### 3. Quarto Websites, RevealJS Slides & Typst PDFs (Quarto `>= 1.8`)

Install the bundled **Quarto Brand Extension** in any Quarto project:

```bash
quarto add scaffoldglobalhealth/branding
```

Quarto automatically activates `_extensions/scaffold-brand/brand.yml` (colours, light/dark logos, and `Ubuntu` / `Inter` / `Ubuntu Mono` typography) across HTML websites, RevealJS presentations, dashboards, and Typst PDFs.

For RevealJS slides, you can also layer the optional companion SCSS (`dist/quarto/revealjs-scaffold.scss`):

```yaml
format:
  revealjs:
    theme: [default, revealjs-scaffold.scss]
```

---

## Asset Directory Reference

<!-- BEGIN:AUTO-ASSETS -->
| Asset | Repo Path | CDN URL (jsDelivr) |
| :--- | :--- | :--- |
| Logo: `horizontalLight` | `assets/logos/logo-horizontal.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/logo-horizontal.png` |
| Logo: `horizontalDark` | `assets/logos/logo-horizontal-dark.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/logo-horizontal-dark.png` |
| Logo: `stackedLight` | `assets/logos/logo-stacked.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/logo-stacked.png` |
| Logo: `stackedDark` | `assets/logos/logo-stacked-dark.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/logo-stacked-dark.png` |
| Logo: `brackets` | `assets/logos/brackets.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/brackets.png` |
| Logo: `faviconPng` | `assets/logos/favicon.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/favicon.png` |
| Logo: `faviconIco` | `assets/logos/favicon.ico` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/logos/favicon.ico` |
| Banner: `light` | `assets/banners/banner-light.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/banners/banner-light.png` |
| Banner: `white` | `assets/banners/banner-white.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/banners/banner-white.png` |
| Banner: `dark` | `assets/banners/banner-dark.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/banners/banner-dark.png` |
| Banner: `transparent` | `assets/banners/banner-transparent.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/banners/banner-transparent.png` |
| Hex (`wireframe`): `lightPng` | `assets/hex/wireframe-light.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/hex/wireframe-light.png` |
| Hex (`wireframe`): `darkPng` | `assets/hex/wireframe-dark.png` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/hex/wireframe-dark.png` |
| Hex (`wireframe`): `lightSvg` | `assets/hex/wireframe-light.svg` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/hex/wireframe-light.svg` |
| Hex (`wireframe`): `darkSvg` | `assets/hex/wireframe-dark.svg` | `https://cdn.jsdelivr.net/gh/scaffoldglobalhealth/branding@main/assets/hex/wireframe-dark.svg` |
<!-- END:AUTO-ASSETS -->

---

## Updating Tokens & Rebuilding

1. Edit [`tokens/tokens.json`](tokens/tokens.json) (W3C DTCG format) or [`tokens/brand.meta.json`](tokens/brand.meta.json).
2. Run the compiler (verifies WCAG AA contrast automatically and regenerates `dist/`, `_brand.yml`, `_extensions/scaffold-brand/`, swatches, and the tables above):
   ```bash
   ./scripts/build.sh
   ```
3. To also regenerate the GIMP `.xcf` masters, exported logo/banner PNGs, and package hex logos first:
   ```bash
   ./scripts/build.sh --assets
   ```
