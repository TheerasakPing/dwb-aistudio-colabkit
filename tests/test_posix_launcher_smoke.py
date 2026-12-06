"""Real POSIX launcher startup and Workspace persistence smoke test."""

from __future__ import annotations

import hashlib
import http.client
import io
import json
import os
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 4197


@unittest.skipIf(os.name == "nt", "requires a POSIX shell launcher")
class PosixLauncherSmokeTests(unittest.TestCase):
    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=5)
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Origin": f"http://127.0.0.1:{PORT}"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        status = response.status
        connection.close()
        if status >= 400:
            raise AssertionError(f"{method} {path} returned {status}: {raw[:500]!r}")
        return json.loads(raw) if raw else {}

    @staticmethod
    def _tree_hash(root: Path) -> tuple[int, str]:
        digest = hashlib.sha256()
        count = 0
        for path in sorted(item for item in root.rglob("*") if item.is_file()):
            relative = path.relative_to(root).as_posix().encode("utf-8")
            digest.update(relative + b"\0" + hashlib.sha256(path.read_bytes()).digest())
            count += 1
        return count, digest.hexdigest()

    def _start(self, source: Path, workspace: Path, log_path: Path) -> subprocess.Popen:
        workspace.mkdir(parents=True, exist_ok=True)
        for name in ("projects", "examples", "backups"):
            (workspace / name).mkdir(exist_ok=True)

        venv_python = workspace / ".venv" / "bin" / "python"
        venv_python.parent.mkdir(parents=True, exist_ok=True)
        if not venv_python.exists() and not venv_python.is_symlink():
            venv_python.symlink_to(Path(sys.executable).resolve())

        environment = os.environ.copy()
        environment.update({
            "DWB_PYTHON": sys.executable,
            "BROWSER": "echo",
            "PYTHONUNBUFFERED": "1",
        })
        log = log_path.open("w", encoding="utf-8")
        process = subprocess.Popen(
            [str(source / "Open-Board.sh")],
            cwd=source,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
        )
        log.close()

        for _ in range(120):
            if process.poll() is not None:
                raise AssertionError(f"POSIX launcher exited: {log_path.read_text(encoding='utf-8', errors='replace')[-2000:]}")
            try:
                diagnostics = self._request("GET", "/api/diagnostics")
                if diagnostics.get("status") == "healthy":
                    return process
            except (OSError, http.client.HTTPException, AssertionError):
                pass
            time.sleep(0.25)

        process.terminate()
        process.wait(timeout=8)
        raise AssertionError(f"POSIX launcher did not become healthy: {log_path.read_text(encoding='utf-8', errors='replace')[-2000:]}")

    @staticmethod
    def _stop(process: subprocess.Popen) -> None:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    def test_shell_launcher_starts_and_reopens_same_workspace_project(self) -> None:
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", PORT))
            except OSError:
                self.skipTest(f"local port {PORT} is already in use")

        with tempfile.TemporaryDirectory(prefix="dwb-posix-launcher-") as temporary:
            base = Path(temporary)
            source = base / "source"
            source.mkdir()
            archive_bytes = subprocess.check_output(
                ["git", "archive", "--format=tar", "HEAD"],
                cwd=ROOT,
            )
            with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:") as archive:
                archive.extractall(source, filter="data")

            launcher = source / "Open-Board.sh"
            self.assertTrue(launcher.is_file())
            self.assertTrue(os.access(launcher, os.X_OK), "packaged POSIX launcher must remain executable")

            first = self._start(source, source, base / "first.log")
            try:
                created = self._request(
                    "POST",
                    "/api/boards",
                    {"title": "POSIX Launcher Smoke", "script": "Workspace persistence acceptance."},
                )
                board_id = created["id"]
                boards = self._request("GET", "/api/boards")
                self.assertTrue(any(
                    item.get("id") == board_id and item.get("title") == "POSIX Launcher Smoke"
                    for item in boards
                ))
                project = source / board_id
                before = self._tree_hash(project)
            finally:
                self._stop(first)

            second = self._start(source, source, base / "second.log")
            try:
                boards = self._request("GET", "/api/boards")
                self.assertTrue(any(
                    item.get("id") == board_id and item.get("title") == "POSIX Launcher Smoke"
                    for item in boards
                ))
                self.assertEqual(self._tree_hash(project), before)
            finally:
                self._stop(second)


if __name__ == "__main__":
    unittest.main()
