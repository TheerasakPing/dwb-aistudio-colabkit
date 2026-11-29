"""Structured H3 prompt builder must preserve legacy compiler behavior."""
import unittest

import graph


class PromptBuilderTests(unittest.TestCase):
    def shot(self):
        return {
            "id": "S01", "title": "Opening", "action": "A person walks.",
            "camera": "Wide shot", "sound": "Rain", "seconds": 5,
            "aspect": "16:9", "role": "character_reference", "image": "",
        }

    def test_legacy_prompt_compilation_is_unchanged(self):
        shot = self.shot()
        compiled = graph.compile_shot(shot)
        self.assertEqual(compiled["prompt"],
                         "detailed_description:\\n[Shot 1] Wide shot\\nA person walks.\\n\\noverall_soundscape:\\nRain".replace("\\n", "\n"))
        self.assertIsNone(compiled["first_frame"])

    def test_structured_prompt_compiles_all_six_fields(self):
        shot = self.shot()
        shot.update(prompt_format="structured_v1", prompt={
            "positive": "A person walks through a quiet street.",
            "negative": "No text, no watermark.",
            "camera": "Slow dolly in.",
            "motion": "The coat moves in the wind.",
            "dialogue": "<d>[Thai] กลับบ้านกันเถอะ</d>",
            "sound": "Rain and distant traffic.",
        })
        compiled = graph.compile_shot(shot)
        prompt = compiled["prompt"]
        for expected in ("Slow dolly in.", "A person walks through a quiet street.",
                         "The coat moves in the wind.", "<d>[Thai] กลับบ้านกันเถอะ</d>",
                         "Avoid: No text, no watermark.", "Rain and distant traffic."):
            self.assertIn(expected, prompt)
        self.assertIn("integrated_multimodal_description:", prompt)

    def test_structured_dialogue_uses_existing_speaker_validation(self):
        shot = self.shot()
        shot.update(prompt_format="structured_v1", prompt={
            "positive": "The character turns (S1)",
            "dialogue": "<d>[Thai] ไปกันเถอะ</d>",
        })
        issues = graph.caption_issues(shot)
        self.assertFalse(any("ผู้พูด" in issue for issue in issues))

    def test_structured_prompt_falls_back_to_legacy_fields(self):
        shot = self.shot()
        shot["prompt_format"] = "structured_v1"
        shot["prompt"] = {"positive": "New action", "camera": "New camera", "sound": "New sound"}
        prompt = graph.compile_shot(shot)["prompt"]
        self.assertIn("New action", prompt)
        self.assertIn("New camera", prompt)
        self.assertIn("New sound", prompt)


if __name__ == "__main__":
    unittest.main()
