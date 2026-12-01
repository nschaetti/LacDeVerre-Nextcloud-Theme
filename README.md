# Lac de Verre — Alpine Winter

A glass-inspired, dark, customizable Nextcloud theme. This update targets Nextcloud 33 and the Custom CSS app (`theming_customcss`). No Nextcloud source file is patched.

## Install or update

From the repository root, with Python 3 and permission to run Nextcloud's `occ`:

```bash
# Interactive variant selection (Docker)
./install.py --docker nextcloud

# Non-interactive installation or variant switch
./install.py --docker nextcloud --variant alpine-winter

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

The theme is intentionally scoped to the listed screens; unrelated apps retain their native appearance. High-contrast modes bypass the theme; reduced transparency disables blur and uses opaque surfaces. The theme is dark regardless of the ordinary light/dark preference. Nextcloud still manages the wallpaper: use the existing `wallpaper.webp` or choose your own in the appearance settings. The login background is also managed natively and can differ from an authenticated user's wallpaper.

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

Keep `--ldv-panel-rgb` and `--ldv-ice-rgb` synchronized with their corresponding colors. The tokens have comments in French. The wallpaper remains external to CSS so images are not embedded in the database configuration.

Preview a variant using Stylus or Nextcloud Custom CSS by generating a single file:

```bash
python3 theme.py --variant my-variant --output my-variant.css
```

After editing Alpine Winter, regenerate the committed standalone stylesheet:

```bash
python3 theme.py --variant alpine-winter --output lac-de-verre.css
python3 -m unittest discover -s tests -v
```

## Compatibility and testing

The source is designed for modern Firefox/Chromium with CSS nesting and `:has()`. The login, dashboard and settings selectors were checked against Nextcloud 33 source. Calendar uses FullCalendar CSS variables and should be checked against your installed Calendar version. The automated tests cover variant discovery/selection, assembly, migration, idempotent replacement and uninstallation; they do not replace visual tests on a real instance.

For first installation, verify login in a private browser window, Dashboard widgets, Calendar month/week/day, preferences and administration, then Files in list/grid modes. Check compact screens and high-contrast settings. No live Nextcloud instance was available to visually validate this update.

The existing repository license and wallpaper are unchanged by this update.
