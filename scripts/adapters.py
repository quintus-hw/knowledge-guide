"""Install optional, local Knowledge Guide adapters. All writes require --apply."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from kg_hosts import HOSTS, BUDDY, PLUGINS, home, skill

COMMANDS = dict(claude=("claude", "claude-desktop"), codex=("codex",), workbuddy=("workbuddy",),
                codebuddy=("codebuddy",), qoder=("qodercli", "qoder"), minimax=("mcode", "minimax"),
                pi=("pi",), omp=("omp",), hermes=("hermes",), openclaw=("openclaw",), opencode=("opencode",))
FILES = ["SKILL.md", "LICENSE"] + ["references/" + n + ".md" for n in
         "classroom coffee continuity course decisions dialogue formula growth image inquiry lab library page paper practice process recovery rehearsal relay rolling spiral voice".split()]
FILES += ["scripts/" + n for n in ("classroom.py", "kg_hosts.py", "adapters.py", "experience.py",
          "lesson.py", "prepare.py", "teaching_lab.py", "teaching_matrix.mjs", "native.mjs", "hermes_bridge.py",
          "profile.py", "kg_profile.py", "upgrade.py", "context.py")]
FILES += ["references/prepare.md", "references/teach.md", "references/portrait.md"]
FILES += ["references/welcome.md", "references/upgrade.md", "references/project.md",
          "references/project-examples.md", "references/navigation.md",
          "scripts/project.py", "scripts/kg_map.py", "scripts/kg_notes.py", "references/office.md"]
FILES += ["INSTALL.md", "compatibility/manifest.json", "compatibility/sources.json",
          "compatibility/GUIDE.md", "scripts/kg_compat.py", "scripts/onboard.py"]


def unique(items):
    out = {}
    for k, v in items:
        if k in out:
            raise ValueError("Duplicate JSON key. Merge manually before continuing.")
        out[k] = v
    return out


def read(path):
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("Expected a local configuration file under 8 MiB.")
    return path.read_bytes()


def parse(data):
    if data is None:
        return {}
    value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique,
                       parse_constant=lambda v: int(v))
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf8")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def hook_prefix(groups, raw):
    """Return just our new first property. Do not reformat unrelated settings."""
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    data = encode({"hooks": {k: [v] for k, v in groups.items()}}).rstrip()[1:-2]
    return data.replace(b"\n", nl) + b","


def atomic(path, data):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if data is None:
        path.unlink(missing_ok=True)
        return
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".kg-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def definition(name, script, windows=None):
    win = os.name == "nt" if windows is None else windows
    paths = [Path(sys.executable).absolute(), script.absolute()]
    if any(re.search(r'[\x00-\x1f$%!\x60"]', str(p)) for p in paths):
        raise ValueError("Unsupported shell characters in installation path.")
    args = " hook" + ("" if name == "codex" else " " + name)
    handler = {"type": "command", "timeout": 5}
    if win and name in ("codex", "claude", *BUDDY):
        py, src = ["'" + str(p).replace("'", "''") + "'" for p in paths]
        cmd = f"& {py} -I -B -S {src}" + args
        if name in BUDDY:
            # WorkBuddy's shell: powershell requests pwsh even on systems with
            # only Windows PowerShell. Use the supported direct command instead.
            cmd = 'powershell.exe -NoProfile -NonInteractive -Command "' + cmd + '"'
        else:
            handler["shell"] = "powershell"
        if name == "codex":
            handler["commandWindows"] = cmd
    elif win:
        py, src = ['"' + p.as_posix() + '"' for p in paths]
        cmd = f"{py} -I -B -S {src}" + args
    else:
        py, src = map(lambda p: shlex.quote(str(p)), paths)
        cmd = f"{py} -I -B -S {src}" + args
    handler["command"] = cmd
    # Literal 'compact' also matches the regexp-based clients. Recheck the
    # exact source inside the handler; MiniMax only accepts literal names.
    rule = {"matcher": "^compact$" if name == "codex" else "compact", "hooks": [handler]}
    groups = {"SessionStart": rule}
    if HOSTS[name].tools:
        groups["PreToolUse"] = {"matcher": "|".join(HOSTS[name].tools), "hooks": [handler.copy()]}
    return groups


def version(folder):
    p = folder / "SKILL.md"
    if not p.is_file():
        return None
    header = p.read_text("utf-8-sig").split("---", 2)
    if len(header) != 3 or header[0].strip():
        return "unknown"
    m = re.search(r'(?m)^\s*version:\s*["\x27]?(\d+\.\d+\.\d+(?:-[\w.-]+)?)["\x27]?\s*$', header[1])
    return m[1] if m else "unknown"


def guard(path, base):
    if path.resolve() != path or path.is_symlink() or not path.is_relative_to(base):
        raise ValueError("Refusing a redirected configuration or state file.")


def apply_files(changes, saved):
    # Build the entire write set first. Never include lessons or runtime state.
    for path, (prev, _) in changes.items():
        if read(path) != prev:
            raise ValueError("Configuration changed during preview. Retry.")
    saved.mkdir(parents=True, mode=0o700, exist_ok=False)
    old_files = []
    for i, (path, (prev, _)) in enumerate(changes.items()):
        old_files.append({"file": str(path), "prior": None if prev is None else str(i)})
        if prev is not None:
            atomic(saved / str(i), prev)
    atomic(saved / "files.json", encode(old_files))
    done = []
    try:
        for path, (prev, data) in changes.items():
            if read(path) != prev:
                raise ValueError("File changed during install. Retry.")
            atomic(path, data)
            done.append(path)
            if read(path) != data:
                raise OSError("Readback failed.")
    except BaseException:
        for path in reversed(done):
            prev, data = changes[path]
            if read(path) == data:
                atomic(path, prev)
        raise


def native(name, base, target):
    paths = [name, str(Path(sys.executable).absolute()), str(target.resolve() / "scripts/classroom.py"),
             str(base / "knowledge-guide/classrooms-v1.sqlite3")]
    def render(file):
        source = (ROOT / "scripts" / file).read_text("utf8")
        return source.replace('"__KG_NATIVE_PATHS__"', json.dumps(paths)).encode("utf8")
    if name == "hermes":
        return {"plugins/knowledge-guide/__init__.py": render("hermes_bridge.py"),
                "plugins/knowledge-guide/plugin.yaml": (
                    f'name: knowledge-guide\nversion: "{version(ROOT)}"\ndescription: Classroom recovery\n'
                    'provides_hooks: [pre_tool_call, post_compaction, pre_llm_call]\n').encode()}
    js = render("native.mjs")
    if name == "openclaw":
        return {"extensions/knowledge-guide/index.js": js,
                "extensions/knowledge-guide/package.json": encode({
                    "name": "knowledge-guide", "type": "module", "version": version(ROOT),
                    "openclaw": {"extensions": ["./index.js"]}}),
                "extensions/knowledge-guide/openclaw.plugin.json": encode({
                    "id": "knowledge-guide", "name": "Knowledge Guide", "version": version(ROOT),
                    "configSchema": {"type": "object", "properties": {}, "additionalProperties": False}})}
    if name == "opencode":
        return {"plugins/knowledge-guide/index.ts": js}
    return {"extensions/knowledge-guide.ts": js}


def stage_skill(target, base, managed, change):
    # Keep existing package-manager projections, including junctions, external.
    from kg_profile import LEGACY
    if managed and target.exists():
        import kg_compat
        kg_compat.validate_version(kg_compat.detect(target), kg_compat.registry())
    if any((target / rel).exists() for rel in LEGACY):
        raise ValueError("Personal documents in the old skill. Review them before upgrading.")
    if target.exists() and not managed:
        if not (target / "scripts/kg_hosts.py").is_file() or not (target / "scripts/classroom.py").is_file() or version(target) != version(ROOT):
            if target.resolve() != target or any(p.is_file() or p.is_symlink() for p in target.rglob("*")):
                raise ValueError("Existing skill is externally managed. Update it at source first.")
        else:
            return {}
    if (ROOT / "references/learner-profile.md").exists() or (ROOT / ".skillkit-meta.json").exists():
        raise ValueError("Install public files from a release. Project personal skills via their manager.")
    signature = {}
    for p in FILES:
        file = target / p
        guard(file, base)
        data = read(ROOT / p)
        if data is None or (ROOT / p).resolve() != ROOT / p:
            raise ValueError("Missing or redirected source file: " + p)
        before = read(file)
        if (before is None and p in managed) or (
                before is not None and managed.get(p) != digest(before) and before != data):
            raise ValueError("Local changes in " + p)
        signature[p] = digest(data)
        change(file, before, data)
    return signature


def plugin(name, base, target, receipt, action, apply, info):
    old = read(receipt)
    rec = parse(old)
    want = native(name, base, target)
    owned = rec.get("extensions", {})
    if old is not None and (rec.get("host") != name or rec.get("schema") != 1 or
                            not isinstance(owned, dict) or owned.keys() - want.keys()):
        raise ValueError("Unexpected extension receipt.")
    managed = rec.get("files", {})
    changes = {}
    def change(path, before, after):
        if before != after:
            changes[path] = (before, after)
    if action == "check":
        return dict(info, managed=bool(owned), configured=all(read(base / p) == data for p, data in want.items()),
                    present=all((target / p).is_file() for p in ("SKILL.md", "scripts/classroom.py", "scripts/kg_hosts.py")),
                    intact=all(digest(read(target / p) or b"") == sig for p, sig in managed.items() if p in FILES),
                    current=info["version"] == version(ROOT), runtime="unverified")
    if action == "uninstall" and not owned:
        return dict(info, status="not managed; nothing changed")
    if action == "install":
        managed = stage_skill(target, base, managed, change)
    signature = {}
    for rel, data in want.items():
        path = base / rel
        guard(path, base)
        before = read(path)
        if before is not None and owned.get(rel) != digest(before):
            raise ValueError("Unowned or changed extension: " + rel)
        if action == "install":
            signature[rel] = digest(data)
        change(path, before, data if action == "install" else None)
    new = dict(schema=1, host=name, extensions=signature, files=managed)
    change(receipt, old, encode(new) if managed or signature else None)
    info.update(action=action, paths=list(want), changed_files=len(changes),
                status="preview" if changes else "unchanged", runtime="unverified")
    if apply and changes:
        backup = base / "knowledge-guide/backups" / datetime.datetime.now().strftime("%Y%m%dT%H%M%S-%f")
        apply_files(changes, backup)
        info.update(status="applied", backup=str(backup))
    return info


def manage(name, action, apply=False):
    base, target = home(name), skill(name)
    directory = base / "knowledge-guide"
    config = base / HOSTS[name].settings if name not in PLUGINS else base / next(iter(native(name, base, target)))
    receipt = directory / "adapter.json"
    for p in (receipt, config, directory / "backups"):
        guard(p, base)
    info = {"host": name, "config": str(config), "skill": str(target), "version": version(target)}
    if action == "detect":
        return dict(info, profile=base.is_dir(), command=any(shutil.which(c) for c in COMMANDS[name]))
    if name in PLUGINS:
        return plugin(name, base, target, receipt, action, apply, info)
    prev, saved_receipt = read(config), read(receipt)
    settings, rec = parse(prev), parse(saved_receipt)
    if saved_receipt is not None and (rec.get("host") != name or rec.get("schema") != 1 or
                                      not isinstance(rec.get("groups"), dict)):
        raise ValueError("Adapter receipt is for a different host or schema.")
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("Custom hook configuration. Merge manually.")
    old = rec.get("groups", {})
    wanted = definition(name, target.resolve() / "scripts/classroom.py")
    changes = {}
    managed = rec.get("files", {})
    def change(path, before, after):
        if before != after:
            changes[path] = (before, after)
    for event in old.keys() | wanted.keys():
        if not isinstance(hooks.get(event, []), list):
            raise ValueError("Hook group must be an array.")
    ready = all(hooks.get(k, []).count(g) == 1 for k, g in wanted.items())
    installed = all((target / p).is_file() for p in ("SKILL.md", "scripts/classroom.py", "scripts/kg_hosts.py"))
    if action == "check":
        intact = all(read(target / p) is not None and digest(read(target / p)) == sig
                     for p, sig in managed.items() if p in FILES)
        return dict(info, managed=bool(old), configured=ready, present=installed, intact=intact,
                    current=info["version"] == version(ROOT), runtime="unverified")
    if action == "uninstall" and not old:
        return dict(info, status="not managed; nothing changed")
    if ready and not old and installed:
        return dict(info, status="already configured externally; left untouched")
    # Refuse to take over another installation or a hand-edited command.
    for k, rule in old.items():
        if hooks.get(k, []).count(rule) != 1:
            raise ValueError("Managed Hook changed or missing. Review before replacing.")
        hooks[k].remove(rule)
        if not hooks[k] and k not in rec.get("prior_events", []):
            del hooks[k]
    if action == "install":
        if any("classroom.py" in json.dumps(group) for k in wanted for group in hooks.get(k, [])):
            raise ValueError("Existing classroom hook detected. Resolve it without duplicating.")
        managed = stage_skill(target, base, managed, change)
        initial = rec.get("prior_events", list(hooks))
        rec = dict(schema=1, host=name, files=managed, groups=wanted, prior_events=initial,
                   prior_hooks=rec.get("prior_hooks", "hooks" in parse(prev)))
        for k, rule in wanted.items():
            hooks.setdefault(k, []).append(rule)
        if old == wanted and ready:
            # Preserve original ordering, whitespace and any unrelated edits.
            final = prev
            settings = parse(prev)
        elif not old and prev and "hooks" not in parse(prev) and parse(prev):
            pos = prev.index(b"{") + 1
            final = prev[:pos] + hook_prefix(wanted, prev) + prev[pos:]
        else:
            final = encode(settings)
        new_receipt = encode(rec)
    else:
        if not hooks and not rec.get("prior_hooks"):
            del settings["hooks"]
        final = encode(settings)
        if prev and "hooks" not in settings:
            prefix = hook_prefix(old, prev)
            pos = prev.index(b"{") + 1
            if prev[pos:].startswith(prefix):
                final = prev[:pos] + prev[pos+len(prefix):]
        # Keep ownership hashes so that a later upgrade can still distinguish
        # our own files from a skill provided by a package manager.
        new_receipt = encode(dict(schema=1, host=name, files=managed, groups={})) if managed else None
    if parse(final) != settings:
        raise ValueError("Configuration round trip mismatch.")
    change(config, prev, final)
    change(receipt, saved_receipt, new_receipt)
    info.update(action=action, definitions=wanted if action == "install" else old,
                changed_files=len(changes), status="preview" if changes else "unchanged")
    if apply and changes:
        backup = directory / "backups" / datetime.datetime.now().strftime("%Y%m%dT%H%M%S-%f")
        apply_files(changes, backup)
        info.update(status="applied", backup=str(backup))
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=("detect", "check", "install", "uninstall"))
    ap.add_argument("hosts", nargs="*", metavar="HOST")
    ap.add_argument("--apply", action="store_true", help="write only the named adapters")
    args = ap.parse_args()
    if args.action in ("install", "uninstall") and not args.hosts:
        ap.error("Select hosts explicitly: " + ", ".join(HOSTS))
    if any(n not in HOSTS for n in args.hosts):
        ap.error("Unknown host. Choose from " + ", ".join(HOSTS))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    failed = False
    for name in dict.fromkeys(args.hosts or HOSTS):
        try:
            if args.action == "install":
                from kg_profile import status
                onboarding = status(name, skill(name))
            result = manage(name, args.action, args.apply)
            if args.action == "install":
                result["learner"] = onboarding
            if args.action == "check" and not all(result[k] for k in ("configured", "present", "intact", "current")):
                failed = True
        except (ValueError, OSError, RuntimeError, TypeError, KeyError) as exc:
            failed = True
            result = dict(host=name, error=str(exc))
            if args.action == "install":
                result["next"] = "先向用户说明旧版或自定义修改。不要强制覆盖。Start at INSTALL.md and review references/upgrade.md."
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
