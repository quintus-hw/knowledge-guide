import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import project as p


class Notes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        scope = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                           CODEX_THREAD_ID="isolated-notes-classroom",
                           CODEX_HOME=str(self.home / ".codex"))
        scope.start()
        self.addCleanup(scope.stop)
        self.root = self.home / "旧课"
        self.folder = self.root / "planning"
        self.folder.mkdir(parents=True)
        self.index = self.folder / "INDEX.md"
        self.index.write_text("# OLD_DECISION\n[状态](state.md) [教材](../source.md)\n", "utf8")
        self.state = self.folder / "state.md"
        self.state.write_text("[回](INDEX.md) [预留](../test.md)", "utf8")
        (self.root / "source.md").write_text("material", "utf8")
        (self.root / "test.md").write_bytes(b"\xffKEEP_CLOSED")
        self.key = p.kg_notes.shortcut(p.registry(self.root))

    def attach(self):
        view = p.notes(self.root, "attach")
        return p.notes(self.root, "attach", observed=view["fingerprint"], apply=True)

    def test_discover_and_preview(self):
        found = p.locate(self.root)
        self.assertEqual(found["unregistered"], ["planning/INDEX.md"])
        self.assertFalse(found["candidates"] or found["attached"])
        view = p.brief(self.root)
        self.assertFalse(view["registered"])
        self.assertEqual(len(view["notes"]), 2)
        self.assertEqual(view["source_paths"], ["source.md", "test.md"])
        self.assertNotIn("OLD_DECISION", str(p.evidence(self.root)))
        self.assertIn("OLD_DECISION", str(view))
        self.assertNotIn("KEEP_CLOSED", str(view))
        self.assertEqual(p.notes(self.root, "attach")["status"], "preview")
        self.assertFalse(self.key.parent.exists())
        with self.assertRaises(ValueError):
            p.open_project(self.root)

    def test_ambiguous(self):
        (self.root / "教案").mkdir()
        shutil.copyfile(self.index, self.root / "教案/INDEX.md")
        self.assertTrue(p.locate(self.root)["ambiguous"])
        with self.assertRaises(ValueError):
            p.brief(self.root)
        self.assertFalse(p.brief(self.root, index="planning/INDEX.md")["issues"])

    def test_identity_lookup_leaves_notes_closed(self):
        old = self.attach()
        with patch.object(p.kg_notes, "follow", side_effect=AssertionError("premature read")):
            self.assertEqual(p.open_project(self.root)["id"], old["id"])
        self.index.rename(self.folder / "other.md")
        with self.assertRaises(ValueError):
            p.open_project(self.root)

    def test_manual_edit(self):
        view = p.notes(self.root, "attach")
        self.state.write_text("new evidence", "utf8")
        with self.assertRaises(ValueError):
            p.notes(self.root, "attach", observed=view["fingerprint"], apply=True)
        self.assertFalse(self.key.exists())
        attached = self.attach()
        self.index.write_text("current\n[状态](state.md)", "utf8")
        self.assertIn("current", p.brief(self.root, attached["id"])["entry"])
        self.assertNotIn("current", self.key.read_text("utf8"))
        self.assertNotIn("evidence", self.key.read_text("utf8"))
        self.assertNotEqual(p.evidence(self.root)["fingerprint"], attached["fingerprint"])
        self.assertEqual(p.locate(self.folder)["attached"], [str(self.root)])
        with self.assertRaises(ValueError):
            p.commit(self.root, "init", patch={})

    def test_boundary(self):
        (self.home / "other.md").write_text("DO_NOT_OPEN", "utf8")
        self.state.write_text("[x](../../other.md) [x](%2E%2E/%2E%2E/other.md) [x](file:///raw)"
                              " [x](.hidden) [x](../gone.md)\n~~~\n[x](ignored.md)\n~~~\n", "utf8")
        view = p.brief(self.root)
        self.assertEqual(len(view["issues"]), 5)
        self.assertNotIn("DO_NOT_OPEN", str(view))
        with self.assertRaises(ValueError):
            self.attach()
        self.assertFalse(self.key.exists())

    def test_links_moved(self):
        old = self.attach()
        self.state.rename(self.folder / "renamed.md")
        self.assertTrue(p.brief(self.root, old["id"])["issues"])
        self.root.rename(self.home / "renamed")
        shutil.copytree(self.home / "renamed", self.root)
        with self.assertRaises(ValueError):
            p.evidence(self.root, old["id"])
        with self.assertRaises(ValueError):
            p.open_project(self.home / "renamed")

    def test_detach(self):
        old = self.attach()
        self.assertEqual(self.attach()["id"], old["id"])
        with self.assertRaises(ValueError):
            p.notes(self.root, "detach", expected="different", apply=True)
        p.notes(self.root, "detach", expected=old["id"])
        self.assertTrue(self.key.is_file())
        p.notes(self.root, "detach", expected=old["id"], apply=True)
        self.assertFalse(self.key.exists())
        self.assertTrue(self.index.is_file())
        with self.assertRaises(ValueError):
            p.brief(self.root, old["id"])
        self.assertNotEqual(old["id"], self.attach()["id"])

    def test_reserved_and_limits(self):
        (self.folder / "private").mkdir()
        self.state.write_text("z" * (1 + p.kg_notes.MAX_PAGE), "utf8")
        self.assertTrue(p.brief(self.root)["issues"])
        self.assertNotIn("private", str(p.brief(self.root)))
        self.state.write_text("[x](alias.md)", "utf8")
        os.link(self.root / "test.md", self.folder / "alias.md")
        self.assertEqual(p.brief(self.root)["issues"][0]["unresolved"], "alias.md")

    def test_cli_round_trip(self):
        installed = self.home / ".codex/skills/knowledge-guide"
        installed.mkdir(parents=True)
        shutil.copytree(SCRIPTS, installed / "scripts")
        shutil.copy2(SCRIPTS.parent / "SKILL.md", installed)
        def cli(script, *args, event=None):
            out = subprocess.run([sys.executable, "-I", "-B", "-S", installed / "scripts" / (script+".py"), *args],
                                 capture_output=True, input=json.dumps(event).encode(), timeout=10)
            self.assertEqual(out.returncode, 0, out.stderr.decode("utf8"))
            return json.JSONDecoder().raw_decode(out.stdout.decode("utf8"))[0]
        preview = cli("project", "attach", self.root)
        view = cli("project", "attach", self.root, "--observed", preview["fingerprint"], "--apply")
        idx = view["id"]
        cli("classroom", "start", "--project", self.root)
        event = dict(hook_event_name="SessionStart", source="compact",
                     session_id=os.environ["CODEX_THREAD_ID"], cwd=str(self.root))
        hook = cli("classroom", "hook", event=event)
        self.assertNotIn("OLD_DECISION", str(hook))
        self.assertIn("长期项目", str(hook))
        start = cli("classroom", "begin")
        self.assertEqual(set(start["project"]), {"root", "id"})
        self.assertNotIn("OLD_DECISION", str(cli("project", "evidence", self.root, "--expect", idx)))
        self.assertIn("OLD_DECISION", str(cli("project", "resume", self.root, "--expect", idx)))
        done = cli("classroom", "finish", start["ticket"])
        self.assertIn("下一轮", done["handoff"])
        self.assertEqual(cli("classroom", "status")["state"], "active")
        self.assertNotIn("handoff", cli("classroom", "finish", start["ticket"]))
        cli("classroom", "end")
        cli("project", "detach", self.root, "--expect", idx, "--apply")
        self.assertFalse(self.key.exists())
        self.assertFalse((self.folder / ".kg").exists())
