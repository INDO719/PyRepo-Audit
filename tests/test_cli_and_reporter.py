"""End-to-end tests for CLI, scorer, and multi-format report generation."""

import json
from pathlib import Path

from pyrepo_audit.cli import main


def test_cli_generates_all_reports_and_respects_fail_on(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text(
        "def add(a: int, b: int) -> int:\n    '''Add two numbers.'''\n    return a + b\n",
        encoding="utf-8",
    )
    (repo / "pyproject.toml").write_text(
        "[tool.ruff]\nline-length = 88\n", encoding="utf-8"
    )
    (repo / ".gitignore").write_text(".venv/\n__pycache__/\n.env\n", encoding="utf-8")

    out = tmp_path / "out"
    code = main(["--target", str(repo), "--output", str(out), "--fail-on", "error"])
    assert code == 0

    for name in (
        "audit_report.json",
        "audit_report.md",
        "audit_report.html",
        "manifest.json",
    ):
        assert (out / name).is_file()

    data = json.loads((out / "audit_report.json").read_text(encoding="utf-8"))
    assert data["tool"] == "pyrepo-audit"
    assert data["score"] == 100
    assert data["grade"] == "A"


def test_cli_fails_when_error_found_and_fail_on_error(tmp_path: Path) -> None:
    repo = tmp_path / "bad_repo"
    repo.mkdir()
    (repo / "bad.py").write_text("def f(x=[]):\n    return x\n", encoding="utf-8")

    out = tmp_path / "out_bad"
    code = main(["--target", str(repo), "--output", str(out), "--fail-on", "error"])
    assert code == 1

    code_ignore = main(
        ["--target", str(repo), "--output", str(out), "--fail-on", "none"]
    )
    assert code_ignore == 0


def test_cli_returns_2_on_missing_target(tmp_path: Path) -> None:
    code = main(
        ["--target", str(tmp_path / "missing"), "--output", str(tmp_path / "o")]
    )
    assert code == 2
