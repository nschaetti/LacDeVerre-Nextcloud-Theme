#!/usr/bin/env python3
"""Discover variants and compile a self-contained native CSS stylesheet."""
from pathlib import Path
import argparse
import base64
import json
import re
import textwrap

ROOT = Path(__file__).resolve().parent
DEFAULT = 'alpine-winter'
SCOPE = ('body:is(#body-user, #body-login)'
         ':not([data-theme-dark-highcontrast], [data-theme-light-highcontrast], '
         '[data-theme-highcontrast])'
         ':is(#body-login, :has(:is(#content, #content-vue)'
         ':is(.app-files, .app-dashboard, .app-calendar, .app-settings)))')
MEDIA = '@media (forced-colors: none) and (prefers-contrast: no-preference)'
MIME = {'.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp',
        '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.woff2': 'font/woff2',
        '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf'}
ICON_EXTENSIONS = ('.svg', '.png', '.webp')
WALLPAPER_EXTENSIONS = ('.webp', '.jpg', '.jpeg', '.png')
FONT_FORMATS = {'.woff2': 'woff2', '.woff': 'woff', '.ttf': 'truetype', '.otf': 'opentype'}
FONT_EXTENSIONS = tuple(FONT_FORMATS)
ASSET_REF = re.compile(r"""url\(\s*(['"])asset:([A-Za-z0-9_./-]+)\1\s*\)""")
MAX_ASSET_BYTES = 2 * 1024 * 1024


def variants():
    """A directory with variant.json and tokens.css is an installable variant."""
    result = {}
    for folder in sorted((ROOT / 'variants').iterdir()):
        if not folder.is_dir() or not (folder / 'variant.json').is_file():
            continue
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', folder.name):
            raise ValueError(f'Invalid variant id: {folder.name}')
        data = json.loads((folder / 'variant.json').read_text(encoding='utf-8'))
        if not isinstance(data.get('name'), str) or not (folder / 'tokens.css').is_file():
            raise ValueError(f'Incomplete variant: {folder.name}')
        result[folder.name] = data
    if DEFAULT not in result:
        raise ValueError(f'Missing default variant: {DEFAULT}')
    return result


def resolve_variant(value):
    available = variants()
    if value in available:
        return value
    matches = [key for key, data in available.items() if data['name'].casefold() == value.casefold()]
    if len(matches) == 1:
        return matches[0]
    raise ValueError(f'Unknown variant {value!r}. Available: {", ".join(available)}')


def asset_url(folder, relative, publish=None):
    """Embed a local variant asset; never read a file outside the variant."""
    folder = folder.resolve()
    path = (folder / relative).resolve()
    if folder not in path.parents or path.suffix.lower() not in MIME:
        raise ValueError(f'Invalid asset path: {relative}')
    if not path.is_file():
        raise ValueError(f'Missing variant asset: {relative}')
    if not 0 < path.stat().st_size <= MAX_ASSET_BYTES:
        raise ValueError(f'Asset is empty or exceeds 2 MiB: {relative}')
    if publish is not None:
        return publish(path)
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    return f'url("data:{MIME[path.suffix.lower()]};base64,{encoded}")'


def find_asset(folder, stem, extensions):
    for extension in extensions:
        relative = stem + extension
        if (folder / relative).is_file():
            return relative
    return None


def expand_assets(css, folder, publish=None):
    return ASSET_REF.sub(lambda m: asset_url(folder, m[2], publish), css)


def repository_asset(relative, directory, extensions):
    """Resolve an explicitly configured asset inside a repository asset directory."""
    if not isinstance(relative, str) or not relative:
        raise ValueError('Asset path must be a nonempty string')
    base = (ROOT / directory).resolve()
    path = (ROOT / relative).resolve()
    if base not in path.parents or path.suffix.lower() not in extensions:
        raise ValueError(f'Invalid {directory} asset: {relative}')
    return path


def wallpaper_path(variant):
    """Find the optional wallpaper for native Nextcloud theming installation."""
    key = resolve_variant(variant)
    folder = ROOT / 'variants' / key
    local = find_asset(folder, 'wallpaper', WALLPAPER_EXTENSIONS)
    if local:
        path = (folder / local).resolve()
        if folder.resolve() not in path.parents:
            raise ValueError('Wallpaper must be inside its variant')
        return path
    configured = variants()[key].get('wallpaper')
    if configured:
        path = repository_asset(configured, 'images', WALLPAPER_EXTENSIONS)
        if path.is_file():
            return path
    return None


def font_rules(folder, key, publish=None):
    family = f'"LDV {key}"'
    faces = []
    for style, variable_name, static_names in (
        ('normal', 'variable', (('regular', '400'), ('medium', '500'), ('semibold', '600'), ('bold', '700'))),
        ('italic', 'variable-italic', (('italic', '400'), ('bold-italic', '700'))),
    ):
        variable = find_asset(folder, f'fonts/{variable_name}', FONT_EXTENSIONS)
        if variable:
            faces.append((folder, variable, '100 900', style))
        else:
            for name, weight in static_names:
                path = find_asset(folder, f'fonts/{name}', FONT_EXTENSIONS)
                if path:
                    faces.append((folder, path, weight, style))
    # Variant-local fonts take precedence; otherwise use explicitly mapped
    # repository files (for example the original Google Fonts distribution).
    if not any(face[3] == 'normal' for face in faces):
        for spec in variants()[key].get('font_sources', []):
            path = repository_asset(spec['file'], 'fonts', FONT_EXTENSIONS)
            weight = str(spec.get('weight', '100 900'))
            style = spec.get('style', 'normal')
            if not re.fullmatch(r'[1-9]00(?: [1-9]00)?', weight) or style not in ('normal', 'italic'):
                raise ValueError(f'Invalid font face configuration: {spec}')
            if path.is_file() and not any(face[3] == style for face in faces):
                faces.append((ROOT / 'fonts', path.relative_to((ROOT / 'fonts').resolve()).as_posix(), weight, style))
    if not faces:
        return '', ''
    rules = []
    for base, path, weight, style in faces:
        fmt = FONT_FORMATS[Path(path).suffix.lower()]
        rules.append('@font-face {\n'
                     f'  font-family: {family};\n'
                     f'  src: {asset_url(base, path, publish)} format("{fmt}");\n'
                     f'  font-weight: {weight};\n'
                     f'  font-style: {style};\n'
                     '  font-display: swap;\n}')
    return '\n\n'.join(rules), f'--ldv-bundled-font: {family}, var(--ldv-font-family, system-ui, sans-serif);'


def visual_assets(folder, publish=None):
    """Convention-based assets; missing files keep native icons."""
    rules = []
    for kind in ('folder', 'file'):
        relative = find_asset(folder, f'icons/{kind}', ICON_EXTENSIONS)
        if relative:
            rules.append(f'& :is(#content, #content-vue).app-files .files-list__row-icon > .{kind}-icon {{\n'
                         f'  background-image: {asset_url(folder, relative, publish)};\n'
                         '  background-position: center;\n  background-repeat: no-repeat;\n'
                         '  background-size: var(--ldv-file-icon-size, 90%);\n'
                         '  image-rendering: auto;\n  & > svg { opacity: 0; }\n}')
    icons = folder / 'icons'
    app_ids = set()
    if icons.is_dir():
        for path in icons.iterdir():
            match = re.fullmatch(r'app-([a-zA-Z0-9_-]+)', path.stem)
            if match and path.suffix in ICON_EXTENSIONS and path.is_file():
                app_ids.add(match[1])
    for app in sorted(app_ids):
        relative = find_asset(folder, f'icons/app-{app}', ICON_EXTENSIONS)
        selector = (f'& #header a.app-menu-entry__link:is([href*="/apps/{app}/"], '
                    f'[href$="/apps/{app}"], [href*="/apps/{app}?"]) .app-menu-icon')
        rules.append(f'{selector} {{\n'
                     f'  background-image: {asset_url(folder, relative, publish)};\n'
                     '  background-position: center;\n  background-repeat: no-repeat;\n'
                     '  background-size: var(--ldv-app-icon-size, contain);\n  filter: none;\n'
                     '  & .app-menu-icon__icon { opacity: 0; }\n}')
    return '\n\n'.join(rules)


def render(variant=DEFAULT, *, include_assets=True, publish=None):
    key = resolve_variant(variant)
    folder = ROOT / 'variants' / key
    tokens = folder / 'tokens.css'
    styles = sorted((ROOT / 'styles').glob('*.css'))
    files = [tokens, *(p for p in styles if p.name != '90-accessibility.css')]
    custom = folder / 'overrides.css'
    if custom.is_file():
        files.append(custom)
    chunks = []
    faces, font_token = font_rules(folder, key, publish) if include_assets else ('', '')
    for path in files:
        css = path.read_text(encoding='utf-8').strip()
        if '/* BEGIN Lac de Verre */' in css or '/* END Lac de Verre */' in css:
            raise ValueError(f'Reserved install markers in {path}')
        if path == tokens and font_token:
            css += '\n' + font_token
        chunks.append(f'/* {path.relative_to(ROOT).as_posix()} */\n{expand_assets(css, folder, publish)}')
    assets = visual_assets(folder, publish) if include_assets else ''
    if assets:
        chunks.append('/* Automatically embedded variant assets */\n' + assets)
    accessibility = ROOT / 'styles' / '90-accessibility.css'
    chunks.append(f'/* {accessibility.relative_to(ROOT).as_posix()} */\n'
                  + accessibility.read_text(encoding='utf-8').strip())
    inner = textwrap.indent('\n\n'.join(chunks), '    ')
    font_block = textwrap.indent(faces, '  ') + '\n\n' if faces else ''
    return (f'/* Lac de Verre — generated CSS; variant: {key} */\n'
            f'{MEDIA} {{\n{font_block}  {SCOPE} {{\n{inner}\n  }}\n}}\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', default=DEFAULT)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--no-assets', action='store_true', help='generate a lightweight CSS preview without bundled fonts or convention-based icons')
    parser.add_argument('--list-variants', action='store_true')
    args = parser.parse_args()
    if args.list_variants:
        for key, data in variants().items():
            print(f'{key}: {data["name"]}')
        return
    css = render(args.variant, include_assets=not args.no_assets)
    if args.output:
        args.output.write_text(css, encoding='utf-8')
    else:
        print(css, end='')


if __name__ == '__main__':
    main()
