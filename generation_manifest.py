"""Immutable generation manifests and take lineage for completed render jobs."""
import json
from pathlib import Path
import re

from live_recipe import checksum

TOKEN = re.compile(r"[a-f0-9]{32}")


def manifest_path(project_root, generation_id):
    if not isinstance(generation_id, str) or not TOKEN.fullmatch(generation_id):
        raise ValueError("รหัส Generation ไม่ถูกต้อง")
    render_dir = Path(project_root) / "renders"
    manifest_dir = render_dir / "manifests"
    if render_dir.is_symlink() or manifest_dir.is_symlink():
        raise ValueError("Generation manifest directory ต้องไม่เป็น Symbolic Link")
    return manifest_dir / (generation_id + ".json")


def build(project_root, job, output_path):
    generation_id = job.get("id")
    path = manifest_path(project_root, generation_id)
    output = Path(output_path)
    render_dir = Path(project_root) / "renders"
    expected_output = render_dir / (generation_id + ".mp4")
    if (render_dir.is_symlink() or output.is_symlink() or not output.is_file()
            or output.resolve().parent != render_dir.resolve() or output.name != generation_id + ".mp4"
            or output.resolve() != expected_output.resolve()):
        raise ValueError("ไม่พบไฟล์ผลลัพธ์ที่ปลอดภัย")
    output_hash = checksum(output)
    input_assets = job.get("input_assets", [])
    if not isinstance(input_assets, list):
        raise ValueError("รายการ Input Asset ไม่ถูกต้อง")
    return {
        "schema_version": 1,
        "generation_id": generation_id,
        "provider": job.get("provider", "h3-colab"),
        "provider_version": job.get("provider_version", "legacy"),
        "project_revision": job.get("version"),
        "shot_id": job.get("shot"),
        "take": job.get("take"),
        "parent_generation_id": job.get("source") or job.get("retry_of"),
        "parameters": {
            "recipe": job.get("recipe"),
            "gpu": job.get("gpu"),
            "seed": job.get("seed"),
            "seconds": job.get("raw", {}).get("seconds") if isinstance(job.get("raw"), dict) else None,
            "aspect_ratio": job.get("raw", {}).get("aspect_ratio") if isinstance(job.get("raw"), dict) else None,
        },
        "input_assets": input_assets,
        "output": {
            "path": "renders/" + output.name,
            "sha256": output_hash,
            "bytes": output.stat().st_size,
        },
        "status": "completed",
        "created_at": job.get("created"),
        "completed_at": job.get("ended_at"),
    }


def write(project_root, job, output_path):
    target = manifest_path(project_root, job.get("id"))
    target.parent.mkdir(parents=True, exist_ok=True)
    value = build(project_root, job, output_path)
    encoded = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    # Never silently replace an existing manifest with different lineage.
    if target.exists():
        existing = json.loads(target.read_text(encoding="utf-8"))
        # Completion timestamps can differ when recovery replays a receipt after a
        # crash between manifest publication and queue-state persistence. All
        # generation identity, input, parameter and output fields remain immutable.
        stable_existing = {key: item for key, item in existing.items() if key != "completed_at"}
        stable_value = {key: item for key, item in value.items() if key != "completed_at"}
        if stable_existing != stable_value:
            raise FileExistsError("Generation manifest มีอยู่แล้วและข้อมูลไม่ตรงกัน")
        return target
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(encoded, encoding="utf-8")
    temporary.replace(target)
    return target
