"""Static security contracts for the local-first production application."""
import ast
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Phase6SecurityContractTests(unittest.TestCase):
    def test_http_server_is_loopback_only_and_checks_host_origin(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('ThreadingHTTPServer(("127.0.0.1", port), Handler)', source)
        self.assertIn('if host not in (f"localhost:{port}", f"127.0.0.1:{port}")', source)
        self.assertIn('origin != "http://" + host', source)
        self.assertIn('self.headers.get("X-DWB-Client") == "local-cli"', source)
        self.assertIn('0 < size <= 32*1024*1024', source)

    def test_response_security_headers_are_present(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('"X-Content-Type-Options","nosniff"', source)
        self.assertIn("default-src 'self'", source)
        self.assertIn("frame-ancestors 'none'", source)
        self.assertIn("object-src 'none'", source)
        self.assertNotRegex(source, r"Access-Control-Allow-Origin\\s*[\"']\\s*\\*\\s*[\"']")

    def test_production_python_has_no_shell_true_subprocess_calls(self):
        files = [p for p in ROOT.glob("*.py") if p.name != "phase6_profile.py"]
        findings = []
        for path in files:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr in {"run", "Popen", "call", "check_output", "check_call"}:
                        if any(keyword.arg == "shell" and isinstance(keyword.value, ast.Constant)
                               and keyword.value.value is True for keyword in node.keywords):
                            findings.append(f"{path.name}:{node.lineno}")
        self.assertEqual(findings, [])

    def test_ai_provider_bounds_responses_and_never_forwards_redirect_credentials(self):
        source = (ROOT / "ai_provider.py").read_text(encoding="utf-8")
        self.assertIn("MAX_RESPONSE_BYTES = 2 * 1024 * 1024", source)
        self.assertIn("class _NoRedirect(HTTPRedirectHandler)", source)
        self.assertIn("build_opener(_NoRedirect())", source)
        self.assertIn("response.read(MAX_RESPONSE_BYTES + 1)", source)

    def test_sensitive_files_and_archives_have_path_and_symlink_guards(self):
        checks = {
            "dwb.py": ("assets.is_symlink()", "target.is_symlink()", "MAX_IMAGE_BYTES + 1"),
            "project_backup.py": ("candidate.is_symlink()", "_safe_relative", "MAX_BACKUP_BYTES", "sha256"),
            "story_assistant.py": ("folder.is_symlink()", "path.is_symlink()", "MAX_PROPOSAL_BYTES"),
            "animatic.py": ("renders.is_symlink()", "target.is_symlink()", "MAX_AUDIO_BYTES"),
            "generation_manifest.py": ("render_dir.is_symlink()", "manifest_dir.is_symlink()"),
            "project_inspector.py": ("assets_dir.is_symlink()", "history_dir.is_symlink()"),
        }
        for filename, tokens in checks.items():
            source = (ROOT / filename).read_text(encoding="utf-8")
            for token in tokens:
                self.assertIn(token, source, f"{filename} missing security guard {token}")

    def test_request_logging_omits_bodies_and_query_strings(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("Request bodies, query strings and project paths are intentionally not logged.", source)
        self.assertIn("urlsplit(self.path).path[:240]", source)
        log_block = source[source.index("    def log_message"):source.index("    def send_data")]
        self.assertIn("pass", log_block)
        self.assertNotIn("self.rfile.read", log_block)
        self.assertNotIn("self.headers.get(\"Authorization\"", log_block)

    def test_colab_comfyui_worker_binds_comfyui_to_loopback(self):
        source = (ROOT / "live_worker.py").read_text(encoding="utf-8")
        self.assertIn('API = "http://127.0.0.1:8188"', source)
        self.assertIn('"--listen", "127.0.0.1"', source)

    def test_pillow_security_floor_matches_supported_python_and_ci(self):
        requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        install = (ROOT / "docs/INSTALLATION_RECOVERY_TH.md").read_text(encoding="utf-8")
        workflow = (ROOT / ".github/workflows/offline-checks.yml").read_text(encoding="utf-8")
        self.assertIn("Pillow>=13.0.0,<14", requirements)
        self.assertIn("Python 3.11", readme)
        self.assertIn("Python 3.11", install)
        self.assertIn('python-version: ["3.11", "3.12"]', workflow)
        self.assertNotIn("Python 3.10 ขึ้นไป", readme + install)


if __name__ == "__main__":
    unittest.main()
