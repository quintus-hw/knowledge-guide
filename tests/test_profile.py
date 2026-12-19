"""Scenarios with synthetic learners. All state stays under a temporary home."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import adapters as a
import kg_profile as p
import upgrade as u


class Profile(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="kg learner ")
        self.addCleanup(t.cleanup)
        self.home = Path(t.name).resolve()
        env = {k: v for k, v in os.environ.items()
               if k.upper() in ("PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP")}
        env.update(USERPROFILE=t.name, HOME=t.name)
        ctx = patch.dict(os.environ, env, clear=True)
        ctx.start()
        self.addCleanup(ctx.stop)
        self.space = p.default()
        self.lib = self.space / "private"
        self.host = "codex"

    def cli(self, tool, *args, fail=False):
        r = subprocess.run([sys.executable, "-I", "-B", "-S", str(ROOT / "scripts" / tool), *args],
                           capture_output=True, cwd=self.home, timeout=12)
        self.assertEqual(bool(r.returncode), fail, r.stderr[:120])
        return json.loads(r.stdout or r.stderr)

    def test_install_gives_choices_without_writing_learner_data(self):
        result = self.cli("adapters.py", "install", "codex", "--apply")
        self.assertEqual(result["learner"]["state"], "first")
        self.assertIn("长期", result["learner"]["next"])
        self.assertEqual(self.cli("profile.py", "status", "--host", "codex")["state"], "first")
        self.assertEqual(self.cli("experience.py", self.lib, "list"), [])
        self.cli("profile.py", "init", "--mode", "local", "--host", "shared", "--use", "background")
        self.assertFalse(self.space.exists())

    def test_shared_and_exceptions(self):
        p.init("shared","local",["background","methods"],apply=True)
        self.assertFalse(self.lib.exists())
        doc = self.space / "profile/learner-profile.md"
        doc.write_text("not in status", "utf8")
        for client in ("codex", "workbuddy", "claude", "pi"):
            s = p.status(client)
            self.assertEqual(s["state"], "linked")
            self.assertEqual(s["paths"]["background"], str(doc.parent))
            self.assertNotIn("library", s["paths"])
            self.assertNotIn("not in status", str(s))
        p.init("workbuddy","session",[],apply=True)
        self.assertNotIn("paths",p.status("workbuddy"))
        self.assertNotIn("paths",p.status())
        with self.assertRaises(ValueError):
            p.init("shared","local",["library"],apply=True)
        p.init("shared","local",["library"],apply=True,replace=True)
        self.assertTrue(doc.is_file())
        self.assertEqual(p.status("workbuddy")["state"],"session")
        self.assertNotIn("background",p.status("codex")["paths"])

    def test_old_library_new_client_and_closed_receipt(self):
        def run(*args):
            return self.cli("experience.py", self.lib, *args)
        one = run("once","--title","feedback","--when","practice","--source","A",
                  "--proposal","feedback after opening","--quote","OK")
        self.assertEqual(p.status("claude")["state"],"review")
        p.init("shared","local",["library"],apply=True)
        directory = p.status("workbuddy")["paths"]["library"]
        self.assertEqual(self.cli("experience.py",directory,"list")[0]["key"],one["key"])
        run("finish",one["key"],"--result","done")
        run("keep","own","--rev","0","--title","practice","--when","only on request",
            "--detail","try first","--source","B","--quote","keep it")
        self.assertEqual([i["key"] for i in run("list")],["own"])
        dest = self.home / "backup"
        facts = p.copy_library(self.lib,dest)
        self.assertEqual(facts["events"],3)
        self.assertFalse(dest.exists())
        p.copy_library(self.lib,dest,True)
        self.assertEqual(p.inspect_library(dest),p.inspect_library(self.lib))
        self.assertEqual(self.cli("experience.py",dest,"history",one["key"]),run("history",one["key"]))
        with self.assertRaises(ValueError):
            p.copy_library(self.lib,dest,True)
        self.lib.rename(self.home / "moved")
        self.assertEqual(p.status("codex")["state"],"review")
        self.assertFalse(self.lib.exists())

    def test_future_database_rejected(self):
        self.lib.mkdir(parents=True)
        db = self.lib/"library.sqlite3"
        p.log.initialize(db)
        conn = sqlite3.connect(db)
        conn.execute("PRAGMA user_version = 999")
        conn.close()
        before = db.read_bytes()
        self.cli("experience.py",self.lib,"list",fail=True)
        with self.assertRaises(ValueError):
            p.init("shared","local",["library"],apply=True)
        self.assertEqual(before,db.read_bytes())
        self.assertFalse(p.connection("shared").exists())

    def fixture(self):
        base = self.home/"clean"
        for rel in a.FILES:
            (base/rel).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/rel,base/rel)
        note = '---\nname: knowledge-guide\nmetadata:\n  version: "3.4.0"\n---\nOriginal lesson\n'
        (base/"SKILL.md").write_text(note,"utf8")
        target = self.home/"mine"
        shutil.copytree(base,target)
        (target/"SKILL.md").write_text(note.replace("Original","Modified"),"utf8")
        (target/"references/learner-profile.md").write_text("synthetic learner","utf8")
        (target/"local-extra").write_text("keep","utf8")
        return target,base

    def test_review_protects_local_edits_and_rollback(self):
        t,b = self.fixture()
        original = (t/"SKILL.md").read_bytes()
        plan = u.inspect(t,b,self.space)
        self.assertFalse(self.space.exists())
        q = Path(u.prepare(plan)["review"])
        with self.assertRaises(ValueError):
            u.apply(t,self.space,q)
        self.assertEqual((t/"SKILL.md").read_bytes(),original)
        (q/"decisions.json").write_bytes(a.encode({"SKILL.md":"methods","references/learner-profile.md":"move"}))
        (q/"approved.md").write_text("ask for a counterexample first","utf8")
        u.apply(t,self.space,q)
        self.assertEqual((t/"SKILL.md").read_bytes(),(ROOT/"SKILL.md").read_bytes())
        self.assertFalse((t/"references/learner-profile.md").exists())
        self.assertEqual((t/"local-extra").read_text(),"keep")
        self.assertEqual(p.status("codex")["state"],"review")
        guide=self.space/"customizations/guide.md"
        self.assertIn("counterexample",guide.read_text())
        self.assertEqual(u.restore(t,self.space,q,False)["action"],"preview")
        data = guide.read_bytes()
        guide.write_text("new","utf8")
        with self.assertRaises(ValueError):
            u.restore(t,self.space,q,True)
        guide.write_bytes(data)
        u.restore(t,self.space,q,True)
        self.assertEqual((t/"SKILL.md").read_bytes(),original)
        self.assertTrue((t/"references/learner-profile.md").is_file())

    def test_review_drift_and_overlap(self):
        self.assertEqual(u.merge("a\nb\nc\n","A\nb\nc\n","a\nb\nC\n"),"A\nb\nC\n")
        self.assertIsNone(u.merge("a\n","A\n","x\n"))
        t,b = self.fixture()
        q=Path(u.prepare(u.inspect(t,b,self.space))["review"])
        (t/"SKILL.md").write_text("modified after review","utf8")
        with self.assertRaises(ValueError):
            u.apply(t,self.space,q)
        self.assertFalse((q/"backup").exists())


if __name__ == "__main__":
    unittest.main()
