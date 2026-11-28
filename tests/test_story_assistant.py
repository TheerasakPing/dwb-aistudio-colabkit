"""Story Assistant proposal review, revision guards and immutable audit tests."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import history
import story_assistant

REPO = Path(__file__).resolve().parents[1]


class StoryAssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "film"
        shutil.copytree(REPO / "examples" / "yuna", self.root)
        (self.root / ".edit.lock").unlink(missing_ok=True)
        self.current = history.current(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def payload(self, **overrides):
        data = {
            "version": self.current["number"],
            "title": "ปรับ Logline",
            "rationale": "ทำให้เป้าหมายของตัวเอกชัดขึ้น",
            "source": "external-ai",
            "patches": [{"target": "story.logline", "value": "หญิงสาวตามหาความจริงก่อนรุ่งสาง"}],
        }
        data.update(overrides)
        return data

    def test_create_is_non_mutating_and_records_audit(self):
        before_plan = json.loads((self.root / "shots.json").read_text(encoding="utf-8"))
        before_revision = self.current["review"]["revision"]
        record = story_assistant.create(self.root, self.current, self.payload())
        after_plan = json.loads((self.root / "shots.json").read_text(encoding="utf-8"))
        self.assertEqual(before_plan, after_plan)
        self.assertEqual(history.current(self.root)["review"]["revision"], before_revision)
        self.assertEqual(record["status"], "pending")
        self.assertEqual(record["patches"][0]["before"], "")
        self.assertEqual(story_assistant.detail(self.root, record["id"])["audit"][0]["action"], "created")

    def test_explicit_approval_commits_revision_and_audits_action(self):
        record = story_assistant.create(self.root, self.current, self.payload())
        result = story_assistant.approve(self.root, self.current, record["id"], self.current["number"])
        committed = history.current(self.root)
        self.assertEqual(committed["plan"]["story"]["logline"], "หญิงสาวตามหาความจริงก่อนรุ่งสาง")
        self.assertEqual(committed["number"], self.current["number"] + 1)
        self.assertEqual(committed["author"], "agent")
        self.assertIn(record["id"], committed["action"])
        self.assertEqual(result["proposal"]["status"], "approved")
        self.assertEqual([row["action"] for row in story_assistant.detail(self.root, record["id"])["audit"]],
                         ["created", "approved"])

    def test_stale_project_revision_blocks_approval(self):
        record = story_assistant.create(self.root, self.current, self.payload())
        newer = history.commit(self.root, self.current["plan"], self.current["script"] + "\n",
                               self.current["review"], "user", "แก้บท")
        with self.assertRaisesRegex(FileExistsError, "Revision เก่า"):
            story_assistant.approve(self.root, newer, record["id"], newer["number"])
        self.assertEqual(history.current(self.root)["plan"].get("story"), None)

    def test_rejection_does_not_mutate_project(self):
        record = story_assistant.create(self.root, self.current, self.payload())
        rejected = story_assistant.reject(self.root, record["id"], "ไม่ตรงกับทิศทางของเรื่อง")
        current = history.current(self.root)
        self.assertEqual(current["number"], self.current["number"])
        self.assertNotIn("story", current["plan"])
        self.assertEqual(rejected["status"], "rejected")
        self.assertEqual([row["action"] for row in story_assistant.detail(self.root, record["id"])["audit"]],
                         ["created", "rejected"])

    def test_invalid_target_and_dangling_story_references_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Target ไม่ถูกต้อง"):
            story_assistant.create(self.root, self.current, self.payload(
                patches=[{"target": "story.__class__", "value": "bad"}]))
        with self.assertRaises(ValueError):
            story_assistant.create(self.root, self.current, self.payload(
                patches=[{"target": "story.scenes", "value": [{
                    "id": "SC01", "heading": "INT. ROOM - DAY", "order": 1,
                    "location_id": "LOC_MISSING", "character_ids": [], "prop_ids": [],
                    "wardrobe_ids": [], "status": "planned",
                }]}]))
        self.assertEqual(story_assistant.list_proposals(self.root), [])

    def test_duplicate_targets_and_oversized_patch_lists_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "ซ้ำกัน"):
            story_assistant.create(self.root, self.current, self.payload(patches=[
                {"target": "story.logline", "value": "one"},
                {"target": "story.logline", "value": "two"},
            ]))
        with self.assertRaisesRegex(ValueError, "1–12"):
            story_assistant.create(self.root, self.current, self.payload(patches=[]))

    def test_non_finite_values_are_rejected_as_invalid_json(self):
        with self.assertRaisesRegex(ValueError, "JSON"):
            story_assistant.create(self.root, self.current, self.payload(
                patches=[{"target": "story.logline", "value": float("nan")}]))

    def test_approval_commit_is_reconciled_after_status_write_crash(self):
        record = story_assistant.create(self.root, self.current, self.payload())
        plan = json.loads(json.dumps(self.current["plan"]))
        plan["story"] = {"version": 1, "logline": "หญิงสาวตามหาความจริงก่อนรุ่งสาง", "synopsis": "",
                          "genre": "", "themes": [], "acts": [], "beats": [], "characters": [],
                          "locations": [], "props": [], "wardrobe": [], "scenes": []}
        import dwb
        revision = dwb.revision_of(plan, self.current["script"])
        committed = history.commit(self.root, plan, self.current["script"],
            {"revision": revision, "status": "pending", "note": ""}, "agent",
            "อนุมัติ Story Assistant " + record["id"])
        detail = story_assistant.detail(self.root, record["id"])
        self.assertEqual(detail["proposal"]["status"], "approved")
        self.assertEqual(detail["proposal"]["approved_revision_number"], committed["number"])
        self.assertEqual(detail["audit"][-1]["action"], "approved_recovered")

    def test_symlink_proposal_directory_is_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "proposals").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "ไม่ปลอดภัย"):
            story_assistant.list_proposals(self.root)


if __name__ == "__main__":
    unittest.main()
