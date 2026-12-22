import base64
import builtins
from pathlib import Path
import streamlit as st
from streamlit_ace import st_ace
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

import config
from agent.agent import build_agent


# --- Page Setup ---
st.set_page_config(
    page_title="AI Coding Agent",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Fixed single-viewport layout (prevents page scrolling & keeps title visible)
st.markdown(
    """
    <style>
        html, body, [data-testid="stAppViewContainer"], .main {
            overflow: hidden !important;
            height: 100vh !important;
        }
        [data-testid="stHeader"] {
            height: 2.2rem !important;
            min-height: 2.2rem !important;
            background: transparent !important;
        }
        .block-container {
            padding-top: 2.3rem !important;
            padding-bottom: 0.5rem !important;
            padding-left: 1.2rem !important;
            padding-right: 1.2rem !important;
            max-width: 100% !important;
            height: 100vh !important;
            overflow: hidden !important;
        }
        [data-testid="stSidebar"] > div:first-child {
            padding-top: 0.75rem;
            height: 100vh;
            overflow-y: auto;
        }
        .top-bar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            margin-bottom: 0.5rem;
            padding-bottom: 0.35rem;
            border-bottom: 1px solid rgba(128, 128, 128, 0.25);
        }
        .top-title {
            font-size: 1.35rem;
            font-weight: 700;
            line-height: 1.2;
            margin: 0;
            white-space: nowrap;
        }
        .status-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem;
        }
        .status-pill {
            display: inline-block;
            padding: 0.1rem 0.5rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 500;
            background: rgba(128, 128, 128, 0.15);
            border: 1px solid rgba(128, 128, 128, 0.25);
            white-space: nowrap;
        }
        .file-meta {
            font-size: 0.78rem;
            color: #9ca3af;
            margin-bottom: 0.3rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        [data-testid="stChatInput"] {
            margin-top: 0.35rem !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

WORKSPACE_DIR = Path(getattr(config, "WORKSPACE_DIR", "workspace")).resolve()
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)


# --- Helpers ---
def get_workspace_files() -> list[str]:
    """Return sorted relative POSIX paths for all visible files inside workspace/."""
    files = []
    skip_dirs = {"__pycache__", ".git", ".venv", "node_modules"}
    for path in WORKSPACE_DIR.rglob("*"):
        if not path.is_file():
            continue
        relative_path = path.relative_to(WORKSPACE_DIR).as_posix()
        rel_parts = Path(relative_path).parts
        if any(part.startswith(".") or part in skip_dirs for part in rel_parts):
            continue
        try:
            safe_workspace_file(relative_path)
        except ValueError:
            continue
        files.append(relative_path)
    return sorted(files)


def detect_ace_mode(filename: str) -> str:
    """Map file extensions to Ace editor syntax modes."""
    ext_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "tsx",
        ".jsx": "jsx",
        ".html": "html",
        ".css": "css",
        ".json": "json",
        ".md": "markdown",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".toml": "toml",
        ".sh": "sh",
        ".c": "c_cpp",
        ".cpp": "c_cpp",
        ".java": "java",
        ".sql": "sql",
        ".txt": "text",
    }
    return ext_map.get(Path(filename).suffix.lower(), "text")


def safe_workspace_file(rel_path: str) -> Path:
    """Resolve a relative path safely inside WORKSPACE_DIR."""
    return config.safe_path(rel_path)


def format_size(num_bytes: int) -> str:
    """Human-readable file size."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def render_copy_button(text: str):
    encoded_text = base64.b64encode(text.encode("utf-8")).decode("ascii")
    st.components.v1.html(
        f"""
        <button type="button" onclick="copyCode(this)" style="
            width: 100%;
            height: 38px;
            border: 1px solid rgba(128, 128, 128, 0.35);
            border-radius: 0.5rem;
            background: transparent;
            color: inherit;
            font-size: 0.9rem;
            cursor: pointer;
        ">Copy code</button>
        <script>
        async function copyCode(button) {{
            try {{
                const raw = atob("{encoded_text}");
                const bytes = Uint8Array.from(raw, char => char.charCodeAt(0));
                await navigator.clipboard.writeText(new TextDecoder().decode(bytes));
                button.textContent = "Copied!";
                setTimeout(() => button.textContent = "Copy code", 1200);
            }} catch (error) {{
                button.textContent = "Copy failed";
            }}
        }}
        </script>
        """,
        height=42,
    )


def run_agent_turn(agent, messages: list, allow_destructive: bool):
    """
    Invoke the agent while preventing terminal input() hangs in Streamlit.
    If allow_destructive is False, terminal confirmation prompts auto-decline ('n').
    If allow_destructive is True, confirmation prompts auto-confirm ('y').
    """
    original_input = builtins.input

    def web_safe_input(prompt: str = "") -> str:
        return "y" if allow_destructive else "n"

    builtins.input = web_safe_input
    try:
        return agent.invoke(
            {"messages": messages},
            config={"recursion_limit": 40},
        )
    finally:
        builtins.input = original_input


def handle_prompt(prompt: str, allow_destructive: bool):
    """Append user prompt, invoke agent, collect tool steps, and rerun."""
    st.session_state.ui_messages.append({"role": "user", "content": prompt})
    prev_len = len(st.session_state.lc_messages)
    pending_lc = st.session_state.lc_messages + [HumanMessage(content=prompt)]

    with st.spinner("Thinking and running tools..."):
        try:
            result = run_agent_turn(
                st.session_state.agent,
                pending_lc,
                allow_destructive=allow_destructive,
            )
            updated_messages = result["messages"]
            new_messages = updated_messages[prev_len + 1 :]
            st.session_state.lc_messages = updated_messages

            tool_steps = []
            tool_calls_by_id = {}
            final_answer = ""

            for m in new_messages:
                if isinstance(m, AIMessage):
                    if getattr(m, "tool_calls", None):
                        for tc in m.tool_calls:
                            step = {
                                "name": tc.get("name", "tool"),
                                "args": tc.get("args", {}),
                                "output": "",
                            }
                            tool_steps.append(step)
                            if tc.get("id"):
                                tool_calls_by_id[tc["id"]] = step
                    if m.content:
                        final_answer = m.content if isinstance(m.content, str) else str(m.content)
                elif isinstance(m, ToolMessage):
                    content_str = m.content if isinstance(m.content, str) else str(m.content)
                    if m.tool_call_id in tool_calls_by_id:
                        tool_calls_by_id[m.tool_call_id]["output"] = content_str
                    else:
                        tool_steps.append({"name": m.name or "tool", "args": {}, "output": content_str})

            if not final_answer:
                final_answer = "Done."

            st.session_state.ui_messages.append(
                {
                    "role": "assistant",
                    "content": final_answer,
                    "tool_steps": tool_steps,
                }
            )
        except Exception as exc:
            st.session_state.ui_messages.append(
                {
                    "role": "assistant",
                    "content": f"**Agent error:** `{exc}`",
                    "tool_steps": [],
                }
            )
    st.rerun()


# --- Session State Initialization ---
if "agent" not in st.session_state:
    try:
        st.session_state.agent = build_agent()
    except Exception as exc:
        st.error(f"Failed to initialize agent. Check `GROQ_API_KEY` in `.env`: {exc}")
        st.stop()

if "lc_messages" not in st.session_state:
    st.session_state.lc_messages = []

if "ui_messages" not in st.session_state:
    st.session_state.ui_messages = []

if "last_uploaded_id" not in st.session_state:
    st.session_state.last_uploaded_id = None

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

if "confirm_delete" not in st.session_state:
    st.session_state.confirm_delete = None


# --- Sidebar: Workspace Explorer & Controls ---
with st.sidebar:
    st.markdown("### Workspace")

    col_refresh, col_clear = st.columns(2)
    with col_refresh:
        if st.button("Refresh", use_container_width=True):
            st.rerun()
    with col_clear:
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.lc_messages = []
            st.session_state.ui_messages = []
            st.session_state.pending_prompt = None
            st.rerun()

    allow_destructive = st.toggle(
        "Auto-approve delete & install",
        value=False,
        help="When off, delete_file and install_package confirmation prompts are automatically declined.",
    )

    st.divider()

    uploaded_file = st.file_uploader("Upload to workspace", label_visibility="visible")
    if uploaded_file is not None and uploaded_file.file_id != st.session_state.last_uploaded_id:
        try:
            dest = safe_workspace_file(Path(uploaded_file.name).name)
            dest.write_bytes(uploaded_file.getvalue())
            st.session_state.last_uploaded_id = uploaded_file.file_id
            st.toast(f"Uploaded {dest.name}", icon="✅")
            st.rerun()
        except Exception as exc:
            st.error(f"Upload failed: {exc}")

    with st.expander("New File", expanded=False):
        new_file_name = st.text_input("Relative path", placeholder="e.g. app.py or src/utils.py")
        if st.button("Create File", use_container_width=True, disabled=not new_file_name.strip()):
            try:
                target = safe_workspace_file(new_file_name.strip())
                if target.exists():
                    st.warning("File already exists.")
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text("", encoding="utf-8")
                    st.toast(f"Created {new_file_name.strip()}", icon="📄")
                    st.rerun()
            except Exception as exc:
                st.error(f"Could not create file: {exc}")

    files = get_workspace_files()
    st.caption(f"{len(files)} file{'s' if len(files) != 1 else ''} in `{WORKSPACE_DIR.name}/`")
    selected_file = st.radio(
        "Files",
        options=files if files else ["(workspace is empty)"],
        disabled=not bool(files),
        label_visibility="collapsed",
    )


# --- Fixed Header ---
model_name = getattr(config, "MODEL_NAME", "openai/gpt-oss-120b")
approval_badge = "Auto-approve ON" if allow_destructive else "Safe Mode"

st.markdown(
    f"""
    <div class="top-bar">
        <div class="top-title">💻 AI Coding Agent</div>
        <div class="status-row">
            <span class="status-pill">Model: {model_name}</span>
            <span class="status-pill">Workspace: {WORKSPACE_DIR.name}/</span>
            <span class="status-pill">{approval_badge}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

chat_col, editor_col = st.columns([1.1, 1.0], gap="large")


# --- Left Column: Chat Interface ---
with chat_col:
    st.markdown("**Chat**")

    chat_container = st.container(height=470, border=True)
    with chat_container:
        if not st.session_state.ui_messages:
            st.markdown("Ask the agent to **create, read, edit, search, or run code** inside `workspace/`.")
            q1, q2 = st.columns(2)
            with q1:
                if st.button("List workspace files", use_container_width=True):
                    st.session_state.pending_prompt = "List all files in the workspace"
                if st.button("Create & run fizzbuzz.py", use_container_width=True):
                    st.session_state.pending_prompt = "Create fizzbuzz.py and run it"
            with q2:
                if st.button("Explain project structure", use_container_width=True):
                    st.session_state.pending_prompt = "Inspect the files in workspace and summarize what they do"
                if st.button("Build a calculator script", use_container_width=True):
                    st.session_state.pending_prompt = "Create calculator.py with basic arithmetic functions and test it"

        for msg in st.session_state.ui_messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                steps = msg.get("tool_steps", [])
                if steps:
                    label = f"Tool activity ({len(steps)} step{'s' if len(steps) != 1 else ''})"
                    with st.expander(label, expanded=False):
                        for idx, step in enumerate(steps, 1):
                            st.markdown(f"**{idx}. `{step['name']}`**")
                            if step.get("args"):
                                st.json(step["args"])
                            if step.get("output"):
                                st.code(step["output"], language="text")
                            if idx < len(steps):
                                st.divider()

    user_input = st.chat_input("Ask the coding agent...")
    active_prompt = user_input or st.session_state.pending_prompt
    if active_prompt:
        st.session_state.pending_prompt = None
        handle_prompt(active_prompt, allow_destructive=allow_destructive)


# --- Right Column: Workspace File Viewer / Editor ---
with editor_col:
    st.markdown("**Editor & Preview**")

    if files and selected_file in files:
        file_path = safe_workspace_file(selected_file)
        stat = file_path.stat()

        try:
            raw_bytes = file_path.read_bytes()
            text_content = raw_bytes.decode("utf-8")
            is_text = True
        except UnicodeDecodeError:
            is_text = False
            text_content = ""

        line_count = len(text_content.splitlines()) if is_text else 0
        meta_text = f"workspace/{selected_file} • {format_size(stat.st_size)}"
        if is_text:
            meta_text += f" • {line_count} line{'s' if line_count != 1 else ''}"
        st.markdown(f"<div class='file-meta'>{meta_text}</div>", unsafe_allow_html=True)

        if is_text:
            is_html = file_path.suffix.lower() == ".html"
            if is_html:
                tab_code, tab_preview = st.tabs(["Code Editor", "HTML Preview"])
            else:
                tab_code = st.container()
                tab_preview = None

            with tab_code:
                editor_key = f"ace_{selected_file}_{stat.st_mtime_ns}"
                edited_content = st_ace(
                    value=text_content,
                    language=detect_ace_mode(selected_file),
                    theme="monokai",
                    key=editor_key,
                    height=410,
                    font_size=13,
                    tab_size=4,
                    show_gutter=True,
                    wrap=False,
                    auto_update=True,
                )
                current_content = edited_content if edited_content is not None else text_content
                is_dirty = current_content != text_content

                btn_save, btn_copy, btn_download, btn_delete = st.columns([1.1, 1.0, 1.1, 0.8])
                with btn_save:
                    if st.button(
                        "Save Changes *" if is_dirty else "Save Changes",
                        type="primary" if is_dirty else "secondary",
                        use_container_width=True,
                    ):
                        file_path.write_text(current_content, encoding="utf-8")
                        st.toast(f"Saved {selected_file}", icon="💾")
                        st.rerun()
                with btn_copy:
                    render_copy_button(current_content)
                with btn_download:
                    st.download_button(
                        label="Download",
                        data=current_content.encode("utf-8"),
                        file_name=file_path.name,
                        mime="text/plain",
                        use_container_width=True,
                    )
                with btn_delete:
                    if st.button("Delete", use_container_width=True):
                        st.session_state.confirm_delete = selected_file

                if st.session_state.confirm_delete == selected_file:
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Confirm Delete", type="primary", use_container_width=True):
                            file_path.unlink(missing_ok=True)
                            st.session_state.confirm_delete = None
                            st.toast(f"Deleted {selected_file}", icon="🗑️")
                            st.rerun()
                    with c2:
                        if st.button("Cancel", use_container_width=True):
                            st.session_state.confirm_delete = None
                            st.rerun()

            if tab_preview is not None:
                with tab_preview:
                    st.components.v1.html(current_content, height=410, scrolling=True)
        else:
            st.info("Binary file detected (cannot edit as UTF-8 text).")
            st.download_button(
                label="Download Binary File",
                data=raw_bytes,
                file_name=file_path.name,
                use_container_width=True,
            )
    else:
        st.info("No files in `workspace/` yet. Ask the agent to create one, use **New File**, or upload a file from the sidebar.")
