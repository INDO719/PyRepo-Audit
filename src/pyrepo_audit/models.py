"""Data models for PyRepo Audit reports."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class Finding:
    """Single quality or configuration issue discovered during audit."""

    rule_id: str
    severity: str  # "error" | "warning" | "info"
    file: str
    line: int
    message: str
    suggestion: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FunctionMetrics:
    """AST metrics collected for a single function or method."""

    name: str
    line: int
    end_line: int
    length: int
    complexity: int
    args_count: int
    has_docstring: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FileMetrics:
    """AST metrics aggregated at the Python source file level."""

    path: str
    lines: int
    functions_count: int
    max_complexity: int
    avg_complexity: float
    docstring_coverage: float
    functions: list[FunctionMetrics] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "lines": self.lines,
            "functions_count": self.functions_count,
            "max_complexity": self.max_complexity,
            "avg_complexity": round(self.avg_complexity, 2),
            "docstring_coverage": round(self.docstring_coverage, 2),
            "functions": [fn.to_dict() for fn in self.functions],
        }


@dataclass(slots=True)
class AuditReport:
    """Complete repository audit result."""

    target: str
    score: int
    grade: str
    summary: dict[str, Any]
    files: list[FileMetrics]
    findings: list[Finding]

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": "pyrepo-audit",
            "schema_version": "1.0",
            "target": self.target,
            "score": self.score,
            "grade": self.grade,
            "summary": self.summary,
            "files": [item.to_dict() for item in self.files],
            "findings": [item.to_dict() for item in self.findings],
        }
