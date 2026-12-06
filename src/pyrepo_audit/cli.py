"""Command-line interface for PyRepo Audit."""

import argparse
import sys
from pathlib import Path

from pyrepo_audit.reporter import write_reports
from pyrepo_audit.scorer import run_audit

_SEVERITY_RANK = {"info": 1, "warning": 2, "error": 3}


def build_parser() -> argparse.ArgumentParser:
    """Construct CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="pyrepo_audit",
        description="Static AST and configuration quality analyzer for Python repos.",
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=Path("."),
        help="Path to the Python repository to audit (default: current directory).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("dist"),
        help="Directory where audit reports will be written (default: dist).",
    )
    parser.add_argument(
        "--max-complexity",
        type=int,
        default=10,
        help="Cyclomatic complexity threshold per function (default: 10).",
    )
    parser.add_argument(
        "--max-function-lines",
        type=int,
        default=50,
        help="Function length threshold in lines (default: 50).",
    )
    parser.add_argument(
        "--fail-on",
        choices=("none", "info", "warning", "error"),
        default="error",
        help="Minimum finding severity that causes a non-zero exit code.",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Relative directory prefix to exclude from Python file discovery.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run CLI and return process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        report = run_audit(
            target=args.target,
            max_complexity=args.max_complexity,
            max_function_lines=args.max_function_lines,
            exclude=tuple(args.exclude),
        )
    except ValueError as exc:
        print(f"[pyrepo-audit] Error: {exc}", file=sys.stderr)
        return 2

    written = write_reports(report, args.output)
    s = report.summary
    print(
        f"[pyrepo-audit] Target={report.target} | Score={report.score}/100 ({report.grade}) | "
        f"Files={s['files_analyzed']} | Errors={s['errors']} Warnings={s['warnings']} Info={s['infos']}"
    )
    print(f"[pyrepo-audit] Reports written to: {written['markdown'].parent}")

    if args.fail_on == "none":
        return 0

    threshold = _SEVERITY_RANK[args.fail_on]
    has_failure = any(
        _SEVERITY_RANK.get(item.severity, 0) >= threshold for item in report.findings
    )
    return 1 if has_failure else 0
