import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import shutil
import json

import theme
from install import BEGIN, END, BLOCK, choose_variant, update_stylesheet, parse_args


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

    def test_list_without_target(self):
        self.assertTrue(parse_args(['--list-variants']).list_variants)


if __name__ == '__main__':
    unittest.main()
