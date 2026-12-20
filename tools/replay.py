"""Exercise archived public files in disposable learner homes. Run only the current code."""
from pathlib import Path
from unittest.mock import patch
import json
import os
import tempfile

import adapters as a
import history
import kg_compat as compat
import kg_profile as p
import onboard
import upgrade


def put(root, name, data):
    file=root/name
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_bytes(data)


def dump(root):
    return {q.relative_to(root).as_posix():q.read_bytes() for q in root.rglob("*") if q.is_file()}


def check(ok,label):
    if not ok:
        raise ValueError("Historical regression: "+label)


def run(repo, records, files):
    spec=compat.registry()
    originals={v:history.archive(repo,pin) for v,(pin,_) in spec["history"].items()}
    for version,raw in originals.items():
        with tempfile.TemporaryDirectory(prefix="kg matrix ") as tmp, patch.dict(
                os.environ,{"HOME":tmp,"USERPROFILE":tmp},clear=True):
            home=Path(tmp).resolve()
            base,old,space=home/"base",home/"old",p.default()
            check(history.fingerprint(raw)==records[version],version)
            for n,b in raw.items():
                put(base,n,b)
                put(old,n,b)
            # CLI and bare use must not write anything to a user's course or home.
            before=dump(home)
            plan=upgrade.inspect(old,None,space)
            check(plan["from"]==version and not plan["custom"] and not plan["legacy"],version+" clean plan")
            check(onboard.inspect(target=old)["install"]["route"]=="upgrade",version+" route")
            check(before==dump(home),version+" read-only")
            for modified in [False,True]:
                if modified:
                    put(old,"references/learner-profile.md",b"learner fixture")
                    put(old,"references/teaching-cases.md",b"sample fixture")
                    put(old,"references/maintenance.md",b"course fixture")
                    put(old,"SKILL.md",raw["SKILL.md"]+b"\nMy own teaching note.\n")
                    put(old,"notes/custom.md",b"not owned")
                    plan=upgrade.inspect(old,base,space)
                    check(plan["custom"]==["SKILL.md"] and len(plan["legacy"])==3,version+" custom detected")
                before=dump(old)
                review=Path(upgrade.prepare(plan)["review"])
                if modified:
                    try:
                        upgrade.apply(old,space,review)
                        raise AssertionError("Missing choice allowed")
                    except ValueError:
                        check(before==dump(old),version+" changed without consent")
                    put(review,"decisions.json",a.encode({"SKILL.md":"methods",**dict.fromkeys(p.LEGACY,"move")}))
                    put(review,"approved.md",b"My own teaching note.")
                upgrade.apply(old,space,review)
                check(all((old/n).read_bytes()==b for n,b in files.items()),version+" installed")
                if modified:
                    for rel,dest in p.LEGACY.items():
                        check(not (old/rel).exists() and (space/dest).read_bytes()==before[rel],version+" personal")
                    check((space/"customizations/guide.md").read_bytes().strip()==b"My own teaching note.",version)
                    check((old/"notes/custom.md").read_bytes()==b"not owned",version+" foreign")
                check(not (space/"preferences/shared.json").exists() and
                      not (space/"private/library.sqlite3").exists(),version+" grant or empty database")
                check(upgrade.restore(old,space,review,False)["action"]=="preview",version)
                upgrade.restore(old,space,review,True)
                check(before==dump(old),version+" rollback")
            print("PASS",version,"clean and customized with rollback",flush=True)
