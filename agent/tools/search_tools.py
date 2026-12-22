"""Search tool: search_code."""

from langchain_core.tools import tool

from config import WORKSPACE_DIR, safe_path, truncate

SKIP_DIRS = {"__pycache__", ".git", ".venv", "node_modules"}
MAX_RESULTS = 50


@tool
def search_code(keyword: str, path: str = ".") -> str:
    """Search the workspace for a keyword, function name or class name.
    Case-insensitive plain-text search; returns 'file:line: text' matches.

    Args:
        keyword: Text to look for, e.g. 'def add' or 'class User'.
        path: Folder (or file) relative to the workspace to search in.
    """
    try:
        if not keyword:
            return "Error: keyword must not be empty."
        root = safe_path(path)
        if not root.exists():
            return f"Error: '{path}' does not exist."

        files = [root] if root.is_file() else sorted(root.rglob("*"))
        needle = keyword.lower()
        results = []

        for file in files:
            if not file.is_file() or any(part in SKIP_DIRS for part in file.parts):
                continue
            try:
                lines = file.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, OSError):
                continue  # skip binary / unreadable files
            for number, line in enumerate(lines, 1):
                if needle in line.lower():
                    rel = file.relative_to(WORKSPACE_DIR)
                    results.append(f"{rel}:{number}: {line.strip()}")
                    if len(results) >= MAX_RESULTS:
                        results.append(f"... stopped after {MAX_RESULTS} matches")
                        return truncate("\n".join(results))

        return truncate("\n".join(results)) if results else f"No matches for '{keyword}'."
    except Exception as e:
        return f"Error: {e}"
