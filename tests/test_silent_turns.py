"""A missing answer must never turn into a successful lesson-preparation receipt."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import teaching_lab as lab


def proof():
    return dict(session='class',turn='second',status='completed',finalSeen=True,lengths=[0,0])


class Silent(unittest.TestCase):
    def test_normal_replies_and_attested_empty_final(self):
        lab.validate_reply("课备好了","class","first")
        lab.validate_reply("","class","second",proof())
        for value in (" ", "\n", "占位"):
            with self.assertRaises(ValueError):
                lab.validate_reply(value,"class","second",proof())

    def test_reject_missing_interrupted_mixed_or_wrong_turn(self):
        for record in [None, {}, *[dict(proof(), **patch) for patch in (
            {"turn":"old"},{"session":"foreign"},{"status":"inProgress"},{"finalSeen":False},
            {"lengths":[]},{"lengths":[1,0]},{"lengths":[False]},{"untrusted":"extra"})]]:
            with self.subTest(record=record), self.assertRaises(ValueError):
                lab.validate_reply("","class","second",record)

    def test_cli_roundtrip_and_history_check(self):
        with TemporaryDirectory() as tmp:
            t=Path(tmp).resolve()
            labdir=t/"lab"
            seed=t/"course"
            seed.mkdir()
            (seed/'page.md').write_text('fixture',encoding='utf8')
            clean=t/'clean'
            clean.mkdir()
            (clean/'SKILL.md').write_text('fixture',encoding='utf8')
            def invoke(cmd,*args,fail=False):
                r=subprocess.run([sys.executable,'-I','-B','-S',ROOT/'scripts/teaching_lab.py',
                                  cmd,labdir,'class',*args],cwd=t,capture_output=True,timeout=10)
                self.assertEqual(bool(r.returncode),fail,r.stderr.decode('utf8'))
                if not fail:return json.loads(r.stdout)
            invoke('stage','--skill',clean,'--course',seed)
            reply=t/'reply.txt'
            note=t/'receipt.json'
            reply.write_text('Ready',encoding='utf8')
            def record(num,turn,*more,fail=False):
                return invoke('record',str(num),'--session','class','--turn',turn,'--reply',reply,*more,fail=fail)
            record(1,'first')
            reply.write_bytes(b'')
            record(2,'second',fail=True)
            note.write_text(json.dumps(proof()),'utf8')
            record(2,'second','--silent-proof',note)
            record(3,'second','--silent-proof',note,fail=True)
            reply.write_text('Lesson',encoding='utf8')
            record(3,'third')
            self.assertEqual(invoke('check')['turns'],3)
            last=labdir/'control/class/000002.json'
            data=json.loads(last.read_bytes())
            data['silentProof']['lengths']=[7,0]
            last.write_text(json.dumps(data),'utf8')
            invoke('check',fail=True)

    def test_js_controller_contract(self):
        code=r"""
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const {runMatrix} = await import(pathToFileURL(process.argv[1]));
const opts = {authorized:true,model:'synthetic',effort:'synthetic',forkFields:['fork_context']};
const job = [{room:'class',prompts:['hello']}];
const proof = {session:'demo',turn:'step',status:'completed',finalSeen:true,lengths:[0,0]};
const saved=[];
function fake(row){
  return {
    multi_agent_v1__spawn_agent:async spec=>{
      assert.equal(spec.fork_context,false); return {agent_id:'demo'};
    },
    multi_agent_v1__send_input:async()=>{},
    multi_agent_v1__read_thread:async()=>row,
    stage:async()=>'sandbox', observe:async read=>await read(),
    record:async r=>saved.push(r),check:async()=>true
  };
}
const zero={session:'demo',turn:'step',complete:true,reply:'',silentProof:proof};
await assert.rejects(runMatrix(fake(zero),job,opts));
for (const bad of [{silentProof:null},{complete:false},{session:'other'},{reply:' '},
  {silentProof:{...proof,lengths:[6,0]}},{silentProof:{...proof,finalSeen:false}},
  {silentProof:{...proof,turn:'other'}},{silentProof:{...proof,status:'interrupted'}}]){
 await assert.rejects(runMatrix(fake({...zero,...bad}),job,{...opts,allowSilent:true}));
}
assert.equal(saved.length,0);
await runMatrix(fake(zero),job,{...opts,allowSilent:true});
assert.deepEqual(saved[0].silentProof,proof);
await runMatrix(fake({session:'demo',turn:'ordinary',complete:true,reply:'hello'}),job,opts);
assert.equal(saved[1].reply,'hello');
"""
        r=subprocess.run(["node","--input-type=module","-e",code,ROOT/'scripts/teaching_matrix.mjs'],
                         cwd=ROOT,capture_output=True,timeout=15)
        self.assertEqual(r.returncode,0,r.stderr.decode('utf8'))


if __name__=="__main__":
    unittest.main()
