"""Cross-platform launcher contract tests."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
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

    def test_existing_virtualenv_python_version_is_checked_and_preserved(self):
        command = (ROOT / "Open-Board.command").read_text(encoding="utf-8")
        shell = (ROOT / "Open-Board.sh").read_text(encoding="utf-8")
        windows = (ROOT / "Open-Board.cmd").read_text(encoding="utf-8")

        for content in (command, shell):
            self.assertIn('"$VENV/bin/python" -c', content)
            self.assertIn("sys.version_info >= (3, 10)", content)
            self.assertIn('.venv-legacy', content)

        self.assertIn('".venv\\Scripts\\python.exe" -c "import sys;', windows)
        self.assertIn("sys.version_info >= (3,10)", windows)
        self.assertIn(".venv-legacy-%RANDOM%", windows)
        self.assertIn("setlocal EnableExtensions EnableDelayedExpansion", windows)
        self.assertIn("!LEGACY_VENV!", windows)
        self.assertIn(":legacy_collision", windows)
        self.assertIn(":incompatible_venv", windows)

    @unittest.skipIf(os.name == "nt", "requires a POSIX shell interpreter")
    def test_shell_launcher_preserves_incompatible_venv_before_recreating(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            launcher = root / "Open-Board.sh"
            launcher.write_text(
                (ROOT / "Open-Board.sh").read_text(encoding="utf-8"),
                encoding="utf-8",
            )

            old_python = root / ".venv" / "bin" / "python"
            old_python.parent.mkdir(parents=True)
            old_python.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            old_python.chmod(0o755)

            fake_bin = root / "fake-bin"
            fake_bin.mkdir()
            fake_python = fake_bin / "python3"
            fake_python.write_text(
                """#!/bin/sh
if [ "$1" = "-c" ]; then
  exit 0
fi
if [ "$1" = "-m" ] && [ "$2" = "venv" ]; then
  mkdir -p "$3/bin"
  cat > "$3/bin/python" <<'PY'
#!/bin/sh
if [ "$1" = "-c" ]; then
  exit 0
fi
exit 0
PY
  chmod +x "$3/bin/python"
  exit 0
fi
exit 0
""",
                encoding="utf-8",
            )
            fake_python.chmod(0o755)

            environment = os.environ.copy()
            environment["PATH"] = str(fake_bin) + os.pathsep + environment.get("PATH", "")
            environment["DWB_PYTHON"] = str(fake_python)
            result = subprocess.run(
                ["bash", str(launcher)],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((root / ".venv-legacy" / "bin" / "python").is_file())
            self.assertTrue((root / ".venv" / "bin" / "python").is_file())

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
