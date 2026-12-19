import json
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import adapters as a


class Install(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="kg profile 中国 ")
        self.addCleanup(t.cleanup)
        p = patch.dict(os.environ, {"USERPROFILE": t.name, "HOME": t.name}, clear=True)
        p.start()
        self.addCleanup(p.stop)

    def test_lifecycle(self):
        for name in a.HOSTS.keys() - set(a.PLUGINS):
            with self.subTest(host=name):
                root = a.home(name)
                self.assertEqual(a.manage(name, "install")["status"], "preview")
                self.assertFalse(root.exists())
                root.mkdir(parents=True)
                file = root / a.HOSTS[name].settings
                other = {"matcher": "startup", "hooks": [{"type": "command", "command": "old"}]}
                old = {"hooks": {"SessionStart": [other]}, "unrelated": [False, "甲"]}
                source = json.dumps(old).encode()
                file.write_bytes(source)
                res = a.manage(name, "install", True)
                self.assertEqual((Path(res["backup"]) / str(len(a.FILES))).read_bytes(), source)
                self.assertTrue(a.manage(name, "check")["configured"])
                self.assertEqual(a.manage(name, "install", True)["changed_files"], 0)
                cfg = json.loads(file.read_bytes())
                self.assertEqual(cfg["hooks"]["SessionStart"][0], other)
                self.assertEqual(len(cfg["hooks"]["SessionStart"]), 2)
                cfg["hooks"]["SessionStart"].append({"matcher": "resume", "hooks": []})
                cfg["unrelated"].append("changed")
                file.write_bytes(a.encode(cfg))
                self.assertEqual(a.manage(name, "install", True)["changed_files"], 0)
                a.manage(name, "uninstall", True)
                old["unrelated"].append("changed")
                old["hooks"]["SessionStart"].append({"matcher": "resume", "hooks": []})
                self.assertEqual(json.loads(file.read_bytes()), old)
                self.assertFalse(a.manage(name, "check")["configured"])
                self.assertTrue(a.skill(name).is_dir())
                self.assertTrue(a.manage(name, "install", True)["changed_files"] > 0)

    def test_guardrails(self):
        h = a.home("claude")
        h.mkdir()
        f = h / "settings.json"
        for b in (b'{"hooks":null}', b'{"hooks":{"SessionStart":{}}}', b'bad',
                  b'{"x":1, "x":2}', b'{"hooks":{"SessionStart":[{"command":"other classroom.py"}]}}'):
            f.write_bytes(b)
            with self.assertRaises(ValueError):
                a.manage("claude", "install", True)
            self.assertEqual(f.read_bytes(), b)
            self.assertFalse(a.skill("claude").exists())
        f.write_bytes(b'{}')
        a.manage("claude", "install", True)
        p = a.skill("claude") / "scripts/classroom.py"
        p.write_bytes(b"custom")
        with self.assertRaises(ValueError):
            a.manage("claude", "install", True)
        self.assertEqual(p.read_bytes(), b"custom")
        f.write_bytes(f.read_bytes().replace(b"classroom.py", b"changed.py"))
        with self.assertRaises(ValueError):
            a.manage("claude", "uninstall", True)

    def test_rollback_and_preserve_original_config(self):
        d = a.home("workbuddy")
        d.mkdir()
        f = d / "settings.json"
        src = b'{"theme":"dark"}'
        f.write_bytes(src)
        atomic = a.atomic
        def fail_at_receipt(p, data):
            if p.name == "adapter.json":
                raise OSError("simulated write failure")
            atomic(p, data)
        with patch.object(a, "atomic", side_effect=fail_at_receipt), self.assertRaises(OSError):
            a.manage("workbuddy", "install", True)
        self.assertEqual(f.read_bytes(), src)
        self.assertFalse((a.skill("workbuddy") / "SKILL.md").exists())
        self.assertEqual(a.manage("workbuddy", "install", True)["status"], "applied")
        self.assertTrue(a.manage("workbuddy", "check")["configured"])
        a.manage("workbuddy", "uninstall", True)
        self.assertEqual(f.read_bytes(), src)

    def test_external_configuration_is_not_owned(self):
        a.manage("codex", "install", True)
        (a.home("codex") / "knowledge-guide/adapter.json").unlink()
        path = a.home("codex") / "hooks.json"
        before = path.read_bytes()
        a.manage("codex", "install", True)
        a.manage("codex", "uninstall", True)
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
