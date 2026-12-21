"""Exercise the read-only teaching entry using disposable course and learner data."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import kg_profile as profile


class Handoff(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="kg 接手 ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in ("PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP")
        }
        env.update(USERPROFILE=temp.name, HOME=temp.name)
        ctx = patch.dict(os.environ, env, clear=True)
        ctx.start()
        self.addCleanup(ctx.stop)
        self.space = profile.default()
        self.lib = self.space / "private"

    def snapshot(self):
        return {
            f.relative_to(self.home).as_posix(): (
                hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
            )
            for f in self.home.rglob("*")
        }

    def call(self, script, *args, ok=True, **env):
        r = subprocess.run(
            [sys.executable, "-I", "-B", "-S", ROOT / "scripts" / script, *args],
            cwd=self.home,
            env={**os.environ, **env},
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(r.returncode == 0, ok, r.stderr[:220])
        return json.loads(r.stdout) if ok else r

    def read(self, *args, **env):
        before = self.snapshot()
        value = self.call("context.py", *args, **env)
        self.assertEqual(before, self.snapshot())
        return value

    def xp(self, *args):
        return self.call("experience.py", self.lib, *args)

    def seed(self, host="shared"):
        profile.init(
            host, "local", ["background", "methods", "library", "examples"], apply=True
        )
        (self.space / "profile/learner-profile.md").write_text(
            "BIO-读过循环网络", "utf8"
        )
        (self.space / "customizations/guide.md").write_text("STYLE-一行伪代码", "utf8")
        (self.space / "preferences/maintenance.md").write_text("SCOPE-先问", "utf8")
        (self.space / "examples/teaching-cases.md").write_text(
            "## 设计一次演示\nFULL-过往实录", "utf8"
        )
        self.xp(
            "keep",
            "talk",
            "--rev",
            "0",
            "--title",
            "演讲结尾",
            "--when",
            "正式排练",
            "--detail",
            "DETAIL-放一句英文",
            "--source",
            "demo",
            "--quote",
            "CONSENT-只准下次提议",
        )

    def test_first_and_empty(self):
        self.assertEqual(self.read()["state"], "first")
        profile.init("shared", "local", ["background", "library"], apply=True)
        a = self.read()
        self.assertEqual(a["state"], "linked")
        self.assertTrue(a["needs_introduction"])
        self.assertEqual(a["library"]["items"], [])
        self.assertFalse((self.lib / "library.sqlite3").exists())

    def test_scoped_preview_and_selection(self):
        self.seed()
        a = self.read()
        self.assertIn("BIO-", str(a))
        self.assertIn("STYLE-", str(a))
        self.assertIn("SCOPE-", str(a))
        self.assertIn("演讲结尾", str(a))
        self.assertNotIn("DETAIL-", str(a))
        self.assertNotIn("FULL-", str(a))
        b = self.read("--entry", "talk")
        self.assertIn("CONSENT-", str(b))
        self.assertIn("DETAIL-", str(b))
        self.assertNotIn("BIO-", str(b))
        self.assertIn("FULL-", str(self.read("--section", "examples")))
        self.xp(
            "retire", "talk", "--rev", "1", "--source", "fixture", "--quote", "stop"
        )
        self.assertNotIn("演讲结尾", str(self.read()))
        self.assertNotIn("DETAIL-", str(self.read("--entry", "talk")))

    def test_specific_connection_beats_shared(self):
        self.seed()
        profile.init("codex", "session", [], apply=True)
        profile.init("claude", "local", ["methods"], apply=True)
        denied = self.read(CODEX_THREAD_ID="lesson-local")
        self.assertEqual(denied["state"], "session")
        self.assertEqual(self.read()["state"], "review")
        self.assertNotIn(
            "BIO-", str(self.read("--host", "claude", CODEX_THREAD_ID="lesson-local"))
        )
        self.assertNotIn(
            "STYLE-", str(self.read("--host", "claude", CODEX_THREAD_ID="lesson-local"))
        )
        self.assertNotIn(
            "DETAIL-", str(self.read("--host", "codex", "--entry", "talk"))
        )
        part = self.read("--host", "claude")
        self.assertIn("STYLE-", str(part))
        for token in ("BIO-", "DETAIL-", "SCOPE-", "FULL-", "演讲结尾"):
            self.assertNotIn(token, str(part))
        self.assertNotIn(
            "FULL-", str(self.read("--host", "claude", "--section", "examples"))
        )
        self.assertIn("BIO-", str(self.read("--host", "workbuddy")))
        self.assertNotEqual(
            self.call("context.py", "--host", "shared", ok=False).returncode, 0
        )

    def test_review_does_not_use_stale_or_broken_data(self):
        self.seed()
        file = self.space / "preferences/shared.json"
        saved = file.read_bytes()
        file.unlink()
        self.assertEqual(self.read()["state"], "review")
        self.assertNotIn("BIO-", str(self.read()))
        file.write_bytes(saved)
        (self.lib / "library.sqlite3").write_bytes(b"unknown schema")
        response = self.read()
        self.assertEqual(response["state"], "review")
        self.assertNotIn("BIO-", str(response))
        self.assertNotIn("DETAIL-", str(self.read("--entry", "talk")))
        file.write_bytes(b"bad SYNTHETIC-CONFIG")
        result = self.read()
        self.assertEqual(result["state"], "review")
        self.assertNotIn("SYNTHETIC-CONFIG", str(result))

    def test_once_not_consumed_and_closed_removed(self):
        self.seed()
        a = self.xp(
            "once",
            "--title",
            "WARMUP",
            "--when",
            "下次演示",
            "--proposal",
            "SINGLE-PROPOSAL",
            "--source",
            "fixture",
            "--quote",
            "OK",
        )
        self.assertIn(a["key"], str(self.read()))
        self.assertIn("SINGLE-PROPOSAL", str(self.read("--entry", a["key"])))
        self.xp("finish", a["key"], "--result", "done")
        self.assertNotIn("WARMUP", str(self.read()))
        self.assertNotIn("SINGLE-PROPOSAL", str(self.read("--entry", a["key"])))

    def test_long_text_and_change(self):
        self.seed()
        f = self.space / "customizations/guide.md"
        f.write_text("一次独立练习\n" * 1700 + "尾页仅限提议", "utf8")
        summary = self.read()
        self.assertTrue(summary["methods"]["more"])
        self.assertLess(len(json.dumps(summary, ensure_ascii=False)), 6500)
        chunks = []
        i = 1
        while True:
            doc = self.read("--section", "methods", "--page", str(i))["methods"]
            chunks.append(doc["text"])
            if not doc["more"]:
                break
            i += 1
        self.assertEqual("".join(chunks), f.read_text("utf8"))
        f.write_text("UPDATED", "utf8")
        self.assertEqual(self.read()["methods"]["text"], "UPDATED")

    def test_listing_respects_pages_and_revision(self):
        self.seed()
        for i in range(10):
            self.xp(
                "keep",
                "a%02d" % i,
                "--rev",
                "0",
                "--title",
                "Test%02d" % i,
                "--when",
                "First class",
                "--detail",
                "EXTRA-%02d" % i,
                "--source",
                "lab",
                "--quote",
                "ok",
            )
        page1 = self.read()["library"]
        self.assertTrue(page1["more"])
        self.assertEqual(len(page1["items"]), 10)
        page2 = self.read(*page1["continue_with"])["library"]
        self.assertFalse(page2["more"])
        self.assertEqual(page2["items"][0]["key"], "talk")
        self.assertNotIn("EXTRA-", str(page1))
        self.xp(
            "keep",
            "talk",
            "--rev",
            "1",
            "--title",
            "Change",
            "--when",
            "Another topic",
            "--detail",
            "REVISED",
            "--source",
            "lab",
            "--quote",
            "new scope",
        )
        current = self.read("--entry", "talk")
        self.assertNotIn("DETAIL-", str(current))
        self.assertIn("REVISED", str(current))

    def test_unavailable_data_and_restricted_host(self):
        self.seed()
        profile.init("codex", "local", ["library"], apply=True)
        a = self.read(CODEX_THREAD_ID="this-session")
        self.assertIn("演讲结尾", str(a))
        self.assertNotIn("BIO-", str(a))
        self.assertNotIn("FULL-", str(a))
        self.assertNotIn("SCOPE-", str(a))
        self.assertNotIn(
            "STYLE-",
            str(self.read("--section", "methods", CODEX_THREAD_ID="this-session")),
        )
        self.assertEqual(
            self.read(CODEX_THREAD_ID="one", CLAUDE_CODE_SESSION_ID="two")["state"],
            "review",
        )

    def test_project_resume_only_returns_a_pointer(self):
        self.seed()
        p = self.home / "项目"
        (p / "planning").mkdir(parents=True)
        (p / "planning/INDEX.md").write_text("# old lesson", "utf8")
        response = self.call("project.py", "resume", p)
        self.assertIn("scripts/context.py", response["learner_handoff"])
        self.assertNotIn("STYLE-", str(response))
        self.assertNotIn("BIO-", str(response))
        self.assertNotIn("演讲结尾", str(response))
        self.assertIn("old lesson", str(response))
        before = self.read("--project", p)
        self.assertIn("planning/INDEX.md", str(before["project"]))
        self.assertNotIn("old lesson", str(before))

    def test_no_borrowing_a_file_from_another_area(self):
        self.seed()
        f = self.space / "profile/learner-profile.md"
        try:
            os.link(f, self.home / "duplicate.md")
        except OSError:
            self.skipTest("Hard links are not supported in this test directory")
        response = self.read()
        self.assertEqual(response["state"], "review")
        self.assertNotIn("BIO-", str(response))
        self.assertNotIn("STYLE-", str(response))

    def test_explicit_project_discovery_only(self):
        self.seed()
        p = self.home / "一门新课"
        (p / "planning").mkdir(parents=True)
        (p / "planning/lesson.md").write_text("PRIVATE LESSON TEXT", "utf8")
        self.assertNotIn("project", self.read())
        brief = self.read("--project", p)
        self.assertIn("lesson.md", str(brief["project"]))
        self.assertNotIn("PRIVATE LESSON TEXT", str(brief))


if __name__ == "__main__":
    unittest.main()
