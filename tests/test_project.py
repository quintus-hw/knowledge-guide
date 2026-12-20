"""Project state tests use a separate temporary learner, client and workspace."""

import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import project as p


def plan():
    return dict(
        title="听读专项",
        goal="在没看提示的条件下选出证据句",
        roadmap="先独立定位，再辨别陈述强度，最后用未见过的文章复查。",
        learner="只在原句已划出时答对。还没有独立定位证据。",
        active="reading",
        resources={
            "教材": dict(role="原件，按章查", status="只核了第一节", inventory=True),
            "教材/一.txt": dict(role="训练", status="示范过第一行"),
            "独立.txt": dict(role="检测用", status="尚未展示", reserved=True),
        },
        modules={
            "reading": dict(
                title="阅读",
                evidence="给过行号，随后判断正确。",
                lesson="换一段，遮掉行号。",
                next="先找定位词。",
                watch="若能独立定位，换到语气判断。",
                sources=["教材/一.txt"],
            ),
            "listening": dict(
                title="听力",
                evidence="未检测",
                lesson="先听再对照文字。",
                next="第一遍不发原文。",
                sources=["教材"],
            ),
        },
    )


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="kg 项目 ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "英语"
        self.folder = self.root / "planning"
        self.env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in ("PATH", "PATHEXT", "COMSPEC", "WINDIR", "SYSTEMROOT", "TEMP", "TMP")
        }
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home))
        context = patch.dict(os.environ, self.env, clear=True)
        context.start()
        self.addCleanup(context.stop)
        for name in ("英语", "另一门课"):
            root = self.home / name
            (root / "教材").mkdir(parents=True)
            (root / "教材/一.txt").write_text("Someone might be late.", encoding="utf8")
            (root / "独立.txt").write_text("not sent to tutor", encoding="utf8")

    def init(self, **kw):
        return p.commit(self.root, "init", plan(), apply=True, **kw)

    def save(self, rev, **patches):
        return p.commit(
            self.root, "save", patches, at=rev, reason="new work", apply=True
        )

    def test_preview_ownership_and_close(self):
        native = self.root / "AGENTS.md"
        prior = "# Other rules\n".encode()
        native.write_bytes(prior)
        self.assertFalse(p.locate(self.root)["candidates"])
        p.commit(self.root, "init", plan(), entries=["AGENTS.md"])
        self.assertFalse(self.folder.exists())
        self.assertFalse(p.registry(self.root).exists())
        self.init(entries=["AGENTS.md"])
        self.assertIn("evidence", native.read_text(encoding="utf8"))
        self.assertNotIn("planning/state.md", native.read_text(encoding="utf8"))
        self.assertEqual(p.locate(self.root / "教材")["candidates"], [str(self.root)])
        self.assertTrue(native.read_bytes().startswith(prior))
        self.assertNotIn(plan()["goal"].encode(), native.read_bytes())
        self.assertEqual(p.inspect(self.root, "check", deep=True)["total"], 0)
        with self.assertRaises(ValueError):
            self.init()
        native.write_bytes(native.read_bytes() + b"later note\n")
        p.commit(self.root, "close", at=1, reason="complete", apply=True)
        self.assertNotIn(b"knowledge-guide", native.read_bytes())
        self.assertIn(b"later note", native.read_bytes())
        with self.assertRaises(ValueError):
            p.brief(self.root)
        p.commit(self.root, "reopen", at=2, reason="resume", apply=True)
        self.assertEqual(p.brief(self.root)["active"], "reading")

    def test_old_lesson_is_not_replaced(self):
        self.folder.mkdir()
        old = self.folder / "state.md"
        old.write_bytes(b"my original")
        with self.assertRaises(ValueError):
            self.init()
        self.assertEqual(old.read_bytes(), b"my original")
        self.assertFalse(p.registry(self.root).exists())

    def test_module_switch_and_branch_return(self):
        self.init()
        old = p.brief(self.root)
        self.save(1, active="listening")
        self.assertEqual(p.brief(self.root)["active"], "listening")
        self.save(
            2,
            active="word",
            modules={
                "word": dict(
                    title="词义",
                    evidence="未查",
                    lesson="比较两段音频",
                    next="听第二段",
                    sources=["教材"],
                    return_to="listening",
                    return_step="重听原句",
                )
            },
        )
        self.assertEqual(p.brief(self.root)["return_path"], ["word", "listening"])
        with self.assertRaises(ValueError):
            self.save(
                3, modules={"listening": {"return_to": "word", "return_step": "bad"}}
            )
        self.save(
            3, active="reading", notes={"patterns": "# 重复误区\n助词改变肯定程度。"}
        )
        self.assertEqual(p.brief(self.root)["state"], old["state"])
        self.assertTrue((self.folder / "notes/patterns.md").exists())

    def test_changes_and_irreversible_exposure(self):
        self.init()
        self.save(1, resources={"独立.txt": {"seen": True}})
        (self.root / "教材/一.txt").write_text("replaced", encoding="utf8")
        (self.root / "教材/二.txt").write_text("new", encoding="utf8")
        self.save(2, modules={"reading": {"review": "2000-01-01"}})
        alerts = p.inspect(self.root, "check", deep=True)["issues"]
        self.assertTrue(
            {"new", "changed_source", "exposed_test", "review_due"}
            <= {i["kind"] for i in alerts}
        )
        p.commit(self.root, "restore", at=3, to=1, apply=True, reason="revisit")
        self.assertIn(
            "exposed_test", [i["kind"] for i in p.inspect(self.root, "check")["issues"]]
        )
        self.assertEqual((self.root / "教材/一.txt").read_text(), "replaced")

    def test_concurrent_updates_and_manual_edits(self):
        self.init()

        def update(label):
            try:
                self.save(1, goal=label)
            except ValueError:
                return False
            return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(update, ["first", "second"])), 1)
        self.assertEqual(p.brief(self.root)["revision"], 2)
        changed = self.folder / "state.md"
        changed.write_bytes(b"learner edit")
        with self.assertRaises(ValueError):
            self.save(2, active="listening")
        with self.assertRaises(ValueError):
            p.brief(self.root)
        self.assertEqual(changed.read_bytes(), b"learner edit")

    def test_transient_sharing_lock_and_conflicting_edit(self):
        self.init()
        atomic = p.files.atomic

        def locked(path, data):
            if path.name == "state.md" and not locked.hit:
                locked.hit = True
                if locked.conflict:
                    path.write_bytes(b"external edit")
                e = PermissionError("file in use")
                e.winerror = 5
                raise e
            atomic(path, data)

        locked.hit = False
        locked.conflict = False
        with patch.object(p.files, "atomic", side_effect=locked):
            self.save(1, active="listening")
            self.assertTrue(locked.hit)
            locked.hit = False
            locked.conflict = True
            with self.assertRaises(ValueError):
                self.save(2, active="reading")
        self.assertEqual((self.folder / "state.md").read_bytes(), b"external edit")
        with self.assertRaises(ValueError):
            p.inspect(self.root, "repair", apply=True)

    def test_interrupted_write(self):
        self.init()
        real = p.files.atomic

        def broken(path, data):
            if path.name == "state.md":
                raise OSError("test interruption")
            real(path, data)

        with (
            patch.object(p.files, "atomic", side_effect=broken),
            self.assertRaises(OSError),
        ):
            self.save(1, active="listening")
        with self.assertRaises(ValueError):
            p.brief(self.root)
        p.inspect(self.root, "repair")
        p.inspect(self.root, "repair", apply=True)
        self.assertEqual(p.brief(self.root)["active"], "listening")
        self.assertFalse(p.inspect(self.root, "check")["issues"])

    def test_cold_history_restore(self):
        self.init()
        for i in range(1, 7):
            self.save(i, goal="Goal " + str(i))
        self.assertEqual(
            p.inspect(self.root, "archive", apply=True, keep=2, at=7)["revisions"], 5
        )
        self.assertEqual(p.inspect(self.root, "history", to=1)["goal"], plan()["goal"])
        p.commit(self.root, "restore", at=7, to=1, apply=True, reason="revert")
        self.assertEqual(p.brief(self.root)["goal"], plan()["goal"])

    def test_reject_unsafe_paths(self):
        for name in (
            "../elsewhere",
            "/outside",
            "C:/test",
            "foo/../../x",
            "NUL",
            "planning/.kg/id",
        ):
            data = plan()
            data["resources"][name] = dict(role="x", status="y")
            with self.assertRaises(ValueError):
                p.commit(self.root, "init", data, apply=True)
        self.assertFalse(p.registry(self.root).exists())

    def test_evidence_covers_tail_without_revealing_next(self):
        data = plan()
        src = ["本课%d.txt" % i for i in range(15)]
        for file in src:
            (self.root / file).write_text("UNOPENED_BODY", encoding="utf8")
            data["resources"][file] = dict(role="source", status="old explanation")
        data["modules"]["reading"].update(
            sources=src + ["独立.txt"], next="OUTDATED_DECISION", lesson="OLD_PLAN")
        p.commit(self.root, "init", data, apply=True)
        first = p.evidence(self.root)
        with self.assertRaisesRegex(ValueError, "project.root"):
            p.evidence(self.home, first["id"])
        self.assertIn(src[6], first["source_paths"])
        self.assertGreater(first["pages"], 1)
        views = [p.evidence(self.root, at=1, page=i)
                 for i in range(1, first["pages"]+1)]
        self.assertEqual([k for a in views for k in a["source_paths"]], src)
        self.assertEqual(views[-1]["reserved"], ["独立.txt"])
        for word in ("OUTDATED_DECISION", "OLD_PLAN", "old explanation", "UNOPENED_BODY"):
            self.assertNotIn(word, str(views))
        self.assertEqual(p.evidence(self.root, module="listening")["source_paths"], ["教材"])
        with self.assertRaises(ValueError):
            p.evidence(self.root, page=0)
        self.save(1, learner="handed in")
        with self.assertRaises(ValueError):
            p.evidence(self.root, page=2, at=1)

    def test_legacy_native_entry_review_and_close(self):
        self.init(entries=["AGENTS.md","CLAUDE.md"])
        pid = p.open_project(self.root)["id"]
        native = self.root / "AGENTS.md"
        prior = "keep my notes\n".encode()
        suffix = b"another guide\r\n"
        old = prior+p.legacy_entry(pid)+suffix
        native.write_bytes(old)
        self.assertEqual(p.inspect(self.root,"check")["issues"][0]["kind"], "older_entry")
        def upgrade(apply=False):
            return p.commit(self.root, "renew", at=1, reason="confirmed", apply=apply)
        self.assertIn("AGENTS.md", upgrade()["files"])
        self.assertEqual(native.read_bytes(),old)
        native.write_bytes(old.replace(b"state.md",b"custom.md"))
        with self.assertRaises(ValueError):
            upgrade(True)
        self.assertIn(b"custom.md", native.read_bytes())
        native.write_bytes(old)
        upgrade(True)
        self.assertEqual(native.read_bytes(),prior+p.entry(pid)+suffix)
        self.assertEqual(p.inspect(self.root, "check")["total"],0)
        self.assertEqual(p.commit(self.root,"renew",at=2,reason="again")["state"],"unchanged")
        native.write_bytes(old)
        p.commit(self.root, "close", at=2, apply=True, reason="finished")
        self.assertEqual(native.read_bytes(), prior+suffix)

    def test_binding_rereads_latest_and_ends(self):
        self.init()
        home = self.home / ".codex"
        target = home / "skills/knowledge-guide"
        target.mkdir(parents=True)
        shutil.copy2(ROOT / "SKILL.md", target)
        shutil.copytree(ROOT / "scripts", target / "scripts")
        sid = "abc12345-project"
        env = dict(self.env, CODEX_THREAD_ID=sid)

        def action(*args, payload=None, fail=False):
            r = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-S",
                    target / "scripts/classroom.py",
                    *args,
                ],
                env=env,
                cwd=self.home,
                input=json.dumps(payload).encode(),
                capture_output=True,
                timeout=12,
            )
            self.assertEqual(bool(r.returncode), fail, r.stderr.decode())
            if not fail:
                return json.loads(r.stdout.decode().splitlines()[0])

        action("start", "--project", self.root)
        other = self.home / "另一门课"
        p.commit(other, "init", plan(), apply=True)
        action("start", "--project", other, fail=True)
        self.save(
            1, active="listening", modules={"listening": {"next": "ONLY_TOOL_RESULT"}}
        )
        msg = dict(session_id=sid, hook_event_name="SessionStart", source="compact")
        wake = action("hook", payload=msg)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("长期项目", wake)
        self.assertNotIn("ONLY_TOOL_RESULT", wake)
        self.assertNotIn(str(self.root), wake)
        state = action("begin")
        self.assertEqual(set(state["project"]), {"root", "id"})
        expected = state["project"]["id"]
        first = p.evidence(self.root, expected)
        self.assertEqual(first["revision"], 2)
        self.assertNotIn("ONLY_TOOL_RESULT", str(first))
        self.assertIn("ONLY_TOOL_RESULT", p.brief(self.root, expected)["state"])
        with self.assertRaises(ValueError):
            p.evidence(self.root, "other")
        self.assertIn("下一轮", action("finish", state["ticket"])["handoff"])
        action("end")
        self.assertEqual(action("hook", payload=msg), {})
        self.assertEqual(p.brief(self.root)["active"], "listening")


if __name__ == "__main__":
    unittest.main()
