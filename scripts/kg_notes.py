"""Local shortcuts to existing Markdown. No generated pages, imports or transcript reads."""

import os
from pathlib import Path, PureWindowsPath
import re
import secrets
from urllib.parse import unquote

import adapters as files
import lesson

LIMIT = 64
MAX_PAGE = 256 * 1024
MAX_BYTES = 1024 * 1024
MAX_EDGES = 256


def need(ok, what):
    if not ok:
        raise ValueError(what)


def shortcut(home_key):
    return home_key.with_suffix(".notes.json")


def load(root, key):
    if not key.exists():
        return None
    need(not key.is_symlink() and key.resolve() == key and key.is_file()
         and key.stat().st_nlink == 1, "Unsafe shortcut")
    rec = files.parse(files.read(key))
    need(set(rec) == {"version", "root", "index", "id", "directory"}
         and rec["version"] == 1 and rec["root"] == str(root)
         and isinstance(rec["index"], str) and re.fullmatch("[0-9a-f]{24}", rec["id"]),
         "Invalid shortcut. Inspect local registration.")
    return rec


def identity(root):
    info = root.stat()
    return [info.st_dev, info.st_ino]


def choices(root, inside):
    # Probe names only at the requested root, never walk its ancestors or open materials.
    found = []
    for folder in sorted(lesson.FOLDERS):
        name = folder + "/INDEX.md"
        try:
            if inside(root, name).is_file():
                found.append(name)
        except (OSError, ValueError, RuntimeError):
            continue
    return found


def target(root, inside, parent, href):
    name = unquote(href.split("#")[0].split("?")[0])
    need(name and not PureWindowsPath(name).anchor and "\\" not in name
         and ":" not in name and len(name) <= 1024, "nonlocal link")
    parts = list(parent.relative_to(root).parts)
    for part in name.split("/"):
        if part == "..":
            need(parts, "outside")
            parts.pop()
        elif part not in ("", "."):
            need(not part.startswith("."), "hidden")
            parts.append(part)
            # Reject a redirected intermediate directory even when followed by '..'.
            inside(root, "/".join(parts))
    dest = inside(root, "/".join(parts))
    need(dest.is_file(), "missing")
    return dest


def follow(root, inside, index, evidence=False):
    start = inside(root, index)
    base = start.parent
    need(start.suffix.lower() == ".md" and base != root and start.is_file()
         and all(not s.startswith(".") for s in Path(index).parts),
         "Choose an existing Markdown entry inside a dedicated notes subfolder")
    todo, seen = [start], {start}
    nodes, refs, issues, edges = {}, {}, [], []
    total = 0
    excerpt = ""
    for item in todo:
        name = item.relative_to(root).as_posix()
        try:
            need(inside(root, name).is_file(), "missing note")
            size = item.stat().st_size
            need(0 < size <= MAX_PAGE and total + size <= MAX_BYTES, "read limit")
            raw = item.read_bytes()
            total += len(raw)
            text = raw.decode("utf-8-sig")
            need(len(raw) == size and text.strip(), "empty or changing")
        except (ValueError, OSError, RuntimeError):
            need(item != start, "Cannot read course index safely")
            issues.append({"unread": name})
            continue
        nodes[name] = files.digest(raw)
        if item == start:
            excerpt = text
        # Only literal inline Markdown links. Never execute course content.
        plain = re.sub(r"(?ms)^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[ \t]*$|\Z)", "", text)
        plain = re.sub(r"<!--.*?-->|[\x60][^\x60\n]*[\x60]", "", plain, flags=re.S)
        for match in lesson.LINK_START.finditer(plain):
            if len(edges) >= MAX_EDGES:
                if not any("link_limit" in w for w in issues):
                    issues.append({"link_limit": MAX_EDGES})
                break
            dest = lesson.DESTINATION.match(plain, match.end())
            if not dest:
                issues.append({"unparsed_link": name})
                break
            href = dest.group(1) or dest.group(2)
            if href.startswith(("#", "http://", "https://", "mailto:")):
                continue
            try:
                nxt = target(root, inside, item.parent, href)
            except (ValueError, RuntimeError, OSError):
                issues.append({"from": name, "unresolved": href[:180]})
                edges.append((name, None))
                continue
            rel = nxt.relative_to(root).as_posix()
            edges.append((name, rel))
            if nxt.suffix.lower() == ".md" and nxt.is_relative_to(base):
                if nxt not in seen:
                    seen.add(nxt)
                    if len(todo) >= LIMIT:
                        issues.append({"note_limit": rel})
                    else:
                        todo.append(nxt)
            else:
                # Source documents and held-out tests outside the notes tree stay closed.
                refs[rel] = None
    result = dict(mode="markdown", index=index, notes=list(nodes), source_paths=list(refs),
                  issues=issues, fingerprint=files.digest(files.encode(nodes)))
    if not evidence:
        result.update(links=edges, entry=excerpt[:4200], more=len(excerpt) > 4200,
                      hashes=nodes)
    return result


def inspect(root, registry, inside, action, index=None, expected=None, apply=False,
            observed=None):
    db = registry(root)
    key = shortcut(db)
    old = load(root, key)
    if expected is not None:
        need(old and expected == old["id"], "Shortcut identity changed")
    if action == "detach":
        need(old and expected, "Use the shortcut identifier from a previous lookup")
        if apply:
            need(load(root, key) == old, "Shortcut changed")
            key.unlink()
        return dict(index=old["index"], status="detached" if apply else "preview", file=str(key))
    need(not db.exists() and not (root / "planning/.kg").exists(),
         "Managed project or marker present. Review its identity.")
    if old:
        need(not index or index == old["index"], "Choose the registered index or detach first")
        need(old["directory"] == identity(root), "Course directory replaced")
        index = old["index"]
    if action == "identify":
        need(old and inside(root, index).is_file(), "Missing shortcut or entry")
        return {"root": str(root), "id": old["id"]}
    if not index:
        options = choices(root, inside)
        need(len(options) == 1, "Choose one notes folder with --index or use lesson.py discover")
        index = options[0]
    view = follow(root, inside, index, action == "evidence")
    view.update(root=str(root), registered=bool(old), id=old["id"] if old else None)
    if action == "attach":
        view["file"] = str(key)
        view["status"] = "already_attached" if old else "preview"
        if apply and not old:
            need(observed == view["fingerprint"], "Preview again. Notes changed or missing --observed.")
            need(not view["issues"], "Resolve incomplete or unsafe links before registering")
            record = dict(version=1, index=index, id=secrets.token_hex(12),
                          root=str(root), directory=identity(root))
            key.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with os.fdopen(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(files.encode(record))
            view.update(status="attached", registered=True, id=record["id"])
    return view
