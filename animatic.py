"""Local storyboard animatic rendering from real shot frames and optional scratch audio."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import dwb
import ffmpeg_setup

MAX_AUDIO_BYTES = 20 * 1024 * 1024
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".ogg"}
KEY = re.compile(r"^[a-f0-9]{64}$")
RESOLUTIONS = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (1080, 1080)}
MAX_DURATION_SECONDS = 1800


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _folder(root, create=False):
    root = Path(root).resolve()
    renders = root / "renders"
    if renders.is_symlink() or (renders.exists() and (not renders.is_dir() or renders.resolve().parent != root)):
        raise ValueError("โฟลเดอร์ renders ไม่ปลอดภัย")
    folder = renders / "animatics"
    if folder.is_symlink() or (folder.exists() and (not folder.is_dir() or folder.resolve().parent != renders)):
        raise ValueError("โฟลเดอร์ animatics ไม่ปลอดภัย")
    if create:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def run(command, cwd, timeout=900):
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                                errors="replace", timeout=timeout,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Animatic ใช้เวลาสร้างเกินกำหนด 15 นาที") from exc
    if result.returncode:
        detail = (result.stderr or "").strip()[-600:]
        raise ValueError("สร้าง Animatic ไม่สำเร็จ · " + detail)
    return result.stdout


def _probe(probe, path, cwd):
    output = run([str(probe), "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], cwd, timeout=60)
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise ValueError("ffprobe ส่งข้อมูลไม่ถูกต้อง") from exc


def _frames(plan):
    frames, missing = [], []
    for shot in plan.get("shots", []):
        image = shot.get("image") or next((ref.get("image") for ref in shot.get("references", [])
                                             if ref.get("role") == "first_frame"), "")
        if not image:
            missing.append(shot.get("id", "?"))
            continue
        if not dwb.ASSET.fullmatch(image):
            raise ValueError("ภาพของช็อต " + shot.get("id", "?") + " ไม่ได้อยู่ใน assets ของโปรเจกต์")
        frames.append({"shot_id": shot["id"], "image": image, "seconds": shot["seconds"]})
    if missing:
        raise ValueError("ยังสร้าง Animatic ไม่ได้ ช็อตที่ไม่มีภาพ First Frame: " + ", ".join(missing[:30]))
    if not frames:
        raise ValueError("ยังไม่มีภาพ Storyboard สำหรับสร้าง Animatic")
    total = sum(row["seconds"] for row in frames)
    if total > MAX_DURATION_SECONDS:
        raise ValueError("Animatic ยาวเกิน 30 นาที กรุณาแบ่งเป็นช่วง")
    return frames, total


def render(root, event, aspect="16:9", audio_bytes=None, audio_name=""):
    if aspect not in RESOLUTIONS:
        raise ValueError("สัดส่วน Animatic ไม่ถูกต้อง")
    plan = event["plan"]
    dwb.check(root, plan, event["script"])
    frames, total = _frames(plan)
    audio_hash, audio_ext = "", ""
    if audio_bytes is not None:
        if not isinstance(audio_bytes, bytes) or not 1 <= len(audio_bytes) <= MAX_AUDIO_BYTES:
            raise ValueError("Scratch audio ต้องมีขนาดไม่เกิน 20 MiB")
        audio_ext = Path(str(audio_name)).suffix.lower()
        if audio_ext not in AUDIO_EXTENSIONS:
            raise ValueError("รองรับ Scratch audio: WAV, MP3, M4A, AAC และ OGG")
        audio_hash = hashlib.sha256(audio_bytes).hexdigest()

    revision = event["review"]["revision"]
    identity = {"revision": revision, "frames": frames, "aspect": aspect, "audio_sha256": audio_hash}
    key = hashlib.sha256(dwb.encoded(identity)).hexdigest()
    tools, status = ffmpeg_setup.find()
    if not tools:
        raise ValueError("ยังไม่พบ FFmpeg/ffprobe บนเครื่อง: " + status.get("message", "กรุณาติดตั้ง FFmpeg ก่อน"))
    ffmpeg, probe = tools
    folder = _folder(root, create=True)
    target = folder / ("animatic-" + key + ".mp4")
    manifest_path = folder / ("animatic-" + key + ".json")
    if target.is_symlink() or manifest_path.is_symlink():
        raise ValueError("ไฟล์ Animatic ปลายทางไม่ปลอดภัย")
    if target.is_file() and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if (manifest.get("key") == key and manifest.get("revision") == revision
                and _sha256(target) == manifest.get("sha256")):
            return manifest
        raise ValueError("Animatic เดิมมีข้อมูล revision หรือ SHA-256 ไม่ตรงกับ manifest")
    width, height = RESOLUTIONS[aspect]
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        work = Path(temp)
        inputs = [str((Path(root) / row["image"]).resolve()) for row in frames]
        audio_path = None
        if audio_bytes is not None:
            audio_path = work / ("scratch" + audio_ext)
            audio_path.write_bytes(audio_bytes)
            audio_probe = _probe(probe, audio_path, work)
            if not any(stream.get("codec_type") == "audio" for stream in audio_probe.get("streams", [])):
                raise ValueError("ไฟล์ Scratch audio ไม่มี Audio stream ที่อ่านได้")

        command = [str(ffmpeg), "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
        for row, image_path in zip(frames, inputs):
            command += ["-loop", "1", "-framerate", "24", "-t", str(row["seconds"]), "-i", image_path]
        if audio_path:
            command += ["-i", str(audio_path)]
        filters = []
        for index in range(len(frames)):
            filters.append(
                f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=24,"
                f"format=yuv420p,setpts=PTS-STARTPTS[v{index}]"
            )
        filters.append("".join(f"[v{i}]" for i in range(len(frames))) +
                       f"concat=n={len(frames)}:v=1:a=0[vout]")
        command += ["-filter_complex", ";".join(filters), "-map", "[vout]"]
        if audio_path:
            command += ["-map", f"{len(frames)}:a:0", "-af", "apad", "-c:a", "aac", "-b:a", "160k"]
        else:
            command += ["-an"]
        temporary_output = work / "animatic.mp4"
        command += ["-t", str(total), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temporary_output)]
        run(command, work)
        if not temporary_output.is_file() or temporary_output.stat().st_size <= 0:
            raise ValueError("FFmpeg ไม่ได้สร้างไฟล์ Animatic")
        verified = _probe(probe, temporary_output, work)
        streams = verified.get("streams", [])
        video = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
        audio = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
        if not video or int(video.get("width", 0)) != width or int(video.get("height", 0)) != height:
            raise ValueError("ตรวจสอบขนาดภาพ Animatic ไม่ผ่าน")
        if audio_path and not audio:
            raise ValueError("ตรวจสอบ Scratch audio ใน Animatic ไม่ผ่าน")
        rendered_duration = float(verified.get("format", {}).get("duration", 0))
        if rendered_duration <= 0 or abs(rendered_duration - total) > max(0.5, total * 0.05):
            raise ValueError("ระยะเวลา Animatic ไม่ตรงกับผลรวม Duration ของ Storyboard")
        os.replace(temporary_output, target)

    digest = _sha256(target)
    manifest = {
        "key": key, "file": target.name, "sha256": digest,
        "revision": revision, "revision_number": event["number"],
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "aspect": aspect, "width": width, "height": height,
        "duration_seconds": total, "frame_rate": 24,
        "shot_ids": [row["shot_id"] for row in frames],
        "image_paths": [row["image"] for row in frames],
        "audio_attached": bool(audio_hash), "audio_sha256": audio_hash,
    }
    dwb.save(manifest_path, dwb.encoded(manifest))
    return manifest


def status(root, revision):
    tools, tools_status = ffmpeg_setup.find()
    availability = {"ffmpeg_available": bool(tools), "ffmpeg_version": tools_status.get("version", "")}
    folder = _folder(root)
    if not folder.exists():
        return {"ready": False, "revision": revision, **availability}
    candidates = []
    for manifest_path in folder.glob("animatic-*.json"):
        if manifest_path.is_symlink() or manifest_path.resolve().parent != folder:
            raise ValueError("ไฟล์ Animatic manifest ไม่ปลอดภัย")
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if manifest.get("revision") == revision and KEY.fullmatch(manifest.get("key", "")):
            target = folder / ("animatic-" + manifest["key"] + ".mp4")
            if target.is_file() and not target.is_symlink() and _sha256(target) == manifest.get("sha256"):
                candidates.append(manifest)
    if not candidates:
        return {"ready": False, "revision": revision, **availability}
    return {"ready": True, **availability, **max(candidates, key=lambda item: item.get("created_at", ""))}


def movie_path(root, key):
    if not isinstance(key, str) or not KEY.fullmatch(key):
        raise FileNotFoundError()
    folder = _folder(root)
    path = folder / ("animatic-" + key + ".mp4")
    manifest_path = folder / ("animatic-" + key + ".json")
    if (path.is_symlink() or manifest_path.is_symlink() or not path.is_file()
            or not manifest_path.is_file() or path.resolve().parent != folder
            or manifest_path.resolve().parent != folder):
        raise FileNotFoundError()
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise FileNotFoundError() from None
    if manifest.get("key") != key or _sha256(path) != manifest.get("sha256"):
        raise FileNotFoundError()
    return path
