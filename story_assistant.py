"""Human-approved Story Assistant proposals with revision pinning and audit events.

This module deliberately does not call a model or mutate a project on proposal
creation. AI-generated JSON can be imported as a proposal, reviewed as a diff,
and only applied after an explicit approval action.
"""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from uuid import uuid4

import dwb
import history
import story as story_model

PROPOSAL_ID = re.compile(r"^[a-f0-9]{32}$")
TARGETS = {
    "script",
    "story.logline", "story.synopsis", "story.genre", "story.target_audience",
    "story.premise", "story.central_conflict", "story.stakes", "story.themes",
    "story.acts", "story.beats", "story.characters", "story.locations",
    "story.props", "story.wardrobe", "story.scenes",
}
MAX_PATCHES = 12
MAX_PROPOSAL_BYTES = 2 * 1024 * 1024


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _root(root, create=False):
    root = Path(root).resolve()
    folder = root / "proposals"
    if folder.is_symlink() or (folder.exists() and (not folder.is_dir() or folder.resolve().parent != root)):
        raise ValueError("โฟลเดอร์ข้อเสนอไม่ปลอดภัย")
    if create:
        folder.mkdir(exist_ok=True)
    return folder


def _folder(root, proposal_id, create=False):
    if not isinstance(proposal_id, str) or not PROPOSAL_ID.fullmatch(proposal_id):
        raise ValueError("รหัสข้อเสนอไม่ถูกต้อง")
    base = _root(root, create=create)
    folder = base / proposal_id
    if folder.is_symlink() or (folder.exists() and (not folder.is_dir() or folder.resolve().parent != base)):
        raise ValueError("ตำแหน่งข้อเสนอไม่ปลอดภัย")
    if create:
        folder.mkdir(exist_ok=True)
    return folder


def _read(root, proposal_id):
    folder = _folder(root, proposal_id)
    path = folder / "proposal.json"
    if path.is_symlink() or not path.is_file() or path.resolve().parent != folder:
        raise FileNotFoundError("ไม่พบข้อเสนอ")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("id") != proposal_id:
        raise ValueError("ข้อมูลข้อเสนอไม่ถูกต้อง")
    return record


def _write(root, record):
    folder = _folder(root, record["id"], create=True)
    path = folder / "proposal.json"
    if path.is_symlink():
        raise ValueError("ไฟล์ข้อเสนอไม่ปลอดภัย")
    dwb.save(path, dwb.encoded(record))


def _audit(root, proposal_id, action, actor, details):
    folder = _folder(root, proposal_id, create=True)
    events = folder / "events"
    if events.is_symlink() or (events.exists() and (not events.is_dir() or events.resolve().parent != folder)):
        raise ValueError("โฟลเดอร์ Audit Trail ไม่ปลอดภัย")
    events.mkdir(exist_ok=True)
    paths = sorted(events.glob("[0-9]" * 6 + ".json"))
    number = int(paths[-1].stem) + 1 if paths else 1
    path = events / f"{number:06d}.json"
    event = {"number": number, "time": _now(), "action": action,
             "actor": actor, "details": deepcopy(details)}
    # Exclusive creation makes audit records append-only.
    with path.open("xb") as stream:
        stream.write(dwb.encoded(event))
        stream.flush()
    return event


def _events(root, proposal_id):
    folder = _folder(root, proposal_id)
    events = folder / "events"
    if not events.exists():
        return []
    if events.is_symlink() or not events.is_dir() or events.resolve().parent != folder:
        raise ValueError("โฟลเดอร์ Audit Trail ไม่ปลอดภัย")
    result = []
    for path in sorted(events.glob("[0-9]" * 6 + ".json")):
        if path.is_symlink() or path.resolve().parent != events:
            raise ValueError("ไฟล์ Audit Trail ไม่ปลอดภัย")
        result.append(json.loads(path.read_text(encoding="utf-8")))
    return result


def _value(plan, script, target):
    if target == "script":
        return script
    field = target.split(".", 1)[1]
    story = plan.get("story", {})
    if field in {"logline", "synopsis", "genre", "target_audience", "premise", "central_conflict", "stakes"}:
        return story.get(field, "")
    return deepcopy(story.get(field, []))


def _apply(plan, script, target, value):
    if target not in TARGETS:
        raise ValueError("ฟิลด์ที่เสนอไม่ได้รับอนุญาต: " + str(target))
    if target == "script":
        if not isinstance(value, str) or len(value) > 1_000_000:
            raise ValueError("บทที่เสนอไม่ถูกต้องหรือมีขนาดเกินกำหนด")
        return plan, value
    story = story_model.ensure(plan)
    field = target.split(".", 1)[1]
    story[field] = deepcopy(value)
    return plan, script


def create(root, current, body):
    if body.get("version") != current["number"]:
        raise FileExistsError("โปรเจกต์มี Revision ใหม่ กรุณาโหลดก่อนสร้างข้อเสนอ")
    title, rationale = body.get("title"), body.get("rationale")
    dwb.required_text(title, "ชื่อข้อเสนอ")
    dwb.required_text(rationale, "เหตุผลและเป้าหมาย")
    if len(title.strip()) > 160 or len(rationale) > 4000:
        raise ValueError("ชื่อหรือเหตุผลของข้อเสนอมีขนาดเกินกำหนด")
    patches = body.get("patches")
    if not isinstance(patches, list) or not 1 <= len(patches) <= MAX_PATCHES:
        raise ValueError(f"ข้อเสนอหนึ่งรายการต้องมี 1–{MAX_PATCHES} patches")
    try:
        if len(json.dumps(patches, ensure_ascii=False, allow_nan=False).encode("utf-8")) > MAX_PROPOSAL_BYTES:
            raise ValueError("ข้อเสนอมีขนาดเกิน 2 MiB")
    except (TypeError, ValueError) as exc:
        if isinstance(exc, ValueError) and "ขนาดเกิน" in str(exc):
            raise
        raise ValueError("Patch ต้องเป็น JSON ที่ถูกต้อง") from exc

    plan, script = deepcopy(current["plan"]), current["script"]
    prepared, seen = [], set()
    for patch in patches:
        if not isinstance(patch, dict):
            raise ValueError("รูปแบบ Patch ไม่ถูกต้อง")
        target = patch.get("target")
        if target not in TARGETS or target in seen:
            raise ValueError("Target ไม่ถูกต้องหรือซ้ำกัน: " + str(target))
        seen.add(target)
        before = _value(plan, script, target)
        after = patch.get("value")
        plan, script = _apply(plan, script, target, after)
        prepared.append({"target": target, "before": before, "after": deepcopy(after)})

    # Validate the entire proposed state without writing to canonical files.
    dwb.check(root, plan, script)
    source = body.get("source", "external-ai")
    if source not in {"external-ai", "manual", "coding-agent"}:
        raise ValueError("แหล่งที่มาของข้อเสนอไม่ถูกต้อง")
    record = {
        "schema_version": 1,
        "id": uuid4().hex,
        "title": title.strip(),
        "rationale": rationale.strip(),
        "source": source,
        "status": "pending",
        "created_at": _now(),
        "base_revision": current["review"]["revision"],
        "base_revision_number": current["number"],
        "patches": prepared,
    }
    payload = dwb.encoded(record)
    if len(payload) > MAX_PROPOSAL_BYTES:
        raise ValueError("ข้อเสนอมีขนาดเกิน 2 MiB")
    _write(root, record)
    _audit(root, record["id"], "created", "user", {
        "base_revision": record["base_revision"], "patch_count": len(prepared),
        "source": source,
    })
    return record


def _reconcile(root, record):
    """Recover the small crash window between project commit and proposal status write."""
    events = _events(root, record["id"])
    actions = {item.get("action") for item in events}
    if not any(action in actions for action in ("created", "created_recovered")):
        _audit(root, record["id"], "created_recovered", "system", {
            "base_revision": record.get("base_revision"),
        })
        events = _events(root, record["id"])
        actions = {item.get("action") for item in events}
    if record.get("status") == "pending":
        action = "อนุมัติ Story Assistant " + record["id"]
        for path in history.entries(root):
            committed = history.read(path)
            if committed.get("action") == action:
                record["status"] = "approved"
                record["approved_revision"] = committed["review"]["revision"]
                record["approved_revision_number"] = committed["number"]
                record["approved_at"] = committed.get("time", _now())
                _write(root, record)
                break
    if record.get("status") == "approved" and not ("approved" in actions or "approved_recovered" in actions):
        _audit(root, record["id"], "approved_recovered", "system", {
            "revision": record.get("approved_revision"),
            "revision_number": record.get("approved_revision_number"),
        })
    if record.get("status") == "rejected" and not ("rejected" in actions or "rejected_recovered" in actions):
        _audit(root, record["id"], "rejected_recovered", "system", {
            "reason": record.get("rejection_reason", ""),
        })
    return record


def list_proposals(root):
    base = _root(root)
    if not base.exists():
        return []
    records = []
    for folder in base.iterdir():
        if not PROPOSAL_ID.fullmatch(folder.name):
            continue
        if folder.is_symlink() or not folder.is_dir() or folder.resolve().parent != base:
            raise ValueError("พบโฟลเดอร์ข้อเสนอที่ไม่ปลอดภัย")
        records.append(_reconcile(root, _read(root, folder.name)))
    return sorted(records, key=lambda item: (item.get("created_at", ""), item["id"]), reverse=True)


def detail(root, proposal_id):
    record = _reconcile(root, _read(root, proposal_id))
    return {"proposal": record, "audit": _events(root, proposal_id)}


def approve(root, current, proposal_id, version):
    if version != current["number"]:
        raise FileExistsError("โปรเจกต์มี Revision ใหม่ กรุณาตรวจข้อเสนออีกครั้ง")
    record = _read(root, proposal_id)
    if record.get("status") != "pending":
        raise ValueError("ข้อเสนอนี้ถูกดำเนินการไปแล้ว")
    if (record.get("base_revision") != current["review"].get("revision")
            or record.get("base_revision_number") != current["number"]):
        raise FileExistsError("ข้อเสนอนี้อ้างอิง Revision เก่า ต้องสร้างข้อเสนอใหม่จากข้อมูลล่าสุด")
    plan, script = deepcopy(current["plan"]), current["script"]
    for patch in record["patches"]:
        if _value(plan, script, patch["target"]) != patch["before"]:
            raise FileExistsError("ข้อมูลต้นฉบับเปลี่ยนไปจากตอนสร้างข้อเสนอ")
        plan, script = _apply(plan, script, patch["target"], patch["after"])
    dwb.check(root, plan, script)
    revision = dwb.revision_of(plan, script)
    review = {"revision": revision, "status": "pending", "note": ""}
    action = "อนุมัติ Story Assistant " + proposal_id
    committed = history.commit(root, plan, script, review, "agent", action)
    record["status"] = "approved"
    record["approved_revision"] = committed["review"]["revision"]
    record["approved_revision_number"] = committed["number"]
    record["approved_at"] = _now()
    _write(root, record)
    _audit(root, proposal_id, "approved", "user", {
        "revision": committed["review"]["revision"],
        "revision_number": committed["number"],
    })
    return {"proposal": record, "event": committed}


def reject(root, proposal_id, reason):
    dwb.required_text(reason, "เหตุผลที่ปฏิเสธ")
    if len(reason) > 2000:
        raise ValueError("เหตุผลที่ปฏิเสธยาวเกินกำหนด")
    record = _read(root, proposal_id)
    if record.get("status") != "pending":
        raise ValueError("ข้อเสนอนี้ถูกดำเนินการไปแล้ว")
    record["status"] = "rejected"
    record["rejected_at"] = _now()
    record["rejection_reason"] = reason.strip()
    _write(root, record)
    _audit(root, proposal_id, "rejected", "user", {"reason": reason.strip()})
    return record
