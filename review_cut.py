"""Assemble finished local takes in board order for review."""
import hashlib
import json
import time
import os
from pathlib import Path
import subprocess
import tempfile
import threading

import live_queue
import ffmpeg_setup


EXPORT_LOCK = threading.Lock()


def sequence(root, shots, upscale=False):
    state = live_queue.load(root)
    rows = []
    for shot in shots:
        sid = shot["id"]
        selected = state["selected"].get(sid)
        jobs = (j for j in state["jobs"] if j["shot"] == sid and j["status"] == "done" and not j.get("source")
                and (not selected or selected == j["id"]) and live_queue.TOKEN.fullmatch(j["id"])
                and (root / "renders" / (j["id"] + ".mp4")).is_file())
        job = max(jobs, key=lambda j: j["take"], default=None)
        native = job and job["id"]
        if upscale and job:
            job = next((j for j in reversed(state["jobs"]) if j.get("source")==native and j["status"]=="done"
                        and live_queue.TOKEN.fullmatch(j["id"]) and (root/"renders"/(j["id"]+".mp4")).is_file()),None)
        rows.append(dict(shot=sid, title=shot["title"], native=native,id=job and job["id"],
                         take=job and job["take"], selected=bool(selected)))
    key = None
    if rows and all(row["id"] for row in rows):
        ids = [row["id"] for row in rows]
        key = hashlib.sha256(("review-v1:" + ",".join(ids)).encode()).hexdigest()
    return dict(rows=rows, key=key, ready=bool(key and movie_path(root, key).is_file()))


def movie_path(root, key):
    return root / "renders" / "cuts" / ("review-" + key + ".mp4")


def manifest_path(root, key):
    return root / "renders" / "cuts" / ("review-" + key + ".json")


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def media_summary(video, audio):
    return {
        "video": {key: video.get(key) for key in
                  ("codec_name", "width", "height", "pix_fmt", "r_frame_rate", "avg_frame_rate", "duration")},
        "audio": ({key: audio.get(key) for key in
                   ("codec_name", "sample_rate", "channels", "channel_layout", "duration")}
                  if audio else None),
    }


def write_manifest(root, spec, target, probe):
    sources = []
    for row in spec["rows"]:
        source = root / "renders" / (row["id"] + ".mp4")
        if not source.is_file():
            raise ValueError("ไฟล์เทคต้นทางหายก่อนสร้าง Export Manifest: " + row["id"])
        video, audio = streams(probe, source)
        sources.append({"shot_id": row["shot"], "title": row["title"], "take": row["take"],
                        "generation_id": row["id"], "path": source.relative_to(root).as_posix(),
                        "sha256": file_sha256(source), "media": media_summary(video, audio)})
    output_video, output_audio = streams(probe, target)
    output = {"path": target.relative_to(root).as_posix(), "sha256": file_sha256(target),
              "bytes": target.stat().st_size, "media": media_summary(output_video, output_audio)}
    manifest = {"schema": "dwb.review-export.v1", "created_at": int(time.time()),
                "sequence_key": spec["key"], "profile": "review-native-or-upscale",
                "shot_count": len(sources), "sources": sources, "output": output}
    destination = manifest_path(root, spec["key"])
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, destination)
    return manifest


def run(command, folder, *, timeout_seconds=600):
    try:
        result = subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8",
                                errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                timeout=timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"คำสั่ง FFmpeg/ffprobe ใช้เวลาเกิน {timeout_seconds} วินาที") from exc
    if result.returncode:
        raise ValueError("รวมคลิปไม่ได้ · " + result.stderr.strip()[-750:])
    return result.stdout


def streams(probe, path):
    output = run([probe, "-v", "error", "-show_streams", "-show_data_hash", "sha256",
                  "-of", "json", str(path)], path.parent)
    tracks = json.loads(output)["streams"]
    video = next((s for s in tracks if s["codec_type"] == "video"), None)
    if video is None:
        raise ValueError("เทคนี้ไม่มีภาพวิดีโอ")
    return video, next((s for s in tracks if s["codec_type"] == "audio"), {})


def signature(tracks):
    video, audio = tracks
    return ([video.get(k) for k in ("codec_name", "extradata_hash", "width", "height", "pix_fmt",
                                    "sample_aspect_ratio", "r_frame_rate", "time_base", "color_space")],
            [audio.get(k) for k in ("codec_name", "extradata_hash", "sample_rate", "channels",
                                    "channel_layout", "time_base")])


def export(root, spec):
    renders = root / "renders"
    target = movie_path(root, spec["key"])
    with EXPORT_LOCK:
        tools, _ = ffmpeg_setup.find()
        if target.is_file():
            if not tools:
                raise ValueError("ไม่พบ FFmpeg/ffprobe สำหรับตรวจ Export Manifest")
            return write_manifest(root, spec, target, tools[1])
        if not tools:
            raise ValueError("กดติดตั้ง FFmpeg ในหน้ารวมคลิปก่อนสร้าง MP4")
        ffmpeg, probe = tools
        inputs = [renders / (row["id"] + ".mp4") for row in spec["rows"]]
        tracks = [streams(probe, path) for path in inputs]
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            work = Path(temp)
            ff = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error"]
            video, audio = tracks[0]
            compatible = (video["codec_name"] == "h264" and audio.get("codec_name") == "aac"
                          and all(signature(pair) == signature(tracks[0]) for pair in tracks))
            # Generated IDs and temporary filenames contain only ASCII hex or digits.
            names = [os.path.relpath(p, work).replace(os.sep, "/") for p in inputs]
            if not compatible:
                width, height = ((video[k] + 1) // 2 * 2 for k in ("width", "height"))
                vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease:"
                      f"force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24")
                names = []
                for index, (path, (v, a)) in enumerate(zip(inputs, tracks)):
                    name = f"{index}.mp4"
                    length = max(float(v["duration"]), float(a.get("duration", 0)))
                    cmd = ff + ["-i", str(path)]
                    if not a:
                        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
                    run(cmd + ["-map", "0:v:0", "-map", "0:a:0" if a else "1:a:0",
                               "-vf", vf + ",tpad=stop_mode=clone:stop_duration=" + str(length),
                               "-af", "apad", "-t", str(length), "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000",
                               "-ac", "2", "-b:a", "192k", name], work)
                    names.append(name)
            (work / "clips.txt").write_text("".join(f"file '{name}'\n" for name in names), encoding="ascii")
            run(ff + ["-f", "concat", "-safe", "0", "-i", "clips.txt", "-map", "0:v:0",
                      "-map", "0:a:0", "-c", "copy", "-movflags", "+faststart", "review.mp4"], work)
            result = work / "review.mp4"
            out_video, out_audio = streams(probe, result)
            if not out_audio or float(out_video["duration"]) <= 0:
                raise ValueError("ตรวจภาพและเสียงของคลิปรวมไม่ผ่าน")
            os.replace(result, target)
        return write_manifest(root, spec, target, probe)
