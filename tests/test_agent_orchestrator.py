"""Persistent agent orchestration, review gate, and audit integrity tests."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import agent_orchestrator as agents


class AgentOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "film"
        self.root.mkdir()
        self.current = {
            "plan": {"title": "Test", "story": {"scenes": [], "characters": [], "props": [], "locations": [], "wardrobe": []}, "shots": []},
            "script": "INT. ROOM - DAY\n\nA test.",
            "review": {"revision": "b" * 64},
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_continuity_task_runs_and_persists_report_for_human_review(self):
        task = agents.create_task(self.root, "projects/demo", self.current, "continuity_reviewer")
        self.assertEqual(task["status"], "pending")
        completed = agents.run_task(self.root, task["task_id"], self.current)
        self.assertEqual(completed["status"], "completed")
        self.assertIsNotNone(completed["report_sha256"])
        self.assertIsNone(completed["reviewed_at"])
        self.assertEqual(completed["report"]["schema"], "dwb.agent-report.v1")
        reviewed = agents.review_report(self.root, task["task_id"], "ตรวจแล้ว")
        self.assertIsNotNone(reviewed["reviewed_at"])
        self.assertEqual(reviewed["review_note"], "ตรวจแล้ว")

    def test_revision_drift_rejects_execution_and_records_stale(self):
        task = agents.create_task(self.root, "projects/demo", self.current, "continuity_reviewer")
        changed = dict(self.current, script=self.current["script"] + "\nChanged")
        with self.assertRaisesRegex(ValueError, "revision changed"):
            agents.run_task(self.root, task["task_id"], changed)
        self.assertEqual(agents.get_task(self.root, task["task_id"])["status"], "stale")

    def test_pending_task_can_be_cancelled_but_not_run_afterward(self):
        task = agents.create_task(self.root, "projects/demo", self.current, "continuity_reviewer")
        cancelled = agents.cancel_task(self.root, task["task_id"])
        self.assertEqual(cancelled["status"], "cancelled")
        with self.assertRaisesRegex(ValueError, "pending"):
            agents.run_task(self.root, task["task_id"], self.current)

    def test_media_qc_checks_real_manifest_file_hash_and_size(self):
        renders = self.root / "renders"
        (renders / "manifests").mkdir(parents=True)
        data = b"real-media-fixture"
        (renders / "take.mp4").write_bytes(data)
        manifest = {"generation_id": "a" * 32,
                    "output": {"path": "renders/take.mp4", "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}}
        (renders / "manifests" / ("a" * 32 + ".json")).write_text(json.dumps(manifest))
        task = agents.create_task(self.root, "projects/demo", self.current, "media_qc")
        completed = agents.run_task(self.root, task["task_id"], self.current)
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["report"]["findings"], [])

    def test_media_qc_reports_hash_mismatch(self):
        renders = self.root / "renders"
        (renders / "manifests").mkdir(parents=True)
        (renders / "take.mp4").write_bytes(b"changed")
        manifest = {"generation_id": "c" * 32,
                    "output": {"path": "renders/take.mp4", "sha256": "0" * 64, "bytes": 7}}
        (renders / "manifests" / ("c" * 32 + ".json")).write_text(json.dumps(manifest))
        task = agents.create_task(self.root, "projects/demo", self.current, "media_qc")
        completed = agents.run_task(self.root, task["task_id"], self.current)
        self.assertEqual(completed["report"]["findings"][0]["code"], "media_sha256_mismatch")

    def test_audit_chain_is_verifiable_and_detects_tampering(self):
        task = agents.create_task(self.root, "projects/demo", self.current, "continuity_reviewer")
        agents.cancel_task(self.root, task["task_id"])
        entries = agents.audit_log(self.root)
        self.assertGreaterEqual(len(entries), 2)
        self.assertTrue(all(item["valid"] for item in entries))
        conn = agents._db(self.root)
        conn.execute("UPDATE audit SET event='{}' WHERE seq=1")
        conn.commit()
        conn.close()
        self.assertFalse(agents.audit_log(self.root)[0]["valid"])

    def test_report_review_is_not_project_mutation(self):
        task = agents.create_task(self.root, "projects/demo", self.current, "continuity_reviewer")
        agents.run_task(self.root, task["task_id"], self.current)
        self.assertFalse((self.root / "shots.json").exists())
        self.assertFalse((self.root / "renders").exists())


if __name__ == "__main__":
    unittest.main()
