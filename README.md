# Lac de Verre

A glass-inspired customizable Nextcloud theme with light and dark variants. This update targets Nextcloud 33 and the Custom CSS app (`theming_customcss`). No Nextcloud source file is patched.

## Variants

| Variant | Appearance | ID |
| --- | --- | --- |
| Alpine Winter | Dark, blue-grey glass and pixel-art file icons | `alpine-winter` |
| Apalache Spring | Light, pale sage glass, floating dashboard cards and native icons | `apalache-spring` |
| Summer Night Hakone | Dark iOS-inspired midnight glass, pill controls, blue accents and floating dashboard cards | `summer-night-hakone` |

## Install or update

From the repository root, with Python 3 and permission to run Nextcloud's `occ`:

```bash
# Interactive variant selection (Docker)
./install.py --docker nextcloud

# Non-interactive installation or variant switch
./install.py --docker nextcloud --variant alpine-winter
./install.py --docker nextcloud --variant apalache-spring
./install.py --docker nextcloud --variant summer-night-hakone

# List all available variants (no server needed)
./install.py --list-variants
```

Replace `nextcloud` with your actual container name (`docker ps`). The installer enables/installs Custom CSS if needed, updates only the block between `/* BEGIN Lac de Verre */` and `/* END Lac de Verre */`, preserves unrelated custom CSS and refreshes the cachebuster. Running it again updates the same block instead of appending it. When stdin/stdout are not interactive, the previously installed variant is reused, or Alpine Winter is selected on the first install.

Other supported deployments:

```bash
./install.py --compose nextcloud --variant alpine-winter
./install.py --path /var/www/nextcloud --user www-data
./install.py --occ 'sudo nextcloud.occ'
```

To remove only Lac de Verre and preserve unrelated custom CSS:

```bash
./install.py uninstall --docker nextcloud
```

If the stylesheet prevents access to the interface, use the uninstall command from a terminal. If the block markers are damaged, inspect `occ config:app:get theming_customcss customcss` before making changes. Do not delete the entire Custom CSS setting unless you intend to lose every other customization too.

## Screens

- **Files**: original Alpine Winter design, including pixel-art icons, glass panel, toolbar, file rows and navigation.
- **Login**: guest card, inputs, button styling; native authentication and logo retained.
- **Dashboard**: translucent panel and independently configurable widgets.
- **Calendar**: sidebar, calendar grid, today indicator and event radius; event colors are left to Nextcloud Calendar.
- **Personal settings and administration**: section cards, legacy navigation and forms.
- Shared header, buttons, checkboxes, inputs and profile/action menus on supported screens.

The theme is intentionally scoped to the listed screens; unrelated apps retain their native appearance. High-contrast modes bypass the theme; reduced transparency disables blur and uses opaque surfaces. The selected variant determines the palette on supported screens regardless of the ordinary light/dark preference. Wallpaper is controlled by Nextcloud's native appearance settings. Installing or changing a variant does not override a user's selected wallpaper. An explicit `--install-wallpaper` option sets the instance default using the native theming app; it remains in place after uninstall and can be changed in Nextcloud.

## Project structure

```text
LacDeVerre-Nextcloud-Theme/
├── install.py                   # Install, switch, remove
├── theme.py                     # Discover and assemble variants
├── lac-de-verre.css             # Generated standalone Alpine Winter CSS
├── styles/
│   ├── 00-nextcloud.css          # Map theme tokens to Nextcloud variables
│   ├── 10-layout.css            # Header, panel and navigation
│   ├── 20-components.css        # Buttons, inputs, checkboxes and menus
│   ├── 30-files.css
│   ├── 40-login.css
│   ├── 50-dashboard.css
│   ├── 60-calendar.css
│   ├── 70-settings.css
│   └── 90-accessibility.css
├── variants/
│   └── alpine-winter/
│       ├── variant.json
│       └── tokens.css            # All variant-specific visual values
└── tests/
    └── test_theme.py
```

The `styles/*.css` and variant token files are **fragments** of a nested CSS rule. They are assembled inside the same body scope and accessibility media query. Do not paste them individually into Custom CSS: use the generated `lac-de-verre.css` or run the installer. CSS nesting is native; no Node.js, Sass or package installation is required.

## Create another variant

```bash
cp -r variants/alpine-winter variants/my-variant
```

Edit `variants/my-variant/variant.json` to change its display name, then edit `tokens.css`. The variant id is its folder name. It will automatically appear in the installation menu. If the variant needs its own extra rules, add `overrides.css` inside that directory using `&` as the shared body selector. Accessibility rules are applied last.

Keep `--ldv-panel-rgb` and `--ldv-ice-rgb` synchronized with their corresponding colors. The tokens have comments in French. Optional variant assets are installed locally, without external requests.

Preview a variant using Stylus or Nextcloud Custom CSS by generating a single file:

```bash
python3 theme.py --variant my-variant --output my-variant.css
```

After editing Alpine Winter, regenerate the committed standalone stylesheet:

```bash
python3 theme.py --variant alpine-winter --output lac-de-verre.css
python3 -m unittest discover -s tests -v
```

## Icons, fonts and wallpaper

```text
variants/apalache-spring/
├── variant.json
├── tokens.css
├── overrides.css
├── wallpaper.webp           # optional; supplied separately
├── icons/
│   ├── folder.svg
│   ├── file.svg
│   ├── app-files.svg
│   └── app-calendar.svg
└── fonts/
    ├── regular.woff2
    └── bold.woff2
```

Set `--ldv-font-family` to use system fonts; bundled WOFF2 files are optional.
Use `fonts/variable.woff2` for a variable font or the regular/bold pair; WOFF, TTF and OTF are also supported, as is `variable-italic.ttf`. Variant-local files take precedence over configured repository paths. Apalache Spring already maps the normal and italic Inter variable TTF files under `fonts/Apalache-Spring-Inter/` in its variant.json. The installer copies web fonts and icons to the Nextcloud web root under `themes/lac-de-verre-assets/` for Docker, Compose and host path deployments. CSS references content-addressed local URLs, so every browser receives the font without OS installation or storing large binaries in the database. Existing files are retained for cached stylesheets. The web user must be able to write this directory. For subdirectory deployments the URL prefix is inferred from `overwritewebroot` or `overwrite.cli.url`; override it with `--webroot /cloud`. The web server must serve static font files from this directory. Additional scoped CSS may reference `url("asset:icons/custom.svg")`. Missing icons retain native appearance.

The wallpaper `images/Apalache-Spring.png` is mapped in variant.json, and a variant-local `wallpaper.webp` (or JPG/PNG) takes precedence. To install the image as the native instance default:

```bash
./install.py --docker nextcloud --variant apalache-spring --install-wallpaper
```

Without this option, the current Nextcloud wallpaper is untouched. Users can change their own wallpaper in Preferences → Appearance. The option supports Docker, Compose and host `--path`. It uploads the image through `theming:config background` and does not embed it into CSS.

The Docker/Compose/host installers keep the generated stylesheet small using static assets. Standalone CSS generation and the generic `--occ` wrapper retain data URL embedding for compatibility; large embedded stylesheets may exceed OCC or database limits. Prefer the Docker, Compose or host installer. Limit each asset to 2 MiB. Prefer WOFF2 and optimized SVG/WebP. No logo configuration is changed. Only the explicit wallpaper option changes the instance default.

```bash
python3 theme.py --variant apalache-spring --no-assets --output apalache-spring.css
./install.py --docker nextcloud --variant apalache-spring
```

## Compatibility and testing

The source is designed for modern Firefox/Chromium with CSS nesting and `:has()`. The login, dashboard and settings selectors were checked against Nextcloud 33 source. Calendar uses FullCalendar CSS variables and should be checked against your installed Calendar version. The automated tests cover variant discovery/selection, assembly, migration, idempotent replacement and uninstallation; they do not replace visual tests on a real instance.

For first installation, verify login in a private browser window, Dashboard widgets, Calendar month/week/day, preferences and administration, then Files in list/grid modes. Check compact screens and high-contrast settings. No live Nextcloud instance was available to visually validate this update.

The existing license and root wallpaper are unchanged. The lightweight committed Spring CSS omits embedded fonts and icons; the installer always generates the full version from the available assets.

### Summer Night Hakone

Use the recommended Geist Sans variable font (OFL 1.1) from https://vercel.com/font in `variants/summer-night-hakone/fonts/variable.woff2` (or `.ttf`), with its license. The current system font stack is used until the file is provided. Use `variants/summer-night-hakone/wallpaper.webp` (or `wallpaper.png` / `wallpaper.jpg`), then install with `--install-wallpaper` if desired. No CSS wallpaper override is applied. Build a portable preview with `python3 theme.py --variant summer-night-hakone --no-assets --output summer-night-hakone.css`.
