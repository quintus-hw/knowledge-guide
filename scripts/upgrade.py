"""Preview an earlier skill against a pristine baseline and this release.
Never import the old code or automatically run a user's merged changes.
"""
from pathlib import Path
import argparse
import datetime
import difflib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import adapters as a
import kg_profile as profile


def digest(data):
    return None if data is None else a.digest(data)


def normalized(data):
    return data.replace(b"\r\n", b"\n") if data is not None else None


def merge(base, mine, upstream):
    """Line-level preview only. Ambiguous touching edits require a human decision."""
    if mine == base or mine == upstream:
        return upstream
    if upstream == base:
        return mine
    lines = base.splitlines(True)
    edits = []
    for text in (mine, upstream):
        other = text.splitlines(True)
        for op, i, j, u, v in difflib.SequenceMatcher(None, lines, other, autojunk=False).get_opcodes():
            if op != "equal":
                patch = (i, j, other[u:v])
                if patch not in edits:
                    edits.append(patch)
    edits.sort()
    for (_, end, _), (start, _, _) in zip(edits, edits[1:]):
        if end >= start:
            return None
    for i, j, repl in reversed(edits):
        lines[i:j] = repl
    return "".join(lines)


def separate(*paths):
    for n, p in enumerate(paths):
        for q in paths[n+1:]:
            if p.is_relative_to(q) or q.is_relative_to(p):
                raise ValueError("Use separate old, baseline, release and learner directories.")


def content(path, rel):
    return a.read(profile.safe(path, rel))


def inspect(target, base, space):
    separate(target, base, space, ROOT)
    if not target.is_dir() or not base.is_dir() or not a.version(base) or not a.version(target):
        raise ValueError("Select an installed skill and a clean release of its original version.")
    if a.version(base) != a.version(target) or a.version(base) == "unknown":
        raise ValueError("Baseline version mismatch.")
    if any((base / f).exists() for f in profile.LEGACY) or not (base / "scripts/experience.py").is_file():
        raise ValueError("Use a clean, trusted baseline, not another personal installation.")
    if (target / ".skillkit.json").exists():
        raise ValueError("Update the SkillKit source, not a managed copy.")
    if (ROOT / ".skillkit-meta.json").exists() or any((ROOT / k).exists() for k in profile.LEGACY):
        raise ValueError("Run the upgrade from a clean release folder.")
    audit = {"from": a.version(base), "to": a.version(ROOT), "target": str(target),
             "base": str(base), "space": str(space), "files": {}, "custom": [], "legacy": []}
    for rel in a.FILES + ["README.md", "README.zh-CN.md"]:
        original, current, new = (content(path, rel) for path in (base, target, ROOT))
        if new is None:
            raise ValueError("Incomplete release: " + rel)
        if rel.startswith("README") and current is None:
            continue
        audit["files"][rel] = list(map(digest, (original, current, new)))
        if normalized(current) not in (normalized(original), normalized(new)):
            audit["custom"].append(rel)
    for rel in profile.LEGACY:
        data = content(target, rel)
        if data is not None:
            audit["legacy"].append(rel)
            audit["files"][rel] = [None, digest(data), None]
    if content(target, ".skillkit-meta.json") is not None:
        audit["metadata"] = digest(content(target, ".skillkit-meta.json"))
    audit["guide"] = digest(content(space, "customizations/guide.md"))
    return audit


def prepare(audit):
    root, prior, space = (Path(audit[k]) for k in ("target", "base", "space"))
    folder = profile.local(space / "migrations" / datetime.datetime.now().strftime("upgrade-%Y%m%d-%H%M%S-%f"))
    folder.mkdir(parents=True, mode=0o700, exist_ok=False)
    def write(name, data):
        a.atomic(profile.safe(folder, name), data)
    write("plan.json", a.encode(audit))
    decisions = {}
    for rel in audit["custom"]:
        versions = []
        for kind, path in (("base", prior), ("local", root), ("official", ROOT)):
            data = content(path, rel)
            if data is not None:
                write(kind + "/" + rel, data)
            versions.append(normalized(data))
        decisions[rel] = "review"
        if all(x is not None for x in versions) and rel.endswith(".md"):
            b, m, n = (v.decode("utf8") for v in versions)
            combined = merge(b, m, n)
            diff = "".join(difflib.unified_diff(b.splitlines(True), m.splitlines(True), "base", "local"))
            write("diff/" + rel + ".patch", diff.encode("utf8"))
            if combined is not None:
                write("preview/" + rel, combined.encode("utf8"))
            else:
                decisions[rel] = "conflict"
    for rel in audit["legacy"]:
        decisions[rel] = "review"
    write("decisions.json", a.encode(decisions))
    return {"review": str(folder), "decisions": decisions,
            "next": "Present the changes and ask. No skill or permission changes yet."}


def checked_review(folder, target, space):
    folder = profile.local(folder)
    if folder.parent != space / "migrations" or not folder.name.startswith("upgrade-"):
        raise ValueError("Use a review created under this learner space.")
    plan = a.parse(content(folder, "plan.json"))
    if plan.get("target") != str(target) or plan.get("space") != str(space):
        raise ValueError("Wrong review for this installation.")
    return folder, plan


def apply(target, space, folder):
    folder, plan = checked_review(folder, target, space)
    if (folder / "backup").exists():
        raise ValueError("Review already used. Check the backup before retrying.")
    base = Path(plan["base"])
    if inspect(target, base, space) != plan:
        raise ValueError("Input changed. Prepare a fresh review.")
    choices = a.parse(content(folder, "decisions.json"))
    if set(choices) != set(plan["custom"] + plan["legacy"]):
        raise ValueError("Every changed file needs a decision.")
    changes = {}
    index = {}
    def add(scope, rel, after, expected):
        path = profile.safe(target if scope == "skill" else space, rel)
        before = a.read(path)
        if digest(before) != expected:
            raise ValueError("File changed: " + rel)
        if before != after:
            changes[path] = (before, after)
            index[str(path)] = [digest(before), digest(after)]
    for rel in plan["custom"]:
        if choices[rel] not in ("methods", "archive") or (
                choices[rel] == "methods" and not rel.endswith(".md")):
            raise ValueError("Resolve local edits explicitly: " + rel)
    if "methods" in choices.values():
        text = content(folder, "approved.md")
        if not text or not text.decode("utf8").strip():
            raise ValueError("Supply a reviewed approved.md before adopting methods.")
        guide = content(space, "customizations/guide.md") or b""
        if text.strip() not in guide:
            add("user", "customizations/guide.md", (guide.rstrip()+b"\n\n" if guide else b"")+text,
                plan["guide"])
    for rel in plan["legacy"]:
        if choices[rel] != "move":
            raise ValueError("Review the personal file before moving: " + rel)
        new = profile.LEGACY[rel]
        current = content(target, rel)
        if digest(current) != plan["files"][rel][1]:
            raise ValueError("Legacy file changed.")
        if content(space, new) != current:
            add("user", new, current, None)
    for rel, (_, old, new) in plan["files"].items():
        if rel in profile.LEGACY:
            continue
        data = content(ROOT, rel)
        if digest(data) != new:
            raise ValueError("Release changed.")
        add("skill", rel, data, old)
    if plan.get("metadata"):
        meta = a.parse(content(target, ".skillkit-meta.json"))
        if meta.get("name") != "knowledge-guide" or meta.get("version") != plan["from"]:
            raise ValueError("SkillKit metadata mismatch.")
        meta.update(version=plan["to"], updatedAt=datetime.datetime.now(datetime.timezone.utc).isoformat())
        add("skill", ".skillkit-meta.json", a.encode(meta), plan["metadata"])
    for rel in plan["legacy"]:
        add("skill", rel, None, plan["files"][rel][1])
    if changes:
        a.atomic(profile.safe(folder, "changes.json"), a.encode(index))
        a.apply_files(changes, folder / "backup")
    return {"changed": len(changes), "review": str(folder), "connections_changed": False,
            "next": "Confirm which client may use which material. Recheck adapters or refresh your package manager."}


def restore(target, space, folder, write):
    folder, plan = checked_review(folder, target, space)
    changes = {}
    backup = folder / "backup"
    index = a.parse(content(folder, "changes.json"))
    records = json.loads(content(backup, "files.json"))
    valid = {profile.safe(target, rel) for rel in a.FILES + ["README.md", "README.zh-CN.md",
             ".skillkit-meta.json", *profile.LEGACY]}
    valid |= {profile.safe(space, rel) for rel in [*profile.LEGACY.values(), "customizations/guide.md"]}
    if len(records) != len(index) or {r["file"] for r in records} != set(index):
        raise ValueError("Incomplete backup.")
    for i, row in enumerate(records):
        path = Path(row["file"])
        if path not in valid or row["prior"] not in (None, str(i)):
            raise ValueError("Invalid restore target.")
        prior = content(backup, str(i)) if row["prior"] is not None else None
        current = a.read(path)
        if [digest(prior), digest(current)] != index[str(path)]:
            raise ValueError("Modified since upgrade. Preserve newer changes first.")
        changes[path] = (current, prior)
    if write:
        a.apply_files(changes, folder / "before-restore")
    return {"action": "restored" if write else "preview", "files": len(changes),
            "next": "Check client connections and adapter versions separately."}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("target")
    ap.add_argument("--base", help="pristine old release folder")
    ap.add_argument("--space", default=str(profile.default()))
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--prepare", action="store_true")
    g.add_argument("--apply", metavar="REVIEW")
    g.add_argument("--restore", metavar="REVIEW")
    ap.add_argument("--confirm-restore", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf8")
    try:
        target = Path(args.target).expanduser().absolute()
        if target.resolve() != target or target.is_symlink() or target in (target.parent, Path.home()):
            raise ValueError("Select the actual skill source directory.")
        space = profile.local(args.space)
        if args.restore:
            result = restore(target, space, args.restore, args.confirm_restore)
        elif args.apply:
            result = apply(target, space, args.apply)
        else:
            if not args.base:
                ap.error("--base is required for comparison")
            plan = inspect(target, Path(args.base).resolve(strict=True), space)
            result = prepare(plan) if args.prepare else {k:v for k,v in plan.items() if k!="files"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
