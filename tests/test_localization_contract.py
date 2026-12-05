import pathlib
import re
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class LocalizationContractTests(unittest.TestCase):
    def test_language_switcher_and_locale_module_are_loaded(self):
        html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
        self.assertIn('id="uiLanguage"', html)
        self.assertIn('src="/locale.js"', html)
        self.assertEqual(html.count('src="/locale.js"'), 1)

    def test_localization_javascript_modules_parse(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js is not installed in this test environment")
        for filename in ("locale.js", "app.js", "dashboard.js", "graph.js", "live.js", "review-cut.js"):
            result = subprocess.run(
                [node, "--check", str(ROOT / "web" / filename)],
                capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(result.returncode, 0, f"{filename}: {result.stderr}")

    def test_locale_module_has_thai_english_and_persistent_choice(self):
        source = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        self.assertRegex(source, r"th:\s*\{")
        self.assertRegex(source, r"en:\s*\{")
        self.assertIn("localStorage.setItem('dwb-ui-language'", source)
        self.assertIn("localStorage.getItem('dwb-ui-language'", source)
        self.assertIn("window.dispatchEvent(new CustomEvent('localechange'", source)

    def test_all_static_html_translation_keys_exist_in_both_locales(self):
        html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        keys = set(re.findall(r'data-i18n(?:-placeholder|-aria-label)?=[\"\']([^\"\']+)', html))
        for language in ('th', 'en'):
            block = re.search(rf'{language}:\s*\{{(.*?)\n    \}}', locale, re.S)
            self.assertIsNotNone(block, f'missing {language} dictionary')
            available = set(re.findall(r"(?:^|[,\s])([A-Za-z][A-Za-z0-9]*):", block.group(1)))
            self.assertFalse(keys - available, f'{language} missing keys: {sorted(keys - available)}')

    def test_audio_library_heading_is_localized_without_mutating_the_list(self):
        html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        self.assertIn('<h4 data-i18n="audioLibrary">', html)
        self.assertNotIn("cutAudioLibrary:'audioLibrary'", locale)

    def test_dashboard_card_counts_use_locale_dictionary(self):
        dashboard = (ROOT / 'web/dashboard.js').read_text(encoding='utf-8')
        self.assertIn("window.t('shots')", dashboard)
        self.assertIn("window.t('minutes')", dashboard)

    def test_dashboard_actions_use_localized_labels(self):
        dashboard = (ROOT / 'web/dashboard.js').read_text(encoding='utf-8')
        for key in ('emptyCover', 'manageProject', 'projectName', 'scriptSummary',
                    'saveChanges', 'restoreProject', 'archiveProject', 'backupRestore',
                    'verify', 'download', 'restoreAsNew', 'backupEmpty', 'backupProgress',
                    'backupSuccess', 'verifying', 'verified', 'hashValid', 'restoreConfirm',
                    'restoreQuestion', 'restoreProgress', 'restoreSuccess', 'restoreWarning',
                    'openRestored'):
            self.assertIn(f"window.t('{key}')", dashboard, f'dashboard missing {key}')

    def test_story_and_cut_workspaces_use_localized_ui_labels(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        for filename, keys in {
            'app.js': ('confirmDelete', 'confirmDeleteScene', 'chooseFountainFile',
                       'fileTooLarge24', 'buildingAnimatic', 'buildAnimatic',
                       'copyPromptDone', 'selectPromptCopy', 'requestChanges',
                       'renderReview', 'acceptPlan', 'secondsUnit', 'versionReadOnly'),
            'review-cut.js': ('installing', 'installFfmpegMerge', 'gain',
                              'offsetSeconds', 'audioStartSeconds', 'audioEndSeconds',
                              'removeTimeline', 'checkingAddingAudio', 'splitAt',
                              'splitInsideRange', 'readyContinuous', 'readyToMerge',
                              'buildingLocal', 'checkingTakes', 'take', 'waitingTake'),
            'graph.js': ('copyRaw',),
        }.items():
            source = (ROOT / 'web' / filename).read_text(encoding='utf-8')
            for key in keys:
                self.assertIn(f"window.t('{key}')", source, f'{filename} missing {key}')
                self.assertRegex(locale, rf"{key}:\s*'[^']+'")

    def test_live_colab_and_drive_picker_use_bilingual_ui_labels(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        live = (ROOT / 'web/live.js').read_text(encoding='utf-8')
        for key in ('liveQueued', 'liveSending', 'liveRendering', 'liveDone',
                    'liveWaitColab', 'liveQueueCount', 'timeDetails',
                    'liveRestartConfirm', 'liveDriveNewSession', 'liveSavedLocally',
                    'folderReading', 'folderNoChildren', 'folderNoResponse',
                    'folderChooseDriveFirst', 'liveConnectionFailed',
                    'liveWaitNotebook', 'liveT4Limit', 'liveRunTake', 'liveShotTake',
                    'liveOriginal', 'liveUseTake', 'liveTakePrefix', 'liveConnected',
                    'liveNotebookDrive', 'liveUploadNotebook', 'liveDownloadNotebook',
                    'liveT4Preview', 'liveStartNewSession', 'liveOpenDriveDesktop',
                    'liveView2x', 'liveViewOriginal', 'liveUploadNotebook', 'liveDownloadNotebook',
                    'liveReviewNote', 'liveReviewHint', 'liveReviewResult',
                    'liveSaveReview', 'liveHistory', 'liveNoTakes', 'shotReference',
                    'openClip', 'totalTime', 'liveTimeDetails', 'renderQueueOrder'):
            self.assertRegex(locale, rf"{key}:\s*'[^']+'"); self.assertIn(key, live, f'Live Colab missing {key}')
        self.assertIn('new Intl.DateTimeFormat(window.getLocale?.()', live)
        self.assertIn("window.t('dialogueTrack')", (ROOT / 'web/review-cut.js').read_text(encoding='utf-8'))
        self.assertNotIn('takeLabelsEn', live)

    def test_cut_status_and_home_document_title_follow_selected_locale(self):
        cut = (ROOT / 'web/review-cut.js').read_text(encoding='utf-8')
        app = (ROOT / 'web/app.js').read_text(encoding='utf-8')
        self.assertIn("window.t('shots')", cut)
        self.assertIn("window.t('hasAudio')", cut)
        self.assertIn("document.title=window.t('homeTitle')", app)
        self.assertIn("document.title = window.t('homeTitle')", app)
        self.assertNotIn("' · ' + data.rows.length + ' ช็อต'", cut)

    def test_ci_matrix_jobs_are_not_cancelled_by_followup_pushes(self):
        workflow = (ROOT / '.github/workflows/offline-checks.yml').read_text(encoding='utf-8')
        self.assertIn('fail-fast: false', workflow)
        self.assertIn('cancel-in-progress: false', workflow)
        self.assertIn('group: offline-checks-${{ github.ref }}-${{ github.sha }}', workflow)

    def test_dashboard_empty_states_have_bilingual_keys(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        dashboard = (ROOT / 'web/dashboard.js').read_text(encoding='utf-8')
        for key in ('noMatch', 'noArchived', 'noActive'):
            self.assertRegex(locale, rf"{key}:\s*'[^']+'")
            self.assertIn(f"window.t('{key}')", dashboard)


    def test_static_accessibility_attributes_have_english_mappings(self):
        html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        values = {
            value for value in re.findall(r"""(?:aria-label|placeholder|title)=["']([^"']+)""", html)
            if re.search(r'[\u0E00-\u0E7F]', value)
        }
        for value in values:
            self.assertTrue("'" + value + "':" in locale or '"' + value + '":' in locale,
                            f'missing English accessibility attribute translation: {value}')

    def test_dynamic_workspace_dialogs_have_english_ui_translations(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        app = (ROOT / 'web/app.js').read_text(encoding='utf-8')
        self.assertIn('function localizeUiFragment(root)', locale)
        self.assertIn('window.localizeUiFragment = localizeUiFragment', locale)
        self.assertIn("window.localizeUiFragment?.($('fields'))", app)
        self.assertIn("window.localizeUiFragment?.($('dialogTitle'))", app)
        for thai, english in {
            'โครงสร้างองก์และบีต': 'Act & Beat Structure',
            'Story Bible · ตัวละคร': 'Story Bible · Characters',
            'ตรวจสอบความต่อเนื่อง': 'Continuity Check',
            'AI Director · Agent QC': 'AI Director · Agent QC',
            'Storyboard · ลำดับเฟรม': 'Storyboard · Frame Order',
            'บทภาพยนตร์ · Fountain': 'Screenplay · Fountain',
            'ส่งออกโปรเจกต์': 'Export Project',
            'ยังไม่ผูกฉาก': 'Unassigned scene',
            'ข้อแก้ไข': 'Requested changes',
            'บทของโปรเจกต์': 'Project script',
            'ชื่อโปรเจกต์': 'Project title',
            'บันทึกบท': 'Save script',
        }.items():
            self.assertIn(thai, locale)
            self.assertIn(english, locale)

    def test_dynamic_localization_only_translates_exact_ui_text_nodes(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        self.assertIn('const uiOriginalText = new WeakMap()', locale)
        self.assertIn('const uiOriginalAttributes = new WeakMap()', locale)
        self.assertIn('function translateUiText(value)', locale)
        self.assertIn('doc.createTreeWalker(root, NodeFilter.SHOW_TEXT)', locale)
        self.assertIn("node.parentElement?.closest('[data-user-content]')", locale)
        self.assertIn('state.translated !== null && value !== state.translated', locale)
        self.assertIn('node.nodeValue = state.original', locale)
        self.assertIn('window.addEventListener(\'localechange\'', locale)


if __name__ == '__main__':
    unittest.main()
