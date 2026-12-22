"""No accounts, client configuration, or model calls. Run with unittest discover."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENVS = dict(codex="CODEX_THREAD_ID", claude="CLAUDE_CODE_SESSION_ID",
            workbuddy="CODEBUDDY_SESSION_ID", codebuddy="CODEBUDDY_SESSION_ID",
            qoder="QODER_SESSION_ID", minimax=None)
SID = "00000000-1111-4000-baaa-000000000000"


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="kg 课程 ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if k.upper() in
                    ("WINDIR", "SYSTEMROOT", "PATH", "PATHEXT", "COMSPEC", "TEMP", "TMP")}
        self.env.update(HOME=tmp.name, USERPROFILE=tmp.name)
        self.base = self.home / ".codex"
        self.skill = self.base / "skills/knowledge-guide"

    def select(self, host):
        self.host = host
        self.base = self.home / ("." + host)
        self.skill = self.base / "skills/knowledge-guide"
        if not self.skill.exists():
            self.skill.mkdir(parents=True)
            shutil.copy2(ROOT / "SKILL.md", self.skill)
            shutil.copytree(ROOT / "scripts", self.skill / "scripts", ignore=shutil.ignore_patterns("__pycache__"))

    def runpy(self, script, *args, payload=None, sid=None, fail=False, env=None):
        e = self.env.copy()
        if sid and ENVS.get(self.host):
            e[ENVS[self.host]] = sid
        e.update(env or {})
        r = subprocess.run([sys.executable, "-I", "-B", "-S", str(script), *args], cwd=self.home,
                           input=json.dumps(payload).encode(), env=e, capture_output=True, timeout=10)
        self.assertEqual(bool(r.returncode), fail, r.stderr.decode() + r.stdout.decode()[:200])
        return r.stdout.decode().replace("\r\n", "\n")

    def event(self, sid=SID, **more):
        fields = dict(session_id=sid, source="compact", hook_event_name="SessionStart",
                      transcript_path="NEVER_OPEN", prompt="NEVER_PRINT")
        fields.update(more)
        raw = self.runpy(self.skill / "scripts/classroom.py", "hook", self.host, payload=fields)
        self.assertNotIn("NEVER_", raw)
        return json.loads(raw).get("hookSpecificOutput", {}).get("additionalContext", "")

    def teacher(self, *args, sid=SID):
        script = self.skill / "scripts/classroom.py"
        out = self.runpy(script, "--host", self.host, *args, sid=sid)
        state = json.loads(out.splitlines()[0])
        if state["state"] == "pair":
            token = state["nonce"]
            self.assertIn(token, out.splitlines()[1])
            self.assertFalse(self.event(sid, hook_event_name="PreToolUse", source=None,
                                        tool_name="bash", tool_input={"command": out.splitlines()[1]}))
            out = self.runpy(script, "--host", self.host, "link", token)
            state = json.loads(out.splitlines()[0])
        return state, out

    def test_no_unconditional_completion_message(self):
        self.assertNotIn("只简短告诉学生已备好", (ROOT / "scripts/classroom.py").read_text("utf8"))
        self.assertIn("进度和终稿都留空", (ROOT / "references/classroom.md").read_text("utf8"))

    def test_contract(self):
        for host in ENVS:
            with self.subTest(host=host):
                self.select(host)
                self.assertFalse(self.event())
                self.assertFalse((self.base / "knowledge-guide").exists())
                self.assertEqual(self.teacher("start")[0]["state"], "active")
                for ev in (dict(source="resume"), dict(source="startup"), dict(agent_id="child"),
                           dict(sid=SID + "1"), dict(source="clear"), dict(hook_event_name="PostCompact"),
                           dict(source="compact", success=False), dict(parent_session_id=SID + "x")):
                    self.assertFalse(self.event(**ev))
                self.assertEqual(self.teacher("status")[0]["state"], "active")
                extra = dict(agent_type="main", agent_id=SID) if host in ("workbuddy", "codebuddy") else {}
                msg = self.event(**extra)
                ticket = re.search(r"压缩后恢复 ([0-9a-f]{24})", msg)[1]
                self.assertIn(ticket, self.event())
                state, full = self.teacher("begin", ticket)
                self.assertEqual(state["state"], "preparing")
                self.assertIn((ROOT / "SKILL.md").read_text("utf8"), full)
                self.assertIn("重备已开始", self.event())
                reply, _ = self.teacher("finish", ticket)
                self.assertEqual(reply["state"], "active")
                self.assertIn("已约好静默且宿主允许时留空", reply["handoff"])
                self.assertIn("下一轮", reply["handoff"])
                self.assertEqual(self.teacher("begin", ticket)[0]["state"], "stale")
                self.teacher("end")
                self.assertFalse(self.event())
                self.assertNotIn(SID.encode(), (self.base / "knowledge-guide/classrooms-v1.sqlite3").read_bytes())

    def test_pair_is_local_short_lived_and_one_use(self):
        self.select("minimax")
        p = self.skill / "scripts/classroom.py"
        args = ("--host", self.host)
        out = self.runpy(p, *args, "start")
        line = out.splitlines()[1]
        n = json.loads(out.splitlines()[0])["nonce"]
        def use(ok=False):
            return self.runpy(p, *args, "link", n, fail=not ok)
        use()
        for changes in [dict(agent_id="child"), dict(tool_name="read"),
                        dict(tool_input={"command": "echo " + line})]:
            self.event(**dict(dict(hook_event_name="PreToolUse", tool_name="bash",
                                   tool_input={"command": line}), **changes))
            use()
        self.event(hook_event_name="PreToolUse", tool_name="bash", tool_input={"command": line})
        self.assertIn("active", use(True))
        use()
        self.assertTrue(self.event())

    def test_320_registered_codex_and_host_separation(self):
        self.select("codex")
        db = self.base / "knowledge-guide/classrooms-v1.sqlite3"
        db.parent.mkdir()
        con = sqlite3.connect(db)
        old = "ab" * 12
        with con:
            con.execute("CREATE TABLE classes (k TEXT PRIMARY KEY, phase TEXT NOT NULL, ticket TEXT)")
            con.execute("INSERT INTO classes VALUES (?, 'pending', ?)",
                        (hashlib.sha256(("kg-class-v1/" + SID).encode()).hexdigest(), old))
        con.close()
        self.assertIn(old, self.event())
        self.select("claude")
        self.assertFalse(self.event())
        self.teacher("start")
        self.assertNotIn(old, self.event())
        self.select("codex")
        self.assertEqual(self.teacher("begin", old)[0]["state"], "preparing")
        self.assertEqual(self.teacher("finish", old)[0]["state"], "active")


if __name__ == "__main__":
    unittest.main()
