#!/usr/bin/env python3
"""Run the packaged or repo test scopes and record actual timings.

Scopes:
  packaged_without_prepare  pytest -m "not requires_prepared_data"
  full_after_prepare        pytest  (only if NQ gz + tokenizer are present)

Does not weaken assertions. The first scope is what a course zip can run
after copying results -> reports and bundling presentation/evidence under ROOT.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHANGHAI = timezone(timedelta(hours=8))


def has_prepared_data() -> bool:
    raw = ROOT / "data/raw"
    tok = ROOT / "data/tokenizer/tokenizer.json"
    if not tok.is_file():
        return False
    needed = [
        "nq-open-20_total_documents_gold_at_0.jsonl.gz",
        "nq-open-20_total_documents_gold_at_4.jsonl.gz",
        "nq-open-20_total_documents_gold_at_9.jsonl.gz",
        "nq-open-20_total_documents_gold_at_14.jsonl.gz",
        "nq-open-20_total_documents_gold_at_19.jsonl.gz",
    ]
    return all((raw / name).is_file() for name in needed)


def ensure_reports(root: Path) -> str | None:
    """Course zip may keep results/ at the official root and reports/ under code/.

    If reports/ is missing, copy ../results (or leave a message). Does not skip tests.
    """
    reports = root / "reports"
    if any(reports.glob("*")):
        return None
    sibling = root.parent / "results"
    if sibling.is_dir() and any(sibling.glob("*")):
        import shutil
        shutil.copytree(sibling, reports, dirs_exist_ok=True)
        return f"copied {sibling} -> {reports}"
    return "reports/ missing and no sibling results/ to copy; tests that read reports will fail"


def run_pytest(args, cwd):
    started = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args],
        cwd=cwd,
        text=True,
        capture_output=True,
    )
    return {
        "argv": args,
        "exit_code": proc.returncode,
        "wall_seconds": time.perf_counter() - started,
        "stdout_tail": "\n".join(proc.stdout.splitlines()[-30:]),
        "stderr_tail": "\n".join(proc.stderr.splitlines()[-20:]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    out = args.out or (ROOT / "reports/cpu-audit-20261122/verify-submission.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    prepared = has_prepared_data()
    result = {
        "recorded_at": datetime.now(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S %Z"),
        "root": str(ROOT),
        "python": sys.version,
        "platform": platform.platform(),
        "prepared_data_present": prepared,
        "scopes": {},
    }
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    os.environ.update(env)
    result["reports_setup"] = ensure_reports(ROOT)
    result["scopes"]["packaged_without_prepare"] = run_pytest(
        ["-m", "not requires_prepared_data", "--tb=line"], ROOT
    )
    if prepared:
        result["scopes"]["full_after_prepare"] = run_pytest(["--tb=line"], ROOT)
    else:
        result["scopes"]["full_after_prepare"] = {
            "skipped": True,
            "reason": "NQ gz or tokenizer.json not present under data/; run python -m reproduction prepare first.",
        }
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "prepared_data_present": prepared,
        "packaged_exit": result["scopes"]["packaged_without_prepare"]["exit_code"],
        "packaged_seconds": result["scopes"]["packaged_without_prepare"]["wall_seconds"],
        "full": result["scopes"]["full_after_prepare"].get("exit_code", "skipped"),
    }, indent=2))
    return result["scopes"]["packaged_without_prepare"]["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
