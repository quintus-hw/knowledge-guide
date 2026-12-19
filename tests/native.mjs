// Exercise each installed factory through its exported interface.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
const [host, py, skill, extension] = process.argv.slice(2);
const source = readFileSync(extension);
const impl = (await import('data:text/javascript;base64,' + source.toString('base64'))).default;
const api = {};
const sessionId = "registered-0001";
const another = "unrelated-0002";
const handlers = {};
const on = (event, fn) => { handlers[event] = fn; };
let signal, deliver, shell, cleanup;
if (host === 'openclaw') {
  impl.register({on});
  signal = (id, ok) => handlers.after_compaction({compactedCount:ok ? 1 : 0}, {sessionId:id});
  deliver = id => handlers.before_prompt_build({}, {sessionId:id})?.prependContext;
  shell = command => handlers.before_tool_call({toolName:'exec',params:{command}}, {sessionId});
} else if (host === 'opencode') {
  let resume;
  const events = {
    [Symbol.asyncIterator]() { return this; },
    next() { return new Promise(resolve => { resume=resolve; }); }
  };
  cleanup = await impl.setup({event:{subscribe:()=>events},tool:{hook:on},session:{hook:on}});
  signal = async(id, ok) => {
    resume({done:false,value:{type:'session.compaction.' + (ok?'ended':'failed'),data:{sessionID:id}}});
    await new Promise(resolve=>setImmediate(resolve));
  };
  deliver = id => { const messages=[]; handlers['experimental.step']({sessionID:id,messages}); return messages[0]?.text; };
  shell = command => handlers['execute.before']({tool:'bash',input:{command},sessionID:sessionId});
} else {
  impl({on});
  const ctx = id => ({sessionManager:{getSessionId:()=>id}});
  signal = (id,ok) => handlers[ok?'session_compact':'session_compact_failed']?.({},ctx(id));
  deliver = id => handlers.context({messages:[]},ctx(id))?.messages[0]?.content[0]?.text;
  shell = command => handlers.tool_call({toolName:"bash",input:{command}},ctx(sessionId));
}
function execute(...args) {
  const p=spawnSync(py,['-I','-B','-S',join(skill,'scripts','classroom.py'),'--host',host,...args],
                    {cwd:skill,encoding:'utf8',timeout:8000,windowsHide:true});
  assert.equal(p.status,0,p.stderr);
  return p.stdout.split(/\r?\n/);
}
function action(...args) {
  const [state,cmd]=execute(...args);
  assert.equal(JSON.parse(state).state,'pair');
  shell(cmd);
  return JSON.parse(execute('link',JSON.parse(state).nonce)[0]);
}
await signal(sessionId,true);
assert.equal(deliver(sessionId),undefined);
assert.equal(action('start').state,'active');
await signal(sessionId,false);
assert.equal(deliver(sessionId),undefined);
await signal(sessionId,true);
await signal(sessionId,true);
assert.equal(deliver(another),undefined);
const text=deliver(sessionId), ticket=text.match(/压缩后恢复 ([0-9a-f]{24})/)[1];
assert(text.includes('--host '+host));
assert.equal(deliver(sessionId),undefined);
assert.equal(action('begin',ticket).state,'preparing');
await signal(sessionId,true);
assert(deliver(sessionId).includes("重备已开始"));
assert.equal(action('finish',ticket).state,'active');
await signal(sessionId,true);
assert.equal(action('end').state,'inactive');
assert.equal(deliver(sessionId),undefined);
cleanup?.();
console.log('PASS',host);
