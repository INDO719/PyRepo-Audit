"""Clean sample service used as a healthy benchmark for PyRepo Audit."""


def normalize_tags(tags: list[str] | None = None) -> list[str]:
    """Return sorted, lowercase, unique tags."""
    if tags is None:
        return []
    return sorted({tag.strip().lower() for tag in tags if tag.strip()})


def parse_port(raw: str, default: int = 8080) -> int:
    """Parse TCP port safely with fallback."""
    try:
        port = int(raw)
    except ValueError:
        return default
    return port if 1 <= port <= 65535 else default
