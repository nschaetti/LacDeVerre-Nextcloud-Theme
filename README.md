# Lac de Verre

A dark theme for the Nextcloud **Files** app. The Nuit palette combines smoked glass, a deep lake-blue background, glacier-blue highlights, and amber pixel-art folders. On desktop, the Files panel floats over an Alpine lake wallpaper. The icons are drawn on a 16 × 16 pixel grid.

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

The installer installs or enables Custom CSS as needed and adds Lac de Verre in its own CSS block. It preserves any existing CSS rules outside that block. The installer embeds the bundled wallpaper in the stylesheet so Nextcloud serves it with the theme. Reload **Files** after installation. The theme applies to all users who have access to Custom CSS.

## Updating and uninstalling

After running `git pull`, rerun the installation command to update the theme. To uninstall it, add `uninstall` to the command. For example, with Docker run:

```sh
./install.py uninstall --docker nextcloud
```

Custom CSS remains available for your other styles. Avoid editing those styles in the administration interface while the script is running.

## Scope

To show your Nextcloud background in Files, add this rule below the managed block in Custom CSS.

```css
body { --ldv-wallpaper: var(--image-background); }
```

This first version applies the Nuit palette to Files and its menus, including for users who have selected the standard light appearance. High-contrast modes retain the native Nextcloud appearance. Navigation and menus use opaque surfaces when the browser reports a preference for reduced transparency or lacks support for background blur.

Pixel-art icons replace the default folder icons and the icons for files without thumbnails. Nextcloud still handles previews and sharing badges.
