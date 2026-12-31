"""Local Knowledge Guide 3.3 adapter. Queue only. Never create/resume a thread or issue a model request."""

from pathlib import Path
import contextlib
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import threading
import time
import uuid

BASE = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex")).resolve()
DIR = BASE / "knowledge-guide"
SKILL = (BASE / "skills/knowledge-guide").resolve()
# A fixed CLI path can be passed after the script. Never discover a program in
# the lesson directory or accept a command from the event payload.
CLI = (
    Path(sys.argv[1])
    if len(sys.argv) == 2
    else Path.home() / "AppData/Local/Programs/OpenAI/Codex/bin/codex.exe"
)
NOTICE = "Knowledge Guide · 手动压缩后自动接续。请原会话老师立即静默完成本次重新备课，按当前恢复编号检查状态并完成 begin、重读与重备、finish。若已完成请勿重复。只备课，不推进教学，完成后简短确认。若用户已撤销、换任务或结束课程，服从用户最新要求。"


def api():
    here = Path(__file__).resolve()
    packaged = SKILL / "scripts/compact_wake.py"
    if here != packaged and (
        here != DIR / "compact_wake.py" or here.read_bytes() != packaged.read_bytes()
    ):
        raise RuntimeError("unexpected adapter location")
    if DIR.resolve() != DIR:
        raise RuntimeError("installation")
    spec = importlib.util.spec_from_file_location(
        "kg_room", SKILL / "scripts/classroom.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def deliver(sid, turn, ticket):
    # The queue is shared across clients for this local Codex account. Only the
    # original host consumes it. This helper cannot start, resume, or fork a chat.
    if not CLI.is_absolute() or not CLI.is_file():
        raise RuntimeError("missing Codex executable")
    ident = str(uuid.uuid5(uuid.NAMESPACE_URL, "kg/compact/" + sid + "/" + turn))
    msg = NOTICE + " 恢复编号 " + ticket + "。"
    env = os.environ.copy()
    for k in ("CODEX_THREAD_ID", "CODEX_TURN_ID"):
        env.pop(k, None)
    proc = subprocess.Popen(
        [str(CLI), "app-server", "--stdio"],
        cwd=DIR,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    timer = threading.Timer(9, proc.kill)
    timer.daemon = True
    timer.start()

    def send(body):
        proc.stdin.write((json.dumps(body) + "\n").encode())
        proc.stdin.flush()

    def call(i, m, p):
        send(dict(id=i, method=m, params=p))
        for line in proc.stdout:
            a = json.loads(line)
            if a.get("id") == i:
                if "error" in a:
                    raise RuntimeError("rpc")
                return a["result"]
        raise RuntimeError("closed")

    try:
        call(
            1,
            "initialize",
            dict(
                clientInfo=dict(name="kg_compact_queue", version="1.0"),
                capabilities=dict(experimentalApi=True),
            ),
        )
        send({"method": "initialized"})
        r = call(
            2,
            "thread/queue/add",
            dict(
                threadId=sid,
                clientUserMessageId=ident,
                input=[dict(type="text", text=msg, text_elements=[])],
            ),
        )
        if r["queuedSubmission"]["clientUserMessageId"] != ident:
            raise RuntimeError("receipt")
    finally:
        with contextlib.suppress(OSError):
            proc.stdin.close()
        try:
            proc.wait(1)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(2)
        timer.cancel()
        proc.stdout.close()


def warning(s):
    return {"systemMessage": "Knowledge Guide · " + s}


def handle(p):
    ev = p.get("hook_event_name")
    if ev not in ("PostCompact", "Stop") or p.get("agent_id") or p.get("agent_type"):
        return {}
    if not (DIR / "classrooms-v1.sqlite3").is_file():
        return {}
    path = DIR / "compact-wake.sqlite3"
    if DIR.resolve() != DIR or path.resolve() != path:
        raise RuntimeError("storage")
    if ev == "Stop" and not path.is_file():
        return {}
    if ev == "PostCompact" and p.get("trigger") not in ("manual", "auto"):
        return {}
    sid = p.get("session_id")
    turn = p.get("turn_id")
    if not sid or not turn:
        return {}
    mod = api()
    if not mod.ID.fullmatch(sid) or not mod.ID.fullmatch(turn):
        return {}
    key = mod.session_key(sid)
    state = mod.change("status", sid)
    if state["state"] == "inactive":
        return {}
    if state["state"] == "active" and ev == "Stop":
        with contextlib.closing(sqlite3.connect(path, timeout=2)) as db, db:
            db.execute(
                "UPDATE wake SET phase='confirmed',updated=? WHERE k=? AND phase IN ('queued','auto','retry','failed','exhausted')",
                (int(time.time()), key),
            )
        return {}
    now = int(time.time())
    with contextlib.closing(sqlite3.connect(path, timeout=2)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS wake(k TEXT PRIMARY KEY, turn TEXT, ticket TEXT, phase TEXT, updated INTEGER)"
        )
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT turn,ticket,phase,updated FROM wake WHERE k=?", (key,)
        ).fetchone()
        if ev == "Stop":
            if not row or row[1] != state.get("ticket") or now - row[3] > 3600:
                return {}
            if row[2] not in ("queued", "auto", "retry"):
                return {}
            if row[2] == "auto" and turn != row[0]:
                return {}
            if row[2] == "retry" or p.get("stop_hook_active"):
                db.execute(
                    "UPDATE wake SET phase='exhausted',updated=? WHERE k=?", (now, key)
                )
                return warning("本次重备没有收到 finish 回执，已停止自动重试。")
            db.execute("UPDATE wake SET phase='retry',updated=? WHERE k=?", (now, key))
            return {
                "decision": "block",
                "reason": "Knowledge Guide · 本次重备未收到完成回执。仅在原课程仍有效时，核实当前状态并接续静默备课。未完成不要回执。用户明确暂停、结束或改变任务时遵从其要求。仅自动重试一次。",
            }
        if (
            row
            and row[0] == turn
            and (p.get("trigger") == "manual" or row[1] == state.get("ticket"))
        ):
            return {}
        state = mod.change("signal", sid)
        if state["state"] not in ("pending", "preparing"):
            return {}
        ticket = state["ticket"]
        phase = "sending" if p.get("trigger") == "manual" else "auto"
        db.execute(
            "INSERT OR REPLACE INTO wake VALUES(?,?,?,?,?)",
            (key, turn, ticket, phase, now),
        )
        db.execute("DELETE FROM wake WHERE updated<?", (now - 30 * 86400,))
    # Release the write lock before starting a subprocess. An unrelated class
    # must not have to wait for this host's queue.
    if phase == "sending":
        try:
            deliver(sid, turn, ticket)
            phase = "queued"
        except Exception:
            phase = "failed"
        with contextlib.closing(sqlite3.connect(path, timeout=2)) as db, db:
            db.execute(
                "UPDATE wake SET phase=? WHERE k=? AND turn=? AND ticket=? AND phase='sending'",
                (phase, key, turn, ticket),
            )
        if phase == "failed":
            return warning(
                "手动压缩后的原会话消息未确认入队，已保留重备状态。下次接续时请先检查。"
            )
    return {}


if __name__ == "__main__":
    try:
        # Stop can carry a long assistant response. Discard all unneeded fields.
        payload = json.load(sys.stdin.buffer)
        result = handle(
            {
                k: payload.get(k)
                for k in (
                    "hook_event_name",
                    "agent_type",
                    "agent_id",
                    "session_id",
                    "turn_id",
                    "trigger",
                    "stop_hook_active",
                )
            }
        )
    except Exception:
        result = warning("压缩接续检查未成功，未认定备课完成。")
    print(json.dumps(result))
