"""Read-only per-asset registry report for a DWB project."""
import json
from pathlib import Path

from project_inspector import inspect_project


def build_asset_registry(project_root):
    report = inspect_project(project_root)
    assets = report["assets"]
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
