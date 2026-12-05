"""Optional OpenAI-compatible provider adapter tests with mocked network responses."""
from io import BytesIO
import json
import unittest
from unittest.mock import patch

import ai_provider


class AIProviderTests(unittest.TestCase):
    def test_provider_is_disabled_without_explicit_credentials(self):
        self.assertFalse(ai_provider.public_status({"DWB_AI_API_KEY": "", "DWB_AI_MODEL": ""})["configured"])

    def test_provider_rejects_insecure_remote_endpoint(self):
        status = ai_provider.public_status({
            "DWB_AI_API_KEY": "secret", "DWB_AI_MODEL": "test-model",
            "DWB_AI_BASE_URL": "http://example.com/v1/chat/completions",
        })
        self.assertFalse(status["configured"])
        self.assertNotIn("secret", json.dumps(status))

    @patch.dict("os.environ", {
        "DWB_AI_API_KEY": "test-secret", "DWB_AI_MODEL": "test-model",
        "DWB_AI_BASE_URL": "https://ai.example.test/v1/chat/completions",
    }, clear=False)
    @patch("ai_provider._open")
    def test_generate_sends_context_and_parses_single_target_proposal(self, urlopen):
        content = {"title": "Stronger logline", "rationale": "Clearer goal", "patches": [
            {"target": "story.logline", "value": "A musician follows a missing melody."}
        ]}
        response = BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(content)}}]}).encode())
        urlopen.return_value.__enter__.return_value = response
        current = {
            "plan": {"title": "Music Film", "story": {"logline": "Old line", "synopsis": "A short story", "genre": "Drama"}},
            "script": "INT. ROOM - DAY",
        }
        result = ai_provider.generate(current, "story.logline", "Keep it emotional")
        self.assertEqual(result["patches"][0]["value"], "A musician follows a missing melody.")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer test-secret")
        sent = json.loads(request.data)
        self.assertEqual(sent["model"], "test-model")
        self.assertIn("Music Film", sent["messages"][1]["content"])
        self.assertNotIn("test-secret", sent["messages"][1]["content"])

    @patch.dict("os.environ", {"DWB_AI_API_KEY": "secret", "DWB_AI_MODEL": "model"}, clear=False)
    @patch("ai_provider._open")
    def test_provider_rejects_patch_for_unrequested_target(self, urlopen):
        content = {"title": "bad", "rationale": "bad", "patches": [
            {"target": "script", "value": "overwrite"}
        ]}
        response = BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(content)}}]}).encode())
        urlopen.return_value.__enter__.return_value = response
        with self.assertRaisesRegex(ValueError, "target ที่ร้องขอ"):
            ai_provider.generate({"plan": {"title": "Film"}, "script": "old"}, "story.logline")

    def test_public_status_redacts_valid_provider_secret(self):
        status = ai_provider.public_status({
            "DWB_AI_API_KEY": "never-expose-this-secret",
            "DWB_AI_MODEL": "test-model",
            "DWB_AI_BASE_URL": "https://ai.example.test/v1/chat/completions",
        })
        self.assertTrue(status["configured"])
        self.assertEqual(status["endpoint_host"], "ai.example.test")
        self.assertNotIn("never-expose-this-secret", json.dumps(status))
        self.assertNotIn("_key", status)
        self.assertNotIn("_endpoint", status)

    def test_provider_redirect_handler_refuses_redirects(self):
        handler = ai_provider._NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://attacker.example/"))

    @patch.dict("os.environ", {
        "DWB_AI_API_KEY": "never-expose-this-secret", "DWB_AI_MODEL": "test-model",
        "DWB_AI_BASE_URL": "https://ai.example.test/v1/chat/completions",
    }, clear=False)
    @patch("ai_provider._open", side_effect=RuntimeError("never-expose-this-secret"))
    def test_provider_connection_error_never_leaks_credentials(self, _open):
        with self.assertRaises(ValueError) as caught:
            ai_provider.generate({"plan": {"story": {}}, "script": ""}, "story.logline")
        self.assertNotIn("never-expose-this-secret", str(caught.exception))

    @patch.dict("os.environ", {
        "DWB_AI_API_KEY": "test-secret", "DWB_AI_MODEL": "test-model",
        "DWB_AI_BASE_URL": "https://ai.example.test/v1/chat/completions",
    }, clear=False)
    @patch("ai_provider._open")
    def test_provider_response_size_is_bounded(self, urlopen):
        urlopen.return_value.__enter__.return_value = BytesIO(b"x" * (ai_provider.MAX_RESPONSE_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "เกิน 2 MiB"):
            ai_provider.generate({"plan": {"story": {}}, "script": ""}, "story.logline")

    @patch.dict("os.environ", {}, clear=True)
    def test_generate_requires_provider_configuration(self):
        with self.assertRaisesRegex(ValueError, "ยังไม่ได้ตั้งค่า"):
            ai_provider.generate({"plan": {}, "script": ""}, "story.logline")


if __name__ == "__main__":
    unittest.main()
