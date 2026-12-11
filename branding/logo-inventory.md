# Logo Inventory

Source assets are copied from `shared-assets/branding/legacy-brand-images/School and Community Partnerships/DIGITAL/`.

## Primary Web Logos

- `logos/primary/slu-soe-primary-blue.svg`: primary stacked/master logo for light backgrounds.
- `logos/primary/slu-soe-primary-white.svg`: primary stacked/master logo for SLU Blue or Grand Blue backgrounds.

## Horizontal Logos

- `logos/horizontal/slu-soe-horizontal-blue.svg`: horizontal logo for light backgrounds and constrained navigation spaces.
- `logos/horizontal/slu-soe-horizontal-white.svg`: horizontal logo for dark institutional backgrounds.

## Usage Classification

- `dark/`: blue marks intended for white or light neutral surfaces.
- `light/`: white marks intended for dark SLU Blue or Grand Blue surfaces.
- `svg/`: canonical web SVG copies.
- `png/`: fallback raster assets.
- `optimized/`: web-ready SVG copies preserved without recoloring, cropping, or effects.

## Rules

- SVG is the default web format.
- PNG is a fallback only.
- Do not stretch, recolor, crop, shadow, outline, or add visual effects.
- Preserve aspect ratio and clear space.
- Use white variants only on dark institutional backgrounds.

## Portal selection, December 2026

Rendered inspection shows that the SVG lockups contain the former Office of School and Community Partnerships name. They are preserved unchanged as source variants and are not used for the current public office identity.

The transparent RGBA `logos/png/slu-soe-master.png` identifies Saint Louis University and the School of Education. It is used with the current Office of Sponsored Charter Partnerships name in live HTML. `logos/optimized/slu-soe-master.png` preserves every decompressed scanline and all metadata while reducing storage from 5,461,836 to 54,540 bytes through lossless PNG recompression.

`social-preview.html` composes the official mark with current portal text on SLU Blue. Its 1200 by 630 browser capture is `logos/optimized/social-preview.png`. Source logos are not cropped, recolored or distorted. No favicon is derived from the full institutional lockup.

## Authorized OSCP selection

The user explicitly selected `logos/primary/slu-soe-primary-blue.svg` as the OSCP logo. It now replaces the School of Education PNG in every public logo placement and the social preview. The SVG is copied byte-for-byte and displayed on white without editing its artwork or embedded wording. Earlier selection notes above describe the superseded release.

The primary white SVG is now explicitly authorized for the existing blue hero and sharing composition. The navbar retains the primary blue SVG on plain white; no colored navbar logo box is used. Both SVGs are published unchanged.

## Current approved office identity (December 10, 2026)

The stakeholder now confirms Office of School and Community Partnerships, Saint Louis University. The selected blue and white primary SVGs already contain that approved identity and remain byte-for-byte unchanged. Earlier office-name and PNG-selection notes above describe superseded releases. Current HTML, citations, metadata, print and presentation use the approved name.
