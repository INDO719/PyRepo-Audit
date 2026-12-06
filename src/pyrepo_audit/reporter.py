"""Multi-format report generator (JSON, Markdown, HTML, and manifest)."""

import html
import json
from pathlib import Path

from pyrepo_audit.models import AuditReport


def render_markdown(report: AuditReport) -> str:
    """Render AuditReport as a GitHub-flavored Markdown summary."""
    s = report.summary
    lines = [
        f"# PyRepo Audit Report — `{report.target}`",
        "",
        f"**Health Score:** `{report.score}/100` (Grade **{report.grade}**)",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Python files analyzed | {s['files_analyzed']} |",
        f"| Total lines | {s['total_lines']} |",
        f"| Total functions | {s['total_functions']} |",
        f"| Max cyclomatic complexity | {s['max_complexity']} |",
        f"| Errors | {s['errors']} |",
        f"| Warnings | {s['warnings']} |",
        f"| Info | {s['infos']} |",
        "",
        "## Findings",
        "",
    ]

    if not report.findings:
        lines.append("No issues detected.")
    else:
        lines.extend(
            [
                "| Severity | Rule | Location | Message | Suggestion |",
                "|---|---|---|---|---|",
            ]
        )
        for item in report.findings:
            loc = f"`{item.file}:{item.line}`"
            lines.append(
                f"| `{item.severity.upper()}` | `{item.rule_id}` | {loc} | "
                f"{item.message} | {item.suggestion} |"
            )

    lines.extend(["", "## File Metrics", ""])
    if not report.files:
        lines.append("No Python source metrics collected.")
    else:
        lines.extend(
            [
                "| File | Lines | Functions | Max Complexity | Docstring % |",
                "|---|---:|---:|---:|---:|",
            ]
        )
        for fm in report.files:
            lines.append(
                f"| `{fm.path}` | {fm.lines} | {fm.functions_count} | "
                f"{fm.max_complexity} | {fm.docstring_coverage:.0f}% |"
            )

    return "\n".join(lines) + "\n"


def render_html(report: AuditReport) -> str:
    """Render AuditReport as a self-contained HTML dashboard."""
    s = report.summary
    badge_color = (
        "#16a34a"
        if report.score >= 80
        else ("#d97706" if report.score >= 60 else "#dc2626")
    )

    finding_rows = []
    for item in report.findings:
        sev = html.escape(item.severity.upper())
        finding_rows.append(
            f"<tr>"
            f"<td><span class='sev sev-{html.escape(item.severity)}'>{sev}</span></td>"
            f"<td><code>{html.escape(item.rule_id)}</code></td>"
            f"<td><code>{html.escape(item.file)}:{item.line}</code></td>"
            f"<td>{html.escape(item.message)}</td>"
            f"<td>{html.escape(item.suggestion)}</td>"
            f"</tr>"
        )
    findings_html = (
        "\n".join(finding_rows)
        if finding_rows
        else "<tr><td colspan='5'>No issues detected.</td></tr>"
    )

    file_rows = []
    for fm in report.files:
        file_rows.append(
            f"<tr>"
            f"<td><code>{html.escape(fm.path)}</code></td>"
            f"<td>{fm.lines}</td>"
            f"<td>{fm.functions_count}</td>"
            f"<td>{fm.max_complexity}</td>"
            f"<td>{fm.docstring_coverage:.0f}%</td>"
            f"</tr>"
        )
    files_html = (
        "\n".join(file_rows)
        if file_rows
        else "<tr><td colspan='5'>No Python files analyzed.</td></tr>"
    )

    target_esc = html.escape(report.target)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>PyRepo Audit — {target_esc}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 2rem auto; max-width: 1100px; color: #1f2937; background: #f9fafb; padding: 0 1rem; }}
    header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; }}
    .score {{ background: {badge_color}; color: #fff; padding: 0.6rem 1.1rem; border-radius: 8px; font-weight: 700; font-size: 1.2rem; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.8rem; margin-bottom: 1.5rem; }}
    .card {{ background: #fff; border: 1px solid #e5e7eb; border-radius: 8px; padding: 0.9rem; }}
    .card .label {{ font-size: 0.8rem; color: #6b7280; }}
    .card .val {{ font-size: 1.4rem; font-weight: 700; margin-top: 0.2rem; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #e5e7eb; margin-bottom: 2rem; }}
    th, td {{ text-align: left; padding: 0.6rem 0.8rem; border-bottom: 1px solid #e5e7eb; font-size: 0.9rem; }}
    th {{ background: #f3f4f6; }}
    .sev {{ padding: 0.15rem 0.45rem; border-radius: 4px; font-size: 0.75rem; font-weight: 700; color: #fff; }}
    .sev-error {{ background: #dc2626; }}
    .sev-warning {{ background: #d97706; }}
    .sev-info {{ background: #2563eb; }}
  </style>
</head>
<body>
  <header>
    <h1>PyRepo Audit: <code>{target_esc}</code></h1>
    <div class="score">{report.score}/100 ({html.escape(report.grade)})</div>
  </header>
  <section class="cards">
    <div class="card"><div class="label">Python Files</div><div class="val">{s["files_analyzed"]}</div></div>
    <div class="card"><div class="label">Functions</div><div class="val">{s["total_functions"]}</div></div>
    <div class="card"><div class="label">Max Complexity</div><div class="val">{s["max_complexity"]}</div></div>
    <div class="card"><div class="label">Errors</div><div class="val">{s["errors"]}</div></div>
    <div class="card"><div class="label">Warnings</div><div class="val">{s["warnings"]}</div></div>
    <div class="card"><div class="label">Info</div><div class="val">{s["infos"]}</div></div>
  </section>
  <h2>Findings</h2>
  <table>
    <thead><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Message</th><th>Suggestion</th></tr></thead>
    <tbody>{findings_html}</tbody>
  </table>
  <h2>File Metrics</h2>
  <table>
    <thead><tr><th>File</th><th>Lines</th><th>Functions</th><th>Max Complexity</th><th>Docstrings</th></tr></thead>
    <tbody>{files_html}</tbody>
  </table>
</body>
</html>
"""


def write_reports(report: AuditReport, output_dir: Path) -> dict[str, Path]:
    """Write JSON, Markdown, HTML, and manifest.json reports to output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "audit_report.json"
    md_path = output_dir / "audit_report.md"
    html_path = output_dir / "audit_report.html"
    manifest_path = output_dir / "manifest.json"

    json_path.write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_markdown(report), encoding="utf-8")
    html_path.write_text(render_html(report), encoding="utf-8")

    manifest = {
        "project": "pyrepo-audit",
        "target": report.target,
        "score": report.score,
        "grade": report.grade,
        "files": ["audit_report.json", "audit_report.md", "audit_report.html"],
        "summary": report.summary,
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "json": json_path,
        "markdown": md_path,
        "html": html_path,
        "manifest": manifest_path,
    }
