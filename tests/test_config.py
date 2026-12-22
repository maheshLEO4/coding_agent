import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config


class SafePathTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "workspace"
        self.workspace.mkdir()
        self.workspace_patch = patch.object(config, "WORKSPACE_DIR", self.workspace)
        self.workspace_patch.start()

    def tearDown(self):
        self.workspace_patch.stop()
        self.temp_dir.cleanup()

    def test_allows_paths_inside_workspace(self):
        self.assertEqual(config.safe_path("src/main.py"), self.workspace / "src" / "main.py")

    def test_rejects_path_traversal(self):
        with self.assertRaisesRegex(ValueError, "outside the workspace"):
            config.safe_path("../outside.py")

    def test_rejects_windows_environment_variable_components(self):
        with self.assertRaisesRegex(ValueError, "environment-variable component"):
            config.safe_path("%SystemDrive%/ProgramData/file.db")


class DeleteWorkspaceFilesTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "workspace"
        self.workspace.mkdir()
        self.workspace_patch = patch.object(config, "WORKSPACE_DIR", self.workspace)
        self.workspace_patch.start()

    def tearDown(self):
        self.workspace_patch.stop()
        self.temp_dir.cleanup()

    def test_deletes_requested_files_and_preserves_unselected_files(self):
        (self.workspace / "one.py").write_text("one", encoding="utf-8")
        (self.workspace / "two.py").write_text("two", encoding="utf-8")

        deleted_count = config.delete_workspace_files(["one.py"])

        self.assertEqual(deleted_count, 1)
        self.assertFalse((self.workspace / "one.py").exists())
        self.assertTrue((self.workspace / "two.py").exists())

    def test_validates_all_paths_before_deleting_any_files(self):
        (self.workspace / "keep.py").write_text("keep", encoding="utf-8")
        outside_file = Path(self.temp_dir.name) / "outside.py"
        outside_file.write_text("outside", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "outside the workspace"):
            config.delete_workspace_files(["keep.py", "../outside.py"])

        self.assertTrue((self.workspace / "keep.py").exists())
        self.assertTrue(outside_file.exists())

    def test_refuses_environment_variable_paths(self):
        with self.assertRaisesRegex(ValueError, "environment-variable component"):
            config.delete_workspace_files(["%SystemDrive%/ProgramData/file.db"])


class TruncateTests(unittest.TestCase):
    def test_returns_short_text_unchanged(self):
        self.assertEqual(config.truncate("short", limit=10), "short")

    def test_marks_truncated_text(self):
        result = config.truncate("abcdefgh", limit=5)
        self.assertEqual(result, "abcde\n... [truncated, 3 more characters]")


if __name__ == "__main__":
    unittest.main()
