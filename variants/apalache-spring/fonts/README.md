# Variant fonts

Set `--ldv-font-family` in tokens.css to a system font or fallback stack. For bundled fonts, place `variable.woff2` (weights 100–900), `variable-italic.woff2`, or `regular.woff2` (400), `medium.woff2` (500), `semibold.woff2` (600) and `bold.woff2` (700) here. WOFF, TTF and OTF extensions work too. Variant-local files take precedence over repository paths declared in variant.json. The installer copies the font to Nextcloud's `themes/lac-de-verre-assets/` directory and generates @font-face referencing its local URL (Docker, Compose or host path). Standalone CSS and generic --occ use embedded data URLs. Include the redistribution license. No font is downloaded automatically.

Apalache Spring already maps the Inter variable normal and italic TTF files in `fonts/Apalache-Spring-Inter/` at the repository root. No rename or copy is required.
