// Host adapter for a controller. Importing this module starts nothing.
// The host must expose JS-callable native Multi-Agent methods and documented
// parameter names. No shell, CLI or alternate pool fallback is provided.
export async function runMatrix(host, jobs, options = {}) {
  const {authorized, concurrency = 1, forkFields, model, effort} = options;
  if (authorized !== true) throw Error("Explicit authorization required");
  if (!Array.isArray(forkFields)) throw Error("Check the actual spawn schema first");
  const fork = forkFields.includes("fork_turns") ? {fork_turns: "none"} :
    forkFields.includes("fork_context") ? {fork_context: false} : null;
  const methods = ["multi_agent_v1__spawn_agent","multi_agent_v1__send_input",
                   "multi_agent_v1__read_thread","stage","observe","record","check"];
  if (!fork || !methods.every(m => typeof host?.[m] === "function"))
    throw Error("Missing isolated JS Multi-Agent or lab capability. No dispatch.");
  if (!Number.isInteger(concurrency) || concurrency < 1 || !model || !effort)
    throw Error("Check the authorized concurrency and model settings");
  const names = new Set(), sessions = new Set(), turns = new Set();
  const valid = str => typeof str === "string" && !!str.trim();
  if (!Array.isArray(jobs) || !jobs.length) throw Error("No jobs");
  for (const {room, prompts} of jobs) {
    if (!/^[a-z][a-z0-9-]{0,40}$/.test(room) || names.has(room) ||
        !Array.isArray(prompts) || !prompts.length || !prompts.every(valid))
      throw Error("Need new rooms and public prompts");
    names.add(room);
  }
  let cursor = 0, stopped = false;
  const results = [];
  async function worker() {
    while (!stopped && cursor < jobs.length) {
      const i = cursor++, {room, prompts} = jobs[i];
      try {
        // stage returns a room-scoped brief with file access limits, no history,
        // no sub-delegation, and a synthetic home. Never transmit the job object.
        const brief = await host.stage(room);
        if (!valid(brief)) throw Error("Missing room brief");
        if (stopped) return;
        const {agent_id: id} = await host.multi_agent_v1__spawn_agent({
          ...fork, model, reasoning_effort: effort, message: brief + "\n" + prompts[0]
        });
        if (!valid(id) || sessions.has(id)) throw Error("Missing or reused session");
        sessions.add(id);
        const rows = [];
        for (let j=0; j<prompts.length; ++j) {
          if (j && stopped) return;
          if (j) await host.multi_agent_v1__send_input({target:id, message:prompts[j]});
          // observe waits with a host-defined timeout for a NEW completed turn.
          // It returns only permitted public data, never a raw thread dump.
          const row = await host.observe(() => host.multi_agent_v1__read_thread({target:id}),
                                         id, rows.at(-1)?.turn);
          if (row?.session !== id || row.complete !== true || !valid(row.turn) ||
              turns.has(row.turn)) throw Error("Missing or stale turn");
          const proof = row.silentProof;
          if (row.reply === "") {
            if (options.allowSilent !== true || proof?.session !== id || proof.turn !== row.turn ||
                proof.status !== "completed" || proof.finalSeen !== true ||
                !Array.isArray(proof.lengths) || proof.lengths.length < 1 ||
                !proof.lengths.every(x => x === 0)) throw Error("Unverified silent turn");
          } else if (!valid(row.reply) || proof !== undefined) {
            throw Error("Missing or conflicting public reply");
          }
          turns.add(row.turn);
          const receipt = {room, number:j+1, session:id, turn:row.turn, reply:row.reply};
          if (row.reply === "") receipt.silentProof = {
            session:id, turn:row.turn, status:"completed", finalSeen:true, lengths:[...proof.lengths]
          };
          await host.record(receipt);
          if (await host.check(room, j+1) !== true) throw Error("Review room changes");
          rows.push({turn:row.turn});
        }
        results[i] = {room, session:id, rows};
      } catch (e) { stopped = true; throw e; }
    }
  }
  const workers = await Promise.allSettled(Array.from({length:Math.min(jobs.length,concurrency)},worker));
  const failed = workers.find(w => w.status === "rejected");
  if (failed) throw failed.reason;
  return results;
}
