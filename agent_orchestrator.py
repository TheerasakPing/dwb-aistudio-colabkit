"""Persistent, bounded AI Film Studio agent orchestration.

Agents are deterministic local reviewers in this release. They receive immutable,
revision-pinned snapshots and can only emit findings. No provider calls, writes to
film content, render scheduling, or external side effects are exposed here.
"""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

import agent_contract
import continuity

DB_DIR = ".agents"
DB_NAME = "tasks.sqlite3"
MAX_TASKS = 2000


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _db(root):
    folder = Path(root) / DB_DIR
    if folder.is_symlink():
        raise ValueError("Agent store directory must not be a symlink")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / DB_NAME
    if path.is_symlink():
        raise ValueError("Agent store database must not be a symlink")
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.executescript("""
      CREATE TABLE IF NOT EXISTS tasks (
        task_id TEXT PRIMARY KEY, project_id TEXT NOT NULL, role TEXT NOT NULL,
        task_type TEXT NOT NULL, base_revision TEXT NOT NULL, envelope TEXT NOT NULL,
        status TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
        report TEXT, report_sha256 TEXT, reviewed_at INTEGER, review_note TEXT
      );
      CREATE INDEX IF NOT EXISTS tasks_created ON tasks(created_at DESC);
      CREATE TABLE IF NOT EXISTS audit (
        seq INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT NOT NULL,
        previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL, created_at INTEGER NOT NULL
      );
    """)
    return conn


def _audit(conn, event):
    previous = conn.execute("SELECT event_hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
    previous_hash = previous[0] if previous else "0" * 64
    record = {"event": event, "previous_hash": previous_hash}
    digest = hashlib.sha256(_json(record).encode()).hexdigest()
    conn.execute("INSERT INTO audit(event,previous_hash,event_hash,created_at) VALUES(?,?,?,?)",
                 (_json(event), previous_hash, digest, int(time.time())))
    return digest


def revision_hash(plan, script, review):
    return hashlib.sha256(_json({"plan": plan, "script": script,
                                 "review_revision": review.get("revision")}).encode()).hexdigest()


def _task_record(row):
    value = dict(row)
    value["task"] = json.loads(value.pop("envelope"))
    value["report"] = json.loads(value["report"]) if value.get("report") else None
    return value


def create_task(root, project_id, current, role):
    if role == "continuity_reviewer":
        task_type = "continuity_review"
        inputs = {"plan": current["plan"]}
        scope = [f"shots[{i}]" for i in range(len(current["plan"].get("shots", [])))]
        scope += [f"story.scenes[{i}]" for i, _ in enumerate(current["plan"].get("story", {}).get("scenes", []))]
        scope += [f"story.props[{i}]" for i, _ in enumerate(current["plan"].get("story", {}).get("props", []))]
        if not scope:
            scope = ["project.story"]
    elif role == "media_qc":
        task_type = "media_qc"
        manifests = []
        base = Path(root) / "renders" / "manifests"
        if base.is_symlink():
            raise ValueError("Generation manifest directory is unsafe")
        if base.is_dir():
            for path in sorted(base.glob("*.json")):
                if path.is_symlink() or path.resolve().parent != base.resolve():
                    continue
                try:
                    manifest = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                manifests.append(manifest)
        inputs = {"manifests": manifests}
        scope = [m.get("generation_id") for m in manifests if isinstance(m.get("generation_id"), str)]
        if not scope:
            scope = ["project.media"]
    else:
        raise ValueError("Agent role is not enabled")
    task = agent_contract.create_task(role=role, task_type=task_type,
        project_id=project_id.replace("/", "-"),
        base_revision=revision_hash(current["plan"], current["script"], current["review"]),
        scope=scope, inputs=inputs)
    now = int(time.time())
    conn = _db(root)
    try:
        count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count >= MAX_TASKS:
            raise ValueError("Agent task history limit reached; archive the project before creating more")
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO tasks(task_id,project_id,role,task_type,base_revision,envelope,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
                     (task["task_id"], project_id, role, task_type, task["base_revision"], _json(task), "pending", now, now))
        _audit(conn, {"type": "task.created", "task_id": task["task_id"], "role": role,
                      "base_revision": task["base_revision"], "input_sha256": task["input_sha256"]})
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return get_task(root, task["task_id"])


def _run_continuity(task):
    result = continuity.analyze(task["inputs"]["plan"])
    scope = set(task["scope"])
    findings = []
    for item in result["findings"]:
        refs = [ref for ref in item.get("source_paths", []) if ref in scope]
        if not refs:
            # Keep evidence constrained to the snapshot's explicit scope.
            refs = [task["scope"][0]]
        findings.append({"code": item["code"], "severity": item["severity"],
                         "message": item["message"], "evidence_refs": refs})
    return findings


def _run_media(task, root):
    findings = []
    render_root = (Path(root) / "renders").resolve()
    for manifest in task["inputs"]["manifests"]:
        generation = manifest.get("generation_id")
        output = manifest.get("output", {})
        rel = output.get("path")
        code = None
        message = ""
        try:
            parts = Path(rel).parts if isinstance(rel, str) else ()
            if (not isinstance(generation, str) or not rel or Path(rel).is_absolute()
                    or ".." in parts or not parts or parts[0] != "renders"):
                raise ValueError("unsafe output path")
            path = render_root.joinpath(*parts[1:])
            cursor = render_root
            for part in parts[1:]:
                cursor = cursor / part
                if cursor.is_symlink():
                    raise ValueError("media path contains symlink")
            if not path.is_file() or not path.resolve().is_relative_to(render_root):
                raise ValueError("media file missing or outside renders directory")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != output.get("sha256"):
                code, message = "media_sha256_mismatch", "ไฟล์สื่อไม่ตรงกับ SHA-256 ใน Generation Manifest"
            elif path.stat().st_size != output.get("bytes"):
                code, message = "media_size_mismatch", "ขนาดไฟล์สื่อไม่ตรงกับ Generation Manifest"
        except (OSError, ValueError, TypeError):
            code, message = "media_file_unavailable", "ไม่พบไฟล์สื่อที่ปลอดภัยตาม Generation Manifest"
        if code:
            findings.append({"code": code, "severity": "error", "message": message,
                             "evidence_refs": [generation if generation in task["scope"] else task["scope"][0]]})
    return findings


def run_task(root, task_id, current):
    conn = _db(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Agent task not found")
        record = _task_record(row)
        task = record["task"]
        agent_contract.validate_task(task)
        if row["status"] != "pending":
            raise ValueError("Only pending tasks can be executed")
        latest = revision_hash(current["plan"], current["script"], current["review"])
        if latest != task["base_revision"]:
            conn.execute("UPDATE tasks SET status='stale',updated_at=? WHERE task_id=?", (int(time.time()), task_id))
            _audit(conn, {"type": "task.stale", "task_id": task_id, "current_revision": latest})
            conn.commit()
            raise ValueError("Project revision changed; create a new task against the latest revision")
        conn.execute("UPDATE tasks SET status='running',updated_at=? WHERE task_id=?", (int(time.time()), task_id))
        _audit(conn, {"type": "task.started", "task_id": task_id})
        conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        conn.close()
        raise
    conn.close()
    try:
        findings = (_run_continuity(task) if task["role"] == "continuity_reviewer"
                    else _run_media(task, root))
        report = {"schema": agent_contract.REPORT_SCHEMA, "task_id": task_id,
                  "input_sha256": task["input_sha256"], "findings": findings}
        accepted = agent_contract.validate_report(task, report)
        status = "completed"
        error = None
    except Exception as exc:
        accepted, status, error = None, "failed", str(exc)
    conn = _db(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if accepted:
            conn.execute("UPDATE tasks SET status=?,report=?,report_sha256=?,updated_at=? WHERE task_id=? AND status='running'",
                         (status, _json(accepted["report"]), accepted["report_sha256"], int(time.time()), task_id))
            _audit(conn, {"type": "task.completed", "task_id": task_id,
                          "report_sha256": accepted["report_sha256"], "findings": len(findings),
                          "requires_human_review": True})
        else:
            conn.execute("UPDATE tasks SET status='failed',updated_at=? WHERE task_id=? AND status='running'",
                         (int(time.time()), task_id))
            _audit(conn, {"type": "task.failed", "task_id": task_id, "error": error[:500]})
        conn.commit()
    finally:
        conn.close()
    if not accepted:
        raise RuntimeError("Agent task failed: " + error)
    return get_task(root, task_id)


def cancel_task(root, task_id):
    conn = _db(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT status FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Agent task not found")
        if row["status"] != "pending":
            raise ValueError("Only pending tasks can be cancelled")
        conn.execute("UPDATE tasks SET status='cancelled',updated_at=? WHERE task_id=?", (int(time.time()), task_id))
        _audit(conn, {"type": "task.cancelled", "task_id": task_id})
        conn.commit()
    finally:
        conn.close()
    return get_task(root, task_id)


def review_report(root, task_id, note=""):
    if not isinstance(note, str) or len(note) > 2000:
        raise ValueError("Review note is invalid")
    conn = _db(root)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT status,report_sha256 FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Agent task not found")
        if row["status"] != "completed":
            raise ValueError("Only completed reports can be reviewed")
        now = int(time.time())
        conn.execute("UPDATE tasks SET reviewed_at=?,review_note=?,updated_at=? WHERE task_id=?",
                     (now, note, now, task_id))
        _audit(conn, {"type": "report.human_reviewed", "task_id": task_id,
                      "report_sha256": row["report_sha256"], "note": note})
        conn.commit()
    finally:
        conn.close()
    return get_task(root, task_id)


def get_task(root, task_id):
    conn = _db(root)
    try:
        row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Agent task not found")
        return _task_record(row)
    finally:
        conn.close()


def list_tasks(root, limit=100):
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("Task list limit must be between 1 and 200")
    conn = _db(root)
    try:
        return [_task_record(row) for row in conn.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,))]
    finally:
        conn.close()


def audit_log(root, limit=200):
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("Audit limit must be between 1 and 500")
    conn = _db(root)
    try:
        rows = list(conn.execute("SELECT * FROM audit ORDER BY seq DESC LIMIT ?", (limit,)))
        result = []
        previous_hash = None
        previous_seq = None
        for row in reversed(rows):
            event = json.loads(row["event"])
            expected = hashlib.sha256(_json({"event": event, "previous_hash": row["previous_hash"]}).encode()).hexdigest()
            linked = (previous_hash is None or
                      (row["previous_hash"] == previous_hash and row["seq"] == previous_seq + 1))
            valid = expected == row["event_hash"] and linked
            result.append({"seq": row["seq"], "event": event, "previous_hash": row["previous_hash"],
                           "event_hash": row["event_hash"], "valid": valid,
                           "created_at": row["created_at"]})
            previous_hash, previous_seq = row["event_hash"], row["seq"]
        return result
    finally:
        conn.close()
