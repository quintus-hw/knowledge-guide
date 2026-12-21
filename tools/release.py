"""Check the public release, including support for earlier installations. No deployment."""
from pathlib import Path
import argparse
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
sys.path.insert(0, str(ROOT/"tools"))
import adapters
import kg_compat as compat
import history

REVIEW = ROOT/"tools/compatibility-review.json"
SURFACES = {
    "installation": ["scripts/adapters.py","scripts/upgrade.py","scripts/kg_compat.py",
                     "scripts/onboard.py","compatibility/manifest.json","compatibility/sources.json"],
    "learner": ["scripts/experience.py","scripts/profile.py","scripts/kg_profile.py","scripts/context.py"],
    "courses": ["scripts/project.py","scripts/kg_notes.py","scripts/kg_map.py","scripts/lesson.py"],
    "recovery": ["scripts/kg_hosts.py","scripts/classroom.py","scripts/native.mjs","scripts/hermes_bridge.py"],
}
REQUIRED = {"profile","library","project","bookmark","classroom","hook"}
KNOWN = {"profile":"local-1","library":"KGE1:0","project":"project-1",
         "bookmark":"bookmark-1","classroom":"classroom-1","hook":"compact-1"}
PUBLIC = sorted(adapters.FILES+list(compat.DOCS))


def require(ok,message):
    if not ok:
        raise ValueError(message)


def payload(root=ROOT):
    result = {}
    for rel in PUBLIC:
        p=root/rel
        require(p.is_file() and p.resolve()==p and not p.is_symlink(), "Missing or linked file: "+rel)
        result[rel]=p.read_bytes().replace(b"\r\n",b"\n")
    return result


def surface(files):
    data=history.fingerprint(files)
    areas={k:dict((n,data[n]) for n in v) for k,v in SURFACES.items()}
    # A newly shipped script also needs an owner and a compatibility review.
    areas["other_tools"]={n:d for n,d in data.items() if n.startswith("scripts/") and
                           not any(n in names for names in SURFACES.values())}
    return {k:hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
            for k,v in areas.items()}


def check_review(files,approval):
    defects=[]
    for area,value in surface(files).items():
        item=approval.get(area,{})
        if item.get("sha256")!=value or not item.get("decision","").strip():
            defects.append(area+" "+value)
    require(not defects, "Compatibility not reviewed. See MAINTAINING.md. Affected surfaces:\n"
            + "\n".join(defects))


def check_contracts(spec,sources):
    require(set(spec["components"])==REQUIRED,"Missing data contract")
    require(sources.keys()==spec["history"].keys(),"History inventory differs from catalog")
    require(spec["families"][spec["current_family"]]==KNOWN,"Release family does not match storage implementations")
    require(bool(sources),"No historical baselines")
    for component,rule in spec["components"].items():
        value=rule["current"]
        require(value==KNOWN[component] and value in rule["read"] and value in rule["write"],
                "Missing tested reader/writer for "+component)
        require(set(rule["write"]) <= set(rule["read"]), "Write without read support")
        for edge in rule["changes"]:
            require((component,edge["from"],edge["to"],edge["operation"]) ==
                    ("profile","embedded","local-1","review_documents"), "Unimplemented migration")
    for version,(pin,family) in spec["history"].items():
        require(re.fullmatch("[0-9a-f]{40}",pin) and "SKILL.md" in sources[version],"Missing immutable baseline")
        for component,old in spec["families"][family].items():
            rule=spec["components"][component]
            if old!=rule["current"] and old!="markdown":
                require(compat.migration_path(rule,old), "Need an explicit transition from "+old)
        compat.routes(spec,version)
        require(set(sources[version])<=set(PUBLIC),"Retired files need an explicit disposition")


def check_files(files,version):
    require(len(PUBLIC)==len(set(PUBLIC)),"Duplicate build item")
    for name,data in files.items():
        require(name in ("SKILL.md","README.md","README.zh-CN.md","INSTALL.md","LICENSE") or
                re.fullmatch(r"(references/[\w-]+\.md|compatibility/(GUIDE\.md|manifest\.json|sources\.json)|scripts/[\w-]+\.(py|mjs))",name),
                "Unexpected package path: "+name)
        require(Path(name).name not in ("maintenance.md","learner-profile.md","teaching-cases.md"),"Personal document")
        text=data.decode("utf8")
        require(not re.search(r"(?i)[A-Z]:[\\/]Users[\\/]|/(?:home|Users)/[A-Za-z0-9_-]+/|-----BEGIN .*PRIVATE KEY|(?:gh[pousr]_|sk-|github_pat_)[a-z0-9_-]{25,}|01a[0-9a-f]{5}-[0-9a-f-]{26,}",text),
                "Possible private content in "+name)
        if name in ["SKILL.md",*compat.DOCS]:
            require(version in text and "(INSTALL.md)" in text, "Version or installer entry missing in "+name)
        if name.endswith(".md"):
            for target in re.findall(r"\]\(([^()\s]+)\)",text):
                if target.startswith(("#","http://","https://")):
                    continue
                local=((ROOT/name).parent/target.split("#")[0]).resolve().relative_to(ROOT).as_posix()
                require(local in files or any(n.startswith(local+"/") for n in files),
                        f"Missing packaged link: {name} -> {target}")


def check_refs(repo,spec):
    # A previous published tag is found even when an editor forgot the history table.
    tags=history.git(repo,"tag","--list").decode().splitlines()
    current=tuple(map(int,spec["version"].split(".")))
    for tag in tags:
        if not re.fullmatch(r"v?\d+\.\d+\.\d+",tag):
            continue
        tag_version=tag.lstrip("v")
        if tuple(map(int,tag_version.split("."))) >= current:
            continue
        commit=history.git(repo,"rev-parse",tag+"^{commit}").decode().strip()
        require(tag_version in spec["history"] and spec["history"][tag_version][0]==commit,
                "Previous release not pinned: "+tag)
    if os.getenv("GITHUB_REF_TYPE")=="tag":
        require(os.getenv("GITHUB_REF_NAME")==spec["version"],"Tag and skill disagree")


def pack(files,version,output):
    output=output.absolute()
    require(not output.is_relative_to(ROOT/"scripts") and not output.is_relative_to(ROOT/"compatibility"),
            "Choose a separate output directory")
    output.mkdir(parents=True,exist_ok=True)
    path=output/f"knowledge-guide-{version}.zip"
    sums=output/"SHA256SUMS"
    listing=output/f"manifest-{version}.json"
    require(not any(p.exists() or p.is_symlink() for p in (path,sums,listing)),"Choose a fresh output directory")
    with zipfile.ZipFile(path,"x") as z:
        for n,data in sorted(files.items()):
            info=zipfile.ZipInfo("knowledge-guide/"+n,(2025,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as z:
        require(not z.testzip() and {n[16:]:z.read(n) for n in z.namelist()}==files,"Archive verification failed")
    listing.write_bytes((json.dumps(history.fingerprint(files), indent=2, sort_keys=True)+"\n").encode())
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    sums.write_bytes(f"{digest}  {path.name}\n".encode())
    print("Verified archive",path.name,len(files),digest)


def gate(repo,build=None,quick=False):
    if not __debug__:
        raise RuntimeError("Run without optimization")
    files=payload()
    spec=compat.registry()
    records=compat.sources()
    check_contracts(spec,records)
    check_files(files,spec["version"])
    check_review(files,json.loads(REVIEW.read_bytes()))
    for p in ["AGENTS.md","CLAUDE.md","MAINTAINING.md",".github/workflows/compatibility.yml"]:
        require((ROOT/p).is_file(),"Missing developer entry: "+p)
    if quick:
        require(not build,"Packaging requires the full check")
        print("Local compatibility checks passed. Historical replay and tests not run.")
        return
    check_refs(repo,spec)
    require(history.catalog(repo)==records, "Published source checksums do not match pinned Git objects")
    subprocess.run([sys.executable,"-I","-B","-m","unittest","discover","-s",str(ROOT/"tests")],cwd=ROOT,check=True)
    import replay
    replay.run(repo,records,files)
    require(files==payload(),"Files changed during checks")
    if build:
        pack(files,spec["version"],build)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--history-repo",type=Path,default=ROOT)
    ap.add_argument("--quick",action="store_true")
    ap.add_argument("--build",type=Path)
    args=ap.parse_args()
    try:
        gate(args.history_repo.resolve(),args.build,args.quick)
    except (ValueError,KeyError,OSError,RuntimeError,subprocess.CalledProcessError) as e:
        raise SystemExit(str(e))
