"""Real-browser acceptance tests for Phase 6.2/6.3/6.5.

Run with: python -m pip install -r requirements.txt -r requirements-e2e.txt
          python -m playwright install chromium
          python -m unittest discover -s e2e -v
"""
import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Phase6BrowserAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = free_port()
        cls.base = f"http://127.0.0.1:{cls.port}"
        app_python = os.environ.get("APP_PYTHON", sys.executable)
        cls.server = subprocess.Popen(
            [app_python, str(ROOT / "app.py"), "--workspace", str(ROOT), "--port", str(cls.port)],
            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError("application server exited before browser tests")
            try:
                with urllib.request.urlopen(cls.base + "/api/diagnostics", timeout=1) as response:
                    if response.status == 200:
                        break
            except (OSError, urllib.error.URLError):
                time.sleep(0.2)
        else:
            cls.server.terminate()
            raise RuntimeError("application server did not become ready")
        cls.playwright = sync_playwright().start()
        launch = {"headless": True, "args": ["--no-sandbox"]}
        chrome = os.environ.get("CHROME_BIN")
        if chrome:
            launch["executable_path"] = chrome
        cls.browser = cls.playwright.chromium.launch(**launch)

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "browser", None):
            cls.browser.close()
        if getattr(cls, "playwright", None):
            cls.playwright.stop()
        if getattr(cls, "server", None) and cls.server.poll() is None:
            cls.server.terminate()
            try:
                cls.server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.server.kill()

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 1440, "height": 900})
        self.page.set_default_timeout(7000)
        self.page_errors = []
        self.page.on("pageerror", lambda error: self.page_errors.append(str(error)))

    def tearDown(self):
        self.page.close()

    def test_locale_switch_persists_and_title_is_not_duplicated(self):
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.assertEqual(self.page.title(), "คลังโปรเจกต์ · DWB Colab Kit")
        self.page.locator("#uiLanguage").select_option("en")
        self.assertEqual(self.page.locator("html").get_attribute("lang"), "en")
        self.assertEqual(self.page.locator("#catalogTitle").inner_text(), "Project Library")
        self.assertEqual(self.page.title(), "Project Library · DWB Colab Kit")
        self.page.reload(wait_until="networkidle")
        self.assertEqual(self.page.locator("html").get_attribute("lang"), "en")
        self.page.locator("#uiLanguage").select_option("th")
        self.assertEqual(self.page.title(), "คลังโปรเจกต์ · DWB Colab Kit")

    def test_keyboard_skip_link_moves_focus_to_main_workspace(self):
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.page.keyboard.press("Tab")
        self.assertEqual(self.page.evaluate("document.activeElement.className"), "skip-link skip-dashboard")
        self.page.keyboard.press("Enter")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "projectGrid")
        board_page = self.browser.new_page()
        try:
            board_page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
            board_page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
            board_page.keyboard.press("Tab")
            self.assertEqual(board_page.evaluate("document.activeElement.className"), "skip-link skip-board")
            board_page.keyboard.press("Enter")
            self.assertEqual(board_page.evaluate("document.activeElement.id"), "canvas")
        finally:
            board_page.close()

    def test_reduced_motion_disables_smooth_motion(self):
        self.page.emulate_media(reduced_motion="reduce")
        self.page.goto(self.base + "/", wait_until="networkidle")
        values = self.page.evaluate("""() => {
          const el = document.querySelector('.project-open') || document.body;
          return {scroll:getComputedStyle(document.documentElement).scrollBehavior,
                  transition:getComputedStyle(el).transitionDuration,
                  animation:getComputedStyle(el).animationDuration};
        }""")
        self.assertEqual(values["scroll"], "auto")
        self.assertTrue(all(float(x.removesuffix("s")) <= 0.01 for x in values["transition"].split(",")))
        self.assertTrue(all(float(x.removesuffix("s")) <= 0.01 for x in values["animation"].split(",")))

    def test_mobile_project_library_has_no_horizontal_overflow(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(self.base + "/", wait_until="networkidle")
        overflow = self.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        self.assertLessEqual(overflow, 1, f"mobile horizontal overflow: {overflow}px")

    def test_axe_wcag_accessibility_on_home_and_board(self):
        axe = ROOT / "node_modules" / "axe-core" / "axe.min.js"
        self.assertTrue(axe.exists(), "npm ci must install axe-core before browser E2E")
        self.page.add_init_script(path=str(axe))
        for route in ("/", "/#examples/second-verse"):
            self.page.goto(self.base + route, wait_until="networkidle")
            if route != "/":
                self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
                self.page.locator("#world .port").first.wait_for(state="visible", timeout=10000)
                self.page.locator("#fitBoard").click()
                self.page.locator("#world button:disabled").first.wait_for(state="attached", timeout=10000)
                self.page.evaluate("() => document.fonts.ready")
                self.page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
            report = self.page.evaluate("""async () => {
              const result = await axe.run(document, {runOnly:{type:'tag',values:[
                'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'
              ]}});
              return result.violations.map(v => ({id:v.id,impact:v.impact,help:v.help,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}));
            }""")
            self.assertEqual(report, [], f"axe accessibility violations on {route}: {report}")

    def test_axe_wcag_accessibility_on_cut_backup_and_live_dialogs(self):
        axe = ROOT / "node_modules" / "axe-core" / "axe.min.js"
        self.page.add_init_script(path=str(axe))
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.page.locator("#uiLanguage").select_option("en")
        self.page.locator("#manageBackups").click()
        self.page.locator("#backupDialog[open]").wait_for(state="visible", timeout=7000)
        report = self.page.evaluate("""async () => (await axe.run(document,{runOnly:{type:'tag',values:[
          'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'
        ]}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)}))""")
        self.assertEqual(report, [], f"axe violations in backup dialog: {report}")
        self.page.locator("#closeBackup").click()

        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        for control, dialog in (("openCut", "cutDialog"), ("openLive", "liveDialog")):
            with self.subTest(dialog=dialog):
                try:
                    self.page.locator("#" + control).click()
                    self.page.locator("#" + dialog + "[open]").wait_for(state="visible", timeout=7000)
                    report = self.page.evaluate("""async () => (await axe.run(document,{runOnly:{type:'tag',values:[
                      'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'
                    ]}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)}))""")
                    self.assertEqual(report, [], f"axe violations in {dialog}: {report}")
                finally:
                    close = "#closeCut" if dialog == "cutDialog" else "#closeLive"
                    if self.page.locator("#" + dialog + "[open]").count():
                        self.page.locator(close).click(force=True)
        self.page.locator("#openLive").click()
        self.page.locator("#liveDialog[open]").wait_for(state="visible", timeout=7000)
        self.page.locator('#liveBody [data-op="settings"]').click()
        self.page.locator("#driveDialog[open]").wait_for(state="visible", timeout=7000)
        report = self.page.evaluate("""async () => (await axe.run(document,{runOnly:{type:'tag',values:[
          'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'
        ]}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)}))""")
        self.assertEqual(report, [], f"axe violations in drive settings: {report}")
        self.page.locator('#driveDialog [data-pick="root"]').click()
        self.page.locator("#folderDialog[open]").wait_for(state="visible", timeout=7000)
        self.assertEqual(self.page.locator("#folderTitle").inner_text(), "Choose local My Drive")
        report = self.page.evaluate("""async () => (await axe.run(document,{runOnly:{type:'tag',values:[
          'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'
        ]}})).violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)}))""")
        self.assertEqual(report, [], f"axe violations in folder picker: {report}")
        self.page.locator("#cancelFolder").click()
        self.page.locator("#closeDrive").click()
        self.page.locator("#closeLive").click()
        self.assertEqual(self.page_errors, [])

    def test_accessibility_tree_exposes_landmarks_and_named_controls(self):
        for route in ("/", "/#examples/second-verse"):
            self.page.goto(self.base + route, wait_until="networkidle")
            if route != "/":
                self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
            session = self.page.context.new_cdp_session(self.page)
            tree = session.send("Accessibility.getFullAXTree")["nodes"]
            roles = {node.get("role", {}).get("value") for node in tree if not node.get("ignored")}
            self.assertIn("main", roles, f"main landmark missing at {route}")
            buttons = [node for node in tree if not node.get("ignored") and node.get("role", {}).get("value") == "button"]
            unnamed = [node for node in buttons if not node.get("name", {}).get("value", "").strip()]
            self.assertEqual(unnamed, [], f"unnamed AX buttons at {route}")
            session.detach()

    def test_mobile_board_has_no_document_horizontal_overflow(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        overflow = self.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        self.assertLessEqual(overflow, 1, f"mobile board horizontal overflow: {overflow}px")

    def test_board_controls_require_zoom_in_before_interaction(self):
        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        self.assertGreater(self.page.locator("#world button:not(:disabled)").count(), 0)
        self.page.locator("#minus").click()
        self.assertEqual(self.page.locator("#world button:not(:disabled)").count(), 0)
        self.assertGreater(self.page.locator("#world button:disabled").count(), 0)
        self.assertIn("90%", self.page.locator("#scale").get_attribute("aria-label"))
        self.page.locator("#scale").click()
        self.assertGreater(self.page.locator("#world button:not(:disabled)").count(), 0)

    def test_board_interactive_targets_have_minimum_hit_area_when_enabled(self):
        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        result = self.page.evaluate("""() => Array.from(document.querySelectorAll(
          '#world .port, #world .shot-action, #world .edge-chip, #world .expand-photo'
        )).map(button => ({button,rect:button.getBoundingClientRect()}))
          .filter(({button,rect}) => !button.disabled && rect.right>0 && rect.bottom>0 && rect.left<innerWidth && rect.top<innerHeight)
          .map(({button,rect}) => {
            const hit = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
            return {width:rect.width,height:rect.height,centerOwned:hit===button||button.contains(hit)};
          })""")
        self.assertTrue(result, "board should expose interactive controls at normal zoom")
        self.assertTrue(all(x["width"] >= 24 and x["height"] >= 24 and x["centerOwned"] for x in result), result)

    def test_axe_wcag_accessibility_on_core_dialogs(self):
        axe = ROOT / "node_modules" / "axe-core" / "axe.min.js"
        self.page.add_init_script(path=str(axe))
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.page.locator("#uiLanguage").select_option("en")
        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        for control in ("story", "bible", "continuity", "screenplay", "storyboard", "storyAssistant", "export", "agentReview", "assetBrowser", "add"):
            with self.subTest(dialog=control):
                try:
                    self.page.locator("#" + control).click()
                    self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                    report = self.page.evaluate("""async () => {
                      const result = await axe.run(document, {runOnly:{type:'tag',values:[
                        'wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'
                      ]}});
                      return result.violations.map(v => ({id:v.id,impact:v.impact,help:v.help,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}));
                    }""")
                    self.assertEqual(report, [], f"axe violations in #{control}: {report}")
                finally:
                    if self.page.locator("#editor[open]").count():
                        self.page.locator("#close").click(force=True)
                        self.page.locator("#editor[open]").wait_for(state="hidden", timeout=7000)

    def test_cut_backup_and_live_dialogs_use_selected_locale(self):
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.page.locator("#uiLanguage").select_option("en")
        self.page.locator("#manageBackups").click()
        self.page.locator("#backupDialog[open]").wait_for(state="visible", timeout=7000)
        backup_text = self.page.locator("#backupDialog").inner_text()
        for phrase in ("Project Backup / Restore", "Project", "Include renders and video files", "Create backup", "Local backup files"):
            self.assertIn(phrase, backup_text)
        self.page.locator("#closeBackup").click()

        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        self.page.locator("#openCut").click()
        self.page.locator("#cutDialog[open]").wait_for(state="visible", timeout=7000)
        cut_text = self.page.locator("#cutDialog").inner_text()
        for phrase in ("Assemble clips", "Output quality", "Original take", "Upscaled 2× take", "Export profile", "Multi-track audio mixer", "Add audio file", "Track type", "Add audio track"):
            self.assertIn(phrase, cut_text)
        self.page.locator("#closeCut").click()

        self.page.locator("#openLive").click()
        self.page.locator("#liveDialog[open]").wait_for(state="visible", timeout=7000)
        live_text = self.page.locator("#liveDialog").inner_text()
        self.assertNotRegex(live_text, r"[\u0e00-\u0e7f]")
        self.page.locator('#liveBody [data-op="settings"]').click()
        self.page.locator("#driveDialog[open]").wait_for(state="visible", timeout=7000)
        drive_text = self.page.locator("#driveDialog").inner_text()
        for phrase in ("Project Drive settings", "Select My Drive synced on this device", "Choose My Drive", "Project work folder inside My Drive", "Save Drive settings"):
            self.assertIn(phrase, drive_text)
        self.page.locator("#closeDrive").click()
        self.page.locator("#closeLive").click()
        self.assertEqual(self.page_errors, [])

    def test_major_workspaces_use_english_ui_after_language_switch(self):
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.page.locator("#uiLanguage").select_option("en")
        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)

        cases = [
            ("story", ["Act & Beat structure", "No acts yet", "Scene Breakdown", "No scenes yet", "Edit Story Overview", "Add act"]),
            ("bible", ["Characters (0)", "Location (0)", "Prop (0)", "Wardrobe (0)", "Add"]),
            ("continuity", ["Continuity review", "Findings", "Recommendation", "This shot is not linked to a scene."]),
            ("screenplay", ["Screenplay · Fountain", "Scene Outline", "No standard scene headings found", "Download original .fountain", "Import Fountain file"]),
            ("storyboard", ["Storyboard · Frame order", "Create a draft video", "Video aspect ratio", "Scratch audio (optional" ]),
            ("storyAssistant", ["AI Story Assistant", "Proposals do not change the Story", "AI provider is not configured", "No proposals in this project"]),
            ("export", ["Export project", "Screenplay PDF", "Download PDF", "Export is read-only"]),
            ("agentReview", ["AI Director · Agent QC", "local deterministic reviewers", "Review Story continuity", "No agent tasks in this project"]),
            ("assetBrowser", ["Asset library · Asset Browser", "Files", "References", "All statuses", "Referenced", "Unused", "Missing file", "Hash mismatch"]),
            ("add", ["Shot title", "Assigned scene", "Primary image role", "Duration (seconds)", "Save shot"]),
        ]
        for control, expected in cases:
            with self.subTest(workspace=control):
                try:
                    self.page.locator("#" + control).click()
                    self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                    content = self.page.locator("#fields").inner_text() + "\n" + self.page.locator("#formActions").inner_text()
                    title = self.page.locator("#dialogTitle").inner_text()
                    for phrase in expected:
                        self.assertIn(phrase, title + "\n" + content, f"{control} missing translated label: {phrase}\n{content[:1200]}")
                finally:
                    if self.page.locator("#editor[open]").count():
                        self.page.locator("#close").click(force=True)
                        self.page.locator("#editor[open]").wait_for(state="hidden", timeout=7000)
        self.assertEqual(self.page_errors, [])

    def test_major_workspaces_render_thai_labels(self):
        self.page.goto(self.base + "/", wait_until="networkidle")
        self.assertEqual(self.page.evaluate("getLocale()"), "th")
        self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
        self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)
        cases = [
            ("story", ["โครงสร้างองก์และบีต", "ยังไม่มี Act", "Scene Breakdown", "แก้ไข Story Overview", "＋ เพิ่ม Act"]),
            ("bible", ["ตัวละคร (0)", "สถานที่ (0)", "พร็อพ (0)", "เครื่องแต่งกาย (0)"]),
            ("continuity", ["ตรวจสอบความต่อเนื่อง", "ข้อค้นพบ", "แนวทาง", "ช็อตนี้ยังไม่ได้ผูกกับฉาก"]),
            ("add", ["เพิ่มช็อต", "นำเข้าภาพจากเครื่อง", "ภาพแนบของช็อต", "บทพูดให้ใช้รูปแบบ H3", "บันทึกช็อต"]),
        ]
        for control, expected in cases:
            with self.subTest(workspace=control):
                try:
                    self.page.locator("#" + control).click()
                    self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                    content = self.page.locator("#fields").inner_text() + "\n" + self.page.locator("#formActions").inner_text()
                    title = self.page.locator("#dialogTitle").inner_text()
                    for phrase in expected:
                        self.assertIn(phrase, title + "\n" + content, f"{control} missing Thai label: {phrase}")
                finally:
                    if self.page.locator("#editor[open]").count():
                        self.page.locator("#close").click(force=True)
                        self.page.locator("#editor[open]").wait_for(state="hidden", timeout=7000)

    def test_story_proposal_and_scene_forms_follow_locale(self):
        cases = {
            "en": {
                "proposal": ("Create Story proposal", "Story section to propose", "Current value (read-only)", "Proposed value"),
                "scene": ("Add scene", "Scene summary"),
            },
            "th": {
                "proposal": ("สร้างข้อเสนอ Story", "ส่วนของ Story ที่ต้องการเสนอ", "ข้อมูลปัจจุบัน (อ่านอย่างเดียว)", "ข้อมูลที่เสนอใหม่"),
                "scene": ("เพิ่มฉาก", "สรุปเหตุการณ์ในฉาก"),
            },
        }
        for language, expected in cases.items():
            with self.subTest(language=language):
                self.page.goto(self.base + "/", wait_until="networkidle")
                self.page.locator("#uiLanguage").select_option(language)
                self.page.goto(self.base + "/#examples/second-verse", wait_until="networkidle")
                self.page.locator("body:not(.at-home)").wait_for(state="attached", timeout=10000)

                self.page.locator("#storyAssistant").click()
                self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                self.page.locator("#newStoryProposal").click()
                self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                proposal = self.page.locator("#dialogTitle").inner_text() + "\n" + self.page.locator("#fields").inner_text()
                for phrase in expected["proposal"]:
                    self.assertIn(phrase, proposal)
                self.page.locator("#close").click(force=True)

                self.page.locator("#story").click()
                self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                self.page.locator("#addScene").click()
                self.page.locator("#editor[open]").wait_for(state="visible", timeout=7000)
                scene = self.page.locator("#dialogTitle").inner_text() + "\n" + self.page.locator("#fields").inner_text()
                for phrase in expected["scene"]:
                    self.assertIn(phrase, scene)
                self.page.locator("#close").click(force=True)
        self.assertEqual(self.page_errors, [])

    def test_interactive_controls_have_accessible_names_on_home_and_board(self):
        for route in ("/", "/#examples/second-verse"):
            self.page.goto(self.base + route, wait_until="networkidle")
            unnamed = self.page.evaluate("""() => [...document.querySelectorAll('button, input, select, textarea, a[href]')]
              .filter(el => !el.hidden && el.getAttribute('aria-hidden') !== 'true' &&
                !(el.closest('[hidden]')) && !(el.type === 'hidden') &&
                !(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') ||
                  el.getAttribute('title') || (el.labels && [...el.labels].some(label => label.innerText.trim())) ||
                  el.innerText.trim() || el.value || el.alt))
              .map(el => ({tag:el.tagName,id:el.id,cls:String(el.className).slice(0,80)}))""")
            self.assertEqual(unnamed, [], f"unnamed interactive controls at {route}: {unnamed}")
        self.assertEqual(self.page_errors, [])


if __name__ == "__main__":
    unittest.main()
