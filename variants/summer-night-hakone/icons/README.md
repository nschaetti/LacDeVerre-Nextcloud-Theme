# Variant icons

Drop SVG, PNG or WebP files here. The compiler embeds recognized filenames:
- `folder.svg`, `file.svg`: file-list icons.
- `app-files.svg`, `app-dashboard.svg`, `app-calendar.svg`, `app-mail.svg`, etc.: navigation icons keyed by Nextcloud app ID (links with /apps/APP_ID).
- Other icons: use `url("asset:icons/custom.svg")` in the variant's overrides.css.

Missing icons keep the existing/native appearance. SVG, PNG, WebP are searched in that order. Use small optimized assets. App menu DOM structure can vary with Nextcloud versions.
