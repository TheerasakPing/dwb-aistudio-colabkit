"""Standalone, loopback-only collaborative board."""
import argparse
import base64
import binascii
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import logging
import platform
import sys
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import threading
import os
import time
from urllib.parse import urlsplit, unquote
from uuid import uuid4

import dwb
import history
import graph
import live_queue
import drive_picker
import review_cut
import ffmpeg_setup
import project_backup
import story as story_model
import screenplay
import continuity
import project_export
import story_assistant
import ai_provider
import animatic
import asset_registry
import generation_manifest
import agent_orchestrator

HERE = Path(__file__).resolve().parent
SLUG = re.compile(r"[\w][\w. -]{0,99}")
MUTATIONS = threading.RLock()
LOGGER = logging.getLogger("dwb.ai_film_studio")
BACKUP_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,180}\.zip")
STORY_BIBLE_COLLECTIONS = {"characters", "locations", "props", "wardrobe"}


def backup_directory(workspace):
    root = Path(workspace).resolve()
    folder = root / "backups"
    if folder.is_symlink():
        raise ValueError("โฟลเดอร์สำรองข้อมูลไม่ปลอดภัย")
    folder.mkdir(parents=True, exist_ok=True)
    if folder.resolve().parent != root:
        raise ValueError("โฟลเดอร์สำรองข้อมูลอยู่นอก Workspace")
    return folder.resolve()


def safe_backup_file(workspace, name):
    if not isinstance(name, str) or not BACKUP_NAME.fullmatch(name):
        raise ValueError("ชื่อไฟล์สำรองไม่ถูกต้อง")
    folder = backup_directory(workspace)
    path = folder / name
    if path.is_symlink() or not path.is_file() or path.resolve().parent != folder:
        raise FileNotFoundError("ไม่พบไฟล์สำรองหรือไฟล์ไม่ปลอดภัย")
    return path


def safe_project(workspace, group, slug):
    if group not in {"examples", "projects"} or not SLUG.fullmatch(slug):
        raise ValueError("รหัสโปรเจกต์ไม่ถูกต้อง")
    path = workspace / group / slug
    if not path.resolve().is_relative_to(workspace) or path.is_symlink():
        raise ValueError("โฟลเดอร์ไม่ถูกต้อง")
    return path


def summary(event):
    return {key: event[key] for key in ("number", "time", "author", "action")}


def catalog_entry(root, key):
    plan = history.read(root / "shots.json")
    shots = plan["shots"]
    covers = []
    for shot in shots:
        refs = graph.inputs(shot)
        cover = next((r for r in refs if r["role"] == "first_frame"), refs[0] if refs else None)
        if cover and cover["image"] not in covers:
            covers.append(cover["image"])
        if len(covers) == 3:
            break
    state = root / "project.json"
    review = root / "review.json"
    return dict(id=key, title=plan["title"], shots=len(shots), seconds=sum(s["seconds"] for s in shots),
                covers=covers, status=history.read(review)["status"] if review.exists() else "pending",
                archived=state.exists() and history.read(state).get("archived") is True,
                updated=int((root / "shots.json").stat().st_mtime))


@lru_cache(maxsize=64)
def cover_jpeg(path):
    from PIL import Image
    with Image.open(path) as im, io.BytesIO() as buf:
        im.thumbnail((850, 480))
        im.convert("RGB").save(buf, "JPEG", quality=84)
        return buf.getvalue()


def change(root, old, body):
    if old["number"] != body.get("version"):
        raise FileExistsError("กระดานมีฉบับใหม่ โหลดฉบับล่าสุดก่อนบันทึก")
    op = body.get("op")
    plan, script, review = deepcopy(old["plan"]), old["script"], dict(old["review"])
    shots = plan["shots"]
    if op == "script":
        plan["title"], script = body["title"], body["script"]
        action = "แก้ไขบท"
    elif op == "fountain_import":
        source = body.get("text")
        if not isinstance(source, str):
            raise ValueError("ไฟล์ Fountain ต้องเป็นข้อความ UTF-8")
        screenplay.parse_fountain(source)
        script = screenplay.export_fountain(source)
        action = "นำเข้าบท Fountain"
    elif op == "add_asset":
        dwb.required_text(body["label"], "ชื่อการ์ด")
        image = dwb.import_image(root, io.BytesIO(base64.b64decode(body["upload"], validate=True)))
        ref = dict(image=image, label=body["label"], role=body["role"])
        nodes = graph.library(plan)
        nodes[graph.node_id(ref)] = ref
        plan["library"] = nodes
        action = "เพิ่มการ์ดภาพ " + ref["label"]
    elif op in ("connect", "disconnect"):
        shot = next((s for s in shots if s["id"] == body["target"]), None)
        if shot is None:
            raise ValueError("ไม่พบช็อตปลายทาง")
        graph.wire(plan, shot, body["source"], body["kind"], remove=op=="disconnect")
        action = ("ผูกภาพ " if op=="connect" else "ถอดภาพ ") + shot["id"]
    elif op == "story_metadata":
        story = story_model.ensure(plan)
        for field in ("logline", "synopsis", "genre", "target_audience", "premise", "central_conflict", "stakes", "themes"):
            if field in body:
                story[field] = deepcopy(body[field])
        action = "แก้ไข Story Overview"
    elif op == "story_structure":
        collection = body.get("collection")
        item = body.get("item")
        if collection not in {"acts", "beats"} or not isinstance(item, dict):
            raise ValueError("ข้อมูล Act/Beat ไม่ถูกต้อง")
        items = story_model.ensure(plan)[collection]
        item = deepcopy(item)
        item_id = item.get("id")
        idx = next((i for i, row in enumerate(items) if row.get("id") == item_id), len(items))
        if type(body.get("new")) is not bool or body["new"] != (idx == len(items)):
            raise ValueError("รหัส Act/Beat ซ้ำหรือไม่พบรายการเดิม")
        if idx == len(items):
            items.append(item)
            action = "เพิ่ม " + ("Act " if collection == "acts" else "Beat ") + str(item_id)
        else:
            items[idx] = item
            action = "แก้ไข " + ("Act " if collection == "acts" else "Beat ") + str(item_id)
    elif op == "delete_story_structure":
        collection, item_id = body.get("collection"), body.get("id")
        if collection not in {"acts", "beats"}:
            raise ValueError("ประเภท Act/Beat ไม่ถูกต้อง")
        story = story_model.ensure(plan)
        items = story[collection]
        if not any(row.get("id") == item_id for row in items):
            raise ValueError("ไม่พบ Act/Beat ที่ต้องการลบ")
        if collection == "acts" and (any(row.get("act_id") == item_id for row in story["beats"])
                                      or any(row.get("act_id") == item_id for row in story["scenes"])):
            raise ValueError("ยังลบ Act ไม่ได้ เพราะมี Beat หรือ Scene อ้างอิงอยู่")
        story[collection] = [row for row in items if row.get("id") != item_id]
        action = "ลบ " + ("Act " if collection == "acts" else "Beat ") + str(item_id)
    elif op == "scene":
        scene = body.get("scene")
        if not isinstance(scene, dict):
            raise ValueError("ข้อมูลฉากไม่ถูกต้อง")
        scenes = story_model.ensure(plan)["scenes"]
        scene_id = scene.get("id")
        idx = next((i for i, row in enumerate(scenes) if row.get("id") == scene_id), len(scenes))
        if type(body.get("new")) is not bool or body["new"] != (idx == len(scenes)):
            raise ValueError("รหัสฉากซ้ำหรือไม่พบฉากเดิม")
        if idx == len(scenes):
            scenes.append(scene)
            action = "เพิ่มฉาก " + str(scene_id)
        else:
            scenes[idx] = scene
            action = "แก้ไขฉาก " + str(scene_id)
    elif op == "story_entity":
        collection = body.get("collection")
        entity = body.get("entity")
        if collection not in STORY_BIBLE_COLLECTIONS or not isinstance(entity, dict):
            raise ValueError("ข้อมูล Story Bible ไม่ถูกต้อง")
        items = story_model.ensure(plan)[collection]
        entity = deepcopy(entity)
        entity_id = entity.get("id")
        idx = next((i for i, row in enumerate(items) if row.get("id") == entity_id), len(items))
        if type(body.get("new")) is not bool or body["new"] != (idx == len(items)):
            raise ValueError("รหัสข้อมูลซ้ำหรือไม่พบรายการเดิม")
        if body.get("upload"):
            raw = base64.b64decode(body["upload"], validate=True)
            entity["image"] = dwb.import_image(root, io.BytesIO(raw))
        if idx == len(items):
            items.append(entity)
            action = "เพิ่ม " + collection + " " + str(entity_id)
        else:
            items[idx] = entity
            action = "แก้ไข " + collection + " " + str(entity_id)
    elif op == "delete_story_entity":
        collection = body.get("collection")
        entity_id = body.get("id")
        story = plan.get("story")
        if collection not in STORY_BIBLE_COLLECTIONS or not isinstance(story, dict):
            raise ValueError("ไม่พบ Story Bible ที่ต้องการแก้ไข")
        items = story.get(collection, [])
        idx = next((i for i, row in enumerate(items) if row.get("id") == entity_id), None)
        if idx is None:
            raise ValueError("ไม่พบข้อมูลที่ต้องการลบ")
        scenes = story.get("scenes", [])
        linked = []
        if collection == "characters":
            if any(entity_id in scene.get("character_ids", []) for scene in scenes):
                linked.append("ฉาก")
            if any(prop.get("owner_character_id") == entity_id for prop in story.get("props", [])):
                linked.append("พร็อพ")
            if any(item.get("character_id") == entity_id for item in story.get("wardrobe", [])):
                linked.append("ชุด")
        elif collection == "locations" and any(scene.get("location_id") == entity_id for scene in scenes):
            linked.append("ฉาก")
        elif collection == "props" and any(entity_id in scene.get("prop_ids", []) for scene in scenes):
            linked.append("ฉาก")
        elif collection == "wardrobe" and any(entity_id in scene.get("wardrobe_ids", []) for scene in scenes):
            linked.append("ฉาก")
        if linked:
            raise ValueError("ยังลบไม่ได้: รายการนี้ถูกใช้งานใน " + ", ".join(linked) + " กรุณาถอดความเชื่อมโยงก่อน")
        items.pop(idx)
        action = "ลบ " + collection + " " + str(entity_id)
    elif op == "delete_scene":
        story = plan.get("story")
        scene_id = body.get("id")
        scenes = story.get("scenes", []) if isinstance(story, dict) else []
        idx = next((i for i, row in enumerate(scenes) if row.get("id") == scene_id), None)
        if idx is None:
            raise ValueError("ไม่พบฉากที่ต้องการลบ")
        linked_shots = [shot.get("id") for shot in shots if shot.get("scene_id") == scene_id]
        linked_beats = [beat.get("id") for beat in story.get("beats", []) if beat.get("scene_id") == scene_id]
        if linked_shots or linked_beats:
            raise ValueError("ยังลบฉากไม่ได้: ยกเลิกการเชื่อมช็อตและบีตที่อ้างถึงฉากนี้ก่อน")
        scenes.pop(idx)
        action = "ลบฉาก " + str(scene_id)
    elif op == "reorder_shot":
        shot_id = body.get("id")
        target = body.get("index")
        current = next((i for i, row in enumerate(shots) if row.get("id") == shot_id), None)
        if current is None or type(target) is not int or not 0 <= target < len(shots):
            raise ValueError("ลำดับเฟรมที่ต้องการไม่ถูกต้อง")
        frame = shots.pop(current)
        shots.insert(target, frame)
        action = "จัดลำดับเฟรม " + str(shot_id)
    elif op == "shot":
        shot = {k: body["shot"][k] for k in ("id","title","action","camera","sound","aspect","role","seconds","image")}
        if body["shot"].get("prompt_format") == "structured_v1":
            shot["prompt_format"] = "structured_v1"
            shot["prompt"] = body["shot"].get("prompt", {})
        if "storyboard_note" in body["shot"]:
            shot["storyboard_note"] = body["shot"]["storyboard_note"]
        elif not body.get("new"):
            existing_note = next((row for row in shots if row.get("id") == shot["id"]), None)
            if existing_note and "storyboard_note" in existing_note:
                shot["storyboard_note"] = existing_note["storyboard_note"]
        if "scene_id" in body["shot"]:
            if body["shot"]["scene_id"]:
                shot["scene_id"] = body["shot"]["scene_id"]
        elif not body.get("new"):
            existing = next((row for row in shots if row.get("id") == shot["id"]), None)
            if existing and "scene_id" in existing:
                shot["scene_id"] = existing["scene_id"]
        if body.get("upload"):
            raw = base64.b64decode(body["upload"], validate=True)
            shot["image"] = dwb.import_image(root, io.BytesIO(raw))
        idx = next((i for i, row in enumerate(shots) if row["id"] == shot["id"]), len(shots))
        if bool(body["new"]) != (idx == len(shots)):
            raise ValueError("รหัสช็อตซ้ำหรือไม่พบช็อตเดิม")
        if "references" in body["shot"]:
            refs = body["shot"]["references"]
            if not isinstance(refs, list):
                raise ValueError("รายการภาพแนบไม่ถูกต้อง")
            shot["references"] = []
            for ref in refs:
                image = ref.get("image", "")
                if ref.get("upload"):
                    raw = base64.b64decode(ref["upload"], validate=True)
                    image = dwb.import_image(root, io.BytesIO(raw))
                shot["references"].append({"role": ref["role"], "label": ref["label"], "image": image})
        elif idx < len(shots) and "references" in shots[idx]:
            shot["references"] = shots[idx]["references"]
        plan["library"] = graph.library(plan)
        if idx == len(shots) or any(shot[k] != shots[idx][k] for k in ("camera","action","sound")):
            shot["caption_format"] = "native_v1"
        elif "caption_format" in shots[idx]:
            shot["caption_format"] = shots[idx]["caption_format"]
        if idx < len(shots):
            shot["context"] = shots[idx].get("context", [])
            if shot["image"] == shots[idx]["image"] and "image_label" in shots[idx]:
                shot["image_label"] = shots[idx]["image_label"]
        sent = {graph.node_id(ref) for ref in graph.inputs(shot)}
        shot["context"] = [ref for ref in shot.get("context", []) if graph.node_id(ref) not in sent]
        shots[idx:idx+1] = [shot]
        action = "แก้ไข " + shot["id"] if not body["new"] else "เพิ่ม " + shot["id"]
    elif op == "move":
        key = body["key"]
        if key not in ["@script", *graph.library(plan), *(s["id"] for s in shots)]:
            raise ValueError("ไม่พบการ์ด")
        x, y = body["xy"]
        if not all(type(n) in (float,int) and math.isfinite(n) for n in (x,y)):
            raise ValueError("ตำแหน่งการ์ดไม่ถูกต้อง")
        plan.setdefault("layout", {})[key] = [round(x),round(y)]
        action = "ย้ายการ์ด " + key
    elif op == "restore":
        number = int(body["number"])
        event = history.read(root / "history" / f"{number:08d}.json")
        plan, script = event["plan"], event["script"]
        action = "นำฉบับ " + str(number) + " กลับมา"
    elif op in ("approve","changes"):
        if op == "approve":
            dwb.required_text(script, "บท")
        if op == "approve" and any(not graph.inputs(s) for s in shots):
            raise ValueError("ผูกภาพกับช่อง H3 ของทุกช็อตก่อนรับแผน")
        if not shots:
            raise ValueError("เพิ่มช็อตก่อนตรวจรับ")
        note = body.get("note","") if op=="changes" else ""
        if op=="changes":
            dwb.required_text(note, "ข้อแก้ไข")
        review.update(status="approved" if op=="approve" else "changes", note=note)
        action = "รับแผน" if op=="approve" else "ขอแก้ไข"
    else:
        raise ValueError("คำสั่งไม่ถูกต้อง")
    rev = dwb.revision_of(plan, script)
    if rev != review["revision"] or op == "restore":
        review = dict(revision=rev, status="pending", note="")
    return history.commit(root, plan, script, review, "user", action)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Request bodies, query strings and project paths are intentionally not logged.
        pass

    def send_security_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")

    def send_data(self, code, data, mime, download_name=None):
        self.send_response(code)
        self.send_security_headers()
        self.send_header("Content-Type", mime)
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'self'; form-action 'self'; connect-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def dispatch(self, post):
        host = self.headers.get("Host","")
        port = self.server.server_port
        if host not in (f"localhost:{port}", f"127.0.0.1:{port}"):
            raise PermissionError("Localhost required")
        if post:
            origin = self.headers.get("Origin")
            cli_marker = self.headers.get("X-DWB-Client") == "local-cli"
            if (self.headers.get_content_type() != "application/json"
                    or (origin is None and not cli_marker)
                    or (origin is not None and origin != "http://" + host)):
                raise PermissionError("Same-origin browser or marked local CLI request required")
        path = unquote(urlsplit(self.path).path)
        parts = path.strip("/").split("/")
        workspace = self.server.workspace
        body = {}
        if post:
            size = int(self.headers.get("Content-Length",0))
            if not 0 < size <= 32*1024*1024:
                raise ValueError("ขนาดคำขอเกินกำหนด")
            body = json.loads(self.rfile.read(size))
        if path == "/api/diagnostics" and not post:
            workspace_ok = workspace.is_dir() and os.access(workspace, os.R_OK | os.W_OK)
            projects = workspace / "projects"
            examples = workspace / "examples"
            result = {
                "status": "healthy" if workspace_ok and projects.is_dir() and examples.is_dir() else "degraded",
                "app": "DWB AI Studio Colab Kit",
                "python": platform.python_version(),
                "python_implementation": platform.python_implementation(),
                "platform": sys.platform,
                "architecture": platform.machine(),
                "workspace": {"readable_writable": workspace_ok,
                              "projects_directory": projects.is_dir(),
                              "examples_directory": examples.is_dir()},
                "ffmpeg": ffmpeg_setup.status().get("state", "unknown"),
                "checks": {"loopback_only": self.server.server_address[0] == "127.0.0.1",
                           "backup_directory": (workspace / "backups").is_dir()},
            }
            self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
            return
        if path == "/fonts/Anuphan.ttf" and not post:
            self.send_data(200, (HERE / "web/fonts/Anuphan.ttf").read_bytes(), "font/ttf")
            return
        if path in ("/","/app.js","/locale.js","/graph.js","/live.js","/review-cut.js","/live.css","/style.css","/dashboard.js","/dashboard.css","/dwb-ai-studio.svg","/dwb-icon.svg") and not post:
            f = HERE / "web" / ("index.html" if path == "/" else path[1:])
            self.send_data(200, f.read_bytes(), {".html":"text/html",".js":"text/javascript",".css":"text/css",".svg":"image/svg+xml"}[f.suffix]+"; charset=utf-8")
            return
        if path == "/api/tools/ffmpeg":
            result = ffmpeg_setup.status(start=post)
        elif path == "/api/backups" and not post:
            folder = backup_directory(workspace)
            entries = [item for item in folder.glob("*.zip")
                       if not item.is_symlink() and item.is_file() and item.resolve().parent == folder]
            result = []
            for item in sorted(entries, key=lambda item: item.stat().st_mtime, reverse=True):
                try:
                    metadata = project_backup.read_backup_metadata(item)
                except ValueError:
                    metadata = {"project_id": None}
                result.append({"name": item.name, "bytes": item.stat().st_size,
                               "updated": int(item.stat().st_mtime),
                               "project_id": metadata.get("project_id")})
        elif len(parts) == 4 and parts[:2] == ["api", "backups"] and parts[3] == "verify" and not post:
            result = project_backup.inspect_backup(safe_backup_file(workspace, parts[2]))
        elif len(parts) == 4 and parts[:2] == ["api", "backups"] and parts[3] == "download" and not post:
            self.send_backup(safe_backup_file(workspace, parts[2]))
            return
        elif len(parts) == 4 and parts[:2] == ["api", "backups"] and parts[3] == "restore" and post:
            source = safe_backup_file(workspace, parts[2])
            slug = "restored-" + uuid4().hex[:12]
            target = safe_project(workspace, "projects", slug)
            result = project_backup.restore_backup(source, target)
            result["id"] = "projects/" + slug
        elif path == "/api/boards":
            if post:
                dwb.required_text(body["title"],"ชื่อโปรเจกต์")
                if not isinstance(body.get("script"), str):
                    raise ValueError("บทต้องเป็นข้อความ")
                slug = "board-" + uuid4().hex[:12]
                root = safe_project(workspace,"projects",slug)
                root.mkdir(parents=True)
                with dwb.locked(root):
                    (root/"assets").mkdir()
                    plan = dict(version=1,title=body["title"],target=dwb.DEFAULT_TARGET,shots=[])
                    revision = dwb.revision_of(plan,body["script"])
                    history.commit(root,plan,body["script"],dict(revision=revision,status="pending",note=""),"user","สร้างกระดาน")
                result = {"id":"projects/"+slug}
            else:
                result = []
                for group in ("projects","examples"):
                    for f in sorted((workspace/group).glob("*/shots.json")):
                        root = safe_project(workspace,group,f.parent.name)
                        result.append(catalog_entry(root,group+"/"+root.name))
        elif len(parts) >= 4 and parts[:2] == ["api","boards"]:
            root = safe_project(workspace,*parts[2:4])
            tail = parts[4:]
            if not root.is_dir():
                LOGGER.warning("board_root_missing workspace=%s root=%s group=%s project=%s", workspace, root, parts[2], parts[3])
                raise FileNotFoundError()
            if tail != ["audio-tracks"] and not (root / "shots.json").is_file():
                LOGGER.warning("board_shots_missing root=%s shots=%s tail=%s", root, root / "shots.json", "/".join(tail))
                raise FileNotFoundError()
            if tail == ["audio-tracks"]:
                LOGGER.warning("board_audio_registry root=%s renders_exists=%s audio_exists=%s", root, (root / "renders").exists(), (root / "renders" / "audio").exists())

            if tail and tail[0] == "agents":
                if tail == ["agents"] and not post:
                    result = {"tasks": agent_orchestrator.list_tasks(root),
                              "audit": agent_orchestrator.audit_log(root)}
                elif tail == ["agents"] and post:
                    if body.get("role") not in {"continuity_reviewer", "media_qc"}:
                        raise ValueError("Agent role is not enabled")
                    with MUTATIONS, dwb.locked(root):
                        current = history.current(root)
                    result = agent_orchestrator.create_task(root, "/".join(parts[2:4]), current, body["role"])
                elif len(tail) == 2 and tail[1] == "audit" and not post:
                    result = agent_orchestrator.audit_log(root)
                elif len(tail) == 2 and tail[1] == "tasks" and not post:
                    result = agent_orchestrator.list_tasks(root)
                elif len(tail) == 2 and not post:
                    result = agent_orchestrator.get_task(root, tail[1])
                elif len(tail) == 3 and tail[2] == "run" and post:
                    with MUTATIONS, dwb.locked(root):
                        current = history.current(root)
                    result = agent_orchestrator.run_task(root, tail[1], current)
                elif len(tail) == 3 and tail[2] == "cancel" and post:
                    result = agent_orchestrator.cancel_task(root, tail[1])
                elif len(tail) == 3 and tail[2] == "review" and post:
                    result = agent_orchestrator.review_report(root, tail[1], body.get("note", ""))
                else:
                    raise FileNotFoundError()
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            if not post and tail == ["assets"]:
                result = asset_registry.build_asset_registry(root)
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            if post and tail == ["backup"]:
                include_renders = body.get("include_renders", False)
                if type(include_renders) is not bool:
                    raise ValueError("ตัวเลือก renders ไม่ถูกต้อง")
                folder = backup_directory(workspace)
                prefix = re.sub(r"[^A-Za-z0-9_.-]+", "-", root.name).strip("-_.")[:80] or "project"
                filename = f"{prefix}-{time.strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:8]}.zip"
                created = project_backup.create_backup(
                    root, folder / filename, include_renders=include_renders,
                    project_id="/".join(parts[2:4]),
                )
                result = {"name": filename, "files": created["files"], "bytes": created["bytes"],
                          "include_renders": include_renders, "verified": created["verified"],
                          "download_url": "/api/backups/" + filename + "/download"}
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            elif tail == ["audio-tracks"] and not post:
                result = list(review_cut.audio_registry(root).values())
            elif tail == ["audio-tracks"] and post:
                filename, encoded = body.get("filename"), body.get("data")
                if not isinstance(encoded, str) or len(encoded) > 28 * 1024 * 1024:
                    raise ValueError("ข้อมูลไฟล์เสียงไม่ถูกต้องหรือมีขนาดใหญ่เกินไป")
                try:
                    raw = base64.b64decode(encoded, validate=True)
                except (ValueError, binascii.Error):
                    raise ValueError("ข้อมูล Base64 ของไฟล์เสียงไม่ถูกต้อง") from None
                with MUTATIONS, dwb.locked(root):
                    result = review_cut.register_audio_asset(root, filename, raw, body.get("role", "music"))
            elif tail in (["cut"], ["cut","2x"]):
                with MUTATIONS, dwb.locked(root):
                    result = review_cut.sequence(root, history.current(root)["plan"]["shots"],
                                                  len(tail)==2, body.get("trims") if post else None,
                                                  body.get("order") if post else None,
                                                  body.get("segments") if post else None,
                                                  body.get("transitions") if post else None,
                                                  body.get("profile", "landscape_master") if post else "landscape_master",
                                                  body.get("audio_tracks") if post else None)
                if post and body.get("key"):
                    if not result["key"] or result["key"] != body.get("key"):
                        raise FileExistsError("รายการเทคหรือจุดตัดต่อเปลี่ยนแล้ว เปิดรวมคลิปอีกครั้งเพื่อตรวจรายการ")
                    review_cut.validate_export_approval(result)
                    result["manifest"] = review_cut.export(root, result)
                    result["ready"] = True
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            if not post and len(tail) == 2 and tail[0] == "cuts" and re.fullmatch("[a-f0-9]{64}", tail[1]):
                self.send_movie(review_cut.movie_path(root, tail[1]))
                return
            if not post and len(tail) == 2 and tail[0] == "cut-manifest" and re.fullmatch("[a-f0-9]{64}", tail[1]):
                manifest = review_cut.manifest_path(root, tail[1])
                if not manifest.is_file():
                    raise FileNotFoundError()
                self.send_data(200, manifest.read_bytes(), "application/json; charset=utf-8",
                               download_name="review-export-" + tail[1][:12] + ".json")
                return
            if post and tail==["live","pick-folder"]:
                raise FileExistsError("รีเฟรชหน้าเว็บเพื่อเปิดตัวเลือกโฟลเดอร์ในกระดาน")
            if post and tail==["live","folders"]:
                self.send_data(200,dwb.encoded(drive_picker.listing(body)),"application/json; charset=utf-8")
                return
            if not post and len(tail)==2 and tail[0]=="takes" and live_queue.TOKEN.fullmatch(tail[1]):
                self.send_movie(root/"renders"/(tail[1]+".mp4"))
                return
            if not post and len(tail)==2 and tail[0]=="cover" and dwb.ASSET.fullmatch("assets/"+tail[1]):
                image = root / "assets" / tail[1]
                if image.resolve().parent != root / "assets" or not image.is_file():
                    raise FileNotFoundError()
                self.send_data(200,cover_jpeg(image),"image/jpeg")
                return
            if not post and len(tail)==2 and dwb.ASSET.fullmatch("/".join(tail)):
                f = root.joinpath(*tail)
                if f.resolve().parent != root / "assets":
                    raise ValueError("ภาพไม่ถูกต้อง")
                self.send_data(200,f.read_bytes(),"image/png")
                return
            if not post and tail == ["animatic"]:
                with MUTATIONS, dwb.locked(root):
                    current = history.current(root)
                result = animatic.status(root, current["review"]["revision"])
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            if post and tail == ["animatic"]:
                with MUTATIONS, dwb.locked(root):
                    current = history.current(root)
                    if body.get("version") != current["number"]:
                        raise FileExistsError("โปรเจกต์มี Revision ใหม่ กรุณาโหลดก่อนสร้าง Animatic")
                audio = None
                if body.get("audio"):
                    audio = base64.b64decode(body["audio"], validate=True)
                result = animatic.render(root, current, body.get("aspect", "16:9"), audio, body.get("audio_name", ""))
                with MUTATIONS, dwb.locked(root):
                    latest = history.current(root)
                    result["stale"] = latest["review"]["revision"] != current["review"]["revision"]
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            if not post and len(tail) == 2 and tail[0] == "animatic":
                self.send_movie(animatic.movie_path(root, tail[1]))
                return
            if not post and tail == ["assistant", "status"]:
                self.send_data(200, dwb.encoded(ai_provider.public_status()), "application/json; charset=utf-8")
                return
            if post and tail == ["assistant", "generate"]:
                with MUTATIONS, dwb.locked(root):
                    current = history.current(root)
                generated = ai_provider.generate(current, body.get("target"), body.get("instructions", ""))
                with MUTATIONS, dwb.locked(root):
                    latest = history.current(root)
                    if latest["number"] != current["number"] or latest["review"]["revision"] != current["review"]["revision"]:
                        raise FileExistsError("โปรเจกต์เปลี่ยนระหว่างสร้างข้อเสนอ กรุณาเริ่มใหม่จาก Revision ล่าสุด")
                    result = story_assistant.create(root, latest, {"version": latest["number"], **generated})
                self.send_data(200, dwb.encoded(result), "application/json; charset=utf-8")
                return
            with MUTATIONS, dwb.locked(root):
                if tail == ["proposals"]:
                    if post:
                        current = history.current(root)
                        result = story_assistant.create(root, current, body)
                    else:
                        history.current(root)
                        result = story_assistant.list_proposals(root)
                elif len(tail) == 2 and tail[0] == "proposals":
                    if post:
                        raise FileNotFoundError()
                    result = story_assistant.detail(root, tail[1])
                elif len(tail) == 3 and tail[0] == "proposals" and tail[2] == "approve" and post:
                    current = history.current(root)
                    result = story_assistant.approve(root, current, tail[1], body.get("version"))
                elif len(tail) == 3 and tail[0] == "proposals" and tail[2] == "reject" and post:
                    result = story_assistant.reject(root, tail[1], body.get("reason", ""))
                elif not post and tail == ["export", "screenplay.pdf"]:
                    event = history.current(root)
                    self.send_data(200, project_export.screenplay_pdf(
                        event["plan"], event["script"], event["review"]["revision"]),
                        "application/pdf", download_name="screenplay.pdf")
                    return
                elif not post and tail == ["export", "storyboard.pdf"]:
                    event = history.current(root)
                    self.send_data(200, project_export.storyboard_pdf(
                        root, event["plan"], event["review"]["revision"]),
                        "application/pdf", download_name="storyboard.pdf")
                    return
                elif not post and tail == ["export", "scenes.csv"]:
                    event = history.current(root)
                    self.send_data(200, project_export.scene_breakdown_csv(event["plan"]),
                                   "text/csv; charset=utf-8", download_name="scene-breakdown.csv")
                    return
                elif not post and tail == ["export", "storyboard.csv"]:
                    event = history.current(root)
                    self.send_data(200, project_export.storyboard_csv(event["plan"]),
                                   "text/csv; charset=utf-8", download_name="storyboard.csv")
                    return
                elif not post and tail == ["export", "package.zip"]:
                    event = history.current(root)
                    package = project_export.package_bytes(root, event)
                    self.send_data(200, package, "application/zip", download_name="film-studio-export.zip")
                    return
                elif not post and tail == ["export", "print"]:
                    history.current(root)
                    self.send_data(200, (root / "BOARD.html").read_bytes(), "text/html; charset=utf-8")
                    return
                elif not post and tail == ["continuity"]:
                    result = continuity.analyze(history.current(root)["plan"])
                elif not post and tail == ["screenplay", "outline"]:
                    result = screenplay.parse_fountain(history.current(root)["script"])
                elif not post and tail == ["screenplay", "fountain"]:
                    source = screenplay.export_fountain(history.current(root)["script"])
                    self.send_data(200, source.encode("utf-8"), "text/plain; charset=utf-8",
                                   download_name="screenplay.fountain")
                    return
                elif tail == ["live"]:
                    drive = live_queue.ProjectDrive(root,self.server.drive_config)
                    result = (live_queue.action(root, drive, body) if post else
                              live_queue.public(live_queue.load(root), drive))
                    for job in result.get("jobs", []):
                        if job.get("status") != "done":
                            job["manifest_available"] = False
                            continue
                        try:
                            manifest = generation_manifest.manifest_path(root, job.get("id"))
                            job["manifest_available"] = (not manifest.is_symlink() and manifest.is_file()
                                and manifest.resolve().parent == manifest.parent.resolve())
                        except ValueError:
                            job["manifest_available"] = False
                elif not post and tail == ["live","notebook.ipynb"]:
                    session = live_queue.load(root)["session"]
                    if not session:
                        raise ValueError("เตรียมเซสชันก่อน")
                    notebook = live_queue.notebook(root.name,session["id"],session.get("relative","DWBKit"),
                                                   "relative" in session)
                    self.send_data(200,dwb.encoded(notebook),"application/x-ipynb+json",
                                   download_name=notebook["metadata"]["colab"]["name"])
                    return
                elif not post and len(tail)==3 and tail[:2]==["live","snapshot"]:
                    job = next((j for j in live_queue.load(root)["jobs"] if j["id"]==tail[2]), None)
                    if job is None:
                        raise FileNotFoundError()
                    result = (dict(source=job["source"],source_sha256=job["source_sha256"],scale=2,
                                   recipe=job["recipe"],version=job["version"]) if job.get("source") else
                              dict(raw=job["raw"],seed=str(job["seed"]),recipe=job["recipe"],version=job["version"]))
                elif not post and len(tail)==3 and tail[:2]==["live","manifest"]:
                    job_id = tail[2]
                    path = generation_manifest.manifest_path(root, job_id)
                    if path.is_symlink() or not path.is_file() or path.resolve().parent != path.parent.resolve():
                        raise FileNotFoundError("ยังไม่มี Generation Manifest สำหรับเทคนี้")
                    result = dwb.read_json(path)
                elif post and not tail:
                    result = change(root, history.current(root), body)
                elif post and tail==["archive"]:
                    if not isinstance(body.get("archived"), bool):
                        raise ValueError("สถานะคลังไม่ถูกต้อง")
                    dwb.save(root/"project.json", dwb.encoded({"archived": body["archived"]}))
                    result = {"archived": body["archived"]}
                elif not post and not tail:
                    result = history.current(root)
                elif not post and tail==["head"]:
                    paths = history.entries(root)
                    result = {"number":int(paths[-1].stem) if paths else history.current(root)["number"]}
                elif not post and tail==["history"]:
                    result = [summary(history.read(p)) for p in reversed(history.entries(root))]
                elif not post and len(tail)==2 and tail[0]=="history" and tail[1].isdigit():
                    result = history.read(root/"history"/f"{int(tail[1]):08d}.json")
                else:
                    raise FileNotFoundError()
        else:
            raise FileNotFoundError()
        if isinstance(result, dict) and "plan" in result:
            result = graph.view(result)
        self.send_data(200,dwb.encoded(result),"application/json; charset=utf-8")

    def send_movie(self, path):
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            start, end = 0, size-1
            header = self.headers.get("Range")
            if header:
                match = re.fullmatch(r"bytes=(\d+)-(\d*)",header)
                if match:
                    start = int(match[1])
                    end = min(int(match[2]),end) if match[2] else end
                if not match or start > end:
                    self.send_response(416)
                    self.send_security_headers()
                    self.send_header("Content-Range",f"bytes */{size}")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    return
            self.send_response(206 if header else 200)
            self.send_security_headers()
            self.send_header("Content-Type","video/mp4")
            self.send_header("Accept-Ranges","bytes")
            self.send_header("Content-Length",str(end-start+1))
            self.send_header("Cache-Control", "no-store")
            if header:
                self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
            self.end_headers()
            stream.seek(start)
            remaining = end-start+1
            while remaining:
                block = stream.read(min(remaining, 256*1024))
                if not block:
                    break
                self.wfile.write(block)
                remaining -= len(block)

    def send_backup(self, path):
        size = path.stat().st_size
        self.send_response(200)
        self.send_security_headers()
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with path.open("rb") as stream:
            while True:
                block = stream.read(256 * 1024)
                if not block:
                    break
                self.wfile.write(block)

    def handle_route(self, post):
        try:
            self.dispatch(post)
        except ConnectionError:
            return  # The browser closed a request during navigation.
        except (OSError, ValueError, KeyError, TypeError, ImportError, binascii.Error) as exc:
            code = 409 if isinstance(exc,FileExistsError) else 404 if isinstance(exc,FileNotFoundError) else 403 if isinstance(exc,PermissionError) else 400
            LOGGER.warning("request_rejected method=%s path=%s error_type=%s status=%s filename=%s detail=%s",
                           self.command, urlsplit(self.path).path[:240], type(exc).__name__, code,
                           getattr(exc, "filename", None), str(exc)[:180])
            try:
                self.send_data(code,dwb.encoded({"error":str(exc) or "ไม่พบข้อมูล"}),"application/json")
            except ConnectionError:
                return
        except Exception as exc:
            LOGGER.exception("request_failed method=%s path=%s error_type=%s",
                             self.command, urlsplit(self.path).path[:240], type(exc).__name__)
            try:
                self.send_data(500, dwb.encoded({"error": "เกิดข้อผิดพลาดภายในระบบ กรุณาลองใหม่ หากเกิดซ้ำให้ตรวจ Diagnostics"}),
                               "application/json; charset=utf-8")
            except ConnectionError:
                return
    def do_GET(self):
        self.handle_route(False)

    def do_POST(self):
        self.handle_route(True)


def poll_live(server):
    while True:
        time.sleep(3)
        for group in ("projects","examples"):
            for record in (server.workspace/group).glob("*/renders/live.json"):
                try:
                    root = safe_project(server.workspace,group,record.parents[1].name)
                    with MUTATIONS, dwb.locked(root):
                        live_queue.reconcile(root,live_queue.ProjectDrive(root,server.drive_config))
                except (OSError, ValueError, KeyError, TypeError):
                    continue  # Drive may be between writes; retry the same job on the next poll.


def create_server(workspace, port=4197, drive_config=None):
    """Create the production localhost-only HTTP server."""
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.workspace = Path(workspace).resolve()
    server.started_at = time.time()
    server.drive_config = drive_config
    return server


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--workspace", type=Path, default=HERE)
    p.add_argument("--port", type=int, default=4197)
    p.add_argument("--live-drive", default=os.environ.get("DWBKIT_DRIVE"), help="Synced My Drive directory")
    p.add_argument("--open", action="store_true")
    args = p.parse_args()
    server = create_server(args.workspace, args.port, args.live_drive)
    threading.Thread(target=poll_live,args=(server,),daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    print(url,flush=True)
    if args.open:
        import webbrowser
        webbrowser.open(url)
    server.serve_forever()
