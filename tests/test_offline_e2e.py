"""Offline end-to-end smoke test for a complete local project lifecycle."""
import base64
from io import BytesIO
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

from PIL import Image

import app


class OfflineProjectLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp.name).resolve()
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

    def request(self, method, path, payload=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {}
        if body is not None:
            headers = {
                "Content-Type": "application/json",
                "Origin": f"http://127.0.0.1:{self.port}",
            }
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        status = response.status
        connection.close()
        return status, json.loads(raw) if raw and response.getheader("Content-Type", "").startswith("application/json") else raw

    def test_create_script_shot_approve_history_and_archive_without_cloud(self):
        status, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"<!doctype html", page.lower())

        status, created = self.request(
            "POST", "/api/boards",
            {"title": "Offline Film", "script": "First draft."}
        )
        self.assertEqual(status, 200)
        project_id = created["id"]
        project_path = self.workspace / project_id

        status, initial = self.request("GET", "/api/boards/" + project_id)
        self.assertEqual(status, 200)
        self.assertEqual(initial["number"], 1)
        self.assertEqual(initial["review"]["status"], "pending")

        status, edited = self.request(
            "POST", "/api/boards/" + project_id,
            {"version": 1, "op": "script", "title": "Offline Film", "script": "Final script draft."}
        )
        self.assertEqual(status, 200)
        self.assertEqual(edited["number"], 2)

        image = Image.new("RGB", (16, 9), (30, 60, 90))
        image_stream = BytesIO()
        image.save(image_stream, format="PNG")
        shot = {
            "id": "S01",
            "title": "Opening",
            "action": "A character walks into the room.",
            "camera": "Slow dolly-in, medium-wide framing.",
            "sound": "Soft room tone.",
            "aspect": "16:9",
            "role": "first_frame",
            "seconds": 4,
            "image": "",
            "references": [],
        }
        status, shot_event = self.request(
            "POST", "/api/boards/" + project_id,
            {
                "version": 2,
                "op": "shot",
                "new": True,
                "shot": shot,
                "upload": base64.b64encode(image_stream.getvalue()).decode("ascii"),
            }
        )
        self.assertEqual(status, 200)
        self.assertEqual(shot_event["number"], 3)
        self.assertTrue((project_path / "h3_inputs.json").is_file())
        self.assertEqual(len(list((project_path / "assets").glob("*.png"))), 1)

        status, approved = self.request(
            "POST", "/api/boards/" + project_id,
            {"version": 3, "op": "approve"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(approved["number"], 4)
        self.assertEqual(approved["review"]["status"], "approved")

        status, history = self.request("GET", "/api/boards/" + project_id + "/history")
        self.assertEqual(status, 200)
        self.assertEqual([item["number"] for item in history], [4, 3, 2, 1])

        status, current = self.request("GET", "/api/boards/" + project_id)
        self.assertEqual(status, 200)
        self.assertEqual(current["plan"]["title"], "Offline Film")
        self.assertEqual(current["script"], "Final script draft.")
        self.assertEqual(current["plan"]["shots"][0]["id"], "S01")
        self.assertEqual(current["review"]["status"], "approved")

        status, archive = self.request(
            "POST", "/api/boards/" + project_id + "/archive", {"archived": True}
        )
        self.assertEqual(status, 200)
        self.assertTrue(archive["archived"])
        status, catalog = self.request("GET", "/api/boards")
        self.assertEqual(status, 200)
        self.assertTrue(next(item for item in catalog if item["id"] == project_id)["archived"])


if __name__ == "__main__":
    unittest.main()
