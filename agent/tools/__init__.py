"""The 8 tools the agent can use, collected in one list."""

from agent.tools.execution_tools import install_package, run_code
from agent.tools.file_tools import create_file, delete_file, edit_file, list_files, read_file
from agent.tools.search_tools import search_code

ALL_TOOLS = [
    read_file,
    create_file,
    edit_file,
    list_files,
    search_code,
    run_code,
    install_package,
    delete_file,
]
