"""Audit runner and scoring engine."""

from pathlib import Path

from pyrepo_audit.ast_analyzer import analyze_python_file, discover_python_files
from pyrepo_audit.config_analyzer import analyze_repository_config
from pyrepo_audit.models import AuditReport, FileMetrics, Finding

_SEVERITY_PENALTY = {
    "error": 15,
    "warning": 5,
    "info": 1,
}


def compute_score(findings: list[Finding]) -> tuple[int, str]:
    """Compute 0-100 health score and letter grade from findings."""
    penalty = sum(_SEVERITY_PENALTY.get(item.severity, 0) for item in findings)
    score = max(0, 100 - penalty)
    if score >= 90:
        grade = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"
    return score, grade


def run_audit(
    target: Path,
    max_complexity: int = 10,
    max_function_lines: int = 50,
    exclude: tuple[str, ...] = (),
) -> AuditReport:
    """Execute full AST and configuration audit against target directory."""
    root = target.resolve()
    if not root.is_dir():
        raise ValueError(f"Target path is not a directory: {target}")

    python_files = discover_python_files(root, exclude_prefixes=exclude)
    file_metrics: list[FileMetrics] = []
    findings: list[Finding] = []

    for py_file in python_files:
        metrics, file_findings = analyze_python_file(
            py_file,
            root,
            max_complexity=max_complexity,
            max_function_lines=max_function_lines,
        )
        if metrics is not None:
            file_metrics.append(metrics)
        findings.extend(file_findings)

    if not python_files:
        findings.append(
            Finding(
                rule_id="GEN001",
                severity="warning",
                file=".",
                line=1,
                message="No Python (.py) files found in target directory.",
                suggestion="Verify that --target points to a Python repository.",
            )
        )

    findings.extend(analyze_repository_config(root))

    severity_order = {"error": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda f: (severity_order.get(f.severity, 9), f.file, f.line))

    score, grade = compute_score(findings)
    total_functions = sum(f.functions_count for f in file_metrics)
    total_lines = sum(f.lines for f in file_metrics)
    max_comp = max((f.max_complexity for f in file_metrics), default=0)

    summary = {
        "files_analyzed": len(python_files),
        "total_lines": total_lines,
        "total_functions": total_functions,
        "max_complexity": max_comp,
        "errors": sum(1 for f in findings if f.severity == "error"),
        "warnings": sum(1 for f in findings if f.severity == "warning"),
        "infos": sum(1 for f in findings if f.severity == "info"),
    }

    return AuditReport(
        target=root.name,
        score=score,
        grade=grade,
        summary=summary,
        files=file_metrics,
        findings=findings,
    )
