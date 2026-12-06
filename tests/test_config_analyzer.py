"""Tests for repository configuration and dependency hygiene analyzer."""

from pathlib import Path

from pyrepo_audit.config_analyzer import analyze_repository_config


def test_detects_unpinned_and_duplicate_requirements(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        "[tool.ruff]\nline-length = 88\n", encoding="utf-8"
    )
    (tmp_path / ".gitignore").write_text(
        ".venv/\n__pycache__/\n.env\n", encoding="utf-8"
    )
    (tmp_path / "requirements.txt").write_text(
        "# comment\nrequests\npytest>=8.0\nrequests==2.31.0\n", encoding="utf-8"
    )

    findings = analyze_repository_config(tmp_path)
    rule_ids = [f.rule_id for f in findings]
    assert "DEP002" in rule_ids
    assert "DEP001" in rule_ids


def test_detects_invalid_pyproject_toml(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[broken\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(
        ".venv/\n__pycache__/\n.env\n", encoding="utf-8"
    )

    findings = analyze_repository_config(tmp_path)
    assert any(f.rule_id == "CFG002" and f.severity == "error" for f in findings)
