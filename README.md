```markdown
# 🚀 AI Coding Agent

<h1 align="center">💻 AI Coding Agent</h1>

<p align="center">
  <strong>A workspace-scoped AI coding assistant built with LangChain, Groq, and Streamlit.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" alt="LangChain"/>
  <img src="https://img.shields.io/badge/Groq-F55036?style=for-the-badge" alt="Groq"/>
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge" alt="uv"/>
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-available-tools">Tools</a> •
  <a href="#-installation">Installation</a> •
  <a href="#-configuration">Configuration</a>
</p>

---

## 📌 Overview

**AI Coding Agent** is a Python-based coding assistant powered by a Groq-hosted LLM (`openai/gpt-oss-120b`) and LangChain. It provides both a browser-based split-pane web UI and a command-line interface (CLI) to read, create, edit, search, and execute code safely inside a dedicated `workspace/` directory.

## ✨ Features

| Feature                | Description                                                                   |
| ---------------------- | ----------------------------------------------------------------------------- |
| 💻 Split-Pane Web UI   | Chat with live tool logs alongside an Ace code editor, copy/save/run & preview |
| ⌨️ Terminal CLI        | Streaming chat loop that prints tool calls and outputs in real time           |
| 📁 File Management     | Read, create, edit, list, and delete files strictly inside `workspace/`       |
| 🔍 Code Search         | Case-insensitive plain-text search across workspace files (up to 50 matches)  |
| ▶️ Code Execution      | Compile and run Python, JavaScript, C, C++, and Java with optional `stdin`    |
| 🛡️ Safety Controls     | Path containment, regex blocklist, stripped env, timeouts & approval prompts  |
| 📦 Package Installs    | Install PyPI packages via `uv add` only after explicit user approval          |

## 🏗️ Architecture

```text
       Streamlit Web UI (app.py)      Terminal CLI (main.py)
                  \                          /
                   \                        /
                    ▼                      ▼
                 LangChain Agent (agent/agent.py)
                  ChatGroq (openai/gpt-oss-120b)
                            |
                            ▼
            Tool Layer (file / search / execution)
                            |
                            ▼
         Safety & Config (safe_path, ask_approval, truncate)
                            |
                            ▼
                      workspace/ Directory
```

## 🧰 Tech Stack

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/LangChain-1C3C3C?style=flat-square&logo=langchain&logoColor=white" alt="LangChain"/>
  <img src="https://img.shields.io/badge/Groq-F55036?style=flat-square" alt="Groq"/>
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/uv-DE5FE9?style=flat-square" alt="uv"/>
</p>

## 🔧 Available Tools

| Tool              | Description                                                                 |
| ----------------- | --------------------------------------------------------------------------- |
| `read_file`       | Reads a UTF-8 file in `workspace/` with line numbers                        |
| `create_file`     | Creates a new file without overwriting existing ones                        |
| `edit_file`       | Replaces one exact, unique text match inside an existing file               |
| `list_files`      | Lists workspace files recursively as a tree                                 |
| `delete_file`     | Deletes a single file after human approval                                  |
| `search_code`     | Case-insensitive plain-text search returning `file:line: content`           |
| `run_code`        | Runs `.py`, `.js`, `.c`, `.cpp`, and `.java` files with timeout & env strip |
| `install_package` | Installs a PyPI package with `uv add` after human approval                  |

## 💻 Requirements

- Windows, macOS, or Linux
- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- A Groq API key from [console.groq.com/keys](https://console.groq.com/keys)
- *(Optional)* `node`, `gcc`, `g++`, `javac` and `java` on `PATH` to run JS, C, C++, or Java files

## ⚡ Installation

Clone the repository and install locked dependencies:

```bash
git clone [https://github.com/YOUR_USERNAME/YOUR_REPO.git](https://github.com/YOUR_USERNAME/YOUR_REPO.git)

cd YOUR_REPO

uv sync --locked
```

## ⚙️ Configuration

### 1. API Key

Create a `.env` file in the project root (or copy `.env.example` if present):

```env
GROQ_API_KEY=your_actual_groq_api_key
```

> ⚠️ Keep real API keys out of source control.

### 2. Settings in `config.py`

| Constant                  | Default                 | Description                                          |
| ------------------------- | ----------------------- | ---------------------------------------------------- |
| `MODEL_NAME`              | `"openai/gpt-oss-120b"` | Groq-hosted LLM used by `ChatGroq`                   |
| `WORKSPACE_DIR`           | `<repo>/workspace`      | Isolated directory the agent is allowed to access    |
| `MAX_OUTPUT_CHARS`        | `5000`                  | Maximum tool output length before truncation         |
| `RUN_TIMEOUT_SECONDS`     | `30`                    | Timeout for compiling or running a file              |
| `INSTALL_TIMEOUT_SECONDS` | `120`                   | Timeout for `uv add` package installation            |

## 🚀 Usage

### Web Interface (Streamlit)

```bash
uv run streamlit run app.py
```

- **Chat (Left):** Send prompts and watch live tool logs stream inside a collapsible dropdown.
- **Editor & Run (Right):** Edit files with syntax highlighting, copy/download/delete, provide optional `stdin`, run supported code, or preview `.html` files.
- **Sidebar:** Refresh files, clear chat, upload/create files, and toggle **Auto-approve delete & install** (off by default).

### Command-Line Interface (CLI)

```bash
uv run main.py
```

Type your request at `You >`, approve/deny destructive prompts with `[y/N]`, and type `exit` or `quit` to stop.

## 💬 Example Prompts

- List all files in the workspace.
- Create `fizzbuzz.py` and run it.
- Search for `"win"` across the workspace.
- Inspect `script.js` and explain how it works.

## 🔐 Security & Limitations

- **Local learning tool, not a hardened sandbox:** `execution_tools.py` uses a regex blocklist (`DANGEROUS_PATTERNS`), timeouts, and a stripped subprocess environment (without `GROQ_API_KEY`), which can still be bypassed. Do not run untrusted code without OS-level isolation (e.g., Docker).
- **Path containment:** `safe_path()` blocks absolute paths, `..` traversal, and symlink escapes outside `workspace/`.
- **Human approval:** `delete_file` and `install_package` require `[y/N]` confirmation in the CLI, and use the sidebar toggle in Streamlit (auto-declined when off).
- **HTML Preview:** Renders local HTML directly in the browser; avoid previewing untrusted HTML.

## 📁 Project Structure

```text
.
├── .github/workflows/ci.yml   # CI: uv sync, compileall, unittest
├── agent/
│   ├── agent.py               # Builds the LangChain agent with ChatGroq
│   └── tools/                 # file_tools.py, search_tools.py, execution_tools.py
├── tests/                     # Unit tests
├── workspace/                 # Isolated directory for all agent file operations
├── app.py                     # Streamlit web interface
├── config.py                  # Env loading, settings, and safety helpers
├── main.py                    # Terminal CLI loop
└── uv.lock                    # Locked dependencies
```

## 🧪 Testing

```bash
uv run python -m compileall -q app.py config.py main.py agent tests
uv run python -m unittest discover -s tests -v
```

## 🛠️ Troubleshooting

<details>
<summary><strong>GROQ_API_KEY is missing</strong></summary>

- Create a `.env` file in the project root with a valid `GROQ_API_KEY` from [console.groq.com/keys](https://console.groq.com/keys).

</details>

<details>
<summary><strong>Compiler or runtime not found</strong></summary>

- Ensure `node`, `gcc`, `g++`, `javac`/`java`, or `uv` is installed and available on your system `PATH`.

</details>

<details>
<summary><strong>Delete or install is denied in the web UI</strong></summary>

- Enable **Auto-approve delete & install** in the Streamlit sidebar when you intentionally want to allow those actions.

</details>

---

## 🌟 Future Improvements

- Containerized sandboxing (e.g., Docker)
- Per-action approval dialogs in the Streamlit UI
- Configurable model and timeout settings via environment variables

---

<p align="center">
  <strong>Built with Python 🐍, LangChain, Groq, and Streamlit</strong>
  <br/>
  <sub>Safe, workspace-scoped AI coding from your terminal or browser.</sub>
</p>
```