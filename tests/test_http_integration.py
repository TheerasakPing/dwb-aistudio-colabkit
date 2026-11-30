"""Offline HTTP integration/security tests for the local board server."""
import base64
import hashlib
from io import BytesIO
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from PIL import Image

import app


class LocalHTTPIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp.name)
        (self.workspace / "projects").mkdir()
        (self.workspace / "examples").mkdir()
        self.server = app.create_server(self.workspace, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, method="GET", path="/api/boards", payload=None,
                origin="same", host=None, content_type="application/json",
                content_length=None, cli_marker=False):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        body = payload if isinstance(payload, bytes) else (
            json.dumps(payload).encode("utf-8") if payload is not None else None
        )
        headers = {}
        if body is not None:
            headers["Content-Type"] = content_type
        if origin == "same":
            headers["Origin"] = f"http://127.0.0.1:{self.port}"
        elif origin != "missing":
            headers["Origin"] = origin
        if cli_marker:
            headers["X-DWB-Client"] = "local-cli"
        if host is not None:
            headers["Host"] = host
        if content_length is not None:
            headers["Content-Length"] = str(content_length)
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        status = response.status
        connection.close()
        try:
            decoded = json.loads(raw) if raw else None
        except (json.JSONDecodeError, UnicodeDecodeError):
            decoded = raw
        return status, decoded

    def create_project(self, origin="same"):
        return self.request("POST", "/api/boards",
                            {"title": "Integration Film", "script": "Scene one"},
                            origin=origin)

    def test_workspace_pages_expose_keyboard_skip_links_and_landmarks(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'class="skip-link skip-dashboard" href="#projectGrid"', page)
        self.assertIn(b'id="projectGrid" class="project-grid" tabindex="-1"', page)
        self.assertIn(b'class="skip-link skip-board" href="#canvas"', page)
        self.assertIn(b'id="canvas" tabindex="-1" role="region"', page)
        status, css = self.request("GET", "/style.css")
        self.assertEqual(status, 200)
        self.assertIn(b'prefers-reduced-motion:reduce', css)

    def test_language_selector_and_localization_bundle_are_served(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="uiLanguage"', page)
        self.assertIn('<option value="th">ไทย</option>'.encode('utf-8'), page)
        self.assertIn(b'<option value="en">English</option>', page)
        self.assertIn(b'/locale.js', page)
        status, bundle = self.request("GET", "/locale.js")
        self.assertEqual(status, 200)
        self.assertIn(b'localStorage.setItem', bundle)
        self.assertIn(b'Project Library', bundle)
        self.assertIn(b'window.setLocale', bundle)

    def test_dashboard_exposes_accessible_diagnostics_link(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'href="/api/diagnostics"', page)
        self.assertIn(b'rel="noopener"', page)
        self.assertIn('ตรวจสุขภาพระบบ'.encode('utf-8'), page)

    def test_diagnostics_reports_safe_runtime_and_workspace_health(self):
        status, result = self.request("GET", "/api/diagnostics")
        self.assertEqual(status, 200)
        self.assertEqual(result["status"], "healthy")
        self.assertTrue(result["workspace"]["readable_writable"])
        self.assertTrue(result["workspace"]["projects_directory"])
        self.assertTrue(result["workspace"]["examples_directory"])
        self.assertTrue(result["checks"]["loopback_only"])
        self.assertIn("python", result)
        self.assertNotIn("workspace_path", result)

    def test_unexpected_server_error_returns_safe_actionable_500(self):
        with patch.object(app.Handler, "dispatch", side_effect=RuntimeError("secret internal detail")):
            status, result = self.request("GET", "/api/diagnostics")
        self.assertEqual(status, 500)
        self.assertIn("Diagnostics", result["error"])
        self.assertNotIn("secret internal detail", result["error"])

    def test_server_factory_binds_only_to_ipv4_loopback(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.server.workspace, self.workspace.resolve())

    def test_get_board_catalog_works_with_local_host(self):
        status, result = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(result, [])

    def test_post_accepts_matching_browser_origin(self):
        origin = f"http://127.0.0.1:{self.port}"
        status, result = self.create_project(origin=origin)
        self.assertEqual(status, 200)
        self.assertRegex(result["id"], r"^projects/board-[a-f0-9]{12}$")

    def test_post_without_origin_requires_local_cli_marker(self):
        status, result = self.request(
            "POST", "/api/boards", {"title": "Unmarked", "script": "x"},
            origin="missing"
        )
        self.assertEqual(status, 403)
        self.assertIn("error", result)

    def test_post_without_origin_accepts_marked_direct_cli(self):
        status, result = self.request(
            "POST", "/api/boards", {"title": "CLI Film", "script": "x"},
            origin="missing", cli_marker=True
        )
        self.assertEqual(status, 200)
        self.assertTrue(result["id"].startswith("projects/"))

    def test_post_rejects_foreign_origin(self):
        status, result = self.create_project(origin="https://attacker.invalid")
        self.assertEqual(status, 403)
        self.assertIn("error", result)

    def test_post_rejects_invalid_host(self):
        status, result = self.request(
            "POST", "/api/boards", {"title": "x", "script": "y"},
            host="attacker.invalid"
        )
        self.assertEqual(status, 403)
        self.assertIn("error", result)

    def test_post_accepts_localhost_host_alias_with_matching_origin(self):
        host = f"localhost:{self.port}"
        status, result = self.request(
            "POST", "/api/boards", {"title": "Alias Film", "script": "Scene"},
            origin=f"http://{host}", host=host
        )
        self.assertEqual(status, 200)
        self.assertTrue(result["id"].startswith("projects/"))

    def test_post_rejects_non_json_content_type(self):
        status, result = self.request(
            "POST", "/api/boards", {"title": "x", "script": "y"},
            content_type="text/plain"
        )
        self.assertEqual(status, 403)
        self.assertIn("error", result)

    def test_post_rejects_malformed_json(self):
        status, result = self.request("POST", "/api/boards", b'{"title":')
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_post_rejects_empty_body(self):
        status, result = self.request("POST", "/api/boards", b"")
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_post_rejects_body_over_32_mib_before_reading_it(self):
        status, result = self.request(
            "POST", "/api/boards", b"{}", content_length=32 * 1024 * 1024 + 1
        )
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_project_route_rejects_symlink_escape(self):
        outside = self.workspace.parent / (self.workspace.name + "-outside")
        outside.mkdir()
        try:
            (self.workspace / "projects" / "escape").symlink_to(
                outside, target_is_directory=True
            )
            status, result = self.request(path="/api/boards/projects/escape")
            self.assertEqual(status, 400)
            self.assertIn("error", result)
        finally:
            outside.rmdir()

    def test_stale_revision_is_rejected_with_conflict(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        status, result = self.request(
            "POST", f"/api/boards/{created['id']}",
            {"version": 0, "op": "script", "title": "Stale", "script": "Old"}
        )
        self.assertEqual(status, 409)
        self.assertIn("error", result)

    def test_current_project_revision_can_be_read_back(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        status, result = self.request(path=f"/api/boards/{created['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(result["plan"]["title"], "Integration Film")
        self.assertEqual(result["number"], 1)

    def test_animatic_endpoint_is_revision_pinned_and_does_not_change_story(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        key = "a" * 64
        manifest = {"key": key, "revision": current["review"]["revision"],
                    "revision_number": current["number"], "duration_seconds": 5,
                    "audio_attached": False}
        with patch("app.animatic.status", return_value={"ready": False, "ffmpeg_available": True}), \
             patch("app.animatic.render", return_value=manifest) as render:
            status, availability = self.request("GET", path + "/animatic")
            self.assertEqual(status, 200)
            self.assertTrue(availability["ffmpeg_available"])
            status, result = self.request("POST", path + "/animatic", {
                "version": current["number"], "aspect": "16:9", "audio": None, "audio_name": ""})
        self.assertEqual(status, 200, result)
        self.assertEqual(result["key"], key)
        self.assertFalse(result["stale"])
        render.assert_called_once()
        status, latest = self.request("GET", path)
        self.assertEqual(latest["number"], current["number"])

    def test_animatic_movie_endpoint_supports_http_byte_ranges(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        movie = self.workspace / "animatic-test.mp4"
        movie.write_bytes(b"0123456789")
        path = f"/api/boards/{created['id']}/animatic/" + "a" * 64
        with patch("app.animatic.movie_path", return_value=movie):
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
            connection.request("GET", path, headers={"Range": "bytes=2-5"})
            response = connection.getresponse()
            content = response.read()
            self.assertEqual(response.status, 206)
            self.assertEqual(response.getheader("Content-Range"), "bytes 2-5/10")
            self.assertEqual(response.getheader("Accept-Ranges"), "bytes")
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
            self.assertEqual(content, b"2345")
            connection.close()

            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
            connection.request("GET", path, headers={"Range": "bytes=20-30"})
            response = connection.getresponse()
            self.assertEqual(response.status, 416)
            self.assertEqual(response.getheader("Content-Range"), "bytes */10")
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
            response.read()
            connection.close()

    def test_ai_provider_generate_endpoint_creates_pending_proposal_only(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        generated = {"title": "AI logline", "rationale": "A stronger protagonist goal",
                     "source": "external-ai", "patches": [{"target": "story.logline", "value": "A new logline."}]}
        with patch("app.ai_provider.public_status", return_value={"configured": True, "provider": "OpenAI-compatible", "model": "mock", "endpoint_host": "localhost"}), \
             patch("app.ai_provider.generate", return_value=generated):
            status, provider = self.request("GET", path + "/assistant/status")
            self.assertEqual(status, 200)
            self.assertTrue(provider["configured"])
            status, proposal = self.request("POST", path + "/assistant/generate", {
                "target": "story.logline", "instructions": "Keep it short"})
        self.assertEqual(status, 200, proposal)
        self.assertEqual(proposal["status"], "pending")
        status, unchanged = self.request("GET", path)
        self.assertEqual(unchanged["number"], current["number"])
        self.assertNotIn("story", unchanged["plan"])

    def test_story_assistant_review_ui_and_prompt_helper_are_served(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="storyAssistant"', page)
        status, script = self.request("GET", "/app.js")
        self.assertEqual(status, 200)
        for marker in (b"storyAssistantWorkspace", b"copyStoryPrompt", b"approveStoryProposal",
                       b"rejectStoryProposal", b"proposal-diff", b"assistant/status", b"generateStoryWithAI",
                       b"renderAnimatic", b"animaticAudio"):
            self.assertIn(marker, script)

    def test_story_overview_acts_and_beats_are_revisioned_with_safe_delete_guards(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        version = current["number"]
        status, event = self.request("POST", path, {"version": version, "op": "story_metadata",
            "logline": "นักดนตรีตามหาเสียงที่หายไป", "synopsis": "เรื่องย่อภาษาไทย", "genre": "Drama",
            "target_audience": "วัยรุ่นและครอบครัว", "premise": "เสียงเพลงเชื่อมความทรงจำ",
            "central_conflict": "ตัวเอกต้องเลือกระหว่างชื่อเสียงกับครอบครัว", "stakes": "สูญเสียคนที่รัก",
            "themes": ["ครอบครัว", "ความทรงจำ"]})
        self.assertEqual(status, 200, event)
        version = event["number"]
        status, event = self.request("POST", path, {"version": version, "op": "story_structure",
            "collection": "acts", "new": True,
            "item": {"id": "ACT01", "title": "Act One", "summary": "Setup", "order": 1}})
        self.assertEqual(status, 200, event)
        version = event["number"]
        scene = {"id": "SC01", "heading": "INT. MUSIC ROOM - DAY", "order": 1,
                 "act_id": "ACT01", "character_ids": [], "prop_ids": [], "wardrobe_ids": [], "status": "planned"}
        status, event = self.request("POST", path, {"version": version, "op": "scene", "new": True, "scene": scene})
        self.assertEqual(status, 200, event)
        version = event["number"]
        beat = {"id": "BEAT01", "act_id": "ACT01", "scene_id": "SC01", "title": "Inciting incident",
                "description": "The melody returns", "order": 1}
        status, event = self.request("POST", path, {"version": version, "op": "story_structure",
            "collection": "beats", "new": True, "item": beat})
        self.assertEqual(status, 200, event)
        version = event["number"]
        for collection, entity_id in (("acts", "ACT01"),):
            status, result = self.request("POST", path, {"version": version, "op": "delete_story_structure",
                "collection": collection, "id": entity_id})
            self.assertEqual(status, 400)
            self.assertIn("ยังลบ Act ไม่ได้", result["error"])
        status, result = self.request("POST", path, {"version": version, "op": "delete_scene", "id": "SC01"})
        self.assertEqual(status, 400)
        self.assertIn("ยังลบฉากไม่ได้", result["error"])
        status, event = self.request("POST", path, {"version": version, "op": "delete_story_structure",
            "collection": "beats", "id": "BEAT01"})
        self.assertEqual(status, 200, event)
        version = event["number"]
        status, event = self.request("POST", path, {"version": version, "op": "delete_scene", "id": "SC01"})
        self.assertEqual(status, 200, event)
        version = event["number"]
        status, event = self.request("POST", path, {"version": version, "op": "delete_story_structure",
            "collection": "acts", "id": "ACT01"})
        self.assertEqual(status, 200, event)
        self.assertEqual(event["plan"]["story"]["themes"], ["ครอบครัว", "ความทรงจำ"])
        self.assertEqual(event["plan"]["story"]["target_audience"], "วัยรุ่นและครอบครัว")
        self.assertEqual(event["plan"]["story"]["central_conflict"], "ตัวเอกต้องเลือกระหว่างชื่อเสียงกับครอบครัว")
        self.assertEqual(event["plan"]["story"]["acts"], [])

    def test_story_assistant_proposal_requires_explicit_approval_and_records_audit(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        self.assertEqual(status, 200)
        payload = {
            "version": current["number"], "title": "Logline option",
            "rationale": "Clarify the protagonist goal", "source": "external-ai",
            "patches": [{"target": "story.logline", "value": "A young woman finds the truth."}],
        }
        status, proposal = self.request("POST", path + "/proposals", payload)
        self.assertEqual(status, 200, proposal)
        self.assertEqual(proposal["status"], "pending")
        status, pending = self.request("GET", path + "/proposals")
        self.assertEqual(status, 200)
        self.assertEqual(pending[0]["id"], proposal["id"])
        status, detail = self.request("GET", path + "/proposals/" + proposal["id"])
        self.assertEqual(status, 200)
        self.assertEqual(detail["audit"][0]["action"], "created")
        status, unchanged = self.request("GET", path)
        self.assertEqual(status, 200)
        self.assertNotIn("story", unchanged["plan"])
        self.assertEqual(unchanged["number"], current["number"])

        status, approved = self.request("POST", path + "/proposals/" + proposal["id"] + "/approve",
                                        {"version": current["number"]})
        self.assertEqual(status, 200, approved)
        self.assertEqual(approved["proposal"]["status"], "approved")
        self.assertEqual(approved["event"]["plan"]["story"]["logline"], "A young woman finds the truth.")
        self.assertEqual(approved["event"]["author"], "agent")
        status, detail = self.request("GET", path + "/proposals/" + proposal["id"])
        self.assertEqual([row["action"] for row in detail["audit"]], ["created", "approved"])

    def test_story_assistant_rejects_stale_revision_and_dangling_patch(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        payload = {"version": current["number"], "title": "Bad scene", "rationale": "test",
                   "patches": [{"target": "story.scenes", "value": [{
                       "id": "SC01", "heading": "INT. ROOM - DAY", "order": 1,
                       "location_id": "LOC_MISSING", "character_ids": [], "prop_ids": [],
                       "wardrobe_ids": [], "status": "planned",
                   }]}]}
        status, rejected = self.request("POST", path + "/proposals", payload)
        self.assertEqual(status, 400)
        self.assertIn("error", rejected)
        payload["patches"] = [{"target": "story.logline", "value": "A new line."}]
        status, proposal = self.request("POST", path + "/proposals", payload)
        self.assertEqual(status, 200)
        status, newer = self.request("POST", path, {"version": current["number"], "op": "script",
                                                     "title": current["plan"]["title"], "script": "new script"})
        self.assertEqual(status, 200)
        status, conflict = self.request("POST", path + "/proposals/" + proposal["id"] + "/approve",
                                        {"version": newer["number"]})
        self.assertEqual(status, 409)
        self.assertIn("error", conflict)

    def test_story_assistant_rejection_is_audited_without_project_revision(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        proposal_body = {"version": current["number"], "title": "Alternative", "rationale": "Try another tone",
                         "patches": [{"target": "story.genre", "value": "Drama"}]}
        status, proposal = self.request("POST", path + "/proposals", proposal_body)
        self.assertEqual(status, 200)
        status, rejected = self.request("POST", path + "/proposals/" + proposal["id"] + "/reject",
                                        {"reason": "ไม่ใช้แนวทางนี้"})
        self.assertEqual(status, 200)
        self.assertEqual(rejected["status"], "rejected")
        status, latest = self.request("GET", path)
        self.assertEqual(latest["number"], current["number"])
        self.assertNotIn("story", latest["plan"])
        status, detail = self.request("GET", path + "/proposals/" + proposal["id"])
        self.assertEqual([row["action"] for row in detail["audit"]], ["created", "rejected"])

    def test_export_csv_zip_manifest_and_print_view_are_revision_pinned(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        image = Image.new("RGB", (4, 4), (40, 100, 160))
        stream = BytesIO()
        image.save(stream, format="PNG")
        upload = base64.b64encode(stream.getvalue()).decode("ascii")
        shot = {
            "id": "S01", "title": "Opening frame", "action": "Mali enters.",
            "camera": "Wide shot.", "sound": "Room tone.", "aspect": "16:9",
            "role": "character_reference", "seconds": 5, "image": "",
            "storyboard_note": "Keep the doorway visible.", "references": [],
        }
        status, event = self.request("POST", path, {
            "version": 1, "op": "shot", "new": True, "shot": shot, "upload": upload,
        })
        self.assertEqual(status, 200, event)
        source_revision = event["review"]["revision"]
        asset = event["plan"]["shots"][0]["image"]

        status, csv_data = self.request("GET", path + "/export/storyboard.csv")
        self.assertEqual(status, 200)
        csv_text = csv_data.decode("utf-8-sig")
        self.assertIn("frame_order,scene_id,scene_heading,shot_id", csv_text)
        self.assertIn("Keep the doorway visible.", csv_text)
        status, scenes_csv = self.request("GET", path + "/export/scenes.csv")
        self.assertEqual(status, 200)
        self.assertIn("scene_id,order,act_id,beat_id,heading", scenes_csv.decode("utf-8-sig"))

        status, screenplay_pdf = self.request("GET", path + "/export/screenplay.pdf")
        self.assertEqual(status, 200)
        self.assertTrue(screenplay_pdf.startswith(b"%PDF-"))
        self.assertGreater(len(screenplay_pdf), 1500)
        status, storyboard_pdf = self.request("GET", path + "/export/storyboard.pdf")
        self.assertEqual(status, 200)
        self.assertTrue(storyboard_pdf.startswith(b"%PDF-"))
        self.assertGreater(len(storyboard_pdf), 1500)

        status, package_data = self.request("GET", path + "/export/package.zip")
        self.assertEqual(status, 200)
        from zipfile import ZipFile
        with ZipFile(BytesIO(package_data)) as archive:
            names = set(archive.namelist())
            self.assertTrue({"manifest.json", "shots.json", "SCRIPT.md", "BOARD.html", "BOARD.md",
                             "STORYBOARD.csv", "SCENES.csv", "STORY_BIBLE.json", "SCREENPLAY.fountain",
                             "SCREENPLAY.pdf", "STORYBOARD.pdf", "continuity.json", asset}.issubset(names))
            self.assertTrue(archive.read("SCREENPLAY.pdf").startswith(b"%PDF-"))
            self.assertTrue(archive.read("STORYBOARD.pdf").startswith(b"%PDF-"))
            self.assertIn(b"Anuphan", archive.read("SCREENPLAY.pdf"))
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["source_revision"], source_revision)
            self.assertEqual(manifest["source_revision_number"], 2)
            self.assertEqual(manifest["file_count"], len(manifest["files"]))
            for item in manifest["files"]:
                payload = archive.read(item["path"])
                self.assertEqual(len(payload), item["size"])
                self.assertEqual(hashlib.sha256(payload).hexdigest(), item["sha256"])
            self.assertIn(b"@media print", archive.read("BOARD.html"))
            self.assertEqual(archive.read(asset), (self.workspace / created["id"] / asset).read_bytes())

        status, print_view = self.request("GET", path + "/export/print")
        self.assertEqual(status, 200)
        self.assertIn(b"@media print", print_view)
        status, rows = self.request("GET", path + "/history")
        self.assertEqual(status, 200)
        self.assertEqual([row["number"] for row in rows], [2, 1])

    def test_storyboard_reorder_notes_and_generated_board_are_revisioned(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        scene = {
            "id": "SC01", "heading": "INT. STUDIO - NIGHT", "order": 1,
            "character_ids": [], "prop_ids": [], "wardrobe_ids": [], "status": "planned",
        }
        status, event = self.request("POST", path, {
            "version": 1, "op": "scene", "new": True, "scene": scene,
        })
        self.assertEqual(status, 200, event)

        def add_shot(version, shot_id, note):
            shot = {
                "id": shot_id, "title": "Frame " + shot_id, "action": "A character enters.",
                "camera": "Wide shot.", "sound": "Room tone.", "aspect": "16:9",
                "role": "character_reference", "seconds": 5, "image": "",
                "scene_id": "SC01", "storyboard_note": note,
            }
            return self.request("POST", path, {"version": version, "op": "shot", "new": True, "shot": shot})

        for version, shot_id, note in ((2, "S01", "Establish the room"), (3, "S02", "Hold on the doorway"), (4, "S03", "Reveal the letter")):
            status, event = add_shot(version, shot_id, note)
            self.assertEqual(status, 200, event)

        status, event = self.request("POST", path, {
            "version": 5, "op": "reorder_shot", "id": "S03", "index": 0,
        })
        self.assertEqual(status, 200, event)
        self.assertEqual([shot["id"] for shot in event["plan"]["shots"]], ["S03", "S01", "S02"])

        legacy_shot = {
            "id": "S03", "title": "Frame S03 revised", "action": "A character enters.",
            "camera": "Wide shot.", "sound": "Room tone.", "aspect": "16:9",
            "role": "character_reference", "seconds": 5, "image": "",
            "references": [],
        }
        status, event = self.request("POST", path, {
            "version": 6, "op": "shot", "new": False, "shot": legacy_shot,
        })
        self.assertEqual(status, 200, event)
        self.assertEqual(event["plan"]["shots"][0]["scene_id"], "SC01")
        self.assertEqual(event["plan"]["shots"][0]["storyboard_note"], "Reveal the letter")

        board_html = (self.workspace / created["id"] / "BOARD.html").read_text(encoding="utf-8")
        board_md = (self.workspace / created["id"] / "BOARD.md").read_text(encoding="utf-8")
        self.assertIn("SC01 · INT. STUDIO - NIGHT", board_html)
        self.assertIn("Reveal the letter", board_html)
        self.assertIn("Reveal the letter", board_md)

        status, result = self.request("POST", path, {
            "version": 7, "op": "reorder_shot", "id": "S03", "index": 99,
        })
        self.assertEqual(status, 400)
        self.assertIn("ลำดับเฟรม", result["error"])
        status, rows = self.request("GET", path + "/history")
        self.assertEqual(status, 200)
        self.assertEqual([row["number"] for row in rows], [7, 6, 5, 4, 3, 2, 1])

    def test_agent_api_creates_runs_and_human_reviews_revision_pinned_report(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, current = self.request("GET", path)
        self.assertEqual(status, 200)
        status, task = self.request("POST", path + "/agents", {"role": "continuity_reviewer"})
        self.assertEqual(status, 200, task)
        self.assertEqual(task["status"], "pending")
        status, completed = self.request("POST", path + "/agents/" + task["task_id"] + "/run", {})
        self.assertEqual(status, 200, completed)
        self.assertEqual(completed["status"], "completed")
        self.assertTrue(completed["report_sha256"])
        self.assertIsNone(completed["reviewed_at"])
        status, reviewed = self.request("POST", path + "/agents/" + task["task_id"] + "/review", {"note": "Reviewed"})
        self.assertEqual(status, 200, reviewed)
        self.assertIsNotNone(reviewed["reviewed_at"])
        status, latest = self.request("GET", path)
        self.assertEqual(latest["number"], current["number"])
        status, audit = self.request("GET", path + "/agents/audit")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(audit), 3)
        self.assertTrue(all(entry["valid"] for entry in audit))

    def test_agent_api_rejects_unknown_roles_and_stale_revision(self):
        status, created = self.create_project()
        path = f"/api/boards/{created['id']}"
        status, result = self.request("POST", path + "/agents", {"role": "admin"})
        self.assertEqual(status, 400)
        self.assertIn("error", result)
        status, task = self.request("POST", path + "/agents", {"role": "continuity_reviewer"})
        self.assertEqual(status, 200, task)
        status, changed = self.request("POST", path, {"version": 1, "op": "script", "title": "Changed", "script": "New script"})
        self.assertEqual(status, 200, changed)
        status, result = self.request("POST", path + "/agents/" + task["task_id"] + "/run", {})
        self.assertEqual(status, 400)
        self.assertIn("revision changed", result["error"].lower())

    def test_agent_ui_is_served_and_exposes_report_review_controls(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="agentReview"', page)
        status, script = self.request("GET", "/app.js")
        self.assertEqual(status, 200)
        for marker in (b"agentReviewWorkspace", b"data-agent-create", b"data-agent-review", b"data.audit"):
            self.assertIn(marker, script)

    def test_continuity_report_is_read_only_and_does_not_create_history(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        status, report = self.request("GET", path + "/continuity")
        self.assertEqual(status, 200)
        self.assertTrue(report["read_only"])
        self.assertEqual(report["summary"]["total"], 0)
        status, rows = self.request("GET", path + "/history")
        self.assertEqual(status, 200)
        self.assertEqual([row["number"] for row in rows], [1])

    def test_story_bible_crud_links_assets_and_blocks_dangling_deletes(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        image = Image.new("RGB", (3, 3), (25, 90, 140))
        stream = BytesIO()
        image.save(stream, format="PNG")
        upload = base64.b64encode(stream.getvalue()).decode("ascii")

        status, event = self.request("POST", path, {
            "version": 1, "op": "story_entity", "collection": "characters", "new": True,
            "entity": {"id": "CH01", "name": "Mali", "role": "protagonist"}, "upload": upload,
        })
        self.assertEqual(status, 200, event)
        character_image = event["plan"]["story"]["characters"][0]["image"]
        self.assertTrue((self.workspace / created["id"] / character_image).is_file())

        status, event = self.request("POST", path, {
            "version": 2, "op": "story_entity", "collection": "locations", "new": True,
            "entity": {"id": "LOC01", "name": "Small Room", "kind": "interior"},
        })
        self.assertEqual(status, 200, event)
        status, event = self.request("POST", path, {
            "version": 3, "op": "story_entity", "collection": "props", "new": True,
            "entity": {"id": "PROP01", "name": "Old Letter", "owner_character_id": "CH01"},
        })
        self.assertEqual(status, 200, event)
        status, event = self.request("POST", path, {
            "version": 4, "op": "story_entity", "collection": "wardrobe", "new": True,
            "entity": {"id": "WARD01", "name": "Everyday Outfit", "character_id": "CH01"},
        })
        self.assertEqual(status, 200, event)

        scene = {
            "id": "SC01", "heading": "INT. SMALL ROOM - NIGHT", "order": 1,
            "location_id": "LOC01", "character_ids": ["CH01"],
            "prop_ids": ["PROP01"], "wardrobe_ids": ["WARD01"], "status": "planned",
        }
        status, event = self.request("POST", path, {
            "version": 5, "op": "scene", "new": True, "scene": scene,
        })
        self.assertEqual(status, 200, event)
        self.assertEqual(event["number"], 6)

        for collection, entity_id in (
            ("characters", "CH01"), ("locations", "LOC01"),
            ("props", "PROP01"), ("wardrobe", "WARD01"),
        ):
            status, result = self.request("POST", path, {
                "version": 6, "op": "delete_story_entity", "collection": collection, "id": entity_id,
            })
            self.assertEqual(status, 400)
            self.assertIn("ยังลบไม่ได้", result["error"])

        unlinked_scene = {
            "id": "SC01", "heading": "INT. SMALL ROOM - NIGHT", "order": 1,
            "character_ids": [], "prop_ids": [], "wardrobe_ids": [], "status": "planned",
        }
        status, event = self.request("POST", path, {
            "version": 6, "op": "scene", "new": False, "scene": unlinked_scene,
        })
        self.assertEqual(status, 200, event)

        version = 7
        for collection, entity_id in (
            ("props", "PROP01"), ("wardrobe", "WARD01"),
            ("characters", "CH01"), ("locations", "LOC01"),
        ):
            status, event = self.request("POST", path, {
                "version": version, "op": "delete_story_entity", "collection": collection, "id": entity_id,
            })
            self.assertEqual(status, 200, event)
            version += 1
        self.assertEqual(event["number"], 11)
        self.assertTrue((self.workspace / created["id"] / character_image).is_file())
        self.assertEqual(event["plan"]["story"]["characters"], [])
        self.assertEqual(event["plan"]["story"]["locations"], [])

    def test_fountain_import_outline_export_and_history_are_lossless(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        source = (
            "Title: คืนสุดท้าย\r\nAuthor: Test Writer\r\n\r\n"
            "INT. ห้องคาราโอเกะ - NIGHT\r\n\r\n"
            "ซากุระ\r\n(เบา ๆ)\r\nฉันจะรอเธอ\r\n\r\n"
            "CUT TO:\r\n\r\nEXT. ชานชาลา - DAWN\r\n\r\n"
            "@YUNA\r\nWe should go.\r\n"
        )
        status, imported = self.request("POST", path, {
            "version": 1, "op": "fountain_import", "text": source,
        })
        self.assertEqual(status, 200, imported)
        self.assertEqual(imported["number"], 2)
        self.assertEqual(imported["script"], source)

        status, outline = self.request("GET", path + "/screenplay/outline")
        self.assertEqual(status, 200)
        self.assertEqual(outline["stats"]["scenes"], 2)
        self.assertEqual(outline["characters"], ["ซากุระ", "YUNA"])
        self.assertEqual(outline["title_page"]["Title"], "คืนสุดท้าย")

        status, exported = self.request("GET", path + "/screenplay/fountain")
        self.assertEqual(status, 200)
        self.assertEqual(exported, source.encode("utf-8"))
        self.assertEqual((self.workspace / created["id"] / "SCRIPT.md").read_bytes(), source.encode("utf-8"))

        status, rows = self.request("GET", path + "/history")
        self.assertEqual(status, 200)
        self.assertEqual([row["number"] for row in rows], [2, 1])

    def test_fountain_import_rejects_stale_revision(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        status, result = self.request("POST", f"/api/boards/{created['id']}", {
            "version": 0, "op": "fountain_import", "text": "INT. ROOM - DAY\n",
        })
        self.assertEqual(status, 409)
        self.assertIn("ฉบับใหม่", result["error"])

    def test_scene_and_shot_mapping_is_revisioned_and_preserved(self):
        status, created = self.create_project()
        self.assertEqual(status, 200)
        path = f"/api/boards/{created['id']}"
        scene = {
            "id": "SC01", "heading": "INT. SMALL ROOM - NIGHT", "summary": "The first reveal.",
            "order": 1, "character_ids": [], "prop_ids": [], "wardrobe_ids": [], "status": "planned",
        }
        status, event = self.request("POST", path, {
            "version": 1, "op": "scene", "new": True, "scene": scene,
        })
        self.assertEqual(status, 200, event)
        self.assertEqual(event["number"], 2)

        shot = {
            "id": "S01", "title": "Opening", "action": "A door opens.",
            "camera": "Static medium shot.", "sound": "Room tone.", "aspect": "16:9",
            "role": "character_reference", "seconds": 5, "image": "", "references": [],
            "scene_id": "SC01",
        }
        status, event = self.request("POST", path, {
            "version": 2, "op": "shot", "new": True, "shot": shot,
        })
        self.assertEqual(status, 200, event)
        self.assertEqual(event["plan"]["shots"][0]["scene_id"], "SC01")

        legacy_update = {key: value for key, value in shot.items() if key != "scene_id"}
        legacy_update["title"] = "Opening revised"
        status, event = self.request("POST", path, {
            "version": 3, "op": "shot", "new": False, "shot": legacy_update,
        })
        self.assertEqual(status, 200, event)
        self.assertEqual(event["plan"]["shots"][0]["scene_id"], "SC01")

        status, result = self.request("POST", path, {
            "version": 4, "op": "delete_scene", "id": "SC01",
        })
        self.assertEqual(status, 400)
        self.assertIn("ยกเลิกการเชื่อม", result["error"])

        unassigned = {**shot, "scene_id": ""}
        status, event = self.request("POST", path, {
            "version": 4, "op": "shot", "new": False, "shot": unassigned,
        })
        self.assertEqual(status, 200, event)
        self.assertNotIn("scene_id", event["plan"]["shots"][0])

        status, event = self.request("POST", path, {
            "version": 5, "op": "delete_scene", "id": "SC01",
        })
        self.assertEqual(status, 200, event)
        self.assertEqual(event["plan"]["story"]["scenes"], [])
        status, history_rows = self.request("GET", path + "/history")
        self.assertEqual(status, 200)
        self.assertEqual([row["number"] for row in history_rows], [6, 5, 4, 3, 2, 1])


if __name__ == "__main__":
    unittest.main()
