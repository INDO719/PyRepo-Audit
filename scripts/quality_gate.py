"""Runs all independent Quality CI checks with clear diagnostic output."""

import json
import os
import subprocess
import sys
from pathlib import Path

_ENV = {**os.environ, "PYTHONPATH": "src"}

CHECKS = [
    ("ruff-lint", [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"]),
    (
        "ruff-format",
        [sys.executable, "-m", "ruff", "format", "--check", "src", "tests", "scripts"],
    ),
    ("mypy-types", [sys.executable, "-m", "mypy", "-p", "pyrepo_audit"]),
    ("pytest-suite", [sys.executable, "-m", "pytest", "-v"]),
    (
        "self-audit",
        [
            sys.executable,
            "-m",
            "pyrepo_audit",
            "--target",
            ".",
            "--exclude",
            "data/sample_projects",
            "--output",
            "reports/self-audit",
            "--fail-on",
            "error",
        ],
    ),
    ("repo-hygiene", [sys.executable, "scripts/repo_hygiene.py"]),
    ("ai-declaration", [sys.executable, "scripts/check_ai_declaration.py"]),
]


def main() -> int:
    results = []
    for title, command in CHECKS:
        print(f"\n[QUALITY] Check: {title}", flush=True)
        print(f"[QUALITY] Command: {' '.join(command)}", flush=True)
        completed = subprocess.run(command, env=_ENV, check=False)
        status = "PASS" if completed.returncode == 0 else "FAIL"
        results.append(
            {"check": title, "status": status, "exit_code": completed.returncode}
        )
        print(
            f"[QUALITY] Result ({title}): {status} (exit_code={completed.returncode})",
            flush=True,
        )

    failed = [item["check"] for item in results if item["exit_code"] != 0]
    report = {"status": "FAIL" if failed else "PASS", "checks": results}
    output = Path("reports/quality.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"\n[QUALITY] SUMMARY: {report['status']} | failed={failed}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
