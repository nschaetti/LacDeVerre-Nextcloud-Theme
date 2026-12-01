#!/usr/bin/env python3
"""Install or remove Lac de Verre using Nextcloud's occ command."""
import argparse
import getpass
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit, quote

from theme import DEFAULT, render, resolve_variant, variants, wallpaper_path

APP = 'theming_customcss'
BEGIN = '/* BEGIN Lac de Verre */'
END = '/* END Lac de Verre */'
BLOCK = re.compile(r'(?ms)^' + re.escape(BEGIN) + r'\r?\n.*?^' + re.escape(END) + r'(?=\r?$)')


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=('install', 'uninstall'), default='install')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--docker', metavar='CONTAINER', help='Docker container running Nextcloud')
    target.add_argument('--compose', metavar='SERVICE', help='Compose service from the current project')
    target.add_argument('--path', metavar='DIRECTORY', help='host directory containing occ')
    target.add_argument('--occ', metavar='COMMAND', help="custom occ command, e.g. 'sudo nextcloud.occ'")
    parser.add_argument('--user', default='www-data', help='Nextcloud web user')
    parser.add_argument('--variant', help='variant id or display name')
    parser.add_argument('--webroot', help='Nextcloud URL path (e.g. /cloud); normally auto-detected')
    parser.add_argument('--install-wallpaper', action='store_true', help='set the selected variant image as the native instance default wallpaper; personal choices remain available')
    parser.add_argument('--list-variants', action='store_true', help='list variants without contacting Nextcloud')
    args = parser.parse_args(argv)
    if not args.list_variants and not any((args.docker, args.compose, args.path, args.occ)):
        parser.error('specify --docker, --compose, --path or --occ')
    if args.action == 'uninstall' and (args.variant or args.install_wallpaper):
        parser.error('--variant and --install-wallpaper are only used when installing')
    if args.install_wallpaper and args.occ:
        parser.error('--install-wallpaper requires --docker, --compose or --path')
    return args


def occ_command(args):
    if args.docker:
        return ['docker', 'exec', '--user', args.user, '--', args.docker, 'php', 'occ']
    if args.compose:
        return ['docker', 'compose', 'exec', '-T', '--user', args.user, '--', args.compose, 'php', 'occ']
    if args.path:
        path = Path(args.path).expanduser().resolve() / 'occ'
        if not path.is_file():
            raise ValueError(f'occ not found at {path}')
        command = ['php', str(path)]
        if getpass.getuser() != args.user:
            command = ['sudo', '-u', args.user, '--', *command]
        return command
    command = shlex.split(args.occ)
    if not command:
        raise ValueError('--occ requires a command')
    return command


def run_occ(command, *arguments, input_text=None):
    if input_text is not None and command[:2] == ['docker', 'exec']:
        command = [*command[:2], '-i', *command[2:]]
    result = subprocess.run([*command, '--no-interaction', *arguments], text=True,
                            input=input_text, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode:
        detail = (result.stderr or result.stdout or '').strip()
        # Do not dump large CSS or encoded assets in exception messages.
        detail = re.sub(r'data:[^\s\"\']{100,}', '[embedded asset omitted]', detail)[:3000]
        raise RuntimeError(f'occ {arguments[0]} failed (exit {result.returncode}): {detail or "no diagnostic output"}')
    return result.stdout


ASSET_DIR = 'themes/lac-de-verre-assets'


def asset_webroot(args, command):
    """Infer the installation's URL prefix; allow an explicit override."""
    if args.webroot is not None:
        root = args.webroot
    else:
        root = run_occ(command, 'config:system:get', 'overwritewebroot', '--default-value=').strip()
        if not root:
            cli_url = run_occ(command, 'config:system:get', 'overwrite.cli.url', '--default-value=').strip()
            root = urlsplit(cli_url).path
    if root and (not root.startswith('/') or root.startswith('//')
                 or any(part in ('.', '..') for part in root.split('/'))
                 or any(c in root for c in '?#\\\r\n')):
        raise ValueError('Invalid --webroot; use a path such as /cloud or /')
    return quote(root.rstrip('/'), safe='/%-._~')


def asset_publisher(args, command):
    """Copy immutable assets to Nextcloud's web root, outside the database.

    Called while rendering CSS; only content-addressed filenames are created.
    Old assets remain available for cached stylesheets and other variants.
    """
    webroot = None
    published = set()

    def publish(path):
        nonlocal webroot
        if webroot is None:
            webroot = asset_webroot(args, command)
        content = path.read_bytes()
        filename = sha256(content).hexdigest() + path.suffix.lower()
        if filename not in published:
            if args.docker or args.compose:
                prefix = command[:-2]
                if args.docker:
                    prefix = [*prefix[:2], '-i', *prefix[2:]]
                directory = ASSET_DIR
            else:
                prefix = [] if getpass.getuser() == args.user else ['sudo', '-u', args.user, '--']
                directory = str(Path(args.path).expanduser().resolve() / ASSET_DIR)
            script = (
                'set -eu; umask 022; dir=$1; name=$2; '
                'mkdir -p "$dir"; tmp=$(mktemp "$dir/.ldv.XXXXXXXX"); '
                'trap \'rm -f "$tmp"\' EXIT; '
                'cat > "$tmp"; chmod 644 "$tmp"; mv -f "$tmp" "$dir/$name"'
            )
            result = subprocess.run([*prefix, 'sh', '-c', script, 'ldv-asset', directory, filename],
                                    input=content, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode:
                raise RuntimeError(f'Cannot install static asset {path.name}: '
                                   + result.stderr.decode(errors='replace').strip()[:2000])
            published.add(filename)
            print(f'Installed web asset: {path.name}')
        return f'url("{webroot}/{ASSET_DIR}/{filename}")'

    return publish


def read_config(command, key):
    value = json.loads(run_occ(command, 'config:app:get', APP, key, '--default-value=', '--output=json'))
    if not isinstance(value, str):
        raise ValueError(f'Unexpected value for {APP}/{key}')
    return value


def write_stylesheet(command, css):
    """Stream large asset bundles instead of exceeding OS argument limits."""
    if len(css.encode('utf-8')) <= 120_000:
        run_occ(command, 'config:app:set', APP, 'customcss', f'--value={css}')
    else:
        payload = json.dumps({'apps': {APP: {'customcss': css}}})
        run_occ(command, 'config:import', '/dev/stdin', input_text=payload)
    if read_config(command, 'customcss') != css:
        raise RuntimeError('The saved stylesheet differs from the generated stylesheet')


def update_stylesheet(current, theme):
    block = BLOCK.search(current)
    expected = 1 if block else 0
    if current.count(BEGIN) != expected or current.count(END) != expected:
        raise ValueError('Lac de Verre markers are incomplete or repeated in Custom CSS')
    if theme is not None:
        if BEGIN in theme or END in theme:
            raise ValueError('Theme contains reserved installation markers')
        replacement = f'{BEGIN}\n{theme.rstrip()}\n{END}'
        if block:
            return current[:block.start()] + replacement + current[block.end():]
        return f'{current}\n\n{replacement}' if current else replacement
    if not block:
        return current
    start = block.start()
    if current[max(0, start - 2):start] == '\n\n':
        start -= 2
    return current[:start] + current[block.end():]


def choose_variant(requested, current, interactive=None):
    if requested:
        return resolve_variant(requested)
    available = variants()
    block = BLOCK.search(current)
    installed = re.search(r'generated CSS; variant: ([a-z0-9-]+) \*/', block.group() if block else '')
    default = installed[1] if installed and installed[1] in available else DEFAULT
    if interactive is None:
        interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if not interactive:
        return default
    keys = list(available)
    print('Available Lac de Verre variants:')
    for index, key in enumerate(keys, 1):
        print(f'  {index}. {available[key]["name"]} ({key})' + (' [default]' if key == default else ''))
    while True:
        choice = input(f'Choose a variant [{keys.index(default) + 1}]: ').strip()
        if not choice:
            return default
        if choice.isdigit() and 1 <= int(choice) <= len(keys):
            return keys[int(choice) - 1]
        try:
            return resolve_variant(choice)
        except ValueError:
            print('Invalid choice. Enter a number, variant id or name.')


def install_wallpaper(args, command, path):
    """Upload to the server's native theming app, not to Custom CSS."""
    if args.docker or args.compose:
        prefix = command[:-2]  # replace php occ with a temporary-file upload
        if args.docker:
            prefix = [*prefix[:2], '-i', *prefix[2:]]
        script = (
            'set -eu; umask 077; tmp=$(mktemp -d); '
            'trap \'rm -rf "$tmp"\' EXIT; '
            'cat > "$tmp/wallpaper.$1"; '
            'php occ --no-interaction theming:config background "$tmp/wallpaper.$1"'
        )
        subprocess.run([*prefix, 'sh', '-c', script, 'ldv-wallpaper', path.suffix.lower()[1:]],
                       input=path.read_bytes(), check=True)
    else:
        # The web user may differ from the user invoking the installer.
        with tempfile.TemporaryDirectory(prefix='ldv-wallpaper-') as tmp:
            folder = Path(tmp)
            folder.chmod(0o755)
            image = folder / ('wallpaper' + path.suffix.lower())
            image.write_bytes(path.read_bytes())
            image.chmod(0o644)
            run_occ(command, 'theming:config', 'background', str(image))
    print('Native instance wallpaper updated. Personal wallpaper settings remain available.')


def main(argv=None):
    args = parse_args(argv)
    if args.list_variants:
        for key, data in variants().items():
            print(f'{key}: {data["name"]}')
        return
    # Validate explicit variant before touching the server.
    if args.variant:
        resolve_variant(args.variant)
    command = occ_command(args)
    current = read_config(command, 'customcss')
    selected = choose_variant(args.variant, current) if args.action == 'install' else None
    image = wallpaper_path(selected) if args.install_wallpaper else None
    if args.install_wallpaper and image is None:
        raise ValueError(f'No wallpaper found for {selected}')
    # Validate existing markers before publishing files or changing anything.
    update_stylesheet(current, None)
    publish = asset_publisher(args, command) if selected and not args.occ else None
    stylesheet = render(selected, publish=publish) if selected else None
    updated = update_stylesheet(current, stylesheet)
    # Keep the database-backed Custom CSS response reasonably small.
    if len(updated.encode('utf-8')) > 4 * 1024 * 1024:
        raise ValueError('Combined stylesheet exceeds 4 MiB; optimize wallpaper, icons or fonts')
    if selected:
        apps = json.loads(run_occ(command, 'app:list', '--output=json'))
        if APP not in apps['enabled']:
            operation = 'app:enable' if APP in apps['disabled'] else 'app:install'
            run_occ(command, operation, APP)
    if updated != current:
        if read_config(command, 'customcss') != current:
            raise RuntimeError('Custom CSS changed while the installer was running. Retry the command.')
        write_stylesheet(command, updated)
    # Refresh the 24-hour stylesheet cache, even when retrying after a partial write.
    if updated != current or selected or read_config(command, 'enabled') != '':
        cache_version = sha256(updated.encode('utf-8')).hexdigest()[:16]
        if read_config(command, 'cachebuster') != cache_version:
            run_occ(command, 'config:app:set', APP, 'cachebuster', f'--value={cache_version}')
    if selected:
        if '@font-face {' in stylesheet:
            print('Bundled web font installed as static assets.' if publish else 'Bundled web font embedded in Custom CSS.')
        else:
            print('Using the variant system font stack.')
    if image:
        install_wallpaper(args, command, image)
    print(f'Lac de Verre — {variants()[selected]["name"]} installed.' if selected else 'Lac de Verre removed.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, EOFError, subprocess.CalledProcessError) as error:
        sys.exit(f'Lac de Verre: {error}')
    except KeyboardInterrupt:
        sys.exit(130)
