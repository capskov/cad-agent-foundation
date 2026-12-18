"""Bundled drafting guidance works without CAD, a workspace, or optional Skills."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    "STUDIO-DRAWING-BASELINE.zh-CN.md",
    "CIVIL-DRAFTING-DEFAULTS.zh-CN.md",
    "DEFAULT-ANNOTATION-AND-SESSION.zh-CN.md",
    "PRINT-STYLES-AND-WINDOW-PDF.zh-CN.md",
)


class DraftingGuideTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.installed = base / "runtime-package"
        self.caller = base / "other-working-directory"
        self.caller.mkdir()
        for folder in ("client", "support", "docs"):
            (self.installed / folder).mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "client/foundation.py", self.installed / "client/foundation.py")
        shutil.copy2(ROOT / "scripts/readonly-entry.py", self.installed / "support/readonly-entry.py")
        for name in DOCS:
            (self.installed / "docs" / name).write_text("# 中文规则：" + name + "\n", encoding="utf-8-sig")
        self.env = dict(os.environ, CODEX_HOME=str(base / "absent-skills"))

    def run_guide(self, *args):
        return subprocess.run(
            [sys.executable, str(self.installed / "client/foundation.py"), "drafting-guide", *args],
            cwd=self.caller,
            env=self.env,
            capture_output=True,
            encoding="utf-8",
            timeout=15,
        )

    def test_default_index_does_not_open_a_workspace_or_include_full_text(self):
        p = self.run_guide()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertLess(len(p.stdout), 500)
        for name in DOCS:
            self.assertIn("docs/" + name, p.stdout)
        self.assertNotIn("# 中文规则", p.stdout)
        self.assertNotIn(str(self.installed), p.stdout)
        self.assertEqual(list(self.caller.iterdir()), [])

    def test_select_topic_and_open_the_bundle_relative_document(self):
        p = self.run_guide("plot")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(DOCS[3], p.stdout)
        self.assertNotIn(DOCS[0], p.stdout)
        p = self.run_guide("annotation", "--full")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), "# 中文规则：" + DOCS[2])
        p = self.run_guide("--full")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), "# 中文规则：" + DOCS[0])

    def test_missing_document_or_unknown_topic_is_reported(self):
        (self.installed / "docs" / DOCS[3]).unlink()
        p = self.run_guide("plot", "--full")
        self.assertEqual(p.returncode, 1)
        self.assertIn(DOCS[3], p.stderr)
        self.assertFalse(p.stdout)
        p = self.run_guide("../local")
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
