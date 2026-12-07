"""Colab dependency installs must preserve the preinstalled GPU runtime."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import live_worker


class LiveWorkerRuntimeConstraintTests(unittest.TestCase):
    def test_constraints_pin_installed_torch_cuda_stack_without_resolving_new_versions(self):
        versions = {
            "torch": "2.7.1+cu126",
            "torchvision": "0.22.1+cu126",
            "torchaudio": "2.7.1+cu126",
            "triton": "3.3.1",
        }
        def version(name):
            if name not in versions:
                raise live_worker.importlib.metadata.PackageNotFoundError(name)
            return versions[name]
        with tempfile.TemporaryDirectory() as temp, patch.object(
            live_worker.importlib.metadata, "version", side_effect=version
        ):
            target = live_worker.write_gpu_runtime_constraints(Path(temp) / "gpu.txt")
            self.assertEqual(target.read_text(encoding="utf-8"),
                             "torch==2.7.1+cu126\ntorchvision==0.22.1+cu126\n"
                             "torchaudio==2.7.1+cu126\ntriton==3.3.1\n")

    def test_missing_torch_fails_closed_instead_of_resolving_a_new_torch_build(self):
        def missing(name):
            raise live_worker.importlib.metadata.PackageNotFoundError(name)
        with tempfile.TemporaryDirectory() as temp, patch.object(
            live_worker.importlib.metadata, "version", side_effect=missing
        ):
            with self.assertRaisesRegex(RuntimeError, "ไม่พบ PyTorch"):
                live_worker.write_gpu_runtime_constraints(Path(temp) / "gpu.txt")

    def test_checkout_can_pin_source_without_running_upstream_pip_requirements(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "requirements.txt").write_text("unpinned-package\n", encoding="utf-8")
            with patch.object(live_worker.subprocess, "run") as run:
                live_worker.checkout(root, "https://example.invalid/repo.git", "a" * 40,
                                      install_requirements=False)
            self.assertEqual(run.call_count, 2)
            self.assertIn("checkout", run.call_args_list[-1].args[0])

    def test_all_colab_runtime_locks_are_exact_and_hash_pinned(self):
        import re
        root = Path(__file__).resolve().parents[1] / "requirements" / "colab"
        for python_minor in ("311", "312"):
            for recipe in ("h3", "relay", "t4"):
                lock = root / f"runtime-cp{python_minor}-linux-x86_64" / f"{recipe}.txt"
                text = lock.read_text(encoding="utf-8")
                entries = list(re.finditer(r"(?m)^([A-Za-z0-9_.-]+)==([^\s\\]+) \\?$", text))
                self.assertGreaterEqual(len(entries), 100, str(lock))
                for index, entry in enumerate(entries):
                    end = entries[index + 1].start() if index + 1 < len(entries) else len(text)
                    block = text[entry.end():end]
                    self.assertRegex(block, r"--hash=sha256:[0-9a-f]{64}", f"{lock}: {entry.group(1)}")
                names = {entry.group(1).lower().replace("_", "-") for entry in entries}
                self.assertFalse(names.intersection({"torch", "torchvision", "torchaudio", "triton"}))
                self.assertTrue((lock.parent / "inputs" / f"{recipe}.txt").is_file())

    def test_runtime_lock_uses_hashes_and_gpu_constraints(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            lock_dir = root / "requirements" / "colab" / "runtime-cp311-linux-x86_64"
            lock_dir.mkdir(parents=True)
            lock = lock_dir / "h3.txt"
            lock.write_text("sample==1.2.3 --hash=sha256:" + "a" * 64 + "\n", encoding="utf-8")
            constraints = root / "gpu-runtime.txt"
            constraints.write_text("torch==2.7.1+cu126\n", encoding="utf-8")
            with patch.object(live_worker.Path, "resolve", return_value=root / "live_worker.py"), \
                 patch.object(live_worker.sys, "platform", "linux"), \
                 patch.object(live_worker.platform, "machine", return_value="x86_64"), \
                 patch.object(live_worker.sys, "version_info", (3, 11, 9)), \
                 patch.object(live_worker.subprocess, "run") as run:
                result = live_worker.install_runtime_lock(live_worker.RECIPE, constraints)
            self.assertEqual(result, lock)
            command = run.call_args.args[0]
            self.assertIn("--require-hashes", command)
            self.assertIn("--constraint", command)
            self.assertIn(str(constraints), command)
            self.assertIn("--requirement", command)
            self.assertIn(str(lock), command)

    def test_runtime_lock_fails_closed_on_unsupported_runtime(self):
        with patch.object(live_worker.sys, "platform", "darwin"), \
             patch.object(live_worker.platform, "machine", return_value="arm64"), \
             patch.object(live_worker.sys, "version_info", (3, 12, 0)), \
             patch.object(live_worker.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "CPython 3.11/3.12 / Linux x86_64"):
                live_worker.install_runtime_lock(live_worker.RECIPE, Path("gpu.txt"))
            run.assert_not_called()

    def test_checkout_passes_gpu_constraints_to_upstream_requirements_install(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "requirements.txt").write_text("torch\n", encoding="utf-8")
            constraints = root / "gpu.txt"
            constraints.write_text("torch==2.7.1+cu126\n", encoding="utf-8")
            with patch.object(live_worker.subprocess, "run") as run:
                live_worker.checkout(root, "https://example.invalid/repo.git", "a" * 40, constraints)
            install = run.call_args_list[-1].args[0]
            self.assertIn("--constraint", install)
            self.assertIn(str(constraints), install)
            self.assertIn("--requirement", install)
            self.assertNotIn("--upgrade", install)


    def test_process_shutdown_terminates_and_waits_for_comfyui(self):
        from unittest.mock import Mock
        process = Mock()
        process.poll.return_value = None
        live_worker.stop_comfy_process(process)
        process.terminate.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=10)
        process.kill.assert_not_called()

    def test_process_shutdown_kills_comfyui_after_terminate_timeout(self):
        from unittest.mock import Mock
        process = Mock()
        process.poll.return_value = None
        process.wait.side_effect = [live_worker.subprocess.TimeoutExpired("comfy", 10), 0]
        live_worker.stop_comfy_process(process)
        process.terminate.assert_called_once_with()
        process.kill.assert_called_once_with()
        self.assertEqual(process.wait.call_count, 2)

    def test_process_shutdown_does_not_signal_already_exited_process(self):
        from unittest.mock import Mock
        process = Mock()
        process.poll.return_value = 0
        live_worker.stop_comfy_process(process)
        process.terminate.assert_not_called()
        process.wait.assert_not_called()


    def test_runtime_provenance_records_recipe_sources_and_resolved_packages(self):
        from types import SimpleNamespace
        with patch.object(live_worker.importlib.metadata, "distributions", return_value=[
            SimpleNamespace(metadata={"Name": "Example_Pkg"}, version="1.2.3")
        ]), patch.object(live_worker.importlib.metadata, "version", side_effect={
            "torch": "2.7.1+cu126", "torchvision": "0.22.1+cu126",
            "torchaudio": "2.7.1+cu126", "triton": "3.3.1",
        }.get), patch.object(live_worker, "_distribution_exists", return_value=True), patch.object(
            live_worker.subprocess, "run", side_effect=[
                SimpleNamespace(stdout="abc123\n"),
                SimpleNamespace(stdout="ffmpeg version 7.1\n"),
                SimpleNamespace(stdout="ffprobe version 7.1\n"),
            ]
        ) as run, tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "provenance.json"
            result = live_worker.write_runtime_provenance(
                target, live_worker.RECIPE, {"comfyui": Path("/tmp/comfy")}
            )
            self.assertEqual(result["sources"], {"comfyui": "abc123"})
            self.assertEqual(result["packages"], [("example-pkg", "1.2.3")])
            self.assertEqual(result["gpu_runtime"]["torch"], "2.7.1+cu126")
            self.assertTrue(target.is_file())
            self.assertEqual(run.call_count, 3)

    def test_unknown_recipe_fails_before_any_checkout_or_install(self):
        with patch.object(live_worker, "checkout") as checkout:
            with self.assertRaisesRegex(ValueError, "ไม่รู้จัก Colab runtime recipe"):
                live_worker.install_comfy("unknown-recipe")
            checkout.assert_not_called()

    def test_pip_install_is_noninteractive_and_disables_version_check(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "requirements.txt").write_text("sample-package\n", encoding="utf-8")
            with patch.object(live_worker.subprocess, "run") as run:
                live_worker.checkout(root, "https://example.invalid/repo.git", "a" * 40)
            install = run.call_args_list[-1].args[0]
            self.assertIn("--no-input", install)
            self.assertIn("--disable-pip-version-check", install)


if __name__ == "__main__":
    unittest.main()
