"""Read-only integrity inspector for legacy and manifest-based DWB projects."""
from datetime import datetime
import json
from pathlib import Path
import uuid

import dwb
import graph


CANONICAL_FILES = ("shots.json", "SCRIPT.md", "review.json")
DERIVED_FILES = ("BOARD.md", "BOARD.html", "h3_inputs.json")
HISTORY_FIELDS = ("number", "time", "author", "action", "plan", "script", "review")


def _timestamp(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None
    except ValueError:
        return False


def _manifest_issues(root):
    path = root / "project.manifest.json"
    if path.is_symlink():
        return False, ["manifest_symlink"]
    if not path.exists():
        return False, ["manifest_missing"]
    try:
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False, ["manifest_invalid_json"]
    issues = []
    if not isinstance(manifest, dict):
        return False, ["manifest_not_object"]
    if type(manifest.get("manifest_version")) is not int or manifest.get("manifest_version") != 1:
        issues.append("manifest_version_unsupported")
    if type(manifest.get("project_schema_version")) is not int or manifest.get("project_schema_version") != 1:
        issues.append("project_schema_version_unsupported")
    try:
        uuid.UUID(manifest.get("project_id", ""))
    except (ValueError, TypeError, AttributeError):
        issues.append("manifest_project_id_invalid")
    if not _timestamp(manifest.get("created_at")):
        issues.append("manifest_created_at_invalid")
    if not _timestamp(manifest.get("updated_at")):
        issues.append("manifest_updated_at_invalid")
    if manifest.get("application") != {"id": "dwb-aistudio-colabkit"}:
        issues.append("manifest_application_invalid")
    storage = manifest.get("storage")
    if not isinstance(storage, dict):
        issues.append("manifest_storage_invalid")
    else:
        expected = {
            "canonical": {
                "plan": "shots.json", "script": "SCRIPT.md", "review": "review.json",
                "history": "history/", "assets": "assets/",
            },
            "derived": {
                "board_markdown": "BOARD.md", "board_html": "BOARD.html",
                "h3_inputs": "h3_inputs.json",
            },
        }
        if storage != expected:
            issues.append("manifest_storage_contract_invalid")
    migration = manifest.get("migration")
    if migration is not None:
        if not isinstance(migration, dict):
            issues.append("manifest_migration_invalid")
        else:
            if not _timestamp(migration.get("migrated_at")):
                issues.append("manifest_migrated_at_invalid")
            if migration.get("source_format") != "legacy-folder-v1":
                issues.append("manifest_source_format_invalid")
            if migration.get("created_at_source") not in ("history-first-event", "migration-time"):
                issues.append("manifest_created_at_source_invalid")
    return not issues, issues


def _plan_assets(plan):
    found = set()
    if not isinstance(plan, dict) or not isinstance(plan.get("shots"), list):
        return found
    for ref in plan.get("library", {}).values() if isinstance(plan.get("library", {}), dict) else []:
        if isinstance(ref, dict) and isinstance(ref.get("image"), str):
            found.add(ref["image"])
    for shot in plan["shots"]:
        if not isinstance(shot, dict):
            continue
        refs = graph.inputs(shot) + (
            shot.get("context", []) if isinstance(shot.get("context", []), list) else []
        )
        for ref in refs:
            if isinstance(ref, dict) and isinstance(ref.get("image"), str):
                found.add(ref["image"])
    return found


def inspect_project(project_root):
    """Inspect a project without writing files, recovering history or mutating assets."""
    candidate = Path(project_root).expanduser()
    issues = []
    if candidate.is_symlink():
        return {
            "ok": False, "safe_for_migration": False,
            "project_root": str(candidate), "issues": [{
                "severity": "error", "code": "project_root_symlink",
                "message": "Project root must not be a symlink",
            }],
        }
    root = candidate.resolve()
    report = {
        "project_root": str(root),
        "ok": False,
        "safe_for_migration": False,
        "manifest": {"present": False, "valid": None},
        "canonical": {"present": [], "missing": []},
        "history": {"count": 0, "numbers": [], "sequence_valid": False, "pending_marker": False},
        "assets": {"count": 0, "referenced": 0, "current_referenced": 0, "history_referenced": 0, "missing": [], "orphaned": [], "hash_mismatch": [], "invalid_names": [], "entries": []},
        "derived_missing": [],
        "archive": {"present": False, "archived": False},
        "issues": issues,
    }

    def add(severity, code, message):
        issues.append({"severity": severity, "code": code, "message": message})

    if not root.is_dir():
        add("error", "project_root_missing", "Project root does not exist or is not a directory")
        return report

    for name in CANONICAL_FILES:
        path = root / name
        if path.is_file() and not path.is_symlink() and path.resolve().parent == root:
            report["canonical"]["present"].append(name)
        else:
            report["canonical"]["missing"].append(name)
            add("error", "canonical_file_missing", f"Required project file missing or unsafe: {name}")

    assets_dir = root / "assets"
    history_dir = root / "history"
    if assets_dir.is_symlink() or not assets_dir.is_dir() or assets_dir.resolve().parent != root:
        add("error", "assets_directory_unsafe", "Assets directory missing, symlinked or outside project root")
    if history_dir.is_symlink() or not history_dir.is_dir() or history_dir.resolve().parent != root:
        add("error", "history_directory_unsafe", "History directory missing, symlinked or outside project root")

    report["history"]["pending_marker"] = (root / ".pending.json").exists()
    if report["history"]["pending_marker"]:
        add("warning", "pending_recovery", "Pending transaction exists; recover before migration or backup")

    plan = script = review = None
    try:
        plan = dwb.read_json(root / "shots.json")
        script = (root / "SCRIPT.md").read_text(encoding="utf-8-sig")
        review = dwb.read_json(root / "review.json")
        if not isinstance(plan, dict) or not isinstance(script, str) or not isinstance(review, dict):
            raise ValueError("shots.json, SCRIPT.md and review.json have invalid top-level types")
        dwb.check(root, plan, script)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        add("error", "canonical_content_invalid", f"Canonical project data failed validation: {exc}")

    history_events = []
    numbers = []
    if history_dir.is_dir() and not history_dir.is_symlink():
        for event_path in sorted(history_dir.glob("[0-9]" * 8 + ".json")):
            if event_path.is_symlink() or event_path.resolve().parent != history_dir.resolve():
                add("error", "history_file_symlink", f"History file is a symlink or escapes history/: {event_path.name}")
                continue
            try:
                event = dwb.read_json(event_path)
            except (OSError, ValueError) as exc:
                add("error", "history_json_invalid", f"Invalid history file {event_path.name}: {exc}")
                continue
            if not isinstance(event, dict):
                add("error", "history_event_not_object", f"History event must be a JSON object: {event_path.name}")
                continue
            number = int(event_path.stem)
            numbers.append(number)
            missing_fields = [field for field in HISTORY_FIELDS if field not in event]
            if missing_fields:
                add("error", "history_fields_missing", f"{event_path.name} missing fields: {', '.join(missing_fields)}")
                continue
            if event.get("number") != number:
                add("error", "history_number_mismatch", f"History number does not match filename: {event_path.name}")
            if (not isinstance(event.get("plan"), dict)
                    or not isinstance(event.get("script"), str)
                    or not isinstance(event.get("review"), dict)):
                add("error", "history_event_types_invalid", f"History event has invalid plan/script/review types: {event_path.name}")
                continue
            if not _timestamp(event.get("time")):
                add("error", "history_time_invalid", f"History timestamp is invalid: {event_path.name}")
            try:
                dwb.check(root, event["plan"], event["script"])
            except (ValueError, KeyError, TypeError) as exc:
                add("error", "history_snapshot_invalid", f"History snapshot {event_path.name} failed validation: {exc}")
            history_events.append(event)

    report["history"]["count"] = len(history_events)
    report["history"]["numbers"] = numbers
    report["history"]["sequence_valid"] = numbers == list(range(1, len(numbers) + 1))
    if numbers and not report["history"]["sequence_valid"]:
        add("error", "history_sequence_gap", "History revision numbers are missing, duplicated or out of order")
    if not history_events:
        add("warning", "history_empty", "No valid history snapshots were found")

    if history_events and isinstance(plan, dict) and isinstance(script, str) and isinstance(review, dict):
        latest = history_events[-1]
        if (latest.get("plan"), latest.get("script"), latest.get("review")) != (plan, script, review):
            add("error", "projection_mismatch", "Current project files differ from the latest history snapshot")
        expected_revision = dwb.revision_of(plan, script)
        if review.get("revision") != expected_revision:
            add("warning", "review_revision_mismatch", "Review revision does not match current plan/script")

    current_referenced = _plan_assets(plan) if isinstance(plan, dict) else set()
    history_referenced = set()
    for event in history_events:
        history_referenced.update(_plan_assets(event.get("plan")))
    referenced = current_referenced | history_referenced
    report["assets"]["referenced"] = len(referenced)
    report["assets"]["current_referenced"] = len(current_referenced)
    report["assets"]["history_referenced"] = len(history_referenced)

    asset_files = set()
    entry_by_path = {}
    if assets_dir.is_dir() and not assets_dir.is_symlink():
        for asset_path in assets_dir.iterdir():
            relative = "assets/" + asset_path.name
            if asset_path.is_symlink():
                add("error", "asset_symlink", f"Asset is a symlink: {asset_path.name}")
                entry_by_path[relative] = {
                    "path": relative, "exists": True, "status": "symlink",
                    "referenced_current": relative in current_referenced,
                    "referenced_history": relative in history_referenced,
                }
                continue
            if not asset_path.is_file():
                continue
            if not dwb.ASSET.fullmatch(relative):
                report["assets"]["invalid_names"].append(relative)
                add("warning", "asset_name_invalid", f"Asset filename is not content-addressed: {relative}")
                entry_by_path[relative] = {
                    "path": relative, "exists": True, "size_bytes": asset_path.stat().st_size,
                    "status": "invalid_name",
                    "referenced_current": relative in current_referenced,
                    "referenced_history": relative in history_referenced,
                }
                continue
            asset_files.add(relative)
            try:
                content_hash = dwb.digest(asset_path.read_bytes())
            except OSError as exc:
                add("error", "asset_unreadable", f"Asset cannot be read: {relative}: {exc}")
                entry_by_path[relative] = {
                    "path": relative, "exists": True, "status": "unreadable",
                    "referenced_current": relative in current_referenced,
                    "referenced_history": relative in history_referenced,
                }
                continue
            mismatch = content_hash != asset_path.stem
            if mismatch:
                report["assets"]["hash_mismatch"].append(relative)
                add("error", "asset_hash_mismatch", f"Asset SHA-256 does not match filename: {relative}")
            entry_by_path[relative] = {
                "path": relative,
                "sha256": content_hash,
                "size_bytes": asset_path.stat().st_size,
                "exists": True,
                "referenced_current": relative in current_referenced,
                "referenced_history": relative in history_referenced,
                "status": "hash_mismatch" if mismatch else ("referenced" if relative in referenced else "orphaned"),
            }

    report["assets"]["count"] = len(asset_files)
    report["assets"]["missing"] = sorted(referenced - asset_files)
    report["assets"]["orphaned"] = sorted(asset_files - referenced)
    for relative in report["assets"]["missing"]:
        entry_by_path[relative] = {
            "path": relative, "exists": False, "status": "missing",
            "referenced_current": relative in current_referenced,
            "referenced_history": relative in history_referenced,
        }
    report["assets"]["entries"] = [entry_by_path[key] for key in sorted(entry_by_path)]
    if report["assets"]["missing"]:
        add("error", "asset_missing", f"{len(report['assets']['missing'])} referenced asset(s) are missing")
    if report["assets"]["orphaned"]:
        add("warning", "asset_orphaned", f"{len(report['assets']['orphaned'])} asset(s) are not referenced by current/history snapshots")

    manifest_valid, manifest_issues = _manifest_issues(root)
    report["manifest"]["present"] = (root / "project.manifest.json").is_file()
    report["manifest"]["valid"] = manifest_valid if report["manifest"]["present"] else None
    if not report["manifest"]["present"]:
        add("warning", "manifest_missing", "Legacy project has no project.manifest.json")
    for code in manifest_issues:
        if code != "manifest_missing":
            add("error", code, "Project manifest failed v1 validation")

    report["derived_missing"] = [name for name in DERIVED_FILES if not (root / name).is_file()]
    archive_path = root / "project.json"
    if archive_path.is_symlink():
        add("error", "archive_state_symlink", "project.json archive metadata must not be a symlink")
    if archive_path.is_file() and not archive_path.is_symlink():
        report["archive"]["present"] = True
        try:
            archive_state = dwb.read_json(archive_path)
            report["archive"]["archived"] = archive_state.get("archived") is True
            if "archived" in archive_state and type(archive_state["archived"]) is not bool:
                add("error", "archive_state_invalid", "project.json archived field must be boolean")
        except (OSError, ValueError, AttributeError):
            add("error", "archive_state_invalid", "project.json is not valid archive metadata")

    report["ok"] = not any(item["severity"] == "error" for item in issues)
    report["safe_for_migration"] = report["ok"] and not report["history"]["pending_marker"]
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    report = inspect_project(args.project)
    print(json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
