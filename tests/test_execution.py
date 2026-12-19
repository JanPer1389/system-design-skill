import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "skills/system-design-verify"
decide = runpy.run_path(str(VERIFY / "gate.py"))["decide"]


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((VERIFY / "contract.md").read_text().split("```json")[1].split("```")[0])
        self.b = self.data["reviews"][1]

    def test_round(self):
        self.assertEqual(decide(self.data), "CLEAN")
        self.b["findings"] = ["invoice"]
        self.assertEqual(decide(self.data), "CHANGES")
        self.data["current"][1] = "fixed"
        self.assertEqual(decide(self.data), "STALE")
        self.data["current"][1] = "head"
        self.data["current"][2] = "other"
        self.assertEqual(decide(self.data), "STALE")

    def test_incomplete(self):
        for key, value in [("agent", "one"), ("complete", False), ("published", False)]:
            self.assertEqual(decide(dict(self.data, reviews=[self.data["reviews"][0],
                             dict(self.b, **{key: value})])), "BLOCKED")
        self.assertEqual(decide(dict(self.data, checks="pending")), "BLOCKED")
        self.assertEqual(decide(dict(self.data, live=False)), "DRAFT")
        self.assertEqual(decide(dict(self.data, reviews=[self.b])), "BLOCKED")

    def test_task_ledger(self):
        git = shutil.which("git")
        bash = Path(git).resolve().parents[1] / "bin/bash.exe"
        shell = str(bash) if bash.exists() else shutil.which("bash")
        if not shell:
            self.skipTest("Bash unavailable")
        scripts = ROOT / "skills/system-design-execute/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            def call(*args, ok=True):
                result = subprocess.run(args, cwd=tmp, capture_output=True, encoding="utf8")
                self.assertEqual(result.returncode == 0, ok, result.stderr + result.stdout)
                return result.stdout.strip()
            def helper(name, *args, **kwargs):
                return call(shell, (scripts / name).as_posix(), "plan.md", *args, **kwargs)
            call(git, "init", "-q")
            call(git, "config", "user.name", "Test")
            call(git, "config", "user.email", "test@example.org")
            call(git, "config", "commit.gpgsign", "false")
            plan = Path(tmp) / "plan.md"
            plan.write_text("## Task 1: First\nCheck one\n## Task 2: Second\n")
            call(git, "add", "plan.md")
            call(git, "commit", "-qm", "base")
            base = call(git, "rev-parse", "HEAD")
            self.assertIn(base, helper("task-start", "1"))
            scratch = Path(tmp) / ".superpowers/sdd"
            brief = next(scratch.rglob("task-1-brief.md"))
            self.assertNotIn("Second", brief.read_text())
            ledger = brief.parent / "progress.md"
            helper("task-done", "1", base, "--", "false", ok=False)
            self.assertFalse(ledger.exists())
            (Path(tmp) / "result").write_text("done")
            call(git, "add", "result")
            call(git, "commit", "-qm", "done")
            helper("task-done", "1", base, "--", "true")
            self.assertIn("Task 1: complete", ledger.read_text(encoding="utf8"))
            helper("review-package", base, "HEAD")
            self.assertIn("+done", next(scratch.rglob("*.diff")).read_text())
