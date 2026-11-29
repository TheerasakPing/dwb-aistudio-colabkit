"""Input and context links remain distinct and backward-compatible."""
import unittest

import graph


class ReferenceGraphKindTests(unittest.TestCase):
    def setUp(self):
        self.input_ref = {"role": "character_reference", "label": "Hero", "image": "assets/hero.png"}
        self.context_ref = {"role": "location", "label": "Room", "image": "assets/room.png"}
        self.shot = {"id": "S01", "title": "Opening", "role": "first_frame",
                     "image": "assets/first.png", "camera": "Static.", "action": "Walks.",
                     "sound": "Room tone.", "seconds": 5, "aspect": "16:9",
                     "references": [self.input_ref], "context": [self.context_ref]}
        self.plan = {"shots": [self.shot], "library": {}}

    def test_view_exposes_input_and_context_as_distinct_edge_kinds(self):
        result = graph.view({"plan": self.plan})
        kinds = {(edge["source"], edge["kind"]) for edge in result["graph"]["edges"]}
        self.assertIn((graph.node_id(self.input_ref), "input"), kinds)
        self.assertIn((graph.node_id(self.context_ref), "context"), kinds)
        self.assertEqual(len(result["graph"]["edges"]), 3)  # first frame + input + context

    def test_context_link_never_enters_compiled_h3_inputs(self):
        raw = graph.compile_shot(self.shot)
        self.assertEqual([ref["image"] for ref in raw["references"]], [self.input_ref["image"]])
        self.assertNotIn(self.context_ref["image"], str(raw))

    def test_reclassifying_link_removes_old_kind_and_preserves_new_kind(self):
        graph.wire(self.plan, self.shot, graph.node_id(self.input_ref), "context")
        result = graph.view({"plan": self.plan})
        edge = next(edge for edge in result["graph"]["edges"] if edge["source"] == graph.node_id(self.input_ref))
        self.assertEqual(edge["kind"], "context")
        self.assertNotIn(self.input_ref["image"], str(graph.compile_shot(self.shot)))

    def test_legacy_shot_without_context_remains_valid(self):
        legacy = dict(self.shot)
        legacy.pop("context")
        result = graph.view({"plan": {"shots": [legacy]}})
        self.assertTrue(all(edge["kind"] == "input" for edge in result["graph"]["edges"]))


if __name__ == "__main__":
    unittest.main()
