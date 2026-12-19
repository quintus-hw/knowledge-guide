"""Hermes user plugin template. Filled by the local installer."""
import json
from pathlib import Path
import re
import subprocess

BINDING = "__KG_NATIVE_PATHS__"


def send(session_id, event, **fields):
    host, python, script, db = BINDING
    if not session_id or not Path(db).is_file():
        return {}
    try:
        p = subprocess.run([python, "-I", "-B", "-S", script, "hook", host],
                           input=json.dumps(dict(session_id=session_id, hook_event_name=event, **fields)).encode(),
                           capture_output=True, timeout=3.5, check=True)
        return json.loads(p.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}


def tool(tool_name, args, session_id, **kwargs):
    command = args.get("command") if isinstance(args, dict) else None
    if tool_name == "terminal" and isinstance(command, str) and len(command) < 4096 and re.search(
            r" --host hermes link [0-9a-f]{32}$", command.strip()):
        send(session_id, "PreToolUse", tool_name=tool_name, tool_input={"command": command})


def compact(session_id, kind, old_session_id="", **kwargs):
    if kind in ("summarize", "provider_native") and not kwargs.get("error"):
        send(session_id, "KGCompacted", old_session_id=old_session_id)


def deliver(session_id, **kwargs):
    text = send(session_id, "KGDeliver").get("hookSpecificOutput", {}).get("additionalContext")
    if text:
        return {"context": text}


def register(ctx):
    ctx.register_hook("pre_tool_call", tool)
    ctx.register_hook("post_compaction", compact)
    ctx.register_hook("pre_llm_call", deliver)
