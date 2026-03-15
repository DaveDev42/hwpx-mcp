"""Path validation utilities for hwpx-mcp."""

from pathlib import Path


def validate_path(path: str, allowed_dirs: list[str] | None = None) -> Path:
    """Validate and resolve a file path.

    Args:
        path: The file path to validate.
        allowed_dirs: Optional list of allowed directory prefixes.

    Returns:
        Resolved absolute Path.

    Raises:
        ValueError: If the path is invalid or outside allowed directories.
    """
    resolved = Path(path).resolve()

    if ".." in Path(path).parts:
        raise ValueError(f"Path traversal ('..') is not allowed: {path}")

    if allowed_dirs:
        allowed = [Path(d).resolve() for d in allowed_dirs]
        if not any(resolved == a or a in resolved.parents for a in allowed):
            raise ValueError(
                f"Path {resolved} is outside allowed directories: {allowed_dirs}"
            )

    return resolved


def ensure_parent_exists(path: Path) -> None:
    """Create parent directories for a path if they don't exist."""
    path.parent.mkdir(parents=True, exist_ok=True)
