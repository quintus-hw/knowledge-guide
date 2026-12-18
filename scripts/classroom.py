"""Codex root-class registration and one pending recovery per thread. Python 3.9+.

The hook never reads the transcript, lesson, private library or prompt. An
installed teacher reads the actual SKILL.md with begin. finish acknowledges
the teacher's work; it cannot measure learning. No network or model calls.
"""
import argparse
import hashlib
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
ID = re.compile(r"[A-Za-z0-9_-]{8,128}")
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


def storage():
    base = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex"))
    if not base.is_absolute() or (base / "skills" / "knowledge-guide").resolve() != ROOT:
        raise ValueError("仅已安装的当前 Codex 技能可登记。副本请直接读入口。")
    base = base.resolve(strict=True)
    folder = base / "knowledge-guide"
    path = folder / "classrooms-v1.sqlite3"
    if path.resolve() != path or folder.is_symlink() or path.is_symlink():
        raise ValueError("课堂状态目录必须在当前 Codex 主目录内。")
    return path


def session_key(sid):
    if not isinstance(sid, str) or not ID.fullmatch(sid):
        raise ValueError("未取得当前 Codex 会话标识，不登记。")
    return hashlib.sha256(("kg-class-v1/" + sid).encode("ascii")).hexdigest()


def compact(payload):
    if not isinstance(payload, dict) or payload.get("hook_event_name") != "SessionStart":
        return {}
    if payload.get("source") != "compact" or payload.get("agent_id") or payload.get("agent_type"):
        return {}
    state = change("signal", payload.get("session_id"))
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
    if state["state"] == "pending":
        message += (
            f"继续教学前，从该目录运行 python -I -B -S scripts/classroom.py begin {ticket} "
            "完整读回 SKILL.md（max_output_tokens 18000；截断用 page 分段），按其中“重新认识这堂课”执行。"
            "只处理本次有效编号；如已在重备中，从未完成处接续。"
        )
    else:
        message += (
            "本次重备已开始。接着未完成的部分走，勿再次启动；若入口信息已丢失，"
            "只补所缺部分。参照 SKILL.md 的“重新认识这堂课”。"
        )
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": message}}


def change(action, sid, requested=None):
    key = session_key(sid)
    if requested is not None and not TICKET.fullmatch(requested):
        raise ValueError("恢复编号无效。")
    path = storage()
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
        if action == "signal" and phase == "active":
            phase, ticket = "pending", secrets.token_hex(12)
        elif action == "begin" and phase in ("pending", "active"):
            # No argument is the teacher's independent decision to replan.
            phase, ticket, deliver = "preparing", ticket or secrets.token_hex(12), True
        elif action == "finish":
            if phase != "preparing" or requested is None:
                return {"state": "stale"}
            phase, ticket = "active", None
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
    if sys.argv[1:] == ["hook"]:
        try:
            payload = json.loads(sys.stdin.buffer.read(1024 * 128))
            print(json.dumps(compact(payload), ensure_ascii=True))
        except (OSError, RuntimeError, ValueError, sqlite3.Error):
            print("{}")
        return 0
    ap = argparse.ArgumentParser(description="只管理当前 Codex 线程的课内恢复，不读取私人库。")
    sub = ap.add_subparsers(dest="action", required=True)
    for verb in ("start", "status", "end"):
        sub.add_parser(verb)
    sub.add_parser("begin").add_argument("ticket", nargs="?")
    sub.add_parser("page", help="分段读本机 SKILL.md，不写入状态").add_argument("number", type=int)
    sub.add_parser("finish").add_argument("ticket")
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
        state = change(args.action, os.getenv("CODEX_THREAD_ID"), getattr(args, "ticket", None))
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
