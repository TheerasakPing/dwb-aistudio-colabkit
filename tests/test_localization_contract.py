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

    def test_all_static_html_translation_keys_exist_in_both_locales(self):
        html = (ROOT / 'web/index.html').read_text(encoding='utf-8')
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        keys = set(re.findall(r'data-i18n(?:-placeholder|-aria-label)?=[\"\']([^\"\']+)', html))
        for language in ('th', 'en'):
            block = re.search(rf'{language}:\s*\{{(.*?)\n    \}}', locale, re.S)
            self.assertIsNotNone(block, f'missing {language} dictionary')
            available = set(re.findall(r"(?:^|[,\s])([A-Za-z][A-Za-z0-9]*):", block.group(1)))
            for assigned in re.findall(rf'Object\.assign\(dictionaries\.{language},\s*\{{(.*?)\}}\);', locale, re.S):
                available.update(re.findall(r"(?:^|[,\s])([A-Za-z][A-Za-z0-9]*):", assigned))
            self.assertFalse(keys - available, f'{language} missing keys: {sorted(keys - available)}')

    def test_every_runtime_translation_key_exists_in_both_languages(self):
        locale = (ROOT / 'web/locale.js').read_text(encoding='utf-8')
        sources = '\n'.join(path.read_text(encoding='utf-8') for path in (ROOT / 'web').glob('*.js'))
        used = set(re.findall(r"window\.t\(['\"]([A-Za-z][A-Za-z0-9]*)['\"]\)", sources))
        for language in ('th', 'en'):
            block = re.search(rf'{language}:\s*\{{(.*?)\n    \}}', locale, re.S)
            self.assertIsNotNone(block, f'missing {language} dictionary')
            available = set(re.findall(r"(?:^|[,\s])([A-Za-z][A-Za-z0-9]*):", block.group(1)))
            for assigned in re.findall(rf'Object\.assign\(dictionaries\.{language},\s*\{{(.*?)\}}\);', locale, re.S):
                available.update(re.findall(r"(?:^|[,\s])([A-Za-z][A-Za-z0-9]*):", assigned))
            self.assertFalse(used - available, f'{language} missing runtime keys: {sorted(used - available)}')

    def test_phase6_story_workspace_dynamic_labels_use_locale_keys(self):
        app = (ROOT / 'web/app.js').read_text(encoding='utf-8')
        graph = (ROOT / 'web/graph.js').read_text(encoding='utf-8')
        for key in (
            'p6ImagesUsed', 'p6BoardReferences', 'p6ShotImage', 'p6AssetRegistryNote',
            'p6ImageReadError', 'p6ActLabel', 'p6BeatCount', 'p6Logline',
            'p6GenreAudience', 'p6Synopsis', 'p6Premise', 'p6Conflict', 'p6Stakes',
            'p6Themes', 'p6EditScene', 'p6AddScene', 'p6AnimaticPreview', 'p6NoFrame',
            'p6AudioAttached', 'p6NoAudio', 'p6CreateAiProposal', 'p6AiProposalInfo',
            'p6TargetToDevelop', 'p6NoWriteUntilApproved', 'p6ProposalCreated',
            'p6ProposalCompareNote', 'p6StoryProposalTarget', 'p6ProposalValuePlaceholder',
            'p6CreateStoryProposal', 'p6Before', 'p6RejectReasonPlaceholder',
            'p6HashInvalid', 'p6ReviewNotes', 'p6RestoreRevision',
            'p6RestoreRevisionDescription', 'p6AgentCollaborationDescription',
            'p6ProjectFolderLabel', 'p6JumpToSourceCard', 'p6ErrorOpeningData',
        ):
            self.assertIn(f"window.t('{key}')", app + graph, f'missing runtime translation {key}')
        for untranslated in (
            'ภาพที่ใช้', 'ภาพบนกระดานกับช็อต', 'สร้างข้อเสนอด้วย AI Provider',
            'ส่วนของ Story ที่ต้องการเสนอ', 'ข้อมูลปัจจุบัน (อ่านอย่างเดียว)',
            'เอาภาพอ้างอิงเดิมออก', 'ไปที่การ์ดต้นทาง',
        ):
            self.assertNotIn(untranslated, app + graph, f'untranslated UI literal remains: {untranslated}')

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


if __name__ == '__main__':
    unittest.main()
