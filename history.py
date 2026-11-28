"""Append-only revisions, shared by the CLI and the board server under the project lock."""
from datetime import datetime, timezone
import json
from pathlib import Path

from board import write_board


def entries(root):
    return sorted((root / "history").glob("[0-9]" * 8 + ".json"))


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def project_files(root, event):
    from dwb import save, encoded, ROLES
    from graph import compiled
    save(root / "h3_inputs.json", encoded(compiled(event["plan"])))
    save(root / "shots.json", encoded(event["plan"]))
    save(root / "SCRIPT.md", event["script"].encode("utf-8"))
    save(root / "review.json", encoded(event["review"]))
    write_board(root, event["plan"], event["script"], event["review"], ROLES, save)


def recover(root):
    marker = root / ".pending.json"
    if marker.exists():
        finish(root, read(marker))


def finish(root, event):
    from dwb import encoded, save
    project_files(root, event)
    path = root / "history" / f"{event['number']:08d}.json"
    path.parent.mkdir(exist_ok=True)
    save(path, encoded(event))
    (root / ".pending.json").unlink(missing_ok=True)


def commit(root, plan, script, review, author, action):
    from dwb import check, save, encoded
    check(root, plan, script)
    paths = entries(root)
    previous = read(paths[-1]) if paths else {}
    if (plan, script, review) == tuple(previous.get(k) for k in ("plan", "script", "review")):
        return previous
    event = dict(number=previous.get("number", 0)+1, time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 author=author, action=action, plan=plan, script=script, review=review)
    save(root / ".pending.json", encoded(event))
    finish(root, event)
    return event


def current(root):
    from dwb import revision_of
    recover(root)
    plan = read(root / "shots.json")
    # Decode bytes directly: text-mode universal-newline conversion would
    # silently turn Fountain CRLF/CR line endings into LF on every load.
    script = (root / "SCRIPT.md").read_bytes().decode("utf-8")
    rev = revision_of(plan, script)
    review = read(root / "review.json") if (root / "review.json").exists() else {}
    if review.get("revision") != rev:
        review = dict(revision=rev, status="pending", note="")
    return commit(root, plan, script, review, "file", "นำเข้ากระดาน" if not entries(root) else "แก้ไขไฟล์โปรเจกต์")
