"""Assemble finished local takes in board order for review."""
import hashlib
import json
import time
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import re

import live_queue
import ffmpeg_setup


EXPORT_LOCK = threading.Lock()


def normalize_audio_tracks(root, tracks):
    """Validate selected project audio tracks against the local content-addressed registry."""
    if tracks is None:
        return []
    if not isinstance(tracks, list) or len(tracks) > 24:
        raise ValueError("Audio Track ต้องเป็นรายการไม่เกิน 24 แทร็ก")
    registry = audio_registry(root)
    normalized = []
    seen = set()
    for item in tracks:
        if not isinstance(item, dict):
            raise ValueError("ข้อมูล Audio Track ไม่ถูกต้อง")
        track_id = item.get("track_id")
        if not isinstance(track_id, str) or not re.fullmatch(r"[a-f0-9]{64}", track_id) or track_id in seen:
            raise ValueError("Audio Track ID ไม่ถูกต้องหรือซ้ำ")
        asset = registry.get(track_id)
        if not asset:
            raise ValueError("ไม่พบไฟล์ Audio Track ที่เลือก")
        path = root / asset["path"]
        if path.is_symlink() or not path.is_file() or path.resolve().parent != (root / "renders" / "audio").resolve():
            raise ValueError("ไฟล์ Audio Track ไม่ปลอดภัยหรือสูญหาย")
        if file_sha256(path) != track_id:
            raise ValueError("ไฟล์ Audio Track เปลี่ยนแปลงจาก SHA-256 ที่บันทึกไว้")
        role = item.get("role", asset["role"])
        if role not in ("dialogue", "ambience", "music"):
            raise ValueError("ประเภทเสียงต้องเป็น Dialogue, Ambience หรือ Music")
        gain, offset = item.get("gain", 1.0), item.get("offset", 0.0)
        start, end = item.get("start", 0.0), item.get("end", asset["duration"])
        if any(type(v) not in (int, float) for v in (gain, offset, start, end)):
            raise ValueError("Gain, Offset และช่วงตัดเสียงต้องเป็นตัวเลข")
        if not 0 <= gain <= 2 or not 0 <= offset <= 86400 or start < 0 or end <= start or end > asset["duration"] + 0.05:
            raise ValueError("ค่า Gain, Offset หรือช่วงตัดเสียงอยู่นอกขอบเขต")
        seen.add(track_id)
        normalized.append({**asset, "track_id": track_id, "role": role, "gain": float(gain),
                           "offset": float(offset), "start": float(start), "end": float(end)})
    return normalized


def audio_registry(root):
    folder = root / "renders" / "audio"
    if folder.is_symlink():
        raise ValueError("โฟลเดอร์ Audio ไม่ปลอดภัย")
    manifest = folder / "tracks.json"
    if not manifest.exists():
        return {}
    if manifest.is_symlink():
        raise ValueError("Audio Manifest ไม่ปลอดภัย")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Audio Manifest เสียหาย")
    return {item["track_id"]: item for item in data if isinstance(item, dict) and re.fullmatch(r"[a-f0-9]{64}", item.get("track_id", ""))}


def register_audio_asset(root, filename, raw, role="music", probe=None):
    """Store a validated audio asset by SHA-256; never trust the supplied filename or path."""
    allowed = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".opus"}
    if not isinstance(filename, str) or Path(filename).suffix.lower() not in allowed:
        raise ValueError("รองรับไฟล์เสียง WAV, MP3, M4A, AAC, OGG, FLAC และ OPUS")
    if not isinstance(raw, bytes) or not raw or len(raw) > 20 * 1024 * 1024:
        raise ValueError("ไฟล์เสียงต้องมีขนาด 1 ไบต์ถึง 20 MiB")
    if role not in ("dialogue", "ambience", "music"):
        raise ValueError("ประเภทเสียงไม่ถูกต้อง")
    tools, _ = ffmpeg_setup.find()
    if not probe:
        if not tools:
            raise ValueError("ต้องติดตั้ง FFmpeg/ffprobe ก่อนเพิ่มไฟล์เสียง")
        probe = tools[1]
    folder = root / "renders" / "audio"
    if folder.is_symlink():
        raise ValueError("โฟลเดอร์ Audio ไม่ปลอดภัย")
    folder.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(raw).hexdigest()
    target = folder / (digest + Path(filename).suffix.lower())
    if target.is_symlink():
        raise ValueError("ไฟล์เสียงปลายทางไม่ปลอดภัย")
    if not target.exists():
        target.write_bytes(raw)
    try:
        output = run([probe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(target)], folder)
        metadata = json.loads(output)
        audio = next((stream for stream in metadata.get("streams", []) if stream.get("codec_type") == "audio"), None)
        duration = float((audio or {}).get("duration") or metadata.get("format", {}).get("duration") or 0)
        if not audio or duration <= 0:
            raise ValueError("ไฟล์ที่เลือกไม่มี Audio Stream หรือระยะเวลาไม่ถูกต้อง")
    except Exception:
        target.unlink(missing_ok=True)
        raise
    entry = {"track_id": digest, "name": Path(filename).name[:120], "role": role,
             "path": target.relative_to(root).as_posix(), "sha256": digest, "bytes": len(raw),
             "duration": duration, "codec": audio.get("codec_name"),
             "sample_rate": audio.get("sample_rate"), "channels": audio.get("channels")}
    registry = audio_registry(root)
    registry[digest] = entry
    destination = folder / "tracks.json"
    temporary = destination.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(list(registry.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, destination)
    return entry


def sequence(root, shots, upscale=False, trims=None, order=None, segments=None, transitions=None, profile="landscape_master", audio_tracks=None):
    profiles = {"preview": {"width": 1280, "height": 720, "fps": 24, "crf": 26},
                "social_vertical": {"width": 1080, "height": 1920, "fps": 30, "crf": 20},
                "landscape_master": {"width": 1920, "height": 1080, "fps": 24, "crf": 18}}
    if profile not in profiles:
        raise ValueError("Export Profile ไม่รองรับ")
    state = live_queue.load(root)
    by_id = {shot["id"]: shot for shot in shots}
    if order is not None:
        if not isinstance(order, list) or any(not isinstance(item, str) for item in order):
            raise ValueError("ลำดับ Timeline ไม่ถูกต้อง")
        if len(order) != len(shots) or len(set(order)) != len(order) or set(order) != set(by_id):
            raise ValueError("ลำดับ Timeline ต้องมี Shot ID ครบและไม่ซ้ำ")
        shots = [by_id[item] for item in order]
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
        duration = None
        if job:
            tools, _ = ffmpeg_setup.find()
            if tools:
                try:
                    video, _ = streams(tools[1], root / "renders" / (job["id"] + ".mp4"))
                    duration = float(video.get("duration", 0)) or None
                except (ValueError, OSError, TypeError):
                    duration = None
        trim = (trims or {}).get(sid, {})
        start = trim.get("start", 0) if isinstance(trim, dict) else 0
        end = trim.get("end", duration) if isinstance(trim, dict) else duration
        if type(start) not in (int, float) or not 0 <= start:
            raise ValueError("จุดเริ่มตัดต้องเป็นตัวเลขตั้งแต่ 0 วินาที")
        if end is not None and (type(end) not in (int, float) or end <= start):
            raise ValueError("จุดจบต้องมากกว่าจุดเริ่มตัด")
        if duration is not None and end is not None and end > duration + 0.05:
            raise ValueError("จุดจบตัดเกินความยาวของเทค " + sid)
        rows.append(dict(segment_id="segment-" + sid, shot=sid, title=shot["title"], native=native,id=job and job["id"],
                         take=job and job["take"], selected=bool(selected), review_status=(job.get("review_status", "pending") if job else "pending"),
                         review_note=(job.get("review_note", "") if job else ""), duration=duration,
                         trim_start=float(start), trim_end=float(end) if end is not None else duration))
    if segments is not None:
        if not isinstance(segments, list) or not segments:
            raise ValueError("รายการ Timeline segments ไม่ถูกต้อง")
        source_rows = {row["shot"]: row for row in rows}
        seen = set(); expanded = []
        for segment in segments:
            if not isinstance(segment, dict):
                raise ValueError("ข้อมูล Split Clip ไม่ถูกต้อง")
            segment_id, sid = segment.get("segment_id"), segment.get("shot")
            if not isinstance(segment_id, str) or not re.fullmatch(r"segment-[A-Za-z0-9_-]{1,100}", segment_id) or segment_id in seen:
                raise ValueError("Segment ID ต้องถูกต้องและไม่ซ้ำ")
            if sid not in source_rows:
                raise ValueError("Split Clip อ้างอิง Shot ที่ไม่มีอยู่")
            source = source_rows[sid]
            a, b = segment.get("start"), segment.get("end")
            if type(a) not in (int, float) or type(b) not in (int, float) or a < 0 or b <= a:
                raise ValueError("ช่วง Split Clip ไม่ถูกต้อง")
            if source["duration"] is None or b > source["duration"] + 0.05:
                raise ValueError("ช่วง Split Clip เกินความยาวเทคต้นฉบับ")
            seen.add(segment_id)
            expanded.append({**source, "segment_id": segment_id, "trim_start": float(a), "trim_end": float(b)})
        rows = expanded
    if transitions is None:
        transitions = [{"type": "cut", "duration": 0.0} for _ in range(max(0, len(rows)-1))]
    if not isinstance(transitions, list) or len(transitions) != max(0, len(rows)-1):
        raise ValueError("จำนวน Transition ต้องเท่ากับจำนวนรอยต่อระหว่าง Segment")
    normalized_transitions = []
    for index, transition in enumerate(transitions):
        if not isinstance(transition, dict) or transition.get("type") not in ("cut", "crossfade"):
            raise ValueError("ชนิด Transition ไม่รองรับ")
        duration = transition.get("duration", 0 if transition["type"] == "cut" else 0.5)
        if type(duration) not in (int, float) or duration < 0 or duration > 2:
            raise ValueError("ระยะเวลา Crossfade ต้องอยู่ระหว่าง 0 ถึง 2 วินาที")
        if transition["type"] == "cut":
            duration = 0.0
        elif rows[index]["trim_end"] is not None and rows[index+1]["trim_end"] is not None:
            left_len = rows[index]["trim_end"] - rows[index]["trim_start"]
            right_len = rows[index+1]["trim_end"] - rows[index+1]["trim_start"]
            if duration <= 0 or duration >= min(left_len, right_len):
                raise ValueError("Crossfade ต้องสั้นกว่าคลิปทั้งสองด้าน")
        normalized_transitions.append({"type": transition["type"], "duration": float(duration)})
    normalized_audio = normalize_audio_tracks(root, audio_tracks)
    key = None
    if rows and all(row["id"] and row["trim_end"] is not None for row in rows):
        identity = {"segments": [(row["segment_id"], row["id"], round(row["trim_start"], 3), round(row["trim_end"], 3)) for row in rows],
                    "transitions": normalized_transitions, "profile": profile, "audio_tracks": [(t["track_id"], t["role"], round(t["gain"], 4), round(t["offset"], 3), round(t["start"], 3), round(t["end"], 3)) for t in normalized_audio]}
        key = hashlib.sha256(("review-v5:" + json.dumps(identity, separators=(",", ":"))).encode()).hexdigest()
    return dict(rows=rows, transitions=normalized_transitions, profile=profile, profile_settings=profiles[profile], audio_tracks=normalized_audio, key=key, ready=bool(key and movie_path(root, key).is_file()))


def validate_export_approval(spec):
    """Require an explicit approved review for every source generation in a final export."""
    pending = []
    for row in spec.get("rows", []):
        if row.get("review_status") != "approved":
            pending.append(f"{row.get('shot', 'unknown')} · เทค {row.get('take', '?')}")
    if pending:
        raise ValueError("ยัง Export ไม่ได้: ต้องอนุมัติ Review ของทุกเทคก่อน (" + ", ".join(pending) + ")")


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
        sources.append({"shot_id": row["shot"], "segment_id": row.get("segment_id"), "title": row["title"], "take": row["take"],
                        "generation_id": row["id"], "path": source.relative_to(root).as_posix(),
                        "sha256": file_sha256(source), "media": media_summary(video, audio)})
    output_video, output_audio = streams(probe, target)
    output = {"path": target.relative_to(root).as_posix(), "sha256": file_sha256(target),
              "bytes": target.stat().st_size, "media": media_summary(output_video, output_audio)}
    manifest = {"schema": "dwb.review-export.v2", "created_at": int(time.time()),
                "sequence_key": spec["key"], "profile": spec.get("profile", "landscape_master"),
                "profile_settings": spec.get("profile_settings", {}),
                "shot_count": len({row["shot"] for row in spec["rows"]}),
                "segment_count": len(sources), "sources": sources,
                "timeline": [{"segment_id": row.get("segment_id"), "shot_id": row["shot"],
                              "trim_start_seconds": row["trim_start"], "trim_end_seconds": row["trim_end"]}
                             for row in spec["rows"]],
                "transitions": spec.get("transitions", []),
                "audio_tracks": [{key: track.get(key) for key in ("track_id", "name", "role", "path", "sha256", "bytes", "duration", "codec", "sample_rate", "channels", "gain", "offset", "start", "end")} for track in spec.get("audio_tracks", [])],
                "output": output}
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


def validate_media_tracks(tracks, *, require_audio_sync=False):
    """Reject missing/invalid video metadata and material audio/video duration drift."""
    for index, (video, audio) in enumerate(tracks, 1):
        try:
            width, height = int(video.get("width", 0)), int(video.get("height", 0))
            duration = float(video.get("duration", 0))
            rate = video.get("avg_frame_rate") or video.get("r_frame_rate")
            numerator, denominator = (float(part) for part in rate.split("/", 1))
            fps = numerator / denominator if denominator else 0
        except (AttributeError, TypeError, ValueError, ZeroDivisionError):
            raise ValueError(f"ตรวจข้อมูลภาพ/ระยะเวลา/FPS ของ Source #{index} ไม่ได้") from None
        if width <= 0 or height <= 0 or duration <= 0 or fps <= 0:
            raise ValueError(f"Source #{index} มีความละเอียด ระยะเวลา หรือ FPS ไม่ถูกต้อง")
        if audio:
            try:
                audio_duration = float(audio.get("duration", 0))
            except (TypeError, ValueError):
                raise ValueError(f"อ่านระยะเวลาเสียงของ Source #{index} ไม่ได้") from None
            if audio_duration <= 0:
                raise ValueError(f"Source #{index} มี Audio track แต่ระยะเวลาไม่ถูกต้อง")
            if require_audio_sync and abs(audio_duration - duration) > max(0.25, duration * 0.01):
                raise ValueError(f"Audio/Video ของ Source #{index} คลาดกันเกินเกณฑ์ 250 ms หรือ 1%")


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
        validate_media_tracks(tracks, require_audio_sync=True)
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            work = Path(temp)
            ff = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error"]
            video, audio = tracks[0]
            has_trim = any(row["trim_start"] > 0 or row["trim_end"] < float(v["duration"]) - 0.05
                           for row, (v, _) in zip(spec["rows"], tracks))
            has_transition = any(item["type"] == "crossfade" for item in spec.get("transitions", []))
            compatible = (spec.get("profile") == "source" and not has_trim and not has_transition
                          and video["codec_name"] == "h264" and audio.get("codec_name") == "aac"
                          and all(signature(pair) == signature(tracks[0]) for pair in tracks))
            # Generated IDs and temporary filenames contain only ASCII hex or digits.
            names = [os.path.relpath(p, work).replace(os.sep, "/") for p in inputs]
            if not compatible:
                settings = spec.get("profile_settings") or {"width": 1920, "height": 1080, "fps": 24, "crf": 18}
                width, height, fps = settings["width"], settings["height"], settings["fps"]
                vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease:"
                      f"force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}")
                names = []
                for index, (path, (v, a), row) in enumerate(zip(inputs, tracks, spec["rows"])):
                    name = f"{index}.mp4"
                    start = float(row["trim_start"])
                    end = float(row["trim_end"])
                    length = end - start
                    cmd = ff + ["-ss", str(start), "-i", str(path)]
                    if not a:
                        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
                    run(cmd + ["-map", "0:v:0", "-map", "0:a:0" if a else "1:a:0",
                               "-vf", vf + ",tpad=stop_mode=clone:stop_duration=" + str(length),
                               "-af", "apad", "-t", str(length), "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", str(settings["crf"]), "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000",
                               "-ac", "2", "-b:a", "192k", name], work)
                    names.append(name)
            if has_transition:
                graph = []
                for index in range(len(names)):
                    graph.append(f"[{index}:v]settb=AVTB,setpts=PTS-STARTPTS[v{index}];[{index}:a]asetpts=PTS-STARTPTS[a{index}]")
                current_v, current_a = "v0", "a0"
                elapsed = float(spec["rows"][0]["trim_end"] - spec["rows"][0]["trim_start"])
                for index, transition in enumerate(spec["transitions"]):
                    next_v, next_a = f"vx{index}", f"ax{index}"
                    if transition["type"] == "crossfade":
                        duration = transition["duration"]
                        offset = max(0.0, elapsed - duration)
                        graph.append(f"[{current_v}][v{index+1}]xfade=transition=fade:duration={duration}:offset={offset}[{next_v}]")
                        graph.append(f"[{current_a}][a{index+1}]acrossfade=d={duration}:c1=tri:c2=tri[{next_a}]")
                        elapsed += float(spec["rows"][index+1]["trim_end"] - spec["rows"][index+1]["trim_start"]) - duration
                    else:
                        graph.append(f"[{current_v}][v{index+1}]concat=n=2:v=1:a=0[{next_v}]")
                        graph.append(f"[{current_a}][a{index+1}]concat=n=2:v=0:a=1[{next_a}]")
                        elapsed += float(spec["rows"][index+1]["trim_end"] - spec["rows"][index+1]["trim_start"])
                    current_v, current_a = next_v, next_a
                command = ff + sum((["-i", name] for name in names), []) + ["-filter_complex", ";".join(graph),
                    "-map", f"[{current_v}]", "-map", f"[{current_a}]", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", str((spec.get("profile_settings") or {}).get("crf", 18)), "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", "review.mp4"]
                run(command, work)
            else:
                (work / "clips.txt").write_text("".join(f"file '{name}'\n" for name in names), encoding="ascii")
                run(ff + ["-f", "concat", "-safe", "0", "-i", "clips.txt", "-map", "0:v:0",
                          "-map", "0:a:0", "-c", "copy", "-movflags", "+faststart", "review.mp4"], work)
            result = work / "review.mp4"
            audio_tracks = spec.get("audio_tracks", [])
            if audio_tracks:
                mixed = work / "review-mixed.mp4"
                command = ff + ["-i", str(result)]
                graph = ["[0:a]volume=1[base]"]
                labels = ["[base]"]
                for index, track in enumerate(audio_tracks, 1):
                    asset = root / track["path"]
                    command += ["-i", str(asset)]
                    delay = int(round(track["offset"] * 1000))
                    graph.append(f"[{index}:a]atrim=start={track['start']}:end={track['end']},asetpts=PTS-STARTPTS,volume={track['gain']},adelay={delay}|{delay}[mix{index}]")
                    labels.append(f"[mix{index}]")
                graph.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95[aout]")
                command += ["-filter_complex", ";".join(graph), "-map", "0:v:0", "-map", "[aout]",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(mixed)]
                run(command, work)
                os.replace(mixed, result)
            out_video, out_audio = streams(probe, result)
            validate_media_tracks([(out_video, out_audio)], require_audio_sync=True)
            expected = spec.get("profile_settings", {})
            if expected and (int(out_video.get("width", 0)) != expected["width"] or
                             int(out_video.get("height", 0)) != expected["height"]):
                raise ValueError("ความละเอียดไฟล์ส่งออกไม่ตรงกับ Export Profile")
            os.replace(result, target)
        return write_manifest(root, spec, target, probe)
