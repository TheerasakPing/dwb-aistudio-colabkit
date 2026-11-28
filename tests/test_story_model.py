"""Story Bible v1 schema, relationships and existing-pipeline integration tests."""
from io import BytesIO
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from PIL import Image
from jsonschema import Draft202012Validator

import dwb
import history
import project_backup
import project_inspector
import story


REPO = Path(__file__).resolve().parents[1]
YUNA = REPO / "examples" / "yuna"


class StoryModelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / "yuna"
        shutil.copytree(YUNA, self.root)
        (self.root / ".edit.lock").unlink(missing_ok=True)
        self.plan = dwb.read_json(self.root / "shots.json")
        self.script = (self.root / "SCRIPT.md").read_text(encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def make_story(self):
        value = story.default_story()
        value["logline"] = "A young filmmaker discovers a hidden story."
        value["synopsis"] = "A short Thai-English story fixture."
        value["genre"] = "Drama"
        value["themes"] = ["identity", "memory"]
        value["acts"] = [{"id": "ACT01", "title": "Act One", "order": 1}]
        value["beats"] = [{
            "id": "BEAT01", "act_id": "ACT01", "scene_id": "SC01",
            "title": "Inciting incident", "description": "The story begins.", "order": 1,
        }]
        value["characters"] = [{
            "id": "CH01", "name": "Yuna", "role": "protagonist",
            "motivation": "Find the truth.", "appearance": "Short dark hair.",
        }]
        value["locations"] = [{
            "id": "LOC01", "name": "Small Room", "kind": "interior",
            "time_of_day": "night", "lighting": "Soft practical light.",
        }]
        value["props"] = [{
            "id": "PROP01", "name": "Old Letter", "owner_character_id": "CH01",
            "state": "Sealed", "continuity_notes": "Seal remains intact until the reveal.",
        }]
        value["wardrobe"] = [{
            "id": "WARD01", "name": "Everyday Outfit", "character_id": "CH01",
            "state": "Clean", "continuity_notes": "Same outfit through the first scene.",
        }]
        value["scenes"] = [{
            "id": "SC01", "heading": "INT. SMALL ROOM - NIGHT", "order": 1,
            "act_id": "ACT01", "location_id": "LOC01",
            "character_ids": ["CH01"], "prop_ids": ["PROP01"],
            "wardrobe_ids": ["WARD01"], "status": "planned",
        }]
        return value

    def with_story(self):
        plan = json.loads(json.dumps(self.plan))
        plan["story"] = self.make_story()
        plan["shots"][0]["scene_id"] = "SC01"
        return plan

    def test_default_story_is_empty_and_returns_independent_objects(self):
        first = story.default_story()
        second = story.default_story()
        first["characters"].append({"id": "CH01"})
        self.assertEqual(second["characters"], [])
        self.assertEqual(first["version"], 1)

    def test_older_story_v1_without_new_overview_fields_remains_valid(self):
        plan = {"version": 1, "title": "Legacy Story", "target": {}, "shots": [], "story": story.default_story()}
        for field in ("target_audience", "premise", "central_conflict", "stakes"):
            plan["story"].pop(field)
        story.validate(plan, self.root)

    def test_legacy_plan_without_story_remains_valid_and_unmodified(self):
        original = json.dumps(self.plan, sort_keys=True)
        dwb.check(self.root, self.plan, self.script)
        self.assertNotIn("story", self.plan)
        self.assertEqual(json.dumps(self.plan, sort_keys=True), original)

    def test_valid_story_model_passes_project_validation(self):
        plan = self.with_story()
        story.validate(plan, self.root)
        dwb.check(self.root, plan, self.script)

    def test_story_schema_definition_passes_draft_2020_12(self):
        story.validate_schema_definition()

    def test_unknown_story_property_is_rejected(self):
        plan = self.with_story()
        plan["story"]["surprise"] = "not allowed"
        with self.assertRaisesRegex(ValueError, "Story schema invalid"):
            story.validate(plan, self.root)

    def test_duplicate_ids_across_entity_collections_are_rejected(self):
        plan = self.with_story()
        plan["story"]["scenes"][0]["id"] = "CH01"
        with self.assertRaisesRegex(ValueError, "Duplicate Story ID"):
            story.validate(plan, self.root)

    def test_duplicate_act_order_is_rejected(self):
        plan = self.with_story()
        plan["story"]["acts"].append({"id": "ACT02", "title": "Act Two", "order": 1})
        with self.assertRaisesRegex(ValueError, "Duplicate act order"):
            story.validate(plan, self.root)

    def test_duplicate_scene_order_is_rejected(self):
        plan = self.with_story()
        scene = dict(plan["story"]["scenes"][0])
        scene["id"] = "SC02"
        plan["story"]["scenes"].append(scene)
        with self.assertRaisesRegex(ValueError, "Duplicate scene order"):
            story.validate(plan, self.root)

    def test_dangling_beat_act_reference_is_rejected(self):
        plan = self.with_story()
        plan["story"]["beats"][0]["act_id"] = "ACT99"
        with self.assertRaisesRegex(ValueError, "beat.act_id"):
            story.validate(plan, self.root)

    def test_dangling_beat_scene_reference_is_rejected(self):
        plan = self.with_story()
        plan["story"]["beats"][0]["scene_id"] = "SC99"
        with self.assertRaisesRegex(ValueError, "beat.scene_id"):
            story.validate(plan, self.root)

    def test_dangling_scene_location_reference_is_rejected(self):
        plan = self.with_story()
        plan["story"]["scenes"][0]["location_id"] = "LOC99"
        with self.assertRaisesRegex(ValueError, "scene.location_id"):
            story.validate(plan, self.root)

    def test_dangling_scene_character_reference_is_rejected(self):
        plan = self.with_story()
        plan["story"]["scenes"][0]["character_ids"] = ["CH99"]
        with self.assertRaisesRegex(ValueError, "scene.character_ids"):
            story.validate(plan, self.root)

    def test_dangling_scene_prop_reference_is_rejected(self):
        plan = self.with_story()
        plan["story"]["scenes"][0]["prop_ids"] = ["PROP99"]
        with self.assertRaisesRegex(ValueError, "scene.prop_ids"):
            story.validate(plan, self.root)

    def test_dangling_scene_wardrobe_reference_is_rejected(self):
        plan = self.with_story()
        plan["story"]["scenes"][0]["wardrobe_ids"] = ["WARD99"]
        with self.assertRaisesRegex(ValueError, "scene.wardrobe_ids"):
            story.validate(plan, self.root)

    def test_wardrobe_requires_existing_character(self):
        plan = self.with_story()
        plan["story"]["wardrobe"][0]["character_id"] = "CH99"
        with self.assertRaisesRegex(ValueError, "wardrobe.character_id"):
            story.validate(plan, self.root)

    def test_prop_owner_requires_existing_character(self):
        plan = self.with_story()
        plan["story"]["props"][0]["owner_character_id"] = "CH99"
        with self.assertRaisesRegex(ValueError, "prop.owner_character_id"):
            story.validate(plan, self.root)

    def test_shot_scene_reference_requires_existing_scene(self):
        plan = self.with_story()
        plan["shots"][0]["scene_id"] = "SC99"
        with self.assertRaisesRegex(ValueError, "shot.scene_id"):
            story.validate(plan, self.root)

    def test_story_image_must_use_content_addressed_asset_path(self):
        plan = self.with_story()
        plan["story"]["characters"][0]["image"] = "assets/../../outside.png"
        with self.assertRaisesRegex(ValueError, "Story schema invalid"):
            story.validate(plan, self.root)

    def test_missing_story_image_asset_is_rejected(self):
        plan = self.with_story()
        plan["story"]["characters"][0]["image"] = "assets/" + ("0" * 64) + ".png"
        with self.assertRaisesRegex(ValueError, "missing or unsafe"):
            story.validate(plan, self.root)

    def test_story_image_hash_mismatch_is_rejected(self):
        plan = self.with_story()
        relative = "assets/" + ("0" * 64) + ".png"
        (self.root / relative).write_bytes(b"not a real content-addressed image")
        plan["story"]["characters"][0]["image"] = relative
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            story.validate(plan, self.root)

    def test_story_asset_paths_are_returned_without_mutating_plan(self):
        plan = self.with_story()
        image = "assets/" + ("1" * 64) + ".png"
        plan["story"]["characters"][0]["image"] = image
        self.assertEqual(story.asset_paths(plan), {image})
        self.assertNotIn("library", plan)

    def test_story_image_is_included_in_reviewed_package(self):
        plan = self.with_story()
        image = Image.new("RGB", (3, 3), (30, 60, 90))
        stream = BytesIO()
        image.save(stream, format="PNG")
        relative = dwb.import_image(self.root, BytesIO(stream.getvalue()))
        plan["story"]["characters"][0]["image"] = relative
        dwb.check(self.root, plan, self.script)
        package = dwb.pack(self.root, plan, self.script, "storyfixture")
        with ZipFile(self.root / package) as archive:
            self.assertIn(relative, archive.namelist())
            self.assertIn("shots.json", archive.namelist())
            saved_plan = json.loads(archive.read("shots.json"))
            self.assertEqual(saved_plan["story"]["characters"][0]["image"], relative)

    def test_project_inspector_counts_story_image_references(self):
        plan = self.with_story()
        image = Image.new("RGB", (3, 3), (90, 60, 30))
        stream = BytesIO()
        image.save(stream, format="PNG")
        relative = dwb.import_image(self.root, BytesIO(stream.getvalue()))
        plan["story"]["characters"][0]["image"] = relative
        self.assertIn(relative, project_inspector._plan_assets(plan))

    def test_history_and_backup_restore_preserve_story_model(self):
        plan = self.with_story()
        review = {"revision": dwb.revision_of(plan, self.script), "status": "pending", "note": ""}
        history.commit(self.root, plan, self.script, review, "test", "story model")
        current = history.current(self.root)
        self.assertEqual(current["plan"]["story"]["scenes"][0]["id"], "SC01")

        backup = self.base / "story-backup.zip"
        project_backup.create_backup(self.root, backup)
        restored = self.base / "restored-story"
        project_backup.restore_backup(backup, restored)
        restored_plan = dwb.read_json(restored / "shots.json")
        self.assertEqual(restored_plan["story"], plan["story"])
        dwb.check(restored, restored_plan, (restored / "SCRIPT.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
