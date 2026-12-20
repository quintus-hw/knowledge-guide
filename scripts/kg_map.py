"""Teachers supply meaning. This module handles coverage, references and revisions."""

from collections import defaultdict
import hashlib
import json
import posixpath
import re
from urllib.parse import quote

KEY = re.compile(r"[a-z][a-z0-9_-]{0,47}")
ROOT = "planning/INDEX.md"
PAGE_SIZE = 4800
FIELDS = {"title", "summary", "parent", "basis", "when"}


def check(test, message):
    if not test:
        raise ValueError(message)


def fp(value):
    packed = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(packed.encode()).hexdigest()


def cut(s):
    lines = [l.strip().lstrip("# ").strip() for l in s.splitlines() if l.strip()]
    text = " ".join(lines)
    return text if len(text) <= 155 else text[:155] + "…（节选，详见原页）"


def path(ref):
    kind, _, name = ref.partition(":")
    if kind == "group":
        return "planning/maps/" + name + "/INDEX.md"
    if kind == "module":
        return "planning/lessons/" + name + ".md"
    if kind == "note":
        return "planning/notes/" + name + ".md"
    if kind == "source":
        return name
    return "planning/" + ref + ".md"


def label(text):
    return re.sub(r"[\[\]<>\x60\\]", " ", text.replace("\n", " ")).strip()


def link(src, dest, title):
    return (
        "["
        + label(title)
        + "]("
        + quote(posixpath.relpath(dest, posixpath.dirname(src)), safe="/-._~")
        + ")"
    )


def catalog(d):
    nav = d.get("navigation", {})
    check(isinstance(nav, dict), "Navigation must be a map")
    titles = {"roadmap": "全程路线", "learner": "本课学习证据"}
    titles.update({"module:" + k: v["title"] for k, v in d["modules"].items()})
    titles.update(
        {
            "note:" + k: cut(v).split(" ")[0][:64] or k
            for k, v in d.get("notes", {}).items()
        }
    )
    titles.update({"source:" + k: k for k in d["resources"]})
    leaves = set(titles)
    groups = set()
    for key, rec in nav.items():
        check(isinstance(rec, dict) and set(rec) <= FIELDS, "Unknown map field: " + key)
        kind, _, name = key.partition(":")
        if kind in ("bridge", "group"):
            check(
                KEY.fullmatch(name) and rec.get("title") and rec.get("summary"),
                "Name and describe " + key,
            )
            if kind == "group":
                groups.add(key)
        else:
            check(key in leaves, "Missing item: " + key)
        for field in ("title", "summary", "when", "parent"):
            if field in rec:
                s = rec[field]
                check(
                    isinstance(s, str)
                    and s.strip()
                    and not re.search(r"[\n\r\x00]", s)
                    and len(s) <= (100 if field in ("title", "parent") else 900),
                    "Invalid navigation text: " + key,
                )
        if "title" in rec:
            titles[key] = rec["title"]
        basis = rec.get("basis", [])
        check(
            isinstance(basis, list)
            and all(isinstance(k, str) and k in leaves and k != key for k in basis)
            and len(set(basis)) == len(basis),
            "Invalid evidence references: " + key,
        )
        if kind == "bridge":
            check(len(basis) >= 2, "Show both sides of the connection: " + key)
        if key in ("roadmap", "learner"):
            check("parent" not in rec, "Keep project overview at the root")
    children = defaultdict(list)
    for key in titles:
        parent = nav.get(key, {}).get("parent", "")
        check(not parent or parent in groups, "Missing navigation parent for " + key)
        children[parent].append(key)
    for group in groups:
        check(children[group], "Empty group: " + group)
        seen = set()
        node = group
        while node:
            check(node not in seen, "Navigation cycle: " + node)
            seen.add(node)
            node = nav[node].get("parent", "")
    return titles, children


def normalized(value):
    if isinstance(value, str):
        # Preserve block structure and code indentation in free-form lesson text.
        return value.replace("\r\n", "\n") if "\n" in value else " ".join(value.split())
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    return value


def signatures(d):
    """Hash evidence separately from timestamps, whitespace or a changed next step."""
    nav = d.get("navigation", {})
    titles, children = catalog(d)
    evidence = {
        "learner": fp(normalized(d["learner"])),
        "roadmap": fp(normalized(d["roadmap"])),
    }
    for k, r in d["resources"].items():
        item = d["fingerprints"][k]
        evidence["source:" + k] = fp(
            [normalized(r), item.get("sha256", item.get("items"))]
        )
    for key, m in d["modules"].items():
        evidence["module:" + key] = fp(
            [
                normalized(
                    {k: m.get(k) for k in ("title", "lesson", "evidence", "sources")}
                ),
                [evidence["source:" + n] for n in m["sources"]],
            ]
        )
    for key, body in d.get("notes", {}).items():
        evidence["note:" + key] = fp(normalized(body))
    result = {}
    pending = list(titles)
    while pending:
        remaining = []
        for key in pending:
            if any(k not in result for k in children[key]):
                remaining.append(key)
                continue
            row = nav.get(key, {})
            result[key] = fp(
                [
                    evidence.get(key),
                    normalized(row),
                    sorted((k, evidence[k]) for k in row.get("basis", [])),
                    sorted((k, result[k]) for k in children[key]),
                ]
            )
        check(len(remaining) < len(pending), "Navigation cycle")
        pending = remaining
    return {
        k: result[k]
        for k, r in nav.items()
        if any(t in r for t in ("summary", "when", "title"))
    }


def refresh(d, old, reviewed=()):
    stamps = signatures(d)
    check(set(reviewed) <= set(stamps), "Only authored summaries can be reviewed")
    previous = old.get("map_basis", {})
    old_nav = old.get("navigation", {})

    def changed(key):
        return d["navigation"][key].get("summary") != old_nav.get(key, {}).get(
            "summary"
        )

    d["map_format"] = 1
    d["map_basis"] = {
        k: v if k not in previous or k in reviewed or changed(k) else previous[k]
        for k, v in stamps.items()
    }


def stale(d):
    return sorted(
        k for k, v in signatures(d).items() if d.get("map_basis", {}).get(k) != v
    )


def defaults(d, key):
    kind, _, name = key.partition(":")
    if kind == "module":
        m = d["modules"][name]
        return " · ".join([cut(m["evidence"]), cut(m.get("watch") or m["next"])])
    if kind == "note":
        return cut(d["notes"][name])
    if kind == "source":
        r = d["resources"][name]
        return cut(r["role"]) + " · " + cut(r["status"])
    if key in ("learner", "roadmap"):
        return cut(d[key])
    return ""


def invalidated(d, dirty):
    """Find all routes affected by changes that have not entered the history yet."""
    result = set(dirty)
    nav = d.get("navigation", {})
    titles, _ = catalog(d)
    for key, m in d["modules"].items():
        if any("source:" + name in dirty for name in m["sources"]):
            result.add("module:" + key)
    # A bridge cites the underlying fact, never another bridge's interpretation.
    changed = set(result)
    for key in titles:
        rec = nav.get(key, {})
        if set(rec.get("basis", [])) & changed:
            result.add(key)
    for key in list(result):
        while nav.get(key, {}).get("parent"):
            key = nav[key]["parent"]
            result.add(key)
    return result


def pages(d, rev, phase, dirty=()):
    nav = d.get("navigation", {})
    titles, children = catalog(d)
    outdated = set(stale(d)) | set(dirty)
    active = "module:" + d["active"]

    def anchor(src, ref):
        name = titles[ref]
        if ref.startswith("source:"):
            loc = ref.partition(":")[2]
            resource = d["resources"][loc]
            if resource.get("reserved"):
                flag = "已接触，须换题" if resource.get("seen") else "勿提前展示"
                return (
                    label(resource.get("alias") or "检测材料")
                    + "【预留检测，"
                    + flag
                    + "】"
                )
            if "sha256" not in d["fingerprints"][loc]:
                return label(loc if ref in outdated else name) + "（资料目录）"
        return link(src, path(ref), ref if ref in outdated else name)

    def line(src, ref):
        rec = nav.get(ref, {})
        if ref.startswith("bridge:"):
            head = "**" + label(titles[ref]) + "**"
        else:
            head = anchor(src, ref)
        if ref.startswith("source:") and d["resources"][ref[7:]].get("reserved"):
            return (
                "- "
                + head
                + " · 见"
                + link(src, "planning/resources.md", "材料使用记录")
            )
        if ref in outdated:
            head = anchor(src, ref) if not ref.startswith("bridge:") else "关联 " + ref
            text = head + "　**依据已变，先复核**"
        else:
            text = head + "　" + rec.get("summary", defaults(d, ref))
            if rec.get("when"):
                text += " " + rec["when"]
        refs = list(rec.get("basis", []))
        if ref.startswith("module:"):
            refs += ["source:" + n for n in d["modules"][ref[7:]]["sources"][:2]]
        if refs:
            text += "　依据 " + "、".join(anchor(src, b) for b in dict.fromkeys(refs))
        return "- " + text

    out = {}
    for group in [""] + [k for k in titles if k.startswith("group:")]:
        src = path(group) if group else ROOT
        if group:
            parent = nav[group].get("parent", "")
            intro = [
                "# " + (group if group in outdated else titles[group]),
                link(src, ROOT, "全局入口")
                + " · "
                + link(src, path(parent) if parent else ROOT, "返回上层"),
                (
                    "本组依据已变，摘要待核。"
                    if group in outdated
                    else nav[group]["summary"]
                ),
            ]
        else:
            m = d["modules"][d["active"]]
            intro = ["# " + d["title"], phase + " · v" + str(rev), d["goal"]]
            if not d.get("closed"):
                intro.append(
                    "**现在**　"
                    + anchor(src, active)
                    + "　"
                    + cut(m["next"])
                    + "　"
                    + link(src, "planning/state.md", "停点与返回")
                )
            intro.extend(line(src, k) for k in ("roadmap", "learner"))
            if outdated:
                intro.append(
                    "**待复核**　" + "、".join(outdated) + "。旧概括暂不采用。"
                )
        for kinds, heading in (
            (("bridge",), "跨专项线索"),
            (("group", "module"), "学习分支"),
            (("note",), "专题与约定"),
            (("source",), "原件分工"),
        ):
            refs = [k for k in children[group] if k.partition(":")[0] in kinds]
            if refs:
                intro.extend(["## " + heading, "\n".join(line(src, k) for k in refs)])
        intro.append(
            link(src, "planning/resources.md", "全部资料及使用状态")
            + " · 先核原件，区分原题、改编和教师推测。"
        )
        out[src] = ("\n\n".join(intro) + "\n").encode()
    return out


def window(text, number=1):
    """Never silently drop a tail or split a Unicode codepoint."""
    chunks = []
    buf = []
    used = 0
    for l in text.splitlines(keepends=True):
        for i in range(0, len(l), 1100):
            part = l[i : i + 1100]
            size = len(part.encode())
            if used + size > PAGE_SIZE:
                chunks.append("".join(buf))
                used = 0
                buf = []
            buf.append(part)
            used += size
    if buf:
        chunks.append("".join(buf))
    check(1 <= number <= len(chunks), "Invalid map page")
    return {"page": number, "pages": len(chunks), "text": chunks[number - 1]}
