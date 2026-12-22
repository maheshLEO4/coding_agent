"""File tools: read_file, create_file, edit_file, list_files, delete_file."""

from langchain_core.tools import tool

from config import WORKSPACE_DIR, ask_approval, safe_path, truncate

# Folders that are noise for the LLM.
SKIP_DIRS = {"__pycache__", ".git", ".venv", "node_modules"}


@tool
def read_file(path: str) -> str:
    """Read a file inside the workspace and return its text with line numbers.

    Args:
        path: File path relative to the workspace folder, e.g. 'app.py'.
    """
    try:
        file = safe_path(path)
        if not file.is_file():
            return f"Error: '{path}' is not an existing file."
        text = file.read_text(encoding="utf-8")
        numbered = "\n".join(f"{i}: {line}" for i, line in enumerate(text.splitlines(), 1))
        return truncate(numbered) if numbered else "(file is empty)"
    except UnicodeDecodeError:
        return f"Error: '{path}' is not a UTF-8 text file."
    except Exception as e:
        return f"Error: {e}"


@tool
def create_file(path: str, content: str) -> str:
    """Create a NEW file in the workspace and write content (e.g. code) into it.
    Refuses to overwrite an existing file; use edit_file for changes.

    Args:
        path: File path relative to the workspace folder, e.g. 'src/hello.py'.
        content: The full text to write into the file.
    """
    try:
        file = safe_path(path)
        if file.exists():
            return f"Error: '{path}' already exists. Use edit_file to change it."
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
        return f"Created '{path}' ({len(content)} characters)."
    except Exception as e:
        return f"Error: {e}"


@tool
def edit_file(path: str, old_text: str, new_text: str) -> str:
    """Edit an existing file by replacing one exact piece of text with new text.
    old_text must match the file exactly (including spaces/indentation) and
    must appear exactly once. Use read_file first to copy the exact text.

    Args:
        path: File path relative to the workspace folder.
        old_text: The exact existing text to replace.
        new_text: The text to put in its place.
    """
    try:
        file = safe_path(path)
        if not file.is_file():
            return f"Error: '{path}' is not an existing file."
        if not old_text:
            return "Error: old_text must not be empty."
        text = file.read_text(encoding="utf-8")
        count = text.count(old_text)
        if count == 0:
            return "Error: old_text was not found. Re-read the file and copy the text exactly."
        if count > 1:
            return f"Error: old_text appears {count} times. Include more surrounding lines to make it unique."
        file.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
        return f"Edited '{path}' successfully."
    except Exception as e:
        return f"Error: {e}"


@tool
def list_files(path: str = ".") -> str:
    """List files and folders in the workspace (recursively, as a tree).

    Args:
        path: Folder relative to the workspace. Defaults to the workspace root.
    """
    try:
        root = safe_path(path)
        if not root.is_dir():
            return f"Error: '{path}' is not a folder."
        lines = []

        def walk(folder, indent):
            for item in sorted(folder.iterdir(), key=lambda p: (p.is_file(), p.name)):
                if item.name in SKIP_DIRS:
                    continue
                if item.is_dir():
                    lines.append(f"{indent}{item.name}/")
                    walk(item, indent + "  ")
                else:
                    lines.append(f"{indent}{item.name}")

        walk(root, "")
        return truncate("\n".join(lines)) if lines else "(workspace is empty)"
    except Exception as e:
        return f"Error: {e}"


@tool
def delete_file(path: str) -> str:
    """Delete a single file in the workspace. The human user is asked for
    approval first; if they say no, nothing is deleted.

    Args:
        path: File path relative to the workspace folder.
    """
    try:
        file = safe_path(path)
        if not file.is_file():
            return f"Error: '{path}' is not an existing file (folders cannot be deleted)."
        if not ask_approval(f"Delete file 'workspace/{file.relative_to(WORKSPACE_DIR)}'"):
            return "Deletion DENIED by the user. The file was not deleted."
        file.unlink()
        return f"Deleted '{path}'."
    except Exception as e:
        return f"Error: {e}"
