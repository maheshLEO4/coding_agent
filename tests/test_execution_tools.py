import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
from agent.tools import execution_tools


class RunCodeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "workspace"
        self.workspace.mkdir()
        self.config_workspace_patch = patch.object(config, "WORKSPACE_DIR", self.workspace)
        self.tools_workspace_patch = patch.object(execution_tools, "WORKSPACE_DIR", self.workspace)
        self.config_workspace_patch.start()
        self.tools_workspace_patch.start()

    def tearDown(self):
        self.tools_workspace_patch.stop()
        self.config_workspace_patch.stop()
        self.temp_dir.cleanup()

    def test_runs_python_file_and_returns_output(self):
        (self.workspace / "hello.py").write_text("print('hello from workspace')\n", encoding="utf-8")

        result = execution_tools.run_code.invoke({"path": "hello.py"})

        self.assertIn("exit code: 0", result)
        self.assertIn("hello from workspace", result)

    def test_blocks_restricted_python_source(self):
        (self.workspace / "blocked.py").write_text("import os\nos.system('echo unsafe')\n", encoding="utf-8")

        result = execution_tools.run_code.invoke({"path": "blocked.py"})

        self.assertIn("Blocked:", result)

    def test_rejects_paths_outside_workspace(self):
        result = execution_tools.run_code.invoke({"path": "../outside.py"})

        self.assertIn("outside the workspace", result)

    def test_cpp_commands_compile_before_running(self):
        compile_command, run_command = execution_tools._commands(
            self.workspace / "calculator.cpp",
            "",
            self.workspace / "build",
        )

        self.assertEqual(compile_command[0], "g++")
        self.assertEqual(compile_command[1], str(self.workspace / "calculator.cpp"))
        self.assertIn("-o", compile_command)
        executable = "program.exe" if os.name == "nt" else "program"
        self.assertEqual(run_command[0], str(self.workspace / "build" / executable))


if __name__ == "__main__":
    unittest.main()
