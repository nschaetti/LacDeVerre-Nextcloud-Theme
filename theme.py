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
        '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.woff2': 'font/woff2'}
ICON_EXTENSIONS = ('.svg', '.png', '.webp')
WALLPAPER_EXTENSIONS = ('.webp', '.jpg', '.jpeg', '.png')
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


def asset_url(folder, relative):
    """Embed a local variant asset; never read a file outside the variant."""
    folder = folder.resolve()
    path = (folder / relative).resolve()
    if folder not in path.parents or path.suffix.lower() not in MIME:
        raise ValueError(f'Invalid asset path: {relative}')
    if not path.is_file():
        raise ValueError(f'Missing variant asset: {relative}')
    if not 0 < path.stat().st_size <= MAX_ASSET_BYTES:
        raise ValueError(f'Asset is empty or exceeds 2 MiB: {relative}')
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    return f'url("data:{MIME[path.suffix.lower()]};base64,{encoded}")'


def find_asset(folder, stem, extensions):
    for extension in extensions:
        relative = stem + extension
        if (folder / relative).is_file():
            return relative
    return None


def expand_assets(css, folder):
    return ASSET_REF.sub(lambda m: asset_url(folder, m[2]), css)


def font_rules(folder, key):
    family = f'"LDV {key}"'
    variable = find_asset(folder, 'fonts/variable', ('.woff2',))
    if variable:
        faces = [(variable, '100 900')]
    else:
        faces = [(f'fonts/{name}.woff2', weight)
                 for name, weight in (('regular', '400'), ('bold', '700'))
                 if (folder / f'fonts/{name}.woff2').is_file()]
    if not faces:
        return '', ''
    rules = []
    for path, weight in faces:
        rules.append('@font-face {\n'
                     f'  font-family: {family};\n'
                     f'  src: {asset_url(folder, path)} format("woff2");\n'
                     f'  font-weight: {weight};\n'
                     '  font-style: normal;\n'
                     '  font-display: swap;\n}')
    return '\n\n'.join(rules), f'--ldv-bundled-font: {family}, var(--ldv-font-family, system-ui, sans-serif);'


def visual_assets(folder):
    """Convention-based assets; missing files keep native icons."""
    rules = []
    wallpaper = find_asset(folder, 'wallpaper', WALLPAPER_EXTENSIONS)
    if wallpaper:
        rules.append(f'--ldv-wallpaper: {asset_url(folder, wallpaper)};\n'
                     '--image-background: var(--ldv-wallpaper);\n'
                     '--image-login-background: var(--ldv-wallpaper);\n'
                     'background-image: var(--ldv-wallpaper) !important;\n'
                     'background-size: cover;\nbackground-position: center;\n'
                     'background-attachment: fixed;\n'
                     '& :is(#content, #content-vue).app-dashboard #app-dashboard {\n'
                     '  background-image: none;\n}')
    for kind in ('folder', 'file'):
        relative = find_asset(folder, f'icons/{kind}', ICON_EXTENSIONS)
        if relative:
            rules.append(f'& :is(#content, #content-vue).app-files .files-list__row-icon > .{kind}-icon {{\n'
                         f'  background-image: {asset_url(folder, relative)};\n'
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
                     f'  background-image: {asset_url(folder, relative)};\n'
                     '  background-position: center;\n  background-repeat: no-repeat;\n'
                     '  background-size: var(--ldv-app-icon-size, contain);\n  filter: none;\n'
                     '  & .app-menu-icon__icon { opacity: 0; }\n}')
    return '\n\n'.join(rules)


def render(variant=DEFAULT):
    key = resolve_variant(variant)
    folder = ROOT / 'variants' / key
    tokens = folder / 'tokens.css'
    styles = sorted((ROOT / 'styles').glob('*.css'))
    files = [tokens, *(p for p in styles if p.name != '90-accessibility.css')]
    custom = folder / 'overrides.css'
    if custom.is_file():
        files.append(custom)
    chunks = []
    faces, font_token = font_rules(folder, key)
    for path in files:
        css = path.read_text(encoding='utf-8').strip()
        if '/* BEGIN Lac de Verre */' in css or '/* END Lac de Verre */' in css:
            raise ValueError(f'Reserved install markers in {path}')
        if path == tokens and font_token:
            css += '\n' + font_token
        chunks.append(f'/* {path.relative_to(ROOT).as_posix()} */\n{expand_assets(css, folder)}')
    assets = visual_assets(folder)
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
    parser.add_argument('--list-variants', action='store_true')
    args = parser.parse_args()
    if args.list_variants:
        for key, data in variants().items():
            print(f'{key}: {data["name"]}')
        return
    css = render(args.variant)
    if args.output:
        args.output.write_text(css, encoding='utf-8')
    else:
        print(css, end='')


if __name__ == '__main__':
    main()
