"""Bounded, read-only task contracts for AI Film Studio agents.

Agent tasks are data envelopes, not executable tool grants. Every registered
role is read-only; reports must cite scoped project references and can never
mutate a project, enqueue a render, or publish external data.
"""
from copy import deepcopy
import hashlib
import json
import re
from uuid import uuid4

SCHEMA = "dwb.agent-task.v1"
REPORT_SCHEMA = "dwb.agent-report.v1"
ROLES = {
    "continuity_reviewer": {
        "tasks": {"continuity_review"},
        "capabilities": {"story.read", "assets.read", "report.write"},
    },
    "media_qc": {
        "tasks": {"media_qc"},
        "capabilities": {"media.read", "manifest.read", "report.write"},
    },
}
MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_REPORT_BYTES = 2 * 1024 * 1024
MAX_FINDINGS = 500
REF_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _bounded_json(value, limit, label):
    try:
        raw = _canonical(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} ต้องเป็น JSON ที่ถูกต้อง") from exc
    if len(raw) > limit:
        raise ValueError(f"{label} มีขนาดเกินกำหนด")
    return raw


def create_task(*, role, task_type, project_id, base_revision, scope, inputs):
    """Create an immutable task envelope; no agent code or tools are executed."""
    if role not in ROLES or task_type not in ROLES[role]["tasks"]:
        raise ValueError("Agent role หรือ task type ไม่ได้รับอนุญาต")
    if not isinstance(project_id, str) or not REF_ID.fullmatch(project_id):
        raise ValueError("Project ID ไม่ถูกต้อง")
    if not isinstance(base_revision, str) or not re.fullmatch(r"[a-f0-9]{64}", base_revision):
        raise ValueError("Base revision ต้องเป็น SHA-256")
    if not isinstance(scope, list) or not scope or len(scope) > 500:
        raise ValueError("Scope ต้องเป็นรายการอ้างอิง 1–500 รายการ")
    if any(not isinstance(ref, str) or not REF_ID.fullmatch(ref) for ref in scope) or len(set(scope)) != len(scope):
        raise ValueError("Scope มี reference ที่ไม่ถูกต้องหรือซ้ำ")
    raw = _bounded_json(inputs, MAX_INPUT_BYTES, "Task input")
    input_hash = hashlib.sha256(raw).hexdigest()
    return {
        "schema": SCHEMA,
        "task_id": uuid4().hex,
        "role": role,
        "task_type": task_type,
        "project_id": project_id,
        "base_revision": base_revision,
        "scope": list(scope),
        "capabilities": sorted(ROLES[role]["capabilities"]),
        "input_sha256": input_hash,
        "inputs": deepcopy(inputs),
        "status": "pending",
    }


def validate_task(task):
    """Validate a task envelope and reject privilege escalation or input drift."""
    if not isinstance(task, dict) or task.get("schema") != SCHEMA:
        raise ValueError("Agent Task schema ไม่ถูกต้อง")
    allowed = {"schema", "task_id", "role", "task_type", "project_id", "base_revision",
               "scope", "capabilities", "input_sha256", "inputs", "status"}
    if set(task) != allowed:
        raise ValueError("Agent Task มี field ที่ไม่รู้จักหรือขาดหาย")
    if not isinstance(task.get("task_id"), str) or not re.fullmatch(r"[a-f0-9]{32}", task["task_id"]):
        raise ValueError("Task ID ไม่ถูกต้อง")
    if not isinstance(task.get("project_id"), str) or not REF_ID.fullmatch(task["project_id"]):
        raise ValueError("Project ID ไม่ถูกต้อง")
    if not isinstance(task.get("base_revision"), str) or not re.fullmatch(r"[a-f0-9]{64}", task["base_revision"]):
        raise ValueError("Base revision ไม่ถูกต้อง")
    role = task.get("role")
    if role not in ROLES or task.get("task_type") not in ROLES[role]["tasks"]:
        raise ValueError("Agent role/task ไม่ได้รับอนุญาต")
    if task.get("capabilities") != sorted(ROLES[role]["capabilities"]):
        raise ValueError("Agent capabilities เปลี่ยนแปลงหรือเกินสิทธิ์")
    if task.get("status") not in {"pending", "completed", "failed", "cancelled"}:
        raise ValueError("Task status ไม่ถูกต้อง")
    scope = task.get("scope")
    if (not isinstance(scope, list) or not 1 <= len(scope) <= 500
            or any(not isinstance(ref, str) or not REF_ID.fullmatch(ref) for ref in scope)
            or len(set(scope)) != len(scope)):
        raise ValueError("Task scope ไม่ถูกต้อง")
    raw = _bounded_json(task.get("inputs"), MAX_INPUT_BYTES, "Task input")
    if hashlib.sha256(raw).hexdigest() != task.get("input_sha256"):
        raise ValueError("Task input SHA-256 ไม่ตรงกับข้อมูล")
    return True


def validate_report(task, report):
    """Accept findings only; report content cannot request or carry tool actions."""
    validate_task(task)
    if not isinstance(report, dict) or report.get("schema") != REPORT_SCHEMA:
        raise ValueError("Agent Report schema ไม่ถูกต้อง")
    if set(report) != {"schema", "task_id", "input_sha256", "findings"}:
        raise ValueError("Agent Report มี field ที่ไม่รู้จักหรือขาดหาย")
    if report.get("task_id") != task.get("task_id") or report.get("input_sha256") != task.get("input_sha256"):
        raise ValueError("Agent Report ไม่ตรงกับ Task/Revision input")
    findings = report.get("findings")
    if not isinstance(findings, list) or len(findings) > MAX_FINDINGS:
        raise ValueError("Findings ต้องเป็นรายการไม่เกิน 500 รายการ")
    scope = set(task["scope"])
    for item in findings:
        if not isinstance(item, dict):
            raise ValueError("Finding ไม่ถูกต้อง")
        if any(key in item for key in ("action", "tool", "command", "patch", "write", "render")):
            raise ValueError("Agent Report ห้ามมีคำสั่งหรือ side effect")
        if set(item) != {"code", "severity", "message", "evidence_refs"}:
            raise ValueError("Finding มี field ที่ไม่รู้จักหรือขาดหาย")
        if item.get("severity") not in {"info", "warning", "error"}:
            raise ValueError("Finding severity ไม่ถูกต้อง")
        for field in ("code", "message"):
            if not isinstance(item.get(field), str) or not item[field].strip() or len(item[field]) > 2000:
                raise ValueError(f"Finding {field} ไม่ถูกต้อง")
        refs = item.get("evidence_refs")
        if not isinstance(refs, list) or not refs or any(ref not in scope for ref in refs):
            raise ValueError("Evidence reference อยู่นอก Task scope")
    raw = _bounded_json(report, MAX_REPORT_BYTES, "Agent Report")
    return {"report": deepcopy(report), "report_sha256": hashlib.sha256(raw).hexdigest(),
            "requires_human_review": True, "project_mutated": False}
