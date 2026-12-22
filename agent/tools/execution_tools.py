"""Execution tools: run_code and install_package (both with safety checks)."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from langchain_core.tools import tool

from config import (
    INSTALL_TIMEOUT_SECONDS,
    RUN_TIMEOUT_SECONDS,
    WORKSPACE_DIR,
    ask_approval,
    safe_path,
    truncate,
)

# Simple text patterns we refuse to run. This is a beginner-level safety net,
# NOT a real sandbox (see README). It is easy to get around, especially in C/C++.
# The real limits are: a timeout and an environment without API keys.
C_PATTERNS = [
    r"\bsystem\s*\(", r"\bpopen\s*\(", r"\bfork\s*\(", r"\bexec[lv]\w*\s*\(",
    r"\bremove\s*\(\s*\"", r"\bunlink\s*\(", r"\brmdir\s*\(", r"\bsocket\s*\(",
    r"\bgetenv\s*\(", r"\b__asm__\b|\basm\s*\(",
    r"#\s*include\s*[<\"](/|\.\.|windows\.h)",
]

DANGEROUS_PATTERNS = {
    ".py": [
        r"\bos\.system\b", r"\bsubprocess\b", r"\bshutil\.rmtree\b", r"\bos\.remove\b",
        r"\bos\.rmdir\b", r"\bos\.unlink\b", r"\bsocket\b", r"\burllib\b", r"\brequests\b",
        r"\beval\s*\(", r"\bexec\s*\(", r"\b__import__\b", r"\bos\.environ\b", r"\bos\.popen\b",
    ],
    ".c": C_PATTERNS,
    ".cpp": C_PATTERNS + [r"\bfilesystem::remove", r"\bfs::remove"],
    ".java": [
        r"\bRuntime\b", r"\bProcessBuilder\b", r"\bjava\.net\b", r"\.delete\w*\s*\(",
        r"\bSystem\.getenv\b", r"\bjava\.lang\.reflect\b", r"\bClass\.forName\b",
    ],
    ".js": [
        r"\bchild_process\b", r"\bprocess\.env\b", r"\beval\s*\(", r"\bFunction\s*\(",
        r"\b(unlink|rm|rmdir)(Sync)?\s*\(", r"\bfetch\s*\(",
        r"['\"](node:)?(net|http|https|dgram|tls|worker_threads|vm)['\"]",
    ],
}

# Package names: letters, digits, dot, dash, underscore, optional ==version.
PACKAGE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(==[A-Za-z0-9._]+)?$")


def _run(command: list[str]) -> subprocess.CompletedProcess:
    """Run a command in the workspace with a minimal environment."""
    # No API keys or other secrets. The extra names are needed by compilers on Windows.
    keep = ("PATH", "SYSTEMROOT", "TEMP", "TMP")
    clean_env = {name: os.environ[name] for name in keep if name in os.environ}
    clean_env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        command,
        cwd=WORKSPACE_DIR,
        env=clean_env,
        capture_output=True,
        text=True,
        errors="replace",  # programs may print bytes that aren't valid text
        timeout=RUN_TIMEOUT_SECONDS,
        stdin=subprocess.DEVNULL,  # code can't wait for keyboard input
    )


def _commands(file: Path, source: str, build: Path) -> list[list[str]]:
    """Return the steps for a file: [run] or [compile, run]."""
    suffix = file.suffix
    if suffix == ".py":
        return [[sys.executable, str(file)]]
    if suffix == ".js":
        return [["node", str(file)]]
    if suffix in (".c", ".cpp"):
        program = str(build / ("program.exe" if os.name == "nt" else "program"))
        compiler = "gcc" if suffix == ".c" else "g++"
        compile_cmd = [compiler, str(file), "-o", program]
        if os.name != "nt":
            compile_cmd.append("-lm")  # math library, must come after the source
        return [compile_cmd, [program]]
    # Java: the class to run is the file name, plus the package if there is one.
    package = re.search(r"^\s*package\s+([\w.]+)\s*;", source, re.MULTILINE)
    class_name = f"{package.group(1)}.{file.stem}" if package else file.stem
    return [
        ["javac", "-d", str(build), str(file)],
        ["java", "-cp", str(build), class_name],
    ]


@tool
def run_code(path: str) -> str:
    """Run a source file from the workspace and return its output (stdout and
    stderr). Supports Python (.py), C (.c), C++ (.cpp), Java (.java) and
    JavaScript (.js). C, C++ and Java are compiled first. For Java, the file
    name must match the class that has main(). Each step has a timeout.
    Programs cannot read keyboard input. Code that uses dangerous operations
    (shell commands, network, deleting files, eval/exec) is blocked.

    Args:
        path: Path of the source file relative to the workspace folder.
    """
    try:
        file = safe_path(path)
        if not file.is_file() or file.suffix not in DANGEROUS_PATTERNS:
            supported = ", ".join(DANGEROUS_PATTERNS)
            return f"Error: '{path}' must be an existing file of type: {supported}."

        source = file.read_text(encoding="utf-8")
        for pattern in DANGEROUS_PATTERNS[file.suffix]:
            if re.search(pattern, source):
                return f"Blocked: the code matches a restricted pattern ({pattern}). Rewrite it without that."

        # Compiled files go in a temporary folder that is deleted afterwards.
        with tempfile.TemporaryDirectory() as temp:
            steps = _commands(file, source, Path(temp))
            for command in steps[:-1]:  # compile step, if any
                if not shutil.which(command[0]):
                    return f"Error: '{command[0]}' is not installed or not on PATH."
                compiled = _run(command)
                if compiled.returncode != 0:
                    return truncate(f"Compilation failed:\n{compiled.stdout}{compiled.stderr}")

            run_cmd = steps[-1]
            if file.suffix in (".js", ".java") and not shutil.which(run_cmd[0]):
                return f"Error: '{run_cmd[0]}' is not installed or not on PATH."
            result = _run(run_cmd)

        output = f"exit code: {result.returncode}\n"
        if result.stdout:
            output += f"--- stdout ---\n{result.stdout}"
        if result.stderr:
            output += f"--- stderr ---\n{result.stderr}"
        return truncate(output)
    except subprocess.TimeoutExpired:
        return f"Error: compiling or running took longer than {RUN_TIMEOUT_SECONDS} seconds and was stopped."
    except Exception as e:
        return f"Error: {e}"


@tool
def install_package(package: str) -> str:
    """Install a Python package with uv ('uv add'). The human user is asked
    for approval first. Only plain PyPI package names are accepted
    (optionally pinned like 'requests==2.32.3').

    Args:
        package: PyPI package name, e.g. 'requests' or 'pandas==2.2.0'.
    """
    try:
        package = package.strip()
        if not PACKAGE_RE.match(package):
            return "Error: invalid package name. Use only a plain PyPI name, optionally ==version."
        if not ask_approval(f"Install package '{package}' with 'uv add'"):
            return "Installation DENIED by the user."

        project_root = WORKSPACE_DIR.parent
        result = subprocess.run(
            ["uv", "add", package],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=INSTALL_TIMEOUT_SECONDS,
        )
        output = (result.stdout + result.stderr).strip()
        status = "Installed" if result.returncode == 0 else "Install FAILED for"
        return truncate(f"{status} '{package}'.\n{output}")
    except FileNotFoundError:
        return "Error: 'uv' is not installed or not on PATH."
    except subprocess.TimeoutExpired:
        return f"Error: installation took longer than {INSTALL_TIMEOUT_SECONDS} seconds."
    except Exception as e:
        return f"Error: {e}"