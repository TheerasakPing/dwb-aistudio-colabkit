"""Read-only per-asset registry report for a DWB project."""
import json
from pathlib import Path

from project_inspector import inspect_project
import dwb
import graph


def build_asset_registry(project_root):
    report = inspect_project(project_root)
    assets = report["assets"]
    root = Path(project_root).resolve()
    try:
        plan = dwb.read_json(root / "shots.json")
        nodes = graph.library(plan)
        metadata = {}
        for ref in nodes.values():
            if not isinstance(ref, dict) or not isinstance(ref.get("image"), str):
                continue
            metadata.setdefault(ref["image"], {"labels": [], "roles": [], "uses": []})
            item = metadata[ref["image"]]
            if ref.get("label") and ref["label"] not in item["labels"]:
                item["labels"].append(ref["label"])
            if ref.get("role") and ref["role"] not in item["roles"]:
                item["roles"].append(ref["role"])
        for shot in plan.get("shots", []):
            for kind, refs in (("input", graph.inputs(shot)), ("context", shot.get("context", []))):
                for ref in refs:
                    if not isinstance(ref, dict) or not isinstance(ref.get("image"), str):
                        continue
                    item = metadata.setdefault(ref["image"], {"labels": [], "roles": [], "uses": []})
                    use = {"shot_id": shot.get("id", ""), "shot_title": shot.get("title", ""), "kind": kind}
                    if use not in item["uses"]:
                        item["uses"].append(use)
        for entry in assets["entries"]:
            entry.update(metadata.get(entry["path"], {"labels": [], "roles": [], "uses": []}))
            entry["extension"] = Path(entry["path"]).suffix.lower().lstrip(".")
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {
        "project_root": report["project_root"],
        "ok": report["ok"],
        "safe_for_migration": report["safe_for_migration"],
        "summary": {
            "files": assets["count"],
            "referenced": assets["referenced"],
            "referenced_current": assets["current_referenced"],
            "referenced_history": assets["history_referenced"],
            "missing": len(assets["missing"]),
            "orphaned": len(assets["orphaned"]),
            "hash_mismatch": len(assets["hash_mismatch"]),
            "invalid_names": len(assets["invalid_names"]),
        },
        "entries": assets["entries"],
        "issues": [
            issue for issue in report["issues"]
            if issue["code"].startswith("asset_")
        ],
    }


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    result = build_asset_registry(args.project)
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
