"""Opt-in learner connections. Reporting a candidate never authorizes using it."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from types import SimpleNamespace

import experience as log
import kg_hosts

ROOT = Path(__file__).resolve().parents[1]
LEGACY = {"references/learner-profile.md": "profile/learner-profile.md",
          "references/maintenance.md": "preferences/maintenance.md",
          "references/teaching-cases.md": "examples/teaching-cases.md"}
AREAS = {"background": "profile", "examples": "examples",
         "methods": "customizations", "library": "private"}
INTRO = ("请先告诉用户可只上这堂课，也可以介绍长期方向、已有基础、典型困难和希望怎样合作。"
         "旧资料可接续。说明哪些内容会保存、供谁使用，等本人选择后再写。"
         " Offer a one-off lesson, a lasting learner profile or review of an earlier setup before writing.")


def default():
    return Path.home().resolve() / ".knowledge-guide"


def local(value):
    path = Path(value).expanduser().absolute()
    if (path.resolve() != path or path.is_symlink() or path == path.parent or
            path == Path.home().resolve() or path.is_relative_to(ROOT) or
            path.drive.startswith("\\\\") or (path.exists() and not path.is_dir())):
        raise ValueError("Use a dedicated local directory outside the skill, without links.")
    for host in kg_hosts.HOSTS:
        folder = kg_hosts.skill(host)
        if path.is_relative_to(folder):
            raise ValueError("Keep private files outside installed skills.")
    return path


def safe(base, relative):
    p = base / relative
    if (not p.is_relative_to(base) or p.resolve() != p or p.is_symlink() or
            (p.exists() and (not p.is_file() or p.stat().st_nlink != 1))):
        raise ValueError("Unexpected path or link. Check the file locally.")
    return p


def connection(host):
    if host != "shared" and host not in kg_hosts.HOSTS:
        raise ValueError("Specify a supported host.")
    return safe(local(default()), "preferences/" + host + ".json")


def read(host):
    path = connection(host)
    if not path.exists():
        return None
    spec = json.loads(path.read_text("utf-8-sig"))
    if (not isinstance(spec, dict) or spec.get("schema") != 1 or spec.get("host") != host or
            spec.get("mode") not in ("local", "session") or not isinstance(spec.get("use"), list)
            or not set(spec["use"]) <= set(AREAS)):
        raise ValueError("Unrecognized profile. Keep the original and review it.")
    return spec


def status(host=None, package=ROOT):
    if not host:
        try:
            host = kg_hosts.identify()
        except ValueError:
            host = None
    info = {"host": host}
    if not host and any(connection(n).exists() for n in kg_hosts.HOSTS):
        return dict(info, state="review", next="Specify --host before using any shared material. 当前有客户端例外，先确认客户端。")
    spec = (read(host) if host else None) or read("shared")
    if spec:
        info["choice"] = spec["host"]
    if spec and spec["mode"] == "session":
        return dict(info, state="session", next="Teach without cross-course records.")
    legacy = [i for i in LEGACY if (package / i).is_file()]
    if spec:
        space = local(spec["space"])
        paths = {}
        missing = []
        for part in spec["use"]:
            folder = local(spec["library"] if part == "library" else space / AREAS[part])
            paths[part] = str(folder)
            if part == "library":
                if spec.get("existing_library") and not (folder / "library.sqlite3").is_file():
                    missing.append(part)
            elif not folder.is_dir():
                missing.append(part)
            else:
                leaf = {"background": "learner-profile.md", "examples": "teaching-cases.md",
                        "methods": "guide.md"}[part]
                safe(folder, leaf)
        memo = safe(space, "preferences/maintenance.md")
        if "background" in spec["use"] and memo.exists():
            paths["maintenance"] = str(memo)
        no_profile = "background" in paths and not (space / "profile/learner-profile.md").exists()
        if legacy:
            info["in_package"] = legacy
        if "library" in paths:
            from kg_compat import library_state
            try:
                library_state(Path(paths["library"]))
            except (ValueError, OSError):
                info["library_review"] = True
                paths.pop("library")
        review = bool(legacy or missing or info.get("library_review"))
        return dict(info, state="review" if review else "linked", paths=paths, missing=missing,
                    needs_introduction=no_profile,
                    next="Read INSTALL.md. 先核对异常项，保留已有接续选择，可先在本课学习。" if review else
                    INTRO if no_profile else "Use approved material only.")
    seen = [p for p in ("private/library.sqlite3", "profile", "examples", "customizations")
            if (default() / p).exists()]
    return dict(info, state="review" if seen or legacy else "first",
                candidate_paths=seen, in_package=legacy, next=INTRO)


def inspect_library(directory):
    """Validate the original event format, including retired and superseded entries."""
    db = local(directory) / "library.sqlite3"
    if db.with_name(db.name + "-journal").exists():
        raise ValueError("Close writers and recover the original journal first.")
    if not log.check_files(db):
        raise ValueError("No existing library at this location.")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True, isolation_level=None)) as conn:
        active = log.transact(conn, SimpleNamespace(action="list", course=None), False)
        sha = hashlib.sha256()
        count = 0
        for row in conn.execute("SELECT * FROM events ORDER BY key,rev"):
            sha.update(json.dumps(row, ensure_ascii=True).encode())
            count += 1
        return {"format": "KGE1", "events": count, "active": len(active), "digest": sha.hexdigest()}


def copy_library(source, target, apply=False):
    """Copy a verified snapshot, never merge histories by key or replace a live DB."""
    source, target = local(source), local(target)
    db = source / "library.sqlite3"
    dest = safe(target, db.name)
    if dest.exists() or any(target.glob("library.sqlite3-*")):
        raise ValueError("Destination in use. Keep both histories separate.")
    facts = inspect_library(source)
    if apply:
        target.mkdir(parents=True, mode=0o700, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target) as tmp:
            temp = Path(tmp) / db.name
            with closing(sqlite3.connect(db.as_uri()+"?mode=ro", uri=True)) as old, \
                    closing(sqlite3.connect(temp)) as new:
                old.backup(new)
            temp.chmod(0o600)
            if inspect_library(tmp) != facts or inspect_library(source) != facts:
                raise ValueError("Source changed or verification failed.")
            if os.name == "nt":
                temp.rename(dest)
            else:
                os.link(temp, dest)
                temp.unlink()
        if inspect_library(target) != facts:
            raise ValueError("Copy changed. The source is untouched. Do not switch.")
    return dict(facts, operation="copied" if apply else "preview", switched=False)


def init(host, mode, use, space=None, library=None, apply=False, replace=False):
    import adapters
    path = connection(host)
    old = adapters.read(path)
    if old is not None:
        read(host)
    proposed = {"schema": 1, "host": host, "mode": mode, "use": sorted(set(use))}
    dirs = []
    if mode == "session":
        if use or space or library:
            raise ValueError("Session-only preferences take no personal data.")
    else:
        if not use or (library and "library" not in use):
            raise ValueError("Choose the permitted areas explicitly with --use.")
        root = local(space or default())
        proposed["space"] = str(root)
        for name in proposed["use"]:
            if name != "library":
                dirs.append(local(root / AREAS[name]))
        if "library" in use:
            loc = local(library or root / "private")
            proposed["library"] = str(loc)
            exists = (loc / "library.sqlite3").exists()
            if library or exists:
                inspect_library(loc)
            proposed["existing_library"] = exists
    if old and json.loads(old).get("existing_library") is False and proposed.get("existing_library"):
        if dict(json.loads(old), existing_library=True) == proposed:
            return {"state": "unchanged", "connection": json.loads(old)}
    if old and json.loads(old) == proposed:
        return {"state": "unchanged", "connection": proposed}
    if old and not replace:
        raise ValueError("A different choice is saved. Review it before using --replace.")
    if apply:
        for d in dirs:
            d.mkdir(parents=True, mode=0o700, exist_ok=True)
        backup = default() / "migrations" / ("link-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        local(backup)
        adapters.apply_files({path: (old, adapters.encode(proposed))}, backup)
    return {"state": "saved" if apply else "preview", "connection": proposed,
            "notice": "No biography or experience created. A first approved keep/once initializes the database."}
