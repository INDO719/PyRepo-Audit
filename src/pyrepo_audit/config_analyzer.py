"""Repository configuration and dependency hygiene analyzer."""

import re
import tomllib
from pathlib import Path

from pyrepo_audit.models import Finding

_REQ_NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
_PIN_SPEC_RE = re.compile(r"(==|>=|<=|~=|!=|<|>)")
_RECOMMENDED_GITIGNORE = (".venv", "__pycache__", ".env")


def _analyze_pyproject(root: Path) -> list[Finding]:
    """Validate pyproject.toml syntax and core tool/project sections."""
    pyproject = root / "pyproject.toml"
    if not pyproject.is_file():
        return [
            Finding(
                rule_id="CFG001",
                severity="info",
                file="pyproject.toml",
                line=1,
                message="Missing pyproject.toml configuration file.",
                suggestion="Add pyproject.toml to centralize tool and project metadata.",
            )
        ]

    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [
            Finding(
                rule_id="CFG002",
                severity="error",
                file="pyproject.toml",
                line=1,
                message=f"Invalid pyproject.toml: {exc}",
                suggestion="Fix TOML syntax errors in pyproject.toml.",
            )
        ]

    findings: list[Finding] = []
    tool_section = data.get("tool", {})
    if not isinstance(tool_section, dict) or not (
        "ruff" in tool_section or "pytest" in tool_section
    ):
        findings.append(
            Finding(
                rule_id="CFG003",
                severity="info",
                file="pyproject.toml",
                line=1,
                message="No [tool.ruff] or [tool.pytest.ini_options] section found.",
                suggestion="Configure linter and test runner settings in pyproject.toml.",
            )
        )
    return findings


def _analyze_requirements(req_path: Path, root: Path) -> list[Finding]:
    """Check requirements file for unpinned or duplicate dependencies."""
    rel_path = req_path.relative_to(root).as_posix()
    findings: list[Finding] = []
    seen: dict[str, int] = {}

    try:
        lines = req_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return [
            Finding(
                rule_id="DEP000",
                severity="error",
                file=rel_path,
                line=1,
                message=f"Cannot read requirements file: {exc}",
                suggestion="Ensure the requirements file is UTF-8 encoded.",
            )
        ]

    for idx, raw_line in enumerate(lines, start=1):
        line = raw_line.split("#", 1)[0].strip()
        if not line or line.startswith(("-", "git+", "http://", "https://")):
            continue

        match = _REQ_NAME_RE.match(line)
        if not match:
            continue
        pkg = match.group(1).lower().replace("_", "-")

        if pkg in seen:
            findings.append(
                Finding(
                    rule_id="DEP001",
                    severity="warning",
                    file=rel_path,
                    line=idx,
                    message=(
                        f"Duplicate dependency '{pkg}' "
                        f"(previously declared on line {seen[pkg]})."
                    ),
                    suggestion="Keep a single version constraint per package.",
                )
            )
        else:
            seen[pkg] = idx

        if not _PIN_SPEC_RE.search(line):
            findings.append(
                Finding(
                    rule_id="DEP002",
                    severity="warning",
                    file=rel_path,
                    line=idx,
                    message=f"Unpinned dependency '{pkg}' has no version constraint.",
                    suggestion=f"Pin a version range for '{pkg}' (e.g. {pkg}>=1.0,<2).",
                )
            )
    return findings


def _analyze_gitignore(root: Path) -> list[Finding]:
    """Check .gitignore for common Python secret and cache exclusions."""
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        return [
            Finding(
                rule_id="CFG004",
                severity="warning",
                file=".gitignore",
                line=1,
                message="Missing .gitignore file.",
                suggestion="Add .gitignore to exclude .venv, __pycache__, and .env.",
            )
        ]

    content = gitignore.read_text(encoding="utf-8", errors="replace")
    missing = [entry for entry in _RECOMMENDED_GITIGNORE if entry not in content]
    if not missing:
        return []
    return [
        Finding(
            rule_id="CFG005",
            severity="info",
            file=".gitignore",
            line=1,
            message=f".gitignore is missing recommended entries: {', '.join(missing)}.",
            suggestion="Add missing cache/environment patterns to .gitignore.",
        )
    ]


def analyze_repository_config(root: Path) -> list[Finding]:
    """Run all configuration and dependency hygiene checks on root."""
    findings: list[Finding] = []
    findings.extend(_analyze_pyproject(root))
    for req_file in sorted(root.glob("requirements*.txt")):
        findings.extend(_analyze_requirements(req_file, root))
    findings.extend(_analyze_gitignore(root))
    return findings
