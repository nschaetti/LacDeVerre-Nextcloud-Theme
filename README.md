# Lac de Verre

A dark theme for the Nextcloud **Files** app. The Nuit palette combines smoked glass, a deep lake-blue background, glacier-blue highlights, and amber pixel-art folders. On desktop, the Files panel floats over the background selected in Nextcloud, with configurable spacing around the panel and a full-width translucent header. The icons are drawn on a 16 × 16 pixel grid.

## Installation

The installer requires Python 3.8 or later on the machine running the script and access to the `occ` command. The [Custom CSS](https://apps.nextcloud.com/apps/theming_customcss) app must be available for your Nextcloud version. The stylesheet targets **Nextcloud 33**.

From the cloned repository, run the command that matches your setup.

| Nextcloud setup | Command |
| --- | --- |
| Docker | `./install.py --docker nextcloud` |
| Docker Compose | `./install.py --compose nextcloud` |
| Native server installation | `./install.py --path /var/www/nextcloud` |
| Snap or another `occ` command | `./install.py --occ 'sudo nextcloud.occ'` |

Replace `nextcloud` with your container or service name. With Docker Compose, run the script from your Compose project directory and pass the path to `install.py`. Use `--user` to specify a web server user other than `www-data` for Docker, Compose, or a native installation.

The installer installs or enables Custom CSS as needed and adds Lac de Verre in its own CSS block. It preserves any existing CSS rules outside that block. Reload **Files** after installation. The theme applies to all users who have access to Custom CSS.

## Customization

Edit the `--ldv-*` variables near the top of [lac-de-verre.css](lac-de-verre.css). Use a value such as `rgb(180 205 245 / 35%)` to set color and opacity together.

| What you want to change | Variables |
| --- | --- |
| Top bar, panel, sidebar, toolbar and table borders | `--ldv-border-*` and the corresponding `*-width` |
| Button fills, labels, icons and borders | `--ldv-button-primary-*`, `--ldv-button-secondary-*`, `--ldv-button-tertiary-*` |
| Checkbox square and checkmark | `--ldv-check-*` |
| Text fields, placeholders and focus | `--ldv-input-*` |
| Profile menu under the avatar | `--ldv-profile-*` |
| File action menus | `--ldv-menu-*` and `--ldv-menu` for the background |

To try an override in Stylus, scope the style to your Nextcloud site and use the same selector as the theme.

```css
body#body-user:not([data-theme-dark-highcontrast], [data-theme-light-highcontrast], [data-theme-highcontrast]):has(:is(#content, #content-vue).app-files) {
  --ldv-border-header: rgb(180 205 245 / 35%);
  --ldv-profile-bg: rgb(15 26 44 / 75%);
  --ldv-profile-padding: 8px;
  --ldv-profile-blur: blur(18px);
}
```

You can also put that rule after the managed block in Nextcloud Custom CSS. The installer replaces the managed block on each update and preserves CSS outside it. To make a permanent change in the repository, edit the variables in `lac-de-verre.css` and rerun the installer.

## Updating and uninstalling

After running `git pull`, rerun the installation command to update the theme. To uninstall it, add `uninstall` to the command. For example, with Docker run:

```sh
./install.py uninstall --docker nextcloud
```

Custom CSS remains available for your other styles. Avoid editing those styles in the administration interface while the script is running.

## Scope

Choose your background in your personal Nextcloud appearance settings. The included [Alpine lake wallpaper](wallpaper.webp) is available to download and select there.

The theme applies the Nuit palette to Files and its menus, including for users who have selected the standard light appearance. High-contrast modes retain the native Nextcloud appearance. Navigation and menus use opaque surfaces when the browser reports a preference for reduced transparency or lacks support for background blur.

Pixel-art icons replace the default folder icons and the icons for files without thumbnails. Nextcloud still handles previews and sharing badges.
