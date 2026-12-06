"""Tests for AST complexity and anti-pattern detection."""

from pathlib import Path

from pyrepo_audit.ast_analyzer import analyze_python_file, discover_python_files


def test_detects_mutable_default_and_bare_except(tmp_path: Path) -> None:
    target = tmp_path / "bad.py"
    target.write_text(
        "def f(items=[]):\n"
        "    try:\n"
        "        return items\n"
        "    except:\n"
        "        return []\n",
        encoding="utf-8",
    )

    metrics, findings = analyze_python_file(target, tmp_path)
    assert metrics is not None
    assert metrics.functions_count == 1
    rule_ids = {f.rule_id for f in findings}
    assert "AST004" in rule_ids
    assert "AST005" in rule_ids


def test_complexity_threshold_warning(tmp_path: Path) -> None:
    target = tmp_path / "complex.py"
    target.write_text(
        "def branchy(x):\n"
        "    if x == 1:\n"
        "        return 1\n"
        "    elif x == 2:\n"
        "        return 2\n"
        "    elif x == 3:\n"
        "        return 3\n"
        "    return 0\n",
        encoding="utf-8",
    )

    metrics, findings = analyze_python_file(target, tmp_path, max_complexity=2)
    assert metrics is not None
    assert metrics.max_complexity == 4
    assert any(f.rule_id == "AST001" and f.severity == "warning" for f in findings)


def test_handles_syntax_error_gracefully(tmp_path: Path) -> None:
    target = tmp_path / "broken.py"
    target.write_text("def broken(:\n    pass\n", encoding="utf-8")

    metrics, findings = analyze_python_file(target, tmp_path)
    assert metrics is None
    assert len(findings) == 1
    assert findings[0].rule_id == "AST000"
    assert findings[0].severity == "error"


def test_discover_skips_ignored_dirs(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "ok.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "ignored.py").write_text("x = 2\n", encoding="utf-8")

    found = discover_python_files(tmp_path)
    assert [p.name for p in found] == ["ok.py"]
