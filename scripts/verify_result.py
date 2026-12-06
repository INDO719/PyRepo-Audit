"""Verifies Project CI artifacts produced by pyrepo_audit."""

import json
import sys
from pathlib import Path


def verify(directory: Path) -> None:
    """Validate manifest.json, audit_report.json schema, Markdown, and HTML files."""
    manifest_file = directory / "manifest.json"
    if not manifest_file.is_file():
        raise ValueError("Missing manifest.json in artifact directory")

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if manifest.get("project") != "pyrepo-audit":
        raise ValueError(f"Unexpected project in manifest: {manifest.get('project')!r}")

    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("Manifest is missing 'files' list")

    for name in files:
        if not isinstance(name, str) or Path(name).name != name:
            raise ValueError(f"Unsafe filename in manifest: {name!r}")
        file_path = directory / name
        if not file_path.is_file() or file_path.stat().st_size == 0:
            raise ValueError(f"Artifact file missing or empty: {name}")

    report = json.loads((directory / "audit_report.json").read_text(encoding="utf-8"))
    for key in (
        "tool",
        "schema_version",
        "target",
        "score",
        "grade",
        "summary",
        "findings",
    ):
        if key not in report:
            raise ValueError(f"audit_report.json is missing required key: {key}")

    print(
        f"[VERIFY] OK: project={manifest['project']} target={report['target']} "
        f"score={report['score']}/100 ({report['grade']}) files={', '.join(files)}"
    )


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]))
    except (IndexError, ValueError, OSError, json.JSONDecodeError) as error:
        print(f"[VERIFY] ERROR: {error}", file=sys.stderr)
        raise SystemExit(1) from error
