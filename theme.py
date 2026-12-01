#!/usr/bin/env python3
"""Discover variants and compile a self-contained native CSS stylesheet."""
from pathlib import Path
import argparse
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


def render(variant=DEFAULT):
    key = resolve_variant(variant)
    folder = ROOT / 'variants' / key
    files = [folder / 'tokens.css', *sorted((ROOT / 'styles').glob('*.css'))]
    # Variant-specific rules are optional; use the same nesting scope as styles/.
    custom = folder / 'overrides.css'
    if custom.is_file():
        files.insert(-1, custom)  # accessibility remains last
    chunks = []
    for path in files:
        css = path.read_text(encoding='utf-8').strip()
        if '/* BEGIN Lac de Verre */' in css or '/* END Lac de Verre */' in css:
            raise ValueError(f'Reserved install markers in {path}')
        chunks.append(f'/* {path.relative_to(ROOT).as_posix()} */\n{css}')
    inner = textwrap.indent('\n\n'.join(chunks), '    ')
    return (f'/* Lac de Verre — generated CSS; variant: {key} */\n'
            '@media (forced-colors: none) and (prefers-contrast: no-preference) {\n'
            f'  {SCOPE} {{\n{inner}\n  }}\n}}\n')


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
