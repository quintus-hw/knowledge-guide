"""On-demand compatibility checks. Never import, fetch or execute an old installation."""
import json
import re
from collections import deque
from pathlib import Path

import adapters as a
import kg_profile as profile

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "compatibility"
DOCS = ("README.md", "README.zh-CN.md")
OPERATIONS = {"review_documents"}


def registry():
    spec = a.parse(a.read(profile.safe(ROOT, "compatibility/manifest.json")))
    if spec.get("format") != 1 or spec.get("version") != a.version(ROOT):
        raise ValueError("Release and compatibility manifest disagree. Use a clean release.")
    return spec


def sources():
    records = a.parse(a.read(profile.safe(ROOT, "compatibility/sources.json")))
    if records.keys() != registry()["history"].keys():
        raise ValueError("Incomplete release fingerprints")
    return records


def hash_at(folder, rel):
    if not rel or any(part in ("", ".", "..") for part in rel.split("/")) or ":" in rel or "\\" in rel:
        raise ValueError("Bad source path")
    payload = a.read(profile.safe(folder, rel))
    return None if payload is None else a.digest(payload.replace(b"\r\n", b"\n"))


def migration_path(contract, old):
    """Plan a shortest supported path. Unknown edges never become executable commands."""
    if old == contract["current"]:
        return []
    queue, seen = deque([(old, [])]), {old}
    while queue:
        current, steps = queue.popleft()
        for edge in contract["changes"]:
            dest, name = edge["to"], edge["operation"]
            if edge["from"] != current or dest in seen or name not in OPERATIONS:
                continue
            chain = steps + [name]
            if dest == contract["current"]:
                return chain
            seen.add(dest)
            queue.append((dest, chain))
    if old in contract["read"]:
        return []  # Preserve a readable older representation, including plain Markdown.
    raise ValueError("No compatible migration for " + str(old))


def routes(spec, version):
    if version == spec["version"]:
        family = spec["current_family"]
    elif version in spec["history"]:
        family = spec["history"][version][1]
    else:
        return {"baseline": "explicit_only"}
    result = {}
    for key, old in spec["families"][family].items():
        rule = spec["components"][key]
        steps = migration_path(rule, old)
        result[key] = steps if steps else ("reuse" if old in rule["write"] else "read_only")
    return result


def detect(folder):
    """Require exact published evidence for unnumbered copies. A label alone never approves a merge."""
    entry = profile.safe(folder, "SKILL.md")
    if not entry.is_file():
        return "missing"
    raw = entry.read_text("utf-8-sig")
    header = raw.split("---", 2)
    if len(header) != 3 or header[0].strip() or not re.search(
            r'(?m)^name:\s*["\x27]?knowledge-guide["\x27]?\s*$', header[1]):
        return "unknown"
    matches = re.findall(r'(?m)^\s*version:\s*["\x27]?([^\s"\x27]+)', header[1])
    if matches:
        return matches[0] if len(matches) == 1 else "unknown"
    # Before metadata existed, require an exact entry or all three independent anchors.
    records = sources()
    hits = []
    for old in ("2.0.0", "3.0.0-rc.2"):
        ref = records[old]
        if hash_at(folder, "SKILL.md") == ref["SKILL.md"]:
            return old
        anchors = ("README.md", "README.zh-CN.md",
                   "scripts/experience.py" if old.startswith("3.") else "references/continuity.md")
        if all(hash_at(folder, f) == ref[f] for f in anchors):
            hits.append(old)
    return hits[0] if len(hits) == 1 else "unknown"


def validate_version(version, spec):
    if version in spec["history"]:
        return
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Unidentified old build. Keep the original. See INSTALL.md for manual comparison.")
    if tuple(map(int, version.split("."))) > tuple(map(int, spec["version"].split("."))):
        raise ValueError("Newer skill detected. Use its own rollback instructions, never downgrade in place.")


def baseline(target, base, names):
    spec = registry()
    found = detect(target)
    validate_version(found, spec)
    if base and detect(base) != found:
        raise ValueError("Baseline version mismatch.")
    known = sources().get(found)
    if known is None:
        if not base or found == spec["version"]:
            raise ValueError("For local editions provide a trusted same-version --base. Keep current installs separate.")
        if not profile.safe(base,"scripts/experience.py").is_file():
            raise ValueError("Unrecognized local baseline")
        return found, {rel:hash_at(base, rel) for rel in names}, "explicit_local"
    if base:
        for rel in set(known) | set(names):
            actual = hash_at(base, rel)
            if actual is None and rel in DOCS:
                continue
            if actual != known.get(rel):
                raise ValueError("The baseline differs from the pinned release: " + rel)
    # Protect against edited version labels on an unrelated or mixed tree.
    matches = sum(hash_at(target, k) == v for k, v in known.items() if k not in DOCS)
    if matches < 3:
        raise ValueError("Too few matching original files. Preserve this installation for manual review.")
    return found, known, "published" if base else "fingerprints"


def library_state(folder):
    """Read the header only, never deserialize personal entries at first contact."""
    db = profile.safe(folder, "library.sqlite3")
    if not profile.log.check_files(db):
        return "absent"
    if db.with_name(db.name+"-journal").exists():
        raise ValueError("The library is in use. Stop writers before upgrading.")
    with db.open("rb") as f:
        header = f.read(100)
    version = "KGE1:" + str(int.from_bytes(header[60:64], "big"))
    if version not in registry()["components"]["library"]["read"]:
        raise ValueError("Unknown library format. Preserve it in place.")
    return version
