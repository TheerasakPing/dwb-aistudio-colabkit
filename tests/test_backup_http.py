"""HTTP API tests for workspace-scoped project backup workflows."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

import app
import project_backup


class BackupHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp.name).resolve()
        (self.workspace / "projects").mkdir()
        (self.workspace / "examples").mkdir()
        self.server = app.create_server(self.workspace, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_port
        status, created = self.request(
            "POST", "/api/boards", {"title": "HTTP Backup Test", "script": "Scene one"}
        )
        self.assertEqual(status, 200)
        self.project_id = created["id"]
        self.slug = self.project_id.split("/", 1)[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, method="GET", path="/api/backups", payload=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/json"
            headers["Origin"] = f"http://127.0.0.1:{self.port}"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        status = response.status
        content_type = response.getheader("Content-Type")
        connection.close()
        if content_type == "application/zip":
            return status, raw
        try:
            return status, json.loads(raw) if raw else None
        except json.JSONDecodeError:
            return status, raw

    def create_backup(self, include_renders=False):
        return self.request(
            "POST", f"/api/boards/{self.project_id}/backup",
            {"include_renders": include_renders},
        )

    def test_dashboard_serves_backup_wizard_markup_and_script(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="backupDialog"', page)
        self.assertIn(b'id="manageBackups"', page)
        status, script = self.request("GET", "/dashboard.js")
        self.assertEqual(status, 200)
        self.assertIn(b"openBackupManager", script)
        self.assertIn(b"DOMContentLoaded", script)

    def test_create_backup_api_and_workspace_list(self):
        status, created = self.create_backup()
        self.assertEqual(status, 200)
        self.assertTrue(created["verified"])
        self.assertEqual(created["include_renders"], False)
        self.assertTrue(created["name"].endswith(".zip"))
        status, items = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(items[0]["name"], created["name"])
        self.assertEqual(items[0]["project_id"], self.project_id)
        self.assertGreater(items[0]["bytes"], 0)

    def test_verify_and_download_backup_endpoints(self):
        status, created = self.create_backup()
        self.assertEqual(status, 200)
        status, verified = self.request("GET", f"/api/backups/{created['name']}/verify")
        self.assertEqual(status, 200)
        self.assertTrue(verified["valid"])
        self.assertEqual(verified["project_id"], self.project_id)
        status, raw = self.request("GET", f"/api/backups/{created['name']}/download")
        self.assertEqual(status, 200)
        path = self.workspace / "downloaded.zip"
        path.write_bytes(raw)
        self.assertTrue(project_backup.inspect_backup(path)["valid"])

    def test_restore_endpoint_restores_to_new_project_without_overwriting(self):
        status, created = self.create_backup()
        self.assertEqual(status, 200)
        status, restored = self.request(
            "POST", f"/api/backups/{created['name']}/restore", {}
        )
        self.assertEqual(status, 200)
        self.assertTrue(restored["project_valid"])
        self.assertTrue(restored["id"].startswith("projects/restored-"))
        status, project = self.request("GET", f"/api/boards/{restored['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(project["plan"]["title"], "HTTP Backup Test")
        self.assertTrue((self.workspace / restored["id"] / "shots.json").is_file())

    def test_backup_can_include_renders_through_api(self):
        renders = self.workspace / self.project_id / "renders"
        renders.mkdir()
        (renders / "sample.mp4").write_bytes(b"render")
        status, created = self.create_backup(include_renders=True)
        self.assertEqual(status, 200)
        self.assertTrue(created["include_renders"])
        backup = self.workspace / "backups" / created["name"]
        restored = project_backup.restore_backup(
            backup, self.workspace / "projects" / "render-roundtrip"
        )
        self.assertTrue(restored["project_valid"])
        self.assertEqual(
            (self.workspace / "projects" / "render-roundtrip" / "renders" / "sample.mp4").read_bytes(),
            b"render",
        )

    def test_broken_backup_symlink_does_not_break_backup_listing(self):
        folder = self.workspace / "backups"
        folder.mkdir()
        (folder / "broken.zip").symlink_to(self.workspace / "missing-target.zip")
        status, items = self.request("GET", "/api/backups")
        self.assertEqual(status, 200)
        self.assertEqual(items, [])

    def test_invalid_backup_name_is_rejected(self):
        status, result = self.request("GET", "/api/backups/bad%3Bname.zip/verify")
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_non_boolean_render_option_is_rejected(self):
        status, result = self.request(
            "POST", f"/api/boards/{self.project_id}/backup",
            {"include_renders": "yes"},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", result)

    def test_backup_directory_symlink_is_rejected(self):
        outside = self.workspace.parent / (self.workspace.name + "-outside-backups")
        outside.mkdir()
        (self.workspace / "backups").symlink_to(outside, target_is_directory=True)
        status, result = self.request("GET", "/api/backups")
        self.assertEqual(status, 400)
        self.assertIn("error", result)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
