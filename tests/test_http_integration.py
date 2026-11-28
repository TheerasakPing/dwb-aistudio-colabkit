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
