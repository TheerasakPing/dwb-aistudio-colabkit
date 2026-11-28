"""Lossless Fountain parsing and screenplay outline tests."""
import unittest

import screenplay


class FountainParserTests(unittest.TestCase):
    def test_parses_thai_and_english_screenplay_outline(self):
        source = (
            "Title: คืนสุดท้าย\n"
            "Author: Test Writer\n"
            "Draft date: 2026-11-28\n"
            "\n"
            "# ACT ONE\n"
            "\n"
            "INT. ห้องคาราโอเกะ - NIGHT\n"
            "\n"
            "ยูนะนั่งเงียบ\n"
            "\n"
            "ซากุระ\n"
            "(เบา ๆ)\n"
            "ฉันจะรอเธอ\n"
            "\n"
            "CUT TO:\n"
            "\n"
            "EXT. ชานชาลา - DAWN\n"
            "\n"
            "@YUNA\n"
            "We should go.\n"
            "\n"
            "FADE OUT.\n"
        )
        result = screenplay.parse_fountain(source)
        self.assertEqual(result["title_page"]["Title"], "คืนสุดท้าย")
        self.assertEqual(result["title_page"]["Author"], "Test Writer")
        self.assertEqual(result["characters"], ["ซากุระ", "YUNA"])
        self.assertEqual([scene["heading"] for scene in result["scenes"]], [
            "INT. ห้องคาราโอเกะ - NIGHT", "EXT. ชานชาลา - DAWN"
        ])
        self.assertEqual(result["stats"]["dialogue_blocks"], 2)
        self.assertEqual(result["stats"]["dialogue_lines"], 2)
        self.assertEqual(result["stats"]["parentheticals"], 1)
        self.assertEqual(result["stats"]["transitions"], 2)
        self.assertEqual(result["stats"]["sections"], 1)

    def test_parses_forced_scene_heading_synopsis_and_page_break(self):
        source = ".INT. ห้องตัดต่อ - DAY\n\n= เธอพบไฟล์ที่หายไป\n\n===\n"
        result = screenplay.parse_fountain(source)
        self.assertEqual(result["stats"]["scenes"], 1)
        self.assertEqual(result["stats"]["synopses"], 1)
        self.assertEqual(result["stats"]["page_breaks"], 1)
        self.assertEqual(result["synopses"][0]["text"], "เธอพบไฟล์ที่หายไป")

    def test_counts_notes_and_boneyard_without_leaking_them_into_outline(self):
        source = "[[private note]]\n\n/* hidden draft */\n\nINT. ROOM - DAY\n"
        result = screenplay.parse_fountain(source)
        self.assertEqual(result["stats"]["notes"], 1)
        self.assertEqual(result["stats"]["boneyard_blocks"], 1)
        self.assertEqual(result["stats"]["scenes"], 1)

    def test_legacy_prose_is_accepted_without_inventing_outline_items(self):
        source = "ยูนะยืนนิ่งอยู่ในห้องเงียบ\nเสียงเคาะประตูดังสองครั้ง"
        result = screenplay.parse_fountain(source)
        self.assertEqual(result["stats"]["scenes"], 0)
        self.assertEqual(result["stats"]["characters"], 0)
        self.assertEqual(screenplay.export_fountain(source), source)

    def test_utf8_bom_is_parsed_but_preserved_for_export(self):
        source = "\ufeffTitle: Thai Film\r\n\r\nINT. ROOM - DAY\r\n"
        result = screenplay.parse_fountain(source)
        self.assertEqual(result["title_page"]["Title"], "Thai Film")
        self.assertEqual(screenplay.export_fountain(source), source)

    def test_round_trip_preserves_crlf_whitespace_and_unknown_syntax(self):
        source = "Title: Test\r\n\r\nINT. ROOM - NIGHT  \r\n\tUnknown [[inline note]]\r\n\r\nCustom: syntax\r\n"
        exported = screenplay.export_fountain(source)
        self.assertEqual(exported.encode("utf-8"), source.encode("utf-8"))

    def test_non_text_input_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ข้อความ"):
            screenplay.parse_fountain(None)
        with self.assertRaisesRegex(ValueError, "ข้อความ"):
            screenplay.export_fountain(b"not text")


if __name__ == "__main__":
    unittest.main()
