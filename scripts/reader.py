"""Local, bounded Knowledge Guide paging. No network, history access only on explicit --current."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import sys
from collections import defaultdict

SCRIPTS=Path(__file__).resolve().parent
ROOT=SCRIPTS.parent

def local_module(name):
    p=SCRIPTS/(name+".py")
    if p.resolve()!=p:
        raise ValueError("unexpected module path")
    spec=importlib.util.spec_from_file_location(name,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

hosts=local_module("reader_hosts")
prepare=local_module("prepare")
TOKEN=r"(?:[a-z-]{1,48}|case-[a-z0-9-]{1,32})\.[0-9]{4,5}\.[a-f0-9]{16}\.[a-f0-9]{20}"
HEAD=re.compile(r"\[\[KGR1 ("+TOKEN+r") ([1-9][0-9]{0,6})\]\]\n")
NAME=re.compile(TOKEN)
CALL="python -I -B -S scripts/reader.py"
DEFAULT=7800

def digest(b):
    return hashlib.sha256(b).hexdigest()

def source(key):
    if key.startswith("case-"):
        s=prepare.routes.get_case(key)
        if not s.strip() or "[[KGR1 " in s or "[[/KGR1 " in s:
            raise ValueError("empty case or reserved marker")
        return s
    if key=="entry":
        p=ROOT/"SKILL.md"
    elif re.fullmatch(r"[a-z-]{1,48}",key) and key in prepare.catalog():
        p=ROOT/"references"/(key+".md")
    else:
        raise ValueError("use entry or a topic from prepare.py --list")
    if p.resolve()!=p or not p.is_file() or hosts.linked(p) or p.stat().st_size>1024*1024:
        raise ValueError("expected a local packaged Markdown file up to 1 MiB")
    s=p.read_text(encoding="utf-8-sig")
    if not s.strip() or "[[KGR1 " in s or "[[/KGR1 " in s:
        raise ValueError("empty source or reserved marker")
    return s

def wire(t):
    # Count the more expensive Windows CRLF, including newlines inside Markdown.
    return len(t.encode("utf8"))+t.count("\n")

def split(s,limit):
    """Keep source intact including whitespace. Split overlong lines at code points."""
    block=[]; n=0;start=1
    for line_no,line in enumerate(s.splitlines(keepends=True),1):
        size=wire(line)
        if block and size+n>limit:
            yield start,line_no-1,"".join(block)
            start=line_no;block=[];n=0
        if size>limit:
            for ch in line:
                width=wire(ch)
                if n+width>limit:
                    yield start,line_no,"".join(block)
                    block=[];n=0
                block.append(ch);n+=width
        else:
            block.append(line);n+=size
    if block:yield start,line_no,"".join(block)

def frame(ticket,number,body):
    return f"[[KGR1 {ticket} {number}]]\n{body}\n[[/KGR1 {number}]]"

class Plan:
    def __init__(self,key,limit=DEFAULT,ticket=None):
        if not 1536<=limit<=16000:
            raise ValueError("budget must be 1536..16000 bytes")
        key=prepare.canonical(key)
        self.key=key
        self.limit=limit
        self.text=source(key)
        self.version=digest(self.text.encode("utf8"))
        prefix=f"{key}.{limit}.{self.version[:16]}."
        if ticket and not ticket.startswith(prefix):
            raise ValueError("version changed; restart this material with read")
        self.ticket=ticket or prefix+secrets.token_hex(10)
        self.blocks={}
        self.pages=[]
        capacity=limit-630
        page=[]; total=0
        for i,(a,b,body) in enumerate(split(self.text,min(1500,capacity-160)),1):
            value=frame(self.ticket,i,body)
            self.blocks[i]=(a,b,body,value)
            count=wire(value)+2
            if page and total+count>capacity:
                self.pages.append(page);page=[];total=0
            page.append(i);total+=count
        self.pages.append(page)

    @classmethod
    def resume(cls,ticket):
        if not NAME.fullmatch(ticket):raise ValueError("invalid reading ticket")
        key,limit,_,_=ticket.split(".")
        return cls(key,int(limit),ticket)

    def render(self,index=1,single=False,subset=None):
        if single:
            if index not in self.blocks:raise ValueError("invalid block")
            p=next(k for k,g in enumerate(self.pages,1) if index in g)
            ids=[index]
        else:
            p=index
            if p<1 or p>len(self.pages):raise ValueError("invalid page")
            ids=self.pages[p-1]
            if subset is not None:ids=[k for k in ids if k in subset]
        if not ids:raise ValueError("empty page")
        start,end=self.blocks[ids[0]][0],self.blocks[ids[-1]][1]
        count=len(self.pages)
        tag=f"{p}/{count} | lines {start}-{end}/{len(self.text.splitlines())} | blocks "+",".join(map(str,ids))
        if single or subset is not None:
            next_step="REPAIR ONLY | re-check returned evidence"
        elif p<count:
            next_step=f"NEXT {CALL} page {self.ticket} {p+1}"
        else:
            next_step="LAST PAGE | verify every page; last page alone is not receipt evidence"
        body="\n".join(self.blocks[k][3] for k in ids)
        message=f"KGR1 {self.ticket} | PAGE {tag}\n{body}\nEND {self.ticket} | PAGE {tag}\n{next_step}\n"
        if wire(message)>self.limit:raise ValueError("page exceeds wire budget")
        return message

def intervals(numbers):
    spans=[]
    for n in sorted(numbers):
        if spans and n==spans[-1][1]+1:spans[-1][1]=n
        else:spans.append([n,n])
    return spans

def normal(t):
    return t.replace("\r\n","\n").replace("\r","\n")

def proof(text):
    """Report complete frames only. Never carry arbitrary event text into the receipt."""
    s=normal(text)
    for match in HEAD.finditer(s):
        ticket,num=match.groups()
        tail=f"\n[[/KGR1 {num}]]"
        end=s.find(tail,match.end(),match.end()+2048)
        if end<0:continue
        block=s[match.start():end+len(tail)]
        if "[[KGR1 " in block[1:]:continue
        yield ticket,int(num),digest(block.encode("utf8"))

def consume(stream,host,sid):
    if not hosts.valid_sid(sid):
        raise ValueError("provide the authorized session ID")
    budget=hosts.LIMIT*8
    while True:
        line=stream.readline(hosts.LIMIT+1)
        if not line:break
        budget-=len(line)
        if budget<0 or len(line)>hosts.LIMIT:raise ValueError("limit exceeded")
        if not line.strip():continue
        try:e=json.loads(line)
        except ValueError:raise ValueError("expected one JSON event per line") from None
        for layer,t in hosts.extract(e,host,sid):
            yield host+"/"+layer,t

def raw_records(events):
    for kind,t in events:
        if kind=="reset":
            yield "reset",None,None,None
            continue
        for token,n,h in proof(t):
            yield kind,token,n,h

def scoped(folder,host,sid,token,create=False):
    if not hosts.valid_sid(sid) or not NAME.fullmatch(token):raise ValueError("invalid scope")
    folder=Path(folder)
    if (not folder.is_absolute() or str(folder).startswith(("//","\\\\")) or folder.resolve()!=folder
            or not folder.is_dir() or hosts.linked(folder)):
        raise ValueError("use an existing absolute local evidence directory")
    p=folder/("kg-"+digest((host+"\0"+sid+"\0"+token).encode()))
    if create:p.mkdir(mode=0o700,exist_ok=True)
    if p.exists() and (not p.is_dir() or hosts.linked(p)):raise ValueError("unexpected receipt path")
    return p

def tap(obj,host,sid,folder):
    """Opt-in. Only retain a matched fingerprint for this session and current bundled document."""
    if not hosts.valid_sid(sid):return
    cache={}
    for layer,t in hosts.extract(obj,host,sid):
        for token,n,h in proof(t):
            if token not in cache:
                if len(cache)>=8:break
                try:cache[token]=Plan.resume(token)
                except (ValueError,OSError):continue
            doc=cache[token]
            if n not in doc.blocks or h!=digest(doc.blocks[n][3].encode("utf8")):continue
            p=scoped(folder,host,sid,token,True)
            # Atomic idempotent insert; no body, workspace, session or commands stored.
            try:
                with (p/f"{layer}.{n}.{h}").open("xb"):pass
            except FileExistsError:
                continue

def saved(folder,host,sid,token):
    p=scoped(folder,host,sid,token)
    if p.exists():
        for f in p.iterdir():
            m=re.fullmatch(r"(batch|log|stream|hook|command|export|tool-part|dsh-event)\.([1-9][0-9]{0,6})\.([0-9a-f]{64})",f.name)
            if m and f.is_file() and not hosts.linked(f):
                yield host+"/"+m[1],token,int(m[2]),m[3]

def scan(doc,records):
    expected={i:digest(v[3].encode("utf8")) for i,v in doc.blocks.items()}
    by=defaultdict(set)
    for layer,t,n,h in records:
        if layer=="reset":
            by.clear()
            continue
        if t==doc.ticket and expected.get(n)==h:by[layer].add(n)
    # No union across different observation points.
    kind=max(by,key=lambda x:(len(by[x]),x),default="none")
    gaps=set(expected)-by[kind]
    lines=set()
    for n in gaps:
        a,b=doc.blocks[n][:2]
        lines.update(range(a,b+1))
    result={"status":"matched" if not gaps else "incomplete" if by[kind] else "unverified",
            "point":kind, "ticket":doc.ticket,"pages":len(doc.pages),"blocks":len(expected),
            "matched":len(by[kind]),"missing_blocks":intervals(gaps),"affected_lines":intervals(lines),
            "source_sha256":doc.version}
    if gaps:
        result["next"]=f"{CALL} block {doc.ticket} {min(gaps)}"
    return result,gaps

def main():
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf8",newline="\n")
    cli=argparse.ArgumentParser(description="Bounded, read-only paging. See references/reading.md for scoped verification.")
    verbs=cli.add_subparsers(dest="cmd",required=True)
    for name in ("plan","read"):
        p=verbs.add_parser(name)
        p.add_argument("topic",nargs="?",default="entry")
        p.add_argument("--bytes",type=int,default=DEFAULT)
    for name in ("page","block"):
        p=verbs.add_parser(name);p.add_argument("ticket");p.add_argument("number",type=int)
    p=verbs.add_parser("check");p.add_argument("ticket")
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--current",action="store_true",help="opt-in local Codex session only")
    g.add_argument("--stdin",action="store_true",help="filtered JSONL, one host and session")
    g.add_argument("--store",help="receipt directory used by tap")
    p.add_argument("--fill",action="store_true",help="emit one page of missing blocks when partial")
    p.add_argument("--host",choices=hosts.HOSTS)
    p.add_argument("--session",default=os.getenv("KG_READER_SESSION"))
    p=verbs.add_parser("tap")
    p.add_argument("--host",choices=hosts.HOSTS,required=True)
    p.add_argument("--session",default=os.getenv("KG_READER_SESSION"))
    p.add_argument("--store",required=True)
    verbs.add_parser("probe")
    a=cli.parse_args()
    if a.cmd=="tap":
        try:
            event=sys.stdin.buffer.read(hosts.LIMIT+1)
            if len(event)<=hosts.LIMIT:tap(json.loads(event),a.host,a.session,a.store)
        except (ValueError,TypeError,RecursionError,OSError):pass
        print("{}")
        return 0
    if a.cmd=="probe":
        info={"supported_inputs":hosts.HOSTS,"priority":hosts.PRIORITIES,"hints":hosts.hints(),
              "session_bound":hosts.valid_sid(os.getenv("KG_READER_SESSION")), "verified":False}
        version=os.environ.get("CODEX_VERSION","")
        if "codex" in info["hints"] and re.fullmatch(r"[a-zA-Z0-9+._-]{1,55}",version):
            info["codex_version_hint"]=version
        print(json.dumps(info))
        return 0
    if a.cmd in ("read","plan"):
        doc=Plan(a.topic,a.bytes)
        if a.cmd=="read":sys.stdout.write(doc.render())
        else:print(json.dumps({"ticket":doc.ticket,"pages":len(doc.pages),"blocks":len(doc.blocks),
                               "lines":len(doc.text.splitlines()),"budget":a.bytes,"sha256":doc.version}))
        return 0
    doc=Plan.resume(a.ticket)
    if a.cmd in ("page","block"):
        sys.stdout.write(doc.render(a.number,a.cmd=="block"));return 0
    if a.current:
        if a.host or a.session and a.session!=os.getenv("CODEX_THREAD_ID"):raise ValueError("conflicting scope")
        data=raw_records(hosts.recent(doc.ticket.encode("ascii")))
    else:
        if not a.host or not hosts.valid_sid(a.session):raise ValueError("require --host and --session")
        data=(saved(a.store,a.host,a.session,doc.ticket) if a.store
              else raw_records(consume(sys.stdin.buffer,a.host,a.session)))
    report,gaps=scan(doc,data)
    if a.fill and report["status"]=="incomplete":
        i=next(k for k,ids in enumerate(doc.pages,1) if gaps.intersection(ids))
        sys.stdout.write(doc.render(i,subset=gaps))
    else:print(json.dumps(report,ensure_ascii=True))
    return 0 if not gaps else 2 if report["status"]=="incomplete" else 3

if __name__=="__main__":
    try:sys.exit(main())
    except (ValueError,OSError,TypeError,RecursionError,RuntimeError) as exc:
        print(json.dumps({"status":"unverified","reason":str(exc) if type(exc) is ValueError else "unsupported or unavailable evidence/input"}),file=sys.stderr)
        sys.exit(4)
