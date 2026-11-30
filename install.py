#!/usr/bin/env python3
"""Install or remove Lac de Verre using Nextcloud's occ command."""

import argparse
from base64 import b64encode
import getpass
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

APP = "theming_customcss"
BEGIN = "/* BEGIN Lac de Verre */"
END = "/* END Lac de Verre */"
BLOCK = re.compile(r"(?ms)^" + re.escape(BEGIN) + r"\r?\n.*?^" + re.escape(END) + r"(?=\r?$)")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=("install", "uninstall"), default="install")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--docker", metavar="CONTAINER", help="Docker container running Nextcloud")
    target.add_argument("--compose", metavar="SERVICE", help="Compose service from the current project")
    target.add_argument("--path", metavar="DIRECTORY", help="host directory containing occ")
    target.add_argument("--occ", metavar="COMMAND", help="custom occ command, e.g. 'sudo nextcloud.occ'")
    parser.add_argument("--user", default="www-data", help="Nextcloud web user (default: www-data)")
    return parser.parse_args()


def occ_command(args):
    if args.docker:
        return ["docker", "exec", "--user", args.user, "--", args.docker, "php", "occ"]
    if args.compose:
        return ["docker", "compose", "exec", "-T", "--user", args.user, "--", args.compose, "php", "occ"]
    if args.path:
        path = Path(args.path).expanduser().resolve() / "occ"
        if not path.is_file():
            raise ValueError(f"occ not found at {path}")
        command = ["php", str(path)]
        if getpass.getuser() != args.user:
            command = ["sudo", "-u", args.user, "--", *command]
        return command
    command = shlex.split(args.occ)
    if not command:
        raise ValueError("--occ requires a command")
    return command


def run_occ(command, *arguments):
    result = subprocess.run(
        [*command, "--no-interaction", *arguments],
        text=True,
        stdout=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"occ {arguments[0]} failed (exit {result.returncode})")
    return result.stdout


def read_config(command, key):
    value = json.loads(run_occ(command, "config:app:get", APP, key, "--default-value=", "--output=json"))
    if not isinstance(value, str):
        raise ValueError(f"Unexpected value for {APP}/{key}")
    return value


def update_stylesheet(current, theme):
    block = BLOCK.search(current)
    expected_markers = 1 if block else 0
    if current.count(BEGIN) != expected_markers or current.count(END) != expected_markers:
        raise ValueError("Lac de Verre markers are incomplete or repeated in Custom CSS")
    if theme is not None:
        replacement = f"{BEGIN}\n{theme.rstrip()}\n{END}"
        if block:
            return current[:block.start()] + replacement + current[block.end():]
        return f"{current}\n\n{replacement}" if current else replacement
    if not block:
        return current
    start = block.start()
    if current[max(0, start - 2):start] == "\n\n":
        start -= 2
    return current[:start] + current[block.end():]


def main():
    args = parse_args()
    command = occ_command(args)
    current = read_config(command, "customcss")
    theme = None
    if args.action == "install":
        theme_dir = Path(__file__).resolve().parent
        theme = (theme_dir / "lac-de-verre.css").read_text(encoding="utf-8")
        if not theme.strip():
            raise ValueError("lac-de-verre.css is empty")
        wallpaper = b64encode((theme_dir / "wallpaper.webp").read_bytes()).decode("ascii")
        theme += f'\n:root {{ --ldv-wallpaper: url("data:image/webp;base64,{wallpaper}"); }}\n'

    updated = update_stylesheet(current, theme)
    # Leave room for the --value= prefix and the terminating NUL on Linux.
    if len(updated.encode("utf-8")) > 120_000:
        raise ValueError("Combined stylesheet is too large for occ config:app:set")

    if args.action == "install":
        apps = json.loads(run_occ(command, "app:list", "--output=json"))
        if APP not in apps["enabled"]:
            operation = "app:enable" if APP in apps["disabled"] else "app:install"
            run_occ(command, operation, APP)

    if updated != current:
        if read_config(command, "customcss") != current:
            raise RuntimeError("Custom CSS changed while the installer was running. Retry the command.")
        run_occ(command, "config:app:set", APP, "customcss", f"--value={updated}")

    # Custom CSS serves the stylesheet with a 24-hour cache. Refresh its URL
    # even on a retry if the stylesheet write succeeded and the cache update failed.
    if updated != current or args.action == "install" or read_config(command, "enabled") != "":
        cache_version = sha256(updated.encode("utf-8")).hexdigest()[:16]
        if read_config(command, "cachebuster") != cache_version:
            run_occ(command, "config:app:set", APP, "cachebuster", f"--value={cache_version}")
    print("Lac de Verre installed." if args.action == "install" else "Lac de Verre removed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Lac de Verre: {error}")
