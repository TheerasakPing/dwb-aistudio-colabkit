"""Cross-platform launcher contract tests."""
from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LauncherContractTests(unittest.TestCase):
    def test_platform_launchers_exist_and_use_isolated_environment(self):
        for name in ("Open-Board.cmd", "Open-Board.command", "Open-Board.sh"):
            with self.subTest(name=name):
                content = (ROOT / name).read_text(encoding="utf-8")
                self.assertIn(".venv", content)
                self.assertIn("requirements.txt", content)
                self.assertIn("--workspace", content)
                self.assertIn("--open", content)
                compact = content.replace(" ", "").replace("(3,10)", "3,10")
                self.assertIn("3,10", compact)

    def test_shell_launchers_have_valid_syntax(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not installed on this runner")
        subprocess.run(
            [bash, "-n", str(ROOT / "Open-Board.command"), str(ROOT / "Open-Board.sh")],
            check=True,
            cwd=ROOT,
        )

    def test_readmes_document_all_platform_launchers(self):
        thai = (ROOT / "README_TH.md").read_text(encoding="utf-8")
        english = (ROOT / "README.md").read_text(encoding="utf-8")
        for launcher in ("Open-Board.cmd", "Open-Board.command", "Open-Board.sh"):
            self.assertIn(launcher, thai)
            self.assertIn(launcher, english)


if __name__ == "__main__":
    unittest.main()
