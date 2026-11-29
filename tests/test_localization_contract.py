import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class LocalizationContractTests(unittest.TestCase):
    def test_language_switcher_and_locale_module_are_loaded(self):
        html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
        self.assertIn('id="uiLanguage"', html)
        self.assertIn('src="/locale.js"', html)
        self.assertEqual(html.count('src="/locale.js"'), 1)

    def test_locale_module_has_thai_english_and_persistent_choice(self):
        source = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        self.assertRegex(source, r"th:\s*\{")
        self.assertRegex(source, r"en:\s*\{")
        self.assertIn("localStorage.setItem('dwb-ui-language'", source)
        self.assertIn("localStorage.getItem('dwb-ui-language'", source)
        self.assertIn("window.dispatchEvent(new CustomEvent('localechange'", source)

    def test_dashboard_empty_states_have_bilingual_keys(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        dashboard = (ROOT / 'web/dashboard.js').read_text(encoding='utf-8')
        for key in ('noMatch', 'noArchived', 'noActive'):
            self.assertRegex(locale, rf"{key}:\s*'[^']+'")
            self.assertIn(f"window.t('{key}')", dashboard)


if __name__ == '__main__':
    unittest.main()
