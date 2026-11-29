"""Compatibility adapter for the existing MiniMax H3 + Google Colab pipeline.

The adapter deliberately prepares the same raw H3 input and recipe used by the
legacy queue. Actual GPU execution remains an explicit user action in Colab.
"""
from pathlib import Path
import re

import graph
from live_recipe import RECIPE, T4_RECIPE, checksum, make_graph, media_paths
from .base import ProviderCapabilities


class H3ColabProvider:
    provider_id = "h3-colab"
    version = "1.0"
    display_name = "MiniMax H3 · Google Colab"
    capabilities = ProviderCapabilities(
        image_references=True, first_frame=True, audio=True,
        cancellation="cooperative-worker-handshake", remote_execution=True,
    )

    def public_descriptor(self):
        return {
            "id": self.provider_id,
            "version": self.version,
            "name": self.display_name,
            "capabilities": {
                "image_references": self.capabilities.image_references,
                "first_frame": self.capabilities.first_frame,
                "audio": self.capabilities.audio,
                "cancellation": self.capabilities.cancellation,
                "remote_execution": self.capabilities.remote_execution,
            },
            "execution_mode": "user-approved-colab-notebook",
        }

    def prepare(self, project_root, shot, *, job_id, seed, gpu_profile):
        if not isinstance(job_id, str) or not re.fullmatch(r"[a-f0-9]{32}", job_id):
            raise ValueError("รหัส Generation ไม่ถูกต้อง")
        if type(seed) is not int or not 0 <= seed < 2**63:
            raise ValueError("Seed ไม่ถูกต้อง")
        if gpu_profile not in ("l4", "t4"):
            raise ValueError("GPU profile ไม่รองรับ")
        raw = graph.compile_shot(shot)
        recipe = T4_RECIPE if gpu_profile == "t4" else RECIPE
        paths = media_paths(raw)
        root = Path(project_root).resolve()
        if (root / "assets").is_symlink():
            raise ValueError("Asset Library ต้องไม่เป็น Symbolic Link")
        assets_root = (root / "assets").resolve()
        inputs = []
        for relative in paths:
            candidate = root / relative
            # Asset names are content-addressed and must remain inside assets/.
            if candidate.is_symlink() or candidate.resolve().parent != assets_root or not candidate.is_file():
                raise ValueError("ไม่พบภาพอ้างอิงที่ปลอดภัยใน Asset Library")
            digest = checksum(candidate)
            expected = Path(relative).stem
            if digest != expected:
                raise ValueError("แฮชภาพอ้างอิงไม่ตรงกับชื่อไฟล์")
            inputs.append({"path": relative, "sha256": digest, "bytes": candidate.stat().st_size})
        make_graph(raw, seed, job_id, recipe)  # Preserve the legacy local workflow validation gate.
        return {
            "provider": self.provider_id,
            "provider_version": self.version,
            "recipe": recipe,
            "gpu": gpu_profile,
            "raw": raw,
            "seed": seed,
            "input_assets": inputs,
        }

    def validate_snapshot(self, project_root, snapshot, *, job_id):
        raw = snapshot.get("raw")
        seed = snapshot.get("seed")
        recipe = snapshot.get("recipe")
        if recipe not in (RECIPE, T4_RECIPE):
            raise ValueError("Recipe ของ Generation เดิมไม่รองรับการ Retry")
        paths = media_paths(raw)
        declared = snapshot.get("input_assets")
        legacy_snapshot = declared is None
        if legacy_snapshot:
            declared = [{"path": relative} for relative in paths]
        if (not isinstance(declared, list) or any(not isinstance(item, dict) for item in declared)
                or [item.get("path") for item in declared] != paths):
            raise ValueError("รายการ Input Asset ของ Generation เดิมไม่ตรงกัน")
        root = Path(project_root).resolve()
        if (root / "assets").is_symlink():
            raise ValueError("Asset Library ต้องไม่เป็น Symbolic Link")
        assets_root = (root / "assets").resolve()
        pinned = []
        for item in declared:
            candidate = root / item["path"]
            if candidate.is_symlink() or candidate.resolve().parent != assets_root or not candidate.is_file():
                raise ValueError("ไม่พบภาพอ้างอิงเดิมที่ปลอดภัยสำหรับ Retry")
            digest = checksum(candidate)
            size = candidate.stat().st_size
            if legacy_snapshot:
                if digest != candidate.stem:
                    raise ValueError("Input Asset เดิมไม่ผ่าน Content Hash ไม่สามารถ Retry ได้")
            elif digest != item.get("sha256") or size != item.get("bytes"):
                raise ValueError("Input Asset เปลี่ยนแปลงแล้ว ไม่สามารถ Retry ด้วยข้อมูลเดิม")
            pinned.append({"path": item["path"], "sha256": digest, "bytes": size})
        make_graph(raw, seed, job_id, recipe)
        return pinned
