"""Host-scoped root-class registration and one pending recovery per thread. Python 3.9+.

The hook never reads the transcript, lesson, private library or prompt. An
installed teacher reads the actual SKILL.md with begin. finish acknowledges
the teacher's work; it cannot measure learning. No network or model calls.
"""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "SKILL.md"
sys.path.insert(0, str(ROOT / "scripts"))
import kg_hosts as hosts

TICKET = re.compile(r"[a-f0-9]{24}")
PHASES = ("active", "pending", "preparing")


def pages(entry):
    """Keep each fallback response below even a 12 KB tool-output limit."""
    chunks, lines, size = [], [], 0
    for line in entry.splitlines(keepends=True):
        for offset in range(0, len(line), 1800):
            part = line[offset:offset+1800]
            n = len(part.encode("utf-8")) + part.count("\n")
            if lines and size + n > 8200:
                chunks.append("".join(lines))
                lines, size = [], 0
            lines.append(part)
            size += n
    if lines:
        chunks.append("".join(lines))
    return chunks


def compact(payload, name):
    if not hosts.main_session(name, payload):
        return {}
    event = payload.get("hook_event_name")
    if event == "PreToolUse":
        hosts.stamp(name, ROOT, payload)
        return {}
    key = hosts.key_for(name, payload.get("session_id"))
    path = hosts.storage(name, ROOT)
    if name in hosts.PLUGINS:
        if event == "KGCompacted":
            old = payload.get("old_session_id") if name == "hermes" else None
            old_key = hosts.key_for(name, old) if old else None
            queued = change("queue", key, path, old_key=old_key)
            return {"queued": True} if queued["state"] in ("pending", "preparing") else {}
        if event != "KGDeliver":
            return {}
        state = change("deliver", key, path)
    elif event == "SessionStart" and payload.get("source") == "compact":
        state = change("signal", key, path)
    else:
        return {}
    if state["state"] not in ("pending", "preparing"):
        return {}
    ticket = state["ticket"]
    # Paths are derived from this installed script. No transcript or course
    # supplied content is ever elevated into developer context.
    message = (
        f"Knowledge Guide · 仅对本会话仍在进行的系统教学有效。压缩后恢复 {ticket}。"
        "若任务已转向，按用户当前意图处理；旧的已完成唤醒无需重复。"
        f"本机技能根目录 {ROOT.as_posix()} 。"
    )
    cli = "python -I -B -S scripts/classroom.py"
    if name != "codex":
        cli += " --host " + name
        message += f"本次操作用 {cli}，保留宿主参数。若返回 pair，在同目录原样运行下一行。"
    if state["state"] == "pending":
        message += (
            f"继续教学前，从该目录运行 {cli} begin {ticket} "
            "完整读回 SKILL.md（max_output_tokens 18000；截断用 page 分段），按其中“重新认识这堂课”执行。"
            "只处理本次有效编号；如已在重备中，从未完成处接续。"
        )
    else:
        message += (
            "本次重备已开始。接着未完成的部分走，勿再次启动；若入口信息已丢失，"
            "只补所缺部分。参照 SKILL.md 的“重新认识这堂课”。"
        )
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": message}}


def change(action, key, path, requested=None, old_key=None):
    if requested is not None and not TICKET.fullmatch(requested):
        raise ValueError("恢复编号无效。")
    if action == "start":
        path.parent.mkdir(mode=0o700, exist_ok=True)
    elif not path.is_file():
        return {"state": "inactive"}
    # mode=rw prevents a delayed notification from recreating a removed file.
    uri = path.as_uri() + ("?mode=rwc" if action == "start" else "?mode=rw")
    with closing(sqlite3.connect(uri, uri=True, timeout=1.0)) as conn, conn:
        if action == "start":
            conn.execute("CREATE TABLE IF NOT EXISTS classes (k TEXT PRIMARY KEY,"
                         "phase TEXT NOT NULL,ticket TEXT)")
        if action not in ("status",):
            conn.execute("BEGIN IMMEDIATE")
        if action in ("queue", "deliver"):
            conn.execute("CREATE TABLE IF NOT EXISTS wakes (k TEXT PRIMARY KEY, ticket TEXT NOT NULL)")
        if action == "queue" and old_key and old_key != key:
            # Only an explicit, committed rotation may move this class. A
            # different active destination must never inherit the source.
            if conn.execute("SELECT 1 FROM classes WHERE k=?", (key,)).fetchone():
                return {"state": "inactive"}
            conn.execute("UPDATE classes SET k=? WHERE k=?", (key, old_key))
            conn.execute("DELETE FROM wakes WHERE k=?", (old_key,))
        if action == "end" and conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='wakes'").fetchone():
            conn.execute("DELETE FROM wakes WHERE k=?", (key,))
        if action == "end":
            conn.execute("DELETE FROM classes WHERE k=?", (key,))
            return {"state": "inactive"}
        if action == "start":
            conn.execute("INSERT OR IGNORE INTO classes VALUES (?, 'active', NULL)", (key,))
        row = conn.execute("SELECT phase,ticket FROM classes WHERE k=?", (key,)).fetchone()
        if not row:
            return {"state": "inactive"}
        phase, ticket = row
        if phase not in PHASES or (phase != "active" and
                                   (not isinstance(ticket, str) or not TICKET.fullmatch(ticket))):
            raise ValueError("本会话的恢复记录损坏。")
        if requested is not None and requested != ticket:
            return {"state": "stale"}
        deliver = False
        if action == "deliver":
            if not conn.execute("DELETE FROM wakes WHERE k=? AND ticket=?", (key, ticket)).rowcount:
                return {"state": "inactive"}
        if action in ("signal", "queue") and phase == "active":
            phase, ticket = "pending", secrets.token_hex(12)
        elif action == "begin" and phase in ("pending", "active"):
            # No argument is the teacher's independent decision to replan.
            phase, ticket, deliver = "preparing", ticket or secrets.token_hex(12), True
        elif action == "finish":
            if phase != "preparing" or requested is None:
                return {"state": "stale"}
            phase, ticket = "active", None
        if action == "queue":
            conn.execute("INSERT OR REPLACE INTO wakes VALUES (?,?)", (key, ticket))
        if action in ("begin", "finish") and conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='wakes'").fetchone():
            conn.execute("DELETE FROM wakes WHERE k=?", (key,))
        if row != (phase, ticket):
            conn.execute("UPDATE classes SET phase=?,ticket=? WHERE k=?", (phase, ticket, key))
        status = {"state": phase}
        if phase != "active":
            status["ticket"] = ticket
        if deliver:
            status["entry"] = ENTRY.read_text(encoding="utf-8-sig")
        return status


def main():
    # An unrelated session must never be blocked, or receive private details.
    if sys.argv[1:2] == ["hook"]:
        try:
            name = sys.argv[2] if len(sys.argv) == 3 else "codex"
            raw = sys.stdin.buffer.read(131073)
            if name not in hosts.HOSTS or len(sys.argv) > 3 or len(raw) > 131072:
                raise ValueError
            print(json.dumps(compact(json.loads(raw), name), ensure_ascii=True))
        except (OSError, RuntimeError, ValueError, sqlite3.Error):
            print("{}")
        return 0
    ap = argparse.ArgumentParser(description="只管理当前主会话的课内恢复，不读取私人库。")
    ap.add_argument("--host", choices=hosts.HOSTS)
    sub = ap.add_subparsers(dest="action", required=True)
    for verb in ("start", "status", "end"):
        sub.add_parser(verb)
    sub.add_parser("begin").add_argument("ticket", nargs="?")
    sub.add_parser("page", help="分段读本机 SKILL.md，不写入状态").add_argument("number", type=int)
    sub.add_parser("finish").add_argument("ticket")
    sub.add_parser("link").add_argument("nonce")
    args = ap.parse_args()
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8")
    try:
        if args.action == "page":
            parts = pages(ENTRY.read_text(encoding="utf-8-sig"))
            if not 1 <= args.number <= len(parts):
                ap.error(f"页码范围 1–{len(parts)}")
            print(f"SKILL.md · {args.number}/{len(parts)}")
            print(parts[args.number - 1], end="")
            return 0
        name = args.host or hosts.identify()
        path = hosts.storage(name, ROOT)
        action, ticket = args.action, getattr(args, "ticket", None)
        if action == "link":
            key, action, ticket = hosts.consume(path, name, args.nonce)
        else:
            spec = hosts.HOSTS[name]
            sid = os.getenv(spec.session) if spec.session else None
            if not sid and spec.tools:
                if ticket is not None and not TICKET.fullmatch(ticket):
                    raise ValueError("恢复编号无效。")
                if action != "start" and not path.is_file():
                    print('{"state":"inactive"}')
                    return 0
                nonce = hosts.pair(path, name, action, ticket)
                print(json.dumps({"state": "pair", "nonce": nonce}))
                print(hosts.link_command(name, nonce))
                print("请在同一会话、同一目录原样运行上一行（两分钟内有效）。")
                return 0
            key = hosts.key_for(name, sid)
        state = change(action, key, path, ticket)
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        print(f"课堂状态未确认。{error} 仍可按技能原文备课。", file=sys.stderr)
        return 1
    entry = state.pop("entry", None)
    print(json.dumps(state))
    if entry is not None:
        print(f"请读完整入口。若工具省略中间内容，用 page 1 至 page {len(pages(entry))} 分次补读。")
        print(entry)
        print(f"入口结束 · 仅在完成本次静默重备后回执 finish {state['ticket']}")
    elif state["state"] == "preparing":
        print("上次重备尚在进行。接续该编号，检查 SKILL.md 有无缺页，勿从头重复。")
    elif state["state"] == "pending":
        print(f"在继续上课前用 begin {state['ticket']} 读回完整入口。")
    elif state["state"] == "stale":
        print("旧唤醒或不匹配的编号已忽略。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
