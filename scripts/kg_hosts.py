"""Local host boundaries for classroom.py. No settings, prompts or transcript lookups."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from contextlib import closing
from typing import NamedTuple


class Host(NamedTuple):
    directory: str
    session: str
    override: str = ""
    settings: str = "settings.json"
    tools: tuple = ()


HOSTS = {
    "codex": Host(".codex", "CODEX_THREAD_ID", "CODEX_HOME", "hooks.json"),
    "claude": Host(".claude", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CONFIG_DIR"),
    "workbuddy": Host(".workbuddy", "CODEBUDDY_SESSION_ID", "WORKBUDDY_CONFIG_DIR"),
    "codebuddy": Host(".codebuddy", "CODEBUDDY_SESSION_ID", "CODEBUDDY_CONFIG_DIR"),
    "qoder": Host(".qoder", "QODER_SESSION_ID", tools=("Bash", "PowerShell", "bash")),
    "minimax": Host(".minimax", "", settings="hooks.json", tools=("bash",)),
    "pi": Host(".pi/agent", "", "PI_CODING_AGENT_DIR", tools=("bash",)),
    "omp": Host(".omp/agent", "", "OMP_AGENT_DIR", tools=("bash",)),
    "openclaw": Host(".openclaw", "", "OPENCLAW_STATE_DIR", tools=("exec", "bash")),
    "opencode": Host(".config/opencode", "", "OPENCODE_CONFIG_DIR", tools=("bash", "shell")),
    "hermes": Host(".hermes", "", "HERMES_HOME", tools=("terminal",)),
}
PLUGINS = ("pi", "omp", "openclaw", "opencode", "hermes")
BUDDY = ("workbuddy", "codebuddy")
ID = re.compile(r"[A-Za-z0-9_-]{8,128}")
OPAQUE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@-]{0,191}")
NONCE = re.compile(r"[a-f0-9]{32}")


def identify():
    names = [k for k, h in HOSTS.items() if h.session and os.getenv(h.session)]
    if "workbuddy" in names:
        wb = os.getenv("WORKBUDDY_CONFIG_DIR") or Path(os.getenv("CODEBUDDY_CONFIG_DIR", "")).name == ".workbuddy"
        names.remove("codebuddy" if wb else "workbuddy")
    if len(names) != 1:
        raise ValueError("无法唯一确定客户端。按本机接续说明指定 --host，别猜会话编号。")
    return names[0]


def home(name):
    h = HOSTS[name]
    loc = os.getenv(h.override) if h.override else None
    if name == "workbuddy" and not loc and Path(os.getenv("CODEBUDDY_CONFIG_DIR", "")).name == ".workbuddy":
        loc = os.environ["CODEBUDDY_CONFIG_DIR"]
    if name == "opencode" and not loc and os.getenv("XDG_CONFIG_HOME"):
        loc = Path(os.environ["XDG_CONFIG_HOME"]) / "opencode"
    base = Path(loc) if loc else Path.home() / h.directory
    if not base.is_absolute():
        raise ValueError("客户端主目录须为绝对路径。")
    return base.resolve()


def skill(name):
    return home(name) / "skills" / "knowledge-guide"


def storage(name, root):
    base = home(name)
    if skill(name).resolve() != root:
        raise ValueError("仅已安装的当前客户端技能可登记。副本请直接读入口。")
    folder = base / "knowledge-guide"
    path = folder / "classrooms-v1.sqlite3"
    if path.resolve() != path or folder.is_symlink() or path.is_symlink():
        raise ValueError("课堂状态文件必须在当前客户端主目录内。")
    return path


def key_for(name, sid):
    pattern = ID if name == "codex" else OPAQUE_ID
    if not isinstance(sid, str) or not pattern.fullmatch(sid):
        raise ValueError("未取得有效的当前会话标识，不登记。")
    # Keep the original Codex namespace and per-installation database.
    prefix = "kg-class-v1/" if name == "codex" else "kg-class-v2/" + name + "/"
    return hashlib.sha256((prefix + sid).encode("ascii")).hexdigest()


def main_session(name, payload):
    if not isinstance(payload, dict) or any(payload.get(k) for k in (
            "parent_session_id", "parentSessionId", "subagent_id", "is_subagent", "isSubagent", "error")):
        return False
    if payload.get("success") is False or payload.get("cancelled"):
        return False
    agent = payload.get("agent_id")
    if name in BUDDY:
        # Tencent also sends the speaker label on a root session. A child's
        # store ID differs from the parent's session_id even if the name is identical.
        return not agent or agent == payload.get("session_id")
    return not agent and not payload.get("agent_type")


def _pairing(path, create=False):
    if create:
        path.parent.mkdir(mode=0o700, exist_ok=True)
    db = sqlite3.connect(path.as_uri() + ("?mode=rwc" if create else "?mode=rw"),
                         uri=True, timeout=1.0)
    return db


def pair(path, name, action, ticket, course=None):
    """A shell with no session env can ask its own PreToolUse hook to identify it.

    No directory guesses. No per-session startup text. Only an explicit, short-lived
    challenge can be stamped. The hook never executes the command it observes.
    """
    nonce = secrets.token_hex(16)
    with closing(_pairing(path, True)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS pairing (nonce TEXT PRIMARY KEY, host TEXT, "
                   "expires INTEGER, verb TEXT, ticket TEXT, k TEXT)")
        db.execute("DELETE FROM pairing WHERE expires <= ?", (time.time(),))
        db.execute("CREATE TABLE IF NOT EXISTS pair_courses (nonce TEXT PRIMARY KEY, course TEXT)")
        db.execute("DELETE FROM pair_courses WHERE nonce NOT IN (SELECT nonce FROM pairing)")
        if course:
            db.execute("INSERT INTO pair_courses VALUES (?,?)", (nonce, course))
        db.execute("INSERT INTO pairing VALUES (?,?,?,?,?,NULL)",
                   (nonce, name, int(time.time()) + 120, action, ticket))
    return nonce


def link_command(name, nonce):
    path = Path(__file__).resolve().with_name("classroom.py").as_posix()
    if re.search(r'[\x00-\x1f"$%!\x60\\]', path):
        raise ValueError("请从不含 shell 特殊符号的安装目录配对。")
    return f'python -I -B -S "{path}" --host {name} link {nonce}'


def stamp(name, root, payload):
    h = HOSTS[name]
    if not h.tools or payload.get("tool_name") not in h.tools:
        return
    fields = payload.get("tool_input")
    cmd = fields.get("command") if isinstance(fields, dict) else None
    if not isinstance(cmd, str):
        return
    nonce = cmd.strip()[-32:]
    if not NONCE.fullmatch(nonce) or cmd.strip() != link_command(name, nonce):
        return
    path = storage(name, root)
    if not path.is_file():
        return
    key = key_for(name, payload.get("session_id"))
    with closing(_pairing(path)) as db, db:
        db.execute("UPDATE pairing SET k=? WHERE nonce=? AND host=? AND expires>? AND k IS NULL",
                   (key, nonce, name, time.time()))


def consume(path, name, nonce):
    if not HOSTS[name].tools or not NONCE.fullmatch(nonce):
        raise ValueError("无效的临时配对。")
    with closing(_pairing(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT k,verb,ticket FROM pairing WHERE nonce=? AND host=? AND expires>?",
                         (nonce, name, time.time())).fetchone()
        if not row or not row[0]:
            raise ValueError("当前客户端未确认本次配对。检查工具 Hook 或按入口手动备课。")
        db.execute("DELETE FROM pairing WHERE nonce=?", (nonce,))
        course = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pair_courses'").fetchone():
            course = db.execute("SELECT course FROM pair_courses WHERE nonce=?", (nonce,)).fetchone()
            db.execute("DELETE FROM pair_courses WHERE nonce=?", (nonce,))
    return (*row, course[0] if course else None)
