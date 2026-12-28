"""Only yield successful tool results. Never use prompts, display echoes or paths from events."""
import json
import os
from datetime import date, timedelta
from pathlib import Path
import re

PRIORITIES = {"P1": ("codex-desktop", "codex-cli", "claude-code"),
              "P2": ("opencode", "workbuddy", "antigravity", "deepseek-harness", "gemini-cli"),
              "later": ("cursor",)}
HOSTS = sum(PRIORITIES.values(), ()) + ("generic",)
UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
SESSION = re.compile(r"[A-Za-z0-9._:-]{1,192}")
LIMIT = 4 * 1024 * 1024


def valid_sid(s):
    return isinstance(s, str) and bool(SESSION.fullmatch(s))


def hints():
    # No trusted proof of availability until an actual result arrives.
    pairs=(("CLAUDECODE","claude-code"),("CLAUDE_CODE_SESSION_ID","claude-code"),
           ("GEMINI_CLI","gemini-cli"),("CURSOR_AGENT","cursor"),
           ("OPENCODE","opencode"),("WORKBUDDY_SESSION_ID","workbuddy"),
           ("ANTIGRAVITY_SESSION_ID","antigravity"),("DSH_SESSION_ID","deepseek-harness"))
    out={name for key,name in pairs if os.getenv(key)}
    if UUID.fullmatch(os.getenv("CODEX_THREAD_ID","")):out.add("codex")
    return sorted(out)


def texts(obj):
    """Typed text only. Do not chase arbitrary nested properties."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        for part in obj:
            if isinstance(part, str):
                yield part
            elif isinstance(part, dict) and part.get("type") in (None, "text", "input_text", "output_text"):
                if isinstance(part.get("text"), str):
                    yield part["text"]


def result(obj):
    if isinstance(obj, dict):
        if (obj.get("error") or obj.get("isError") or obj.get("is_error") or obj.get("interrupted")
                or obj.get("exitCode", 0) != 0 or obj.get("exit_code", 0) != 0):
            return
        for field in ("stdout", "output", "content", "text"):
            if field in obj:
                yield from texts(obj[field])
                return
    else:
        if isinstance(obj,str) and obj.lstrip().startswith("{"):
            try:
                decoded=json.loads(obj)
            except ValueError:
                decoded=None
            if isinstance(decoded,dict):
                yield from result(decoded)
                return
        yield from texts(obj)


def extract(e, host, sid):
    """(observation point, text). Caller supplies a trusted session ID, never inferred from the event."""
    if not isinstance(e, dict) or not valid_sid(sid) or e.get("error") or e.get("is_error"):
        return
    hook = e.get("hook_event_name")
    if host in ("codex-desktop", "codex-cli", "claude-code", "workbuddy"):
        if e.get("session_id") == sid and not (e.get("agent_id") or e.get("agent_type")):
            if hook == "PostToolUse" and e.get("tool_name"):
                for t in result(e.get("tool_response")):
                    yield "hook", t
            elif host == "claude-code" and hook == "PostToolBatch":
                for x in e.get("tool_calls") or []:
                    if isinstance(x, dict) and x.get("tool_use_id") and not x.get("is_error"):
                        for t in texts(x.get("tool_response")):
                            yield "batch", t
        if host.startswith("codex-") and e.get("method") == "item/completed":
            p = e.get("params")
            if isinstance(p, dict) and p.get("threadId") == sid:
                it = p.get("item")
                if (isinstance(it, dict) and it.get("type") == "commandExecution"
                        and it.get("status") == "completed" and it.get("exitCode") == 0):
                    for t in texts(it.get("aggregatedOutput")):
                        yield "command", t
        if (host == "claude-code" and e.get("type") == "user"
                and e.get("sessionId",e.get("session_id")) == sid
                and not e.get("isSidechain") and not e.get("parent_tool_use_id")):
            m = e.get("message")
            if not isinstance(m, dict) or m.get("role") != "user":
                return
            for x in m.get("content") or []:
                if (isinstance(x, dict) and x.get("type") == "tool_result" and x.get("tool_use_id")
                        and not x.get("is_error")):
                    for t in texts(x.get("content")):
                        yield "log" if "sessionId" in e else "stream", t
    elif host == "deepseek-harness" and e.get("session_id")==sid:
        # Official DSH Claude/Codex hook bridges expose result text, not a log file.
        if (hook=="PostToolUse" and e.get("tool_name") and e.get("tool_use_id")
                and isinstance(e.get("tool_response"),str)):
            yield "hook", e["tool_response"]
        # Native events carry a sequence number but no session identity. A trusted
        # exporter must bind a single-session event to an explicit outer scope.
        event=e.get("event")
        if isinstance(event,dict) and event.get("type")=="tool/result" and isinstance(event.get("seq"),int):
            data=event.get("data")
            if isinstance(data,dict) and not data.get("error"):
                m=data.get("message")
                if isinstance(m,dict) and not m.get("isError") and m.get("role","tool")=="tool":
                    for t in texts(m.get("content")):
                        yield "dsh-event",t
    elif host == "opencode":
        part = e
        if e.get("type") == "message.part.updated" and isinstance(e.get("properties"), dict):
            part = e["properties"].get("part")
        if isinstance(part, dict) and part.get("sessionID") == sid and part.get("type") == "tool" and part.get("callID"):
            state = part.get("state")
            if isinstance(state, dict) and state.get("status") == "completed" and not state.get("error"):
                for t in texts(state.get("output")):
                    yield "tool-part", t
    elif host == "antigravity":
        call = e.get("toolCall")
        if (e.get("conversationId") == sid and e.get("hookEventName") == "PostToolUse"
                and isinstance(call, dict) and call.get("id")):
            for t in texts(e.get("result")):
                yield "hook", t
    elif host == "gemini-cli":
        obj = e.get("tool_response")
        if e.get("session_id") == sid and hook == "AfterTool" and isinstance(obj, dict) and not obj.get("error"):
            for t in texts(obj.get("llmContent")):
                yield "hook", t
    elif host == "cursor":
        if e.get("conversation_id") == sid and hook == "postToolUse":
            obj = e.get("tool_output")
            if isinstance(obj, str):
                try:
                    obj = json.loads(obj)
                except ValueError:
                    return
            for t in result(obj):
                yield "hook", t
    elif host == "generic" and e.get("session_id") == sid and e.get("type") == "tool_result" and e.get("ok") is True:
        for t in texts(e.get("text")):
            yield "export", t


def codex_output(e):
    """For use only after matching the file's session_meta."""
    if not isinstance(e, dict) or e.get("type") != "response_item":
        return
    it = e.get("payload")
    if (isinstance(it, dict) and it.get("type") in ("custom_tool_call_output", "function_call_output")
            and it.get("call_id") and not it.get("is_error")):
        for t in texts(it.get("output")):
            if t.lstrip().startswith("{"):
                yield from result(t)
            else:
                yield t


def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)


def current():
    """Only current Codex thread. Bounded lookup, no workspace-wide history or adjacent transcripts."""
    sid = os.getenv("CODEX_THREAD_ID", "")
    if not UUID.fullmatch(sid):
        raise ValueError("no supported current Codex thread")
    base = Path(os.environ.get("CODEX_HOME") or (Path.home()/".codex"))
    if not base.is_absolute() or str(base).startswith(("//", "\\\\")):
        raise ValueError("local Codex home required")
    base = base.resolve(strict=True)
    hits = []
    # Recent date folders only; a resumed thread can have several segments.
    for i in range(8):
        day = date.today() - timedelta(days=i)
        folder = base/"sessions"/day.strftime("%Y/%m/%d")
        if folder.resolve() != folder or not folder.is_dir():
            continue
        for p in folder.glob("rollout-*.jsonl"):
            if not re.fullmatch(r"rollout-[0-9T-]+-(?:[a-fA-F0-9-]{36}_)?" + re.escape(sid)
                                + r"(?:_[a-fA-F0-9-]{36})?\.jsonl",p.name):
                continue
            if not p.is_file() or linked(p):
                continue
            with p.open("rb") as inp:
                line = inp.readline(LIMIT+1)
            if len(line)>LIMIT:
                continue
            try:
                meta = json.loads(line)
            except ValueError:
                continue
            if not isinstance(meta,dict) or meta.get("type")!="session_meta":
                continue
            payload = meta.get("payload")
            if isinstance(payload,dict) and payload.get("id")==sid:
                hits.append((p.stat().st_mtime_ns,p,{k:payload.get(k) for k in ('originator','cli_version')}))
    if not hits:
        raise ValueError("current thread evidence unavailable")
    _,p,m = max(hits,key=lambda a:a[0])
    source = str(m.get("originator","")).lower()
    host = "codex-desktop" if "desktop" in source else "codex-cli" if "cli" in source else "codex"
    ver = str(m.get("cli_version",""))
    if not re.fullmatch(r"[a-zA-Z0-9+._-]{1,55}",ver):
        ver="unknown"
    return p,host,ver


def recent(marker):
    p,host,ver=current()
    # Never read a path passed by an event. Parse only matching output lines.
    with p.open("rb") as inp:
        limit=inp.seek(0,2)
        if limit>8*LIMIT:
            inp.seek(limit-8*LIMIT)
            inp.readline(LIMIT)
        else:
            inp.seek(0)
        while inp.tell()<limit:
            line=inp.readline(LIMIT+1)
            if len(line)>LIMIT:
                continue
            if b'"compacted"' in line[:120]:
                obj=json.loads(line)
                if isinstance(obj,dict) and obj.get("type")=="compacted":
                    yield "reset", ""
            if marker not in line or b'call_output' not in line:
                continue
            try:
                obj=json.loads(line)
            except ValueError:
                continue
            for t in codex_output(obj):
                yield host+"/log/"+ver,t
