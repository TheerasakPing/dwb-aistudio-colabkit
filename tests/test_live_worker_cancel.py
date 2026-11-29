"""Cooperative Colab worker cancellation protocol tests."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import live_worker
from live_recipe import RECIPE


class LiveWorkerCancellationTests(unittest.TestCase):
    def test_cancel_before_claim_returns_cancelled_receipt_without_render(self):
        with tempfile.TemporaryDirectory() as temp:
            box = Path(temp) / ("c" * 32)
            box.mkdir()
            job = {"id": box.name, "session": "a" * 32, "worker": "b" * 32,
                   "recipe": RECIPE, "raw": {"references": []}}
            (box / "request.json").write_text(json.dumps(job), encoding="utf-8")
            (box / "cancel.json").write_text(json.dumps({"id": box.name}), encoding="utf-8")
            rendered = []
            self.assertTrue(live_worker.consume(box, job["session"], job["worker"],
                                                lambda *_: rendered.append(True)))
            receipt = json.loads((box / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(receipt["status"], "cancelled")
            self.assertEqual(receipt["id"], box.name)
            self.assertFalse((box / "claim.json").exists())
            self.assertEqual(rendered, [])

    def test_comfy_polling_requests_interrupt_and_raises_cancelled(self):
        calls = []
        def fake_request(path, data=None):
            calls.append((path, data))
            if path == "/prompt":
                return {"prompt_id": "prompt-1"}
            return {}
        with patch.object(live_worker, "request", side_effect=fake_request):
            with self.assertRaises(live_worker.RenderCancelled):
                live_worker.run_graph({"node": {}}, "test", cancel_check=lambda: True)
        self.assertEqual(calls[0][0], "/prompt")
        self.assertIn(("/interrupt", {}), calls)


if __name__ == "__main__":
    unittest.main()
