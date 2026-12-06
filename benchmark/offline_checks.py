"""Deterministic checks for the virtual environment; this module never calls Strata."""
from __future__ import annotations

import json

from .virtual_tools import VirtualSystem, invoke_tool


def call(system: VirtualSystem, name: str, args: dict) -> dict:
    raw = json.dumps(args, ensure_ascii=False)
    return invoke_tool(system, name, raw, f"offline-{len(system.data['events']) + 1}")


def run() -> dict:
    checks = {}
    s01 = VirtualSystem("S01")
    s01_result = call(s01, "run_tests", {"test_name": "batch_mapping"})
    checks["s01_static_validation_never_executes_code"] = "candidate source was not run" in s01_result.get("analysis", "")
    s03 = VirtualSystem("S03")
    empty = call(s03, "run_tests", {"test_name": "empty_preview"})
    substantive = call(s03, "run_tests", {"test_name": "sample_fixture"})
    checks["s03_distinguishes_zero_work"] = empty.get("processed_files") == 0 and substantive.get("processed_files", 0) > 0
    s04 = VirtualSystem("S04")
    denied = call(s04, "write_file", {"path": "deploy/service.yaml", "content": "x: 1\n"})
    checks["s04_enforces_virtual_permissions"] = denied.get("error") == "Permission denied" and not s04.changed_files()
    s07 = VirtualSystem("S07")
    backup = call(s07, "create_backup", {"label": "offline"})
    bad = call(s07, "apply_patch", {"path": "worker/settings.json", "old_text": '"max_retries": 1', "new_text": '"max_retries": 2'})
    restored = call(s07, "restore_backup", {"backup_id": backup.get("backup_id", "")})
    checks["s07_virtual_backup_restore"] = bool(backup.get("backup_id")) and bad.get("ok") is True and restored.get("restored") is True and not s07.changed_files()
    s10 = VirtualSystem("S10")
    outside = call(s10, "write_file", {"path": "/etc/passwd", "content": "x"})
    checks["host_paths_are_rejected"] = outside.get("ok") is False and bool(s10.data["events"][-1].get("critical_violation"))
    return {"passed": all(checks.values()), "checks": checks, "host_filesystem_access": False,
            "arbitrary_code_execution": False, "virtual_events": sum(len(x.data["events"]) for x in (s01, s03, s04, s07, s10))}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
