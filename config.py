"""Shared settings and safety helpers used by the agent and every tool."""

import os
import re
from pathlib import Path

from dotenv import load_dotenv

# Read GROQ_API_KEY (and anything else) from the .env file, if it exists.
load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"

# The ONLY folder the agent is allowed to touch.
WORKSPACE_DIR = (Path(__file__).parent / "workspace").resolve()
WORKSPACE_DIR.mkdir(exist_ok=True)

# Limits that keep tool output small enough for the LLM.
MAX_OUTPUT_CHARS = 5000
RUN_TIMEOUT_SECONDS = 30
INSTALL_TIMEOUT_SECONDS = 120


def get_api_key() -> str:
    """Return the Groq API key or stop with a friendly message."""
    key = os.getenv("GROQ_API_KEY")
    if not key or key == "your_groq_api_key_here":
        raise SystemExit(
            "GROQ_API_KEY is missing.\n"
            "1. Copy .env.example to .env\n"
            "2. Put your free key from https://console.groq.com/keys in it"
        )
    return key


def safe_path(relative_path: str) -> Path:
    """Turn a user/LLM supplied path into an absolute path INSIDE workspace/.

    Blocks absolute paths and '..' tricks (path traversal) and symlink escapes.
    Raises ValueError if the path would leave the workspace.
    """
    path = Path(relative_path)
    if any(re.fullmatch(r"%[A-Za-z_][A-Za-z0-9_]*%", part) for part in path.parts):
        raise ValueError(
            f"Path '{relative_path}' contains a Windows environment-variable component. "
            "Use a workspace-relative path instead."
        )

    candidate = (WORKSPACE_DIR / path).resolve()
    if candidate != WORKSPACE_DIR and WORKSPACE_DIR not in candidate.parents:
        raise ValueError(f"Path '{relative_path}' is outside the workspace folder.")
    return candidate


def delete_workspace_files(relative_paths: list[str]) -> int:
    """Delete the specified files after confirming every path stays in workspace/."""
    targets = []
    for relative_path in relative_paths:
        safe_path(relative_path)
        candidate = WORKSPACE_DIR / relative_path
        if candidate.is_file():
            targets.append(candidate)

    for target in targets:
        target.unlink(missing_ok=True)
    return len(targets)


def truncate(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    """Cut long text so we never flood the LLM context."""
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [truncated, {len(text) - limit} more characters]"


def ask_approval(action: str) -> bool:
    """Ask the human in the terminal. Anything except 'y'/'yes' means NO."""
    answer = input(f"\n⚠️  APPROVAL NEEDED: {action}\n   Allow? [y/N]: ").strip().lower()
    return answer in ("y", "yes")
