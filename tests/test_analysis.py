import subprocess
import tempfile
import unittest
from pathlib import Path

from repoatlas.analysis import GitError, analyze


class AnalysisTests(unittest.TestCase):
    def git(self, root, *args):
        subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)

    def test_report_from_real_git_history(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.git(root, "init", "-q")
            self.git(root, "config", "user.name", "Test Author")
            self.git(root, "config", "user.email", "test@example.com")
            (root / "alpha.py").write_text("one\n", encoding="utf-8")
            self.git(root, "add", ".")
            self.git(root, "commit", "-qm", "First commit")
            (root / "alpha.py").write_text("one\ntwo\n", encoding="utf-8")
            (root / "notes.md").write_text("hello\n", encoding="utf-8")
            self.git(root, "add", ".")
            self.git(root, "commit", "-qm", "Second commit")
            report = analyze(root)
            self.assertEqual(report["analyzed_commits"], 2)
            self.assertEqual(report["file_count"], 2)
            self.assertEqual(report["contributors"], [{"name": "Test Author", "commits": 2}])
            self.assertEqual(report["hotspots"][0]["path"], "alpha.py")
            self.assertEqual(report["hotspots"][0]["commits"], 2)
            self.assertEqual(report["recent_commits"][0]["subject"], "Second commit")
            self.assertEqual(sum(item["commits"] for item in report["activity"]), 2)

    def test_non_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(GitError):
                analyze(Path(folder))

    def test_empty_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.git(root, "init", "-q")
            report = analyze(root)
            self.assertEqual(report["analyzed_commits"], 0)
            self.assertEqual(report["files"], [])
            self.assertEqual(report["activity"], [])


if __name__ == "__main__":
    unittest.main()
