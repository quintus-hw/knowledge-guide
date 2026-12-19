// Local, opt-in host extension. The installer replaces the JSON string below.
// Only fixed event fields cross this boundary. Never forward host transcripts.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
const [host, python, script, db] = "__KG_NATIVE_PATHS__";
const pair = / --host [a-z]+ link [a-f0-9]{32}$/;

function send(id, hook_event_name, fields = {}) {
  if (!id || typeof id !== "string" || !existsSync(db)) return;
  try {
    const input = JSON.stringify({ session_id: id, hook_event_name, ...fields });
    const p = spawnSync(python, ["-I", "-B", "-S", script, "hook", host],
      { input, encoding: "utf8", timeout: 3500, windowsHide: true, maxBuffer: 16384 });
    if (p.status === 0) return JSON.parse(p.stdout);
  } catch { /* Teaching remains available if the optional adapter is offline. */ }
}
function tool(id, name, args) {
  const command = args?.command;
  if (typeof command === "string" && command.length < 4096 && pair.test(command.trim())) {
    send(id, "PreToolUse", { tool_name: name, tool_input: { command } });
  }
}
function signal(id) {
  send(id, "KGCompacted");
}
function take(id) {
  return send(id, "KGDeliver")?.hookSpecificOutput?.additionalContext;
}

function pi(api) {
  const id = ctx => ctx.sessionManager?.getSessionId?.();
  api.on("tool_call", (event, ctx) => { tool(id(ctx), event.toolName, event.input); });
  api.on("session_compact", (_event, ctx) => { signal(id(ctx)); });
  api.on("context", (event, ctx) => {
    if (!Array.isArray(event.messages)) return;
    const text = take(id(ctx));
    if (text) return { messages: [...event.messages, {
      role: "user", content: [{ type: "text", text }], timestamp: Date.now()
    }] };
  });
}

const openclaw = {
  id: "knowledge-guide",
  name: "Knowledge Guide",
  register(api) {
    const id = (e, ctx) => ctx?.sessionId || e?.sessionId;
    api.on("before_tool_call", (event, ctx) => {
      tool(id(event, ctx), event.toolName, event.params);
    });
    api.on("after_compaction", (event, ctx) => {
      if (event.error || event.success === false || !(event.compactedCount > 0)) return;
      signal(id(event, ctx));
    });
    api.on("before_prompt_build", (event, ctx) => {
      const text = take(id(event, ctx));
      if (text) return { prependContext: text };
    });
  }
};

// Promise plugin API (v2). The stream is asynchronous. Only a committed
// event arms the following step, never a request for a summary.
const opencode = {
  id: "knowledge-guide",
  async setup(ctx) {
    const type = "session.compaction.ended";
    const abort = new AbortController();
    await ctx.tool.hook("execute.before", event => {
      tool(event.sessionID, event.tool, event.input);
    });
    await ctx.session.hook("experimental.step", event => {
      if (!Array.isArray(event.messages)) return;
      const text = take(event.sessionID);
      if (text) event.messages.push({ text });
    });
    const stream = ctx.event.subscribe({ types: [type], signal: abort.signal });
    const iterator = stream[Symbol.asyncIterator]();
    let stopped = false;
    const listen = async () => {
      while (!stopped) {
        const { done, value } = await iterator.next();
        if (done || stopped) break;
        if (value?.type === type) signal(value.data?.sessionID ?? value.properties?.sessionID ?? value.sessionID);
      }
    };
    listen().catch(() => { /* Never interrupt the user's session. */ });
    return () => { stopped = true; abort.abort(); void iterator.return?.(); };
  }
};

export default host === "openclaw" ? openclaw : host === "opencode" ? opencode : pi;
