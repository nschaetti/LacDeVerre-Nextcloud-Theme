import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import shutil
import json

import theme
from install import BEGIN, END, BLOCK, choose_variant, update_stylesheet, parse_args, write_stylesheet


class ThemeTests(unittest.TestCase):
    def test_generated_css_is_current(self):
        self.assertEqual(theme.render(), (theme.ROOT / 'lac-de-verre.css').read_text())

    def test_all_screens_present(self):
        css = theme.render()
        for selector in ('#body-login', '.app-files', '.app-dashboard', '.app-calendar', '.app-settings'):
            self.assertIn(selector, css)
        self.assertIn('prefers-reduced-transparency', css)
        self.assertIn('prefers-contrast: no-preference', css)
        self.assertNotIn(BEGIN, css)

    def test_reinstall_and_uninstall_preserve_other_css(self):
        original = 'body { font-size: 14px; }\n/* unrelated */'
        installed = update_stylesheet(original, theme.render())
        self.assertEqual(installed, update_stylesheet(installed, theme.render()))
        self.assertEqual(original, update_stylesheet(installed, None))
        replaced = update_stylesheet(installed, '/* another variant */')
        self.assertEqual(replaced.count(BEGIN), 1)
        self.assertNotIn('alpine-winter', replaced)
        self.assertEqual(update_stylesheet(replaced, None), original)

    def test_legacy_block_migration(self):
        legacy = f'{BEGIN}\n/* old style */\n{END}'
        self.assertEqual(choose_variant(None, legacy, False), theme.DEFAULT)
        self.assertEqual(update_stylesheet(legacy, theme.render()).count(BEGIN), 1)

    def test_malformed_markers(self):
        for css in (BEGIN, END, f'{BEGIN}\n{END}\n{BEGIN}\n{END}'):
            with self.assertRaises(ValueError):
                update_stylesheet(css, theme.render())

    def test_variant_choice(self):
        self.assertEqual(choose_variant('Alpine Winter', '', False), theme.DEFAULT)
        self.assertEqual(choose_variant(None, '', False), theme.DEFAULT)
        with patch('builtins.input', return_value='1'):
            self.assertEqual(choose_variant(None, '', True), theme.DEFAULT)
        with self.assertRaises(ValueError):
            choose_variant('not-real', '', False)

    def test_discover_and_switch_second_variant(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(theme.ROOT / 'styles', root / 'styles')
            shutil.copytree(theme.ROOT / 'variants', root / 'variants')
            new = root / 'variants' / 'test-variant'
            shutil.copytree(root / 'variants' / theme.DEFAULT, new)
            (new / 'variant.json').write_text(json.dumps({'name': 'Test Variant'}))
            with patch.object(theme, 'ROOT', root):
                self.assertIn('test-variant', theme.variants())
                css = theme.render('Test Variant')
                installed = update_stylesheet('', css)
                self.assertEqual(choose_variant(None, installed, False), 'test-variant')
                switched = update_stylesheet(installed, theme.render(theme.DEFAULT))
                self.assertNotIn('test-variant', switched)
                self.assertEqual(switched.count(END), 1)

    def test_spring_variant(self):
        css = theme.render('Apalache Spring')
        self.assertIn('--ldv-color-scheme: light;', css)
        self.assertNotIn('image-rendering: pixelated', css)
        self.assertNotIn('--ldv-spring-fallback', css)
        self.assertNotIn('--image-background:', css)
        self.assertNotIn('background-image: none;', css)
        self.assertIn('image-rendering: pixelated', theme.render('alpine-winter'))

    def test_local_assets_and_fonts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(theme.ROOT / 'styles', root / 'styles')
            shutil.copytree(theme.ROOT / 'variants', root / 'variants')
            folder = root / 'variants' / 'apalache-spring'
            (folder / 'icons' / 'folder.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            (folder / 'icons' / 'app-files.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            (folder / 'fonts' / 'regular.woff2').write_bytes(b'wOF2fake-test-fixture')
            (folder / 'wallpaper.webp').write_bytes(b'RIFFfake-test-fixture')
            with patch.object(theme, 'ROOT', root):
                css = theme.render('apalache-spring')
                self.assertIn('data:image/svg+xml;base64,', css)
                self.assertNotIn('data:image/webp;base64,', css)
                self.assertEqual(theme.wallpaper_path('apalache-spring'), folder / 'wallpaper.webp')
                self.assertIn('data:font/woff2;base64,', css)
                self.assertLess(css.index('@font-face'), css.index(theme.SCOPE))
                self.assertIn('a.app-menu-entry__link', css)
                with self.assertRaises(ValueError):
                    theme.asset_url(folder, '../alpine-winter/icons/folder.svg')

    def test_repository_font_and_wallpaper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(theme.ROOT / 'styles', root / 'styles')
            shutil.copytree(theme.ROOT / 'variants', root / 'variants')
            (root / 'fonts').mkdir()
            (root / 'images').mkdir()
            (root / 'fonts' / 'test.ttf').write_bytes(b'test-font')
            (root / 'images' / 'lake.png').write_bytes(b'test-image')
            folder = root / 'variants' / 'apalache-spring'
            (folder / 'variant.json').write_text(json.dumps({
                'name': 'Apalache Spring',
                'wallpaper': 'images/lake.png',
                'font_sources': [{'file': 'fonts/test.ttf', 'weight': '100 900'}],
            }))
            with patch.object(theme, 'ROOT', root):
                css = theme.render('apalache-spring')
                self.assertIn('data:font/ttf;base64,', css)
                self.assertIn('format("truetype")', css)
                self.assertIn('--ldv-bundled-font:', css)
                self.assertNotIn('data:font/ttf;base64,', theme.render('apalache-spring', include_assets=False))
                self.assertEqual(theme.wallpaper_path('apalache-spring'), root / 'images' / 'lake.png')
                self.assertNotIn('data:image/png;base64,', css)

    def test_native_wallpaper_docker_stream(self):
        from install import install_wallpaper, occ_command
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'lake.png'
            path.write_bytes(b'image')
            args = parse_args(['--docker', 'nextcloud', '--install-wallpaper'])
            with patch('install.subprocess.run') as run:
                install_wallpaper(args, occ_command(args), path)
                cmd = run.call_args.args[0]
                self.assertEqual(cmd[:3], ['docker', 'exec', '-i'])
                self.assertIn('theming:config background', ' '.join(cmd))
                self.assertEqual(run.call_args.kwargs['input'], b'image')

    def test_static_asset_render_and_upload(self):
        from install import asset_publisher, occ_command, ASSET_DIR
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(theme.ROOT / 'styles', root / 'styles')
            shutil.copytree(theme.ROOT / 'variants', root / 'variants')
            font = root / 'variants' / 'apalache-spring' / 'fonts' / 'variable.ttf'
            font.write_bytes(b'x' * 900_000)
            args = parse_args(['--docker', 'nextcloud', '--webroot', '/cloud'])
            with patch.object(theme, 'ROOT', root), patch('install.subprocess.run') as run:
                run.return_value.returncode = 0
                publish = asset_publisher(args, occ_command(args))
                css = theme.render('apalache-spring', publish=publish)
                self.assertIn('/cloud/' + ASSET_DIR + '/', css)
                self.assertIn('.ttf") format("truetype")', css)
                self.assertNotIn('data:font/', css)
                self.assertLess(len(css.encode()), 65_000)
                cmd = run.call_args.args[0]
                self.assertEqual(cmd[:3], ['docker', 'exec', '-i'])
                self.assertEqual(run.call_args.kwargs['input'], font.read_bytes())
                self.assertIn('chmod 644', ' '.join(cmd))

    def test_occ_error_includes_diagnostic(self):
        from install import run_occ
        with patch('install.subprocess.run') as run:
            run.return_value.returncode = 1
            run.return_value.stderr = ''
            run.return_value.stdout = 'The file must contain a valid json array'
            with self.assertRaisesRegex(RuntimeError, 'valid json array'):
                run_occ(['php', 'occ'], 'config:import', '/dev/stdin', input_text='{}')

    def test_write_large_css_via_stream(self):
        value = 'x' * 150_000
        with patch('install.run_occ') as run, patch('install.read_config', return_value=value):
            write_stylesheet(['php', 'occ'], value)
            args, kwargs = run.call_args
            self.assertEqual(args[1:], ('config:import', '/dev/stdin'))
            self.assertEqual(json.loads(kwargs['input_text'])['apps']['theming_customcss']['customcss'], value)

    def test_write_small_css(self):
        with patch('install.run_occ') as run, patch('install.read_config', return_value='test'):
            write_stylesheet(['php', 'occ'], 'test')
            run.assert_called_once_with(['php', 'occ'], 'config:app:set',
                                        'theming_customcss', 'customcss', '--value=test')

    def test_summer_night_hakone(self):
        css = theme.render('Summer Night Hakone', include_assets=False)
        self.assertIn('--ldv-color-scheme: dark;', css)
        self.assertIn("--ldv-font-family: 'Geist'", css)
        self.assertIn('--ldv-button-radius: 999px;', css)
        self.assertIn('--ldv-dashboard-bg: transparent;', css)
        self.assertNotIn('--image-background:', css)
        self.assertNotIn('image-rendering: pixelated', css)
        self.assertEqual(theme.resolve_variant('Summer Night Hakone'), 'summer-night-hakone')
        self.assertEqual(css, (theme.ROOT / 'summer-night-hakone.css').read_text(encoding='utf-8'))

    def test_list_without_target(self):
        self.assertTrue(parse_args(['--list-variants']).list_variants)


if __name__ == '__main__':
    unittest.main()
