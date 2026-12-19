import importlib.util
import json
from pathlib import Path
import subprocess
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import adapters as a


class Native(unittest.TestCase):
    def test_factories(self):
        with tempfile.TemporaryDirectory(prefix="kg 插件 ") as tmp:
            env = {k: v for k, v in os.environ.items() if k.upper() in
                   ("WINDIR", "SYSTEMROOT", "PATH", "PATHEXT", "COMSPEC", "TEMP", "TMP")}
            env.update(HOME=tmp, USERPROFILE=tmp)
            with patch.dict(os.environ, env, clear=True):
                for name in a.PLUGINS:
                    with self.subTest(host=name):
                        self.assertEqual(a.manage(name, "install")["status"], "preview")
                        self.assertFalse(a.home(name).exists())
                        info = a.manage(name, "install", True)
                        path = Path(info["config"])
                        self.assertTrue(path.exists())
                        self.assertTrue(a.manage(name, "check")["configured"])
                        self.assertEqual(a.manage(name, "install", True)["changed_files"], 0)
                        if name == "hermes":
                            self.hermes(path)
                        else:
                            subprocess.run(["node", ROOT / "tests/native.mjs", name, sys.executable,
                                            str(a.skill(name)), str(path)], check=True, timeout=55)
                        before = path.read_bytes()
                        path.write_bytes(before + b"\n")
                        with self.assertRaises(ValueError):
                            a.manage(name, "uninstall", True)
                        path.write_bytes(before)
                        a.manage(name, "uninstall", True)
                        self.assertFalse(path.exists())
                        self.assertFalse(a.manage(name, "check")["configured"])

    def hermes(self, path):
        spec = importlib.util.spec_from_file_location("kg_hermes_test", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        hooks = {}
        mod.register(type("Ctx", (), {"register_hook": staticmethod(hooks.__setitem__)})())
        def cli(*args):
            result = subprocess.check_output([sys.executable, "-I", "-B", "-S",
                    a.skill("hermes") / "scripts/classroom.py", "--host", "hermes", *args], timeout=10)
            return result.decode().splitlines()
        def teacher(sid, *args):
            state, line, *_ = cli(*args)
            hooks["pre_tool_call"]("terminal", dict(command=line), sid)
            return json.loads(cli("link", json.loads(state)["nonce"])[0])
        sid = "prior-01"
        post = hooks["post_compaction"]
        take = hooks["pre_llm_call"]
        self.assertEqual(teacher(sid, "start")["state"], "active")
        post(sid, "prune_tool_results")
        self.assertIsNone(take(sid))
        new = "after-01"
        post(new, "summarize", old_session_id=sid)
        self.assertIsNone(take(sid))
        message = take(new)["context"]
        self.assertIn("--host hermes", message)
        self.assertIsNone(take(new))
        st = teacher(new, "status")
        self.assertIn(st["ticket"], message)
        self.assertEqual(teacher(new, "begin", st["ticket"])["state"], "preparing")
        self.assertEqual(teacher(new, "finish", st["ticket"])["state"], "active")
        self.assertEqual(teacher(sid, "status")["state"], "inactive")


if __name__ == "__main__":
    unittest.main()
