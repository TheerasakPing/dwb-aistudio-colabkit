"""Contract guard for the proposed Project Manifest v1 JSON Schema."""
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator


SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs" / "schemas" / "project-manifest-v1.schema.json"
)


class ProjectManifestSchemaTests(unittest.TestCase):
    def test_manifest_schema_is_valid_json(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(schema["type"], "object")
        self.assertEqual(schema["properties"]["manifest_version"]["const"], 1)
        self.assertEqual(schema["properties"]["project_schema_version"]["const"], 1)
        self.assertIn("project_id", schema["required"])
        self.assertIn("storage", schema["required"])

    def test_schema_passes_draft_2020_12_meta_validation(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)

    def test_schema_declares_required_migration_provenance(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        required = schema["properties"]["migration"]["required"]
        self.assertIn("created_at_source", required)

    def test_canonical_paths_preserve_legacy_layout(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        canonical = schema["properties"]["storage"]["properties"]["canonical"]["properties"]
        self.assertEqual(canonical["plan"]["const"], "shots.json")
        self.assertEqual(canonical["script"]["const"], "SCRIPT.md")
        self.assertEqual(canonical["review"]["const"], "review.json")
        self.assertEqual(canonical["history"]["const"], "history/")
        self.assertEqual(canonical["assets"]["const"], "assets/")

    def test_migration_provenance_values_are_declared(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        migration = schema["properties"]["migration"]["properties"]
        self.assertEqual(migration["source_format"]["const"], "legacy-folder-v1")
        self.assertEqual(
            migration["created_at_source"]["enum"],
            ["history-first-event", "migration-time"],
        )

    def test_manifest_does_not_repurpose_legacy_archive_file(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        canonical_names = {
            item["const"]
            for item in schema["properties"]["storage"]["properties"]["canonical"]["properties"].values()
        }
        self.assertNotIn("project.json", canonical_names)


if __name__ == "__main__":
    unittest.main()
