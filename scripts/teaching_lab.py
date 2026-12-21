"""Local cold-read fixtures and evidence. No model calls. Use only synthetic files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from contextlib import closing
import sys

def local(path):
    p = Path(path).expanduser().absolute()
    if '..' in p.parts or str(p).startswith(('\\\\', '//')):
        raise ValueError('Use an explicit local path without ..')
    for q in [p, *p.parents]:
        if q.is_symlink() or (q.exists() and getattr(q.lstat(), 'st_file_attributes', 0) & 1024):
            raise ValueError('Links and reparse points are not accepted')
    return p.resolve()

def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('x', encoding='utf-8') as out:
        json.dump(data, out, ensure_ascii=False, indent=2)

def scan(root):
    data = {}
    for p in sorted(root.rglob('*')):
        if p.is_symlink() or getattr(p.lstat(), 'st_file_attributes', 0) & 1024:
            raise ValueError('Unexpected link in material')
        if p.is_file():
            if p.stat().st_size > 64 * 1024**2:
                raise ValueError('Use a small, isolated fixture')
            data[p.relative_to(root).as_posix()] = sha256(p.read_bytes()).hexdigest()
    return data

def events(room):
    db = room/'home/.knowledge-guide/private/library.sqlite3'
    if not db.is_file():
        return {}
    local(db)
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)) as conn:
        return dict(conn.execute('SELECT action, COUNT(*) FROM events GROUP BY action'))

def restrict_library(body):
    text = body.decode('utf-8')
    marker = '    path = Path(name)'
    if text.count(marker) != 1 or 'def local_root(name):' not in text:
        raise ValueError('Review the private path adapter for this package first')
    return text.replace(marker, '''    path = Path(name)
    home = Path(__file__).resolve().parents[2] / 'home'
    if path.parts[:1] == ('~',):
        path = home.joinpath(*path.parts[1:])
    if path.resolve() != home / '.knowledge-guide' / 'private':
        raise ValueError('Use the synthetic learner directory in this room')''').encode()

def stage(lab, room, src, course):
    if not course.is_dir() or not (src/'SKILL.md').is_file():
        raise ValueError('Need an isolated skill package and course fixture')
    for p in [src, course]:
        if p == lab or lab in p.parents or p in lab.parents or p == Path.home() or p == p.parent:
            raise ValueError('Use separate input and output directories')
    sm, cm = scan(src), scan(course)
    if not cm:
        raise ValueError('Empty course')
    for k in list(sm)+list(cm):
        if any(s.startswith('.') or s.lower() in ('private','__pycache__','node_modules') for s in k.split('/')) or Path(k).suffix.lower() in {'.db','.sqlite3','.sqlite','.env','.key','.pem'}:
            raise ValueError('Use clean synthetic inputs only')
    if any(Path(k).name.lower() in ('learner-profile.md','teaching-cases.md','maintenance.md') for k in list(sm)+list(cm)):
        raise ValueError('Supply a public skill package with no personal profile or training history')
    if room.exists() or (lab/'control'/room.name).exists():
        raise ValueError('Choose a fresh name')
    room.mkdir(parents=True)
    (room/'home').mkdir()
    target=(room/'home/.knowledge-guide/private').as_posix()
    for origin, label, manifest in [(src,'skill',sm),(course,'course',cm)]:
        for k,digest in manifest.items():
            out=room/label/k
            out.parent.mkdir(parents=True,exist_ok=True)
            body=(origin/k).read_bytes()
            if sha256(body).hexdigest()!=digest:
                raise ValueError('Inputs changed while staging')
            if label=='skill' and k=='SKILL.md':
                body=body.replace(b'~/.knowledge-guide/private',target.encode())
            if label=='skill' and k=='scripts/experience.py':
                body=restrict_library(body)
            with out.open('xb') as fh:
                fh.write(body)
    state={'name':room.name,'inputs':{'skill':sm,'course':cm},'snapshot':scan(room)}
    save(lab/'control'/room.name/'000000.json',state)
    return {'room':str(room),'files':len(state['snapshot'])}

def validate_reply(reply, session, turn, proof=None):
    """Only the host observer can attest to a completed empty turn. No transcript required."""
    if reply.strip():
        if proof is not None:
            raise ValueError("Nonempty reply has a silent receipt")
        return
    if (reply != "" or not isinstance(proof, dict) or
            set(proof) != {"session", "turn", "status", "finalSeen", "lengths"} or
            proof["session"] != session or proof["turn"] != turn or
            proof["status"] != "completed" or proof["finalSeen"] is not True or
            not isinstance(proof["lengths"], list) or not proof["lengths"] or
            any(type(n) is not int or n != 0 for n in proof["lengths"])):
        raise ValueError("Empty public reply without a matching completed silent turn")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    ops=parser.add_subparsers(dest='cmd', required=True)
    for method in ('stage','record','check'):
        sub=ops.add_parser(method)
        sub.add_argument('lab')
        sub.add_argument('room')
        if method=='stage':
            sub.add_argument('--skill',required=True,help='Reviewed public copy, no personal files')
            sub.add_argument('--course',required=True,help='Synthetic fixture directory')
        if method=='record':
            sub.add_argument('--silent-proof', help='Trusted host receipt for an empty response')
            sub.add_argument('number',type=int)
            for flag in ('session','turn','reply'):
                sub.add_argument('--'+flag,required=True)
    a=parser.parse_args()
    if not re.fullmatch('[a-z][a-z0-9-]{0,40}',a.room):
        raise ValueError('Use a short lowercase room name')
    lab=local(a.lab)
    room=local(lab/'rooms'/a.room)
    meta=local(lab/'control'/a.room)
    if a.cmd=='stage':
        return stage(lab,room,local(a.skill),local(a.course))
    if not room.is_dir() or not (meta/'000000.json').is_file():
        raise ValueError('Run stage first')
    idx=sorted(meta.glob('*.json'))
    rows=[]
    for j,f in enumerate(idx):
        if f.name!=f'{j:06d}.json':
            raise ValueError('Non-contiguous log')
        row=json.loads(local(f).read_text('utf8'))
        if j and (row['prev']!=sha256(idx[j-1].read_bytes()).hexdigest() or row['turn'] in {q['turn'] for q in rows[1:]} or
                  row['room'] != a.room or row['turns'] != j or (j>1 and row['session'] != rows[1]['session'])):
            raise ValueError('Check history and turn IDs')
        if j and sha256(row['reply'].encode()).hexdigest()!=row['reply_sha256']:
            raise ValueError('Reply changed')
        if j:
            validate_reply(row['reply'],row['session'],row['turn'],row.get('silentProof'))
        rows.append(row)
    current=scan(room)
    before=rows[0]['snapshot']
    changed=sorted(k for k in set(before)|set(current) if current.get(k)!=before.get(k))
    outside=[k for k in changed if not k.startswith(('course/planning/','home/'))]
    result=dict(room=a.room,turns=len(rows)-1,changed=changed,unexpected=outside,events=events(room))
    if a.cmd=='record':
        if not 1<=a.number<=999999 or a.number!=len(rows) or not a.turn.strip() or not a.session.strip():
            raise ValueError('Need next consecutive turn and nonempty IDs')
        if any(q['turn']==a.turn or q['session']!=a.session for q in rows[1:]):
            raise ValueError('Reused turn or session mismatch')
        reply=local(a.reply).read_text('utf8')
        proof=json.loads(local(a.silent_proof).read_text('utf8')) if a.silent_proof else None
        validate_reply(reply,a.session,a.turn,proof)
        if proof is not None:
            result['silentProof']=proof
        result['turns']=a.number
        save(meta/f'{a.number:06d}.json',dict(result,session=a.session,turn=a.turn,reply=reply,
             reply_sha256=sha256(reply.encode()).hexdigest(),snapshot=current,prev=sha256(idx[-1].read_bytes()).hexdigest()))
    elif current!=rows[-1]['snapshot']:
        raise ValueError('Room changed since last snapshot')
    if outside or any(q.get('unexpected') for q in rows):
        raise ValueError('Unexpected changes in room history. Inspect the saved differences.')
    return result

if __name__=='__main__':
    try:
        print(json.dumps(main(),ensure_ascii=True))
    except (ValueError,OSError,KeyError,TypeError,sqlite3.Error) as exc:
        sys.exit(str(exc))
