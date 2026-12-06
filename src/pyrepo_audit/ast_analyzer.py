"""Static AST analyzer for Python source files."""

import ast
from pathlib import Path

from pyrepo_audit.models import FileMetrics, Finding, FunctionMetrics

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    "node_modules",
}

_COMPLEXITY_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.With,
    ast.AsyncWith,
    ast.IfExp,
    ast.comprehension,
)

_MUTABLE_DEFAULT_NODES = (ast.List, ast.Dict, ast.Set)


def calculate_complexity(node: ast.AST) -> int:
    """Compute cyclomatic complexity for a function AST node."""
    complexity = 1
    for child in ast.walk(node):
        if isinstance(child, _COMPLEXITY_NODES):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += max(0, len(child.values) - 1)
    return complexity


def _count_args(func: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count total parameters excluding self/cls."""
    args = func.args
    names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
    if names and names[0] in {"self", "cls"}:
        names = names[1:]
    count = len(names)
    if args.vararg is not None:
        count += 1
    if args.kwarg is not None:
        count += 1
    return count


def _check_function_patterns(
    func: ast.FunctionDef | ast.AsyncFunctionDef,
    rel_path: str,
    max_complexity: int,
    max_function_lines: int,
    findings: list[Finding],
) -> FunctionMetrics:
    """Collect metrics and emit findings for a single function/method."""
    end_line = getattr(func, "end_lineno", func.lineno) or func.lineno
    length = max(1, end_line - func.lineno + 1)
    complexity = calculate_complexity(func)
    args_count = _count_args(func)
    has_docstring = ast.get_docstring(func) is not None

    if complexity > max_complexity:
        findings.append(
            Finding(
                rule_id="AST001",
                severity="warning",
                file=rel_path,
                line=func.lineno,
                message=(
                    f"Function '{func.name}' has cyclomatic complexity "
                    f"{complexity} (limit {max_complexity})."
                ),
                suggestion="Split branching logic into smaller helper functions.",
            )
        )

    if length > max_function_lines:
        findings.append(
            Finding(
                rule_id="AST002",
                severity="info",
                file=rel_path,
                line=func.lineno,
                message=(
                    f"Function '{func.name}' is {length} lines long "
                    f"(limit {max_function_lines})."
                ),
                suggestion="Extract cohesive sub-steps to improve readability.",
            )
        )

    if args_count > 6:
        findings.append(
            Finding(
                rule_id="AST003",
                severity="info",
                file=rel_path,
                line=func.lineno,
                message=f"Function '{func.name}' accepts {args_count} parameters (> 6).",
                suggestion="Group related parameters into a dataclass or config object.",
            )
        )

    all_defaults = list(func.args.defaults) + [
        d for d in func.args.kw_defaults if d is not None
    ]
    for default in all_defaults:
        if isinstance(default, _MUTABLE_DEFAULT_NODES):
            findings.append(
                Finding(
                    rule_id="AST004",
                    severity="error",
                    file=rel_path,
                    line=func.lineno,
                    message=(
                        f"Function '{func.name}' uses a mutable default argument."
                    ),
                    suggestion="Use None as default and initialize inside the function.",
                )
            )
            break

    return FunctionMetrics(
        name=func.name,
        line=func.lineno,
        end_line=end_line,
        length=length,
        complexity=complexity,
        args_count=args_count,
        has_docstring=has_docstring,
    )


def analyze_python_file(
    file_path: Path,
    root: Path,
    max_complexity: int = 10,
    max_function_lines: int = 50,
) -> tuple[FileMetrics | None, list[Finding]]:
    """Analyze a single Python file and return its metrics and findings."""
    rel_path = file_path.relative_to(root).as_posix()
    findings: list[Finding] = []

    try:
        source = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        findings.append(
            Finding(
                rule_id="AST000",
                severity="error",
                file=rel_path,
                line=1,
                message=f"Cannot read file as UTF-8: {exc}",
                suggestion="Ensure the source file is valid UTF-8.",
            )
        )
        return None, findings

    try:
        tree = ast.parse(source, filename=rel_path)
    except SyntaxError as exc:
        findings.append(
            Finding(
                rule_id="AST000",
                severity="error",
                file=rel_path,
                line=exc.lineno or 1,
                message=f"SyntaxError: {exc.msg}",
                suggestion="Fix Python syntax error before running further checks.",
            )
        )
        return None, findings

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(
                Finding(
                    rule_id="AST005",
                    severity="error",
                    file=rel_path,
                    line=node.lineno,
                    message="Bare 'except:' catches SystemExit and KeyboardInterrupt.",
                    suggestion="Catch a specific exception such as 'except Exception:'.",
                )
            )

    functions: list[FunctionMetrics] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn_metrics = _check_function_patterns(
                node, rel_path, max_complexity, max_function_lines, findings
            )
            functions.append(fn_metrics)

    lines_count = len(source.splitlines())
    if functions:
        max_comp = max(fn.complexity for fn in functions)
        avg_comp = sum(fn.complexity for fn in functions) / len(functions)
        doc_cov = (
            sum(1 for fn in functions if fn.has_docstring) / len(functions)
        ) * 100.0
    else:
        max_comp = 0
        avg_comp = 0.0
        doc_cov = 100.0 if ast.get_docstring(tree) else 0.0

    metrics = FileMetrics(
        path=rel_path,
        lines=lines_count,
        functions_count=len(functions),
        max_complexity=max_comp,
        avg_complexity=avg_comp,
        docstring_coverage=doc_cov,
        functions=sorted(functions, key=lambda fn: fn.line),
    )
    return metrics, findings


def discover_python_files(
    root: Path,
    exclude_prefixes: tuple[str, ...] = (),
) -> list[Path]:
    """Find all Python files under root excluding virtualenvs, caches, and prefixes."""
    normalized_excludes = tuple(
        prefix.strip("/").replace("\\", "/") for prefix in exclude_prefixes if prefix
    )
    discovered: list[Path] = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        rel_posix = rel.as_posix()
        if any(
            rel_posix == prefix or rel_posix.startswith(f"{prefix}/")
            for prefix in normalized_excludes
        ):
            continue
        discovered.append(path)
    return discovered
