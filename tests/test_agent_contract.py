"""Agent task contracts are scoped, hash-pinned, and report-only."""
import copy
import unittest

import agent_contract as contract


class AgentContractTests(unittest.TestCase):
    def setUp(self):
        self.task = contract.create_task(
            role="continuity_reviewer", task_type="continuity_review",
            project_id="film-demo", base_revision="a" * 64,
            scope=["SC01", "S01"], inputs={"scene": {"id": "SC01"}, "shots": [{"id": "S01"}]},
        )

    def report(self, **overrides):
        result = {"schema": contract.REPORT_SCHEMA, "task_id": self.task["task_id"],
                  "input_sha256": self.task["input_sha256"],
                  "findings": [{"code": "CONT-001", "severity": "warning",
                                "message": "ตรวจสอบทิศทางการเคลื่อนไหว", "evidence_refs": ["S01"]}]}
        result.update(overrides)
        return result

    def test_task_is_hash_pinned_and_read_only(self):
        self.assertTrue(contract.validate_task(self.task))
        self.assertEqual(self.task["capabilities"], ["assets.read", "report.write", "story.read"])
        self.assertNotIn("story.write", self.task["capabilities"])
        self.assertNotIn("render.execute", self.task["capabilities"])

    def test_report_requires_human_review_and_does_not_mutate_project(self):
        before = copy.deepcopy(self.task)
        accepted = contract.validate_report(self.task, self.report())
        self.assertTrue(accepted["requires_human_review"])
        self.assertFalse(accepted["project_mutated"])
        self.assertEqual(self.task, before)
        self.assertEqual(len(accepted["report_sha256"]), 64)

    def test_rejects_capability_escalation(self):
        task = copy.deepcopy(self.task)
        task["capabilities"].append("story.write")
        with self.assertRaisesRegex(ValueError, "capabilities"):
            contract.validate_task(task)

    def test_rejects_input_hash_drift(self):
        task = copy.deepcopy(self.task)
        task["inputs"]["shots"][0]["id"] = "S02"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            contract.validate_task(task)

    def test_rejects_out_of_scope_evidence(self):
        report = self.report(findings=[{"code": "X", "severity": "error", "message": "bad",
                                       "evidence_refs": ["S99"]}])
        with self.assertRaisesRegex(ValueError, "scope"):
            contract.validate_report(self.task, report)

    def test_rejects_actionable_side_effect_fields(self):
        report = self.report(findings=[{"code": "X", "severity": "error", "message": "bad",
                                       "evidence_refs": ["S01"], "render": True}])
        with self.assertRaisesRegex(ValueError, "side effect"):
            contract.validate_report(self.task, report)

    def test_rejects_role_task_mismatch_and_invalid_scope(self):
        with self.assertRaisesRegex(ValueError, "ไม่ได้รับอนุญาต"):
            contract.create_task(role="media_qc", task_type="continuity_review",
                                 project_id="film-demo", base_revision="a" * 64,
                                 scope=["S01"], inputs={})
        with self.assertRaisesRegex(ValueError, "reference"):
            contract.create_task(role="continuity_reviewer", task_type="continuity_review",
                                 project_id="film-demo", base_revision="a" * 64,
                                 scope=["../outside"], inputs={})


if __name__ == "__main__":
    unittest.main()
