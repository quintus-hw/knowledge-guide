"""The handoff tool should expose evidence, even in legacy notes with two stops."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lesson


class ResumeReadTests(unittest.TestCase):
    def test_legacy_contradiction_is_visible_and_not_auto_rewritten(self):
        for padding in (0, 6000):
            with self.subTest(padding=padding), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                plan = root / "planning" / "lesson.md"
                plan.parent.mkdir()
                body = "# Class\n尚未开讲\n" + ("x" * padding) + "\n## 课上进度\n已演示第一题。第二题还没有交卷。\n"
                data = body.replace("\n", "\r\n").encode("utf-8-sig")
                plan.write_bytes(data)
                out = StringIO()
                with redirect_stdout(out):
                    code = lesson.inspect_notes(root, list(lesson.discover(root)), True)
                self.assertEqual(code, 0)
                self.assertIn("尚未开讲", out.getvalue())
                self.assertIn("已演示第一题", out.getvalue())
                self.assertNotIn("x" * 1000, out.getvalue())
                self.assertEqual(data, plan.read_bytes())

    def test_resuming_one_topic_does_not_load_other_lesson(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folder = root / "lessons"
            folder.mkdir()
            (folder / "a.md").write_text("A handoff\n[see B](b.md)", encoding="utf8")
            (folder / "b.md").write_text("B has its own plan", encoding="utf8")
            expected = ["lessons/a.md"]
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(lesson.inspect_notes(root, expected, False), 0)
                self.assertEqual(lesson.inspect_notes(root, expected, True), 0)
            self.assertIn("A handoff", out.getvalue())
            self.assertNotIn("B has its own plan", out.getvalue())
            self.assertEqual(err.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
