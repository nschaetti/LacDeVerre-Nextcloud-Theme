# Lac de Verre

A glass-inspired customizable Nextcloud theme with light and dark variants. This update targets Nextcloud 33 and the Custom CSS app (`theming_customcss`). No Nextcloud source file is patched.

## Variants

| Variant | Appearance | ID |
| --- | --- | --- |
| Alpine Winter | Dark, blue-grey glass and pixel-art file icons | `alpine-winter` |
| Apalache Spring | Light, pale sage glass, floating dashboard cards and native icons | `apalache-spring` |

## Install or update

From the repository root, with Python 3 and permission to run Nextcloud's `occ`:

```bash
# Interactive variant selection (Docker)
./install.py --docker nextcloud

# Non-interactive installation or variant switch
./install.py --docker nextcloud --variant alpine-winter
./install.py --docker nextcloud --variant apalache-spring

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

The theme is intentionally scoped to the listed screens; unrelated apps retain their native appearance. High-contrast modes bypass the theme; reduced transparency disables blur and uses opaque surfaces. The selected variant determines the palette on supported screens regardless of the ordinary light/dark preference. Variant-local wallpaper overrides the native wallpaper only within the theme scope. Removing the theme restores native appearance settings. The root wallpaper is unchanged.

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

Keep `--ldv-panel-rgb` and `--ldv-ice-rgb` synchronized with their corresponding colors. The tokens have comments in French. Optional variant assets are embedded by the compiler, without external requests.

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
Use `fonts/variable.woff2` for a variable font or the regular/bold pair. The
installer embeds recognized icons, fonts and wallpaper files automatically.
Additional scoped CSS may reference `url("asset:icons/custom.svg")`. Missing
icons retain the native or existing variant appearance. Apalache Spring uses
a green/blue gradient until its photographic wallpaper is placed in the
variant folder.

Large stylesheets are passed to OCC via `config:import /dev/stdin` instead of
command-line arguments; the installer imports only the Custom CSS app setting
and verifies it. This assumes Linux/POSIX with /dev/stdin and an OCC wrapper
forwarding stdin. Limit each asset to 2 MiB and the combined CSS to 4 MiB.
Prefer small WebP, SVG and WOFF2 files; verify database and app limits on your
instance. Data URLs work with Nextcloud's default CSP for images and fonts;
custom policies may differ. No global wallpaper/logo configuration is changed.

```bash
python3 theme.py --variant apalache-spring --output apalache-spring.css
./install.py --docker nextcloud --variant apalache-spring
```

## Compatibility and testing

The source is designed for modern Firefox/Chromium with CSS nesting and `:has()`. The login, dashboard and settings selectors were checked against Nextcloud 33 source. Calendar uses FullCalendar CSS variables and should be checked against your installed Calendar version. The automated tests cover variant discovery/selection, assembly, migration, idempotent replacement and uninstallation; they do not replace visual tests on a real instance.

For first installation, verify login in a private browser window, Dashboard widgets, Calendar month/week/day, preferences and administration, then Files in list/grid modes. Check compact screens and high-contrast settings. No live Nextcloud instance was available to visually validate this update.

The existing license and root wallpaper are unchanged. The generated spring photographic wallpaper is provided separately.
