"""Read-only Story Bible continuity rules tests."""
import copy
import unittest

import continuity


def valid_plan():
    return {
        "shots": [{"id": "S01", "scene_id": "SC01"}],
        "story": {
            "acts": [], "beats": [],
            "characters": [{"id": "CH01", "name": "Mali", "role": "lead"}],
            "locations": [{"id": "LOC01", "name": "Room", "kind": "interior"}],
            "props": [{"id": "PROP01", "name": "Letter", "owner_character_id": "CH01"}],
            "wardrobe": [{"id": "WARD01", "name": "Blue dress", "character_id": "CH01"}],
            "scenes": [{
                "id": "SC01", "heading": "INT. ROOM - DAY", "order": 1,
                "location_id": "LOC01", "character_ids": ["CH01"],
                "prop_ids": ["PROP01"], "wardrobe_ids": ["WARD01"], "status": "planned",
            }],
        },
    }


class ContinuityTests(unittest.TestCase):
    def test_consistent_plan_has_no_findings(self):
        report = continuity.analyze(valid_plan())
        self.assertTrue(report["read_only"])
        self.assertEqual(report["summary"], {"total": 0, "error": 0, "warning": 0, "info": 0})
        self.assertEqual(report["findings"], [])

    def test_reports_actionable_findings_with_source_paths(self):
        plan = valid_plan()
        plan["shots"] = [
            {"id": "S01", "scene_id": "SC01"},
            {"id": "S02", "scene_id": "SC02"},
            {"id": "S03", "scene_id": "SC01"},
            {"id": "S04"},
        ]
        plan["story"]["characters"].append({"id": "CH02", "name": "Noi", "role": "support"})
        plan["story"]["props"][0]["owner_character_id"] = "CH02"
        plan["story"]["props"][0]["continuity_notes"] = ""
        plan["story"]["wardrobe"].append({"id": "WARD02", "name": "Coat", "character_id": "CH02"})
        plan["story"]["scenes"].append({
            "id": "SC02", "heading": "EXT. STREET - NIGHT", "order": 3,
            "character_ids": ["CH01"], "prop_ids": ["PROP01"],
            "wardrobe_ids": ["WARD02"], "status": "planned",
        })
        plan["story"]["scenes"].append({
            "id": "SC03", "heading": "INT. HALL - DAY", "order": 4,
            "character_ids": [], "prop_ids": [], "wardrobe_ids": [], "status": "planned",
        })
        before = copy.deepcopy(plan)

        report = continuity.analyze(plan)
        codes = {item["code"] for item in report["findings"]}
        self.assertTrue({
            "prop_owner_absent", "wardrobe_character_absent", "character_wardrobe_unspecified",
            "scene_without_shots", "scene_without_location", "shot_without_scene",
            "scene_shots_split", "prop_continuity_notes_missing", "scene_order_gaps",
        }.issubset(codes))
        self.assertTrue(all(item["source_paths"] for item in report["findings"]))
        self.assertTrue(all(item["action"] for item in report["findings"]))
        self.assertEqual(plan, before)

    def test_plan_without_story_is_supported_and_read_only(self):
        plan = {"shots": [{"id": "S01"}]}
        before = copy.deepcopy(plan)
        report = continuity.analyze(plan)
        self.assertEqual(report["summary"]["total"], 1)
        self.assertEqual(report["findings"][0]["code"], "shot_without_scene")
        self.assertEqual(plan, before)

    def test_non_object_plan_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "โปรเจกต์"):
            continuity.analyze(None)


if __name__ == "__main__":
    unittest.main()
