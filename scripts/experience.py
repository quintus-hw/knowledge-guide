"""Explicit, local-only teaching experience log. Each event is one key revision."""
import argparse
import hashlib
from contextlib import closing
from itertools import groupby
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
import tempfile


ACTIONS = {
    "list": "列出有效条目摘要，可指定课程查看最近试用状态",
    "show": "查看当前做法和保存凭据，可指定课程查看最近一次试用详情",
    "history": "按版本查看历史，指定课程后展开该课事件并排除其他课",
    "once": "凭双方已谈妥的提议和答复，保存一次性约定，生成独立代号",
    "finish": "仅结束 once 约定，标记已兑现或未用，不写入答题表现",
    "keep": "凭用户明确授权的原句新增或完整替换做法，保留旧版",
    "retire": "凭原句永久撤下，保留历史并停止写入",
    "trial": "记录一次新授权及试用触发场景",
    "used": "记录实际出现的情境和动作，不推断效果",
    "skip": "记录未试用或取消的原因",
    "feedback": "记录用户实际反馈，不自动升级做法或判定受益",
}
FIELDS = {
    "keep": ("title", "when", "detail", "quote"),
    "retire": ("quote",),
    "trial": ("course", "when", "quote"),
    "used": ("course", "case", "detail"),
    "skip": ("course", "detail"),
    "feedback": ("course", "detail", "quote"),
}
REQUIRES = {"used": "trial", "skip": "trial", "feedback": "used"}
# Delivery consumes a one-time trial. Feedback is optional, not a lock.
OPEN = {"trial"}
ONE_TIME = "单次约定 · "
OUTCOMES = {"done": "单次约定已兑现", "unused": "单次约定未用结束"}


def once_key(source):
    """A stable receipt ID makes retries for the same agreement collide."""
    return "once-" + hashlib.sha256(source.strip().encode("utf-8")).hexdigest()[:20]


APP_ID = 0x4B474531  # KGE1
SCHEMA = """CREATE TABLE events (
    key TEXT NOT NULL, rev INTEGER NOT NULL, action TEXT NOT NULL,
    data TEXT NOT NULL, PRIMARY KEY (key, rev)
) WITHOUT ROWID"""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)

    def print_help(self, file=None):
        print(json.dumps({"help": self.format_help()}, ensure_ascii=False), file=file)


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            raise ValueError(f"参数重复：{option_string}")
        setattr(namespace, self.dest, values)


def nonblank(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("必填内容不能为空或含有空字符")
    value.encode("utf-8")
    return value


def arguments():
    parser = Parser(description="只记录明确选择加入的私人经验。由教师核实授权，工具不判断同意。")
    parser.add_argument("root", metavar="ROOT", type=nonblank, help="单独指定的本地库目录")
    commands = parser.add_subparsers(dest="action", required=True, metavar="ACTION")
    for action, description in ACTIONS.items():
        cmd = commands.add_parser(action, description=description, help=description,
                                  allow_abbrev=False)
        if action not in ("list", "once"):
            cmd.add_argument("key", metavar="KEY", type=nonblank)
        if action == "once":
            for field, help_text in (
                ("title", "只写做法，不放私人细节"),
                ("when", "在哪个具体场合试"),
                ("proposal", "学生同意的提议原文，含试完后的处理"),
                ("quote", "本人确认原话"),
                ("source", "稳定且唯一的约定出处，具体到一次讨论中的一项决定"),
            ):
                cmd.add_argument("--" + field, required=True, action=Once,
                                 type=nonblank, help=help_text)
        elif action == "finish":
            cmd.add_argument("--result", action=Once, required=True, choices=tuple(OUTCOMES))
        elif action in FIELDS:
            cmd.add_argument("--rev", required=True, action=Once, help="当前版本，新增填 0")
            cmd.add_argument("--source", required=True, action=Once, type=nonblank,
                             help="证据位置，仅作文字保存")
            for field in FIELDS[action]:
                cmd.add_argument("--" + field, required=True, action=Once, type=nonblank)
            if action == "feedback":
                cmd.add_argument("--carry", action=Once, type=nonblank,
                                 help="经本人同意可带到下门课的一句观察，不改变既有约定")
                cmd.add_argument("--basis", action=Once, type=nonblank,
                                 help="当前 keep 引文中允许跨课参考的连续原话，须与 --carry 同用")
        else:
            cmd.add_argument("--course", action=Once, type=nonblank, help="精确课程名")
    args = parser.parse_args()
    if args.action == "once":
        args.key = once_key(args.source)
        args.rev = 0
        args.when = ONE_TIME + args.when
        args.detail = args.proposal
    elif args.action == "finish":
        args.rev = 1
    if args.action in FIELDS:
        if not args.rev.isascii() or not args.rev.isdecimal():
            raise ValueError("--rev 必须是非负整数")
        args.rev = int(args.rev)
    return args


def local_root(name):
    path = Path(name)
    # Native shells do not always expand a quoted home alias.
    # Expand only the current user's "~", never guess another user's home.
    if path.parts[:1] == ("~",):
        path = Path.home().joinpath(*path.parts[1:])
    if os.name == "nt":
        if path.drive.startswith("\\\\") or (path.drive and not path.root):
            raise ValueError("请使用本地目录路径")
        for part in path.parts[1 if path.anchor else 0:]:
            if part == "..":
                continue
            reserved = (os.path.isreserved(part) if hasattr(os.path, "isreserved")
                        else Path(part).is_reserved())
            if reserved or ":" in part or part.endswith((" ", ".")):
                raise ValueError("目录名无效")
    root = path.resolve()
    package = Path(__file__).resolve(strict=True).parents[1]
    if (root.drive.startswith("\\\\") or root == root.parent or
            root == Path.home().resolve() or root.is_relative_to(package)):
        raise ValueError("请选择技能包之外、非根目录且非主目录的本地目录")
    if root.exists() and not root.is_dir():
        raise ValueError("ROOT 必须是目录")
    return root


def regular(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or
            path.resolve() != path):
        raise ValueError("拒绝链接或非常规数据库文件")
    return True


def initialize(db):
    # Publish a complete, closed file without overwriting a concurrent creator.
    with tempfile.TemporaryDirectory(dir=str(db.parent)) as folder:
        fresh = Path(folder) / db.name
        with closing(sqlite3.connect(str(fresh))) as conn:
            conn.execute(SCHEMA)
            conn.execute(f"PRAGMA application_id = {APP_ID}")
        try:
            if os.name == "nt":
                fresh.rename(db)  # Windows rename never replaces a file.
            else:
                os.link(fresh, db)
                fresh.unlink()
        except FileExistsError:
            pass


def check_files(db):
    for suffix in ("-wal", "-shm"):
        if regular(db.with_name(db.name + suffix)):
            raise ValueError("意外的 SQLite 辅助文件")
    journal = db.with_name(db.name + "-journal")
    if regular(journal):
        # SQLite may truncate an unrelated file occupying its journal name.
        try:
            with journal.open("rb") as stream:
                signature = stream.read(8)
        except FileNotFoundError:  # A concurrent writer finished its commit.
            pass
        else:
            if signature not in (b"", bytes(8), bytes.fromhex("d9d505f920a163d7")) or not regular(db):
                raise ValueError("意外的 SQLite 日志文件")
    exists = regular(db)
    if exists:
        # Reject foreign files before SQLite can perform any journal recovery.
        with db.open("rb") as stream:
            header = stream.read(100)
        if (header[:16] != b"SQLite format 3\0" or header[18:20] != b"\x01\x01" or
                header[68:72] != APP_ID.to_bytes(4, "big")):
            raise ValueError("文件损坏或不属于本工具")
    return exists


class Entry:
    """Replay the same transition rules for stored events and new requests."""
    def __init__(self, key):
        self.key = nonblank(key)
        self.rev = 0
        self.keep = None
        self.keep_rev = 0
        self.carry = None
        self.active = True
        self.trials = {}
        self.authorizations = set()

    @property
    def is_once(self):
        return bool(self.keep and self.keep_rev == 1 and
                    self.keep["when"].startswith(ONE_TIME) and
                    self.key == once_key(self.keep["source"]))

    def apply(self, rev, action, data):
        if (type(rev) is not int or rev != self.rev + 1 or action not in FIELDS or
                not isinstance(data, dict)):
            raise ValueError("版本或事件字段异常")
        expected = {"source", *FIELDS[action]}
        if action == "feedback" and ("basis" in data or "carry" in data):
            if not {"basis", "carry"}.issubset(data):
                raise ValueError("跨课观察需要同时提供 --carry 和 --basis")
            expected.update(("basis", "carry"))
        if set(data) != expected:
            raise ValueError("版本或事件字段异常")
        for value in data.values():
            nonblank(value)
        if not self.active:
            raise ValueError("条目已永久撤下")
        if not self.keep and action != "keep":
            raise ValueError("条目不存在")
        event = dict(key=self.key, rev=rev, action=action, **data)
        if action == "keep":
            if any(t["status"] in OPEN for t in self.trials.values()):
                raise ValueError("仍有未结束的试用，不能替换做法")
            if data == self.keep:
                raise ValueError("重复保存")
            self.keep = data
            self.keep_rev = rev
            self.carry = None
        elif action == "retire":
            self.active = False
            self.carry = None
        else:
            course = data["course"]
            trial = self.trials.get(course)
            if action == "trial":
                if trial and trial["status"] in OPEN:
                    raise ValueError("该课已有未结束的试用")
                evidence = (course, data["source"], data["quote"])
                if evidence in self.authorizations:
                    raise ValueError("该课已用过这份试用授权，请提供新凭据")
                self.authorizations.add(evidence)
                trial = self.trials[course] = {"course": course, "events": []}
            elif not trial or trial["status"] != REQUIRES[action]:
                raise ValueError("试用顺序应为 trial → used → feedback 或 trial → skip")
            if action == "feedback":
                # Only a separately approved observation travels. New evidence
                # invalidates a stale preview, even when the new text is private.
                self.carry = None
                if "carry" in data:
                    if trial["events"][0]["rev"] <= self.keep_rev:
                        raise ValueError("试用属于旧版约定，不能带入新的跨课观察")
                    if data["basis"] not in self.keep["quote"]:
                        raise ValueError("未在当前约定引文中找到跨课依据，不能从教师摘要推断")
                    self.carry = dict(note=data["carry"], feedback_rev=rev,
                                      agreement_rev=self.keep_rev)
            trial.update(status=action, rev=rev)
            trial["events"].append(event)
        self.rev = rev
        return event

    def view(self, course, summary=False):
        result = dict(key=self.key, rev=self.rev, title=self.keep["title"],
                      when=self.keep["when"])
        if self.is_once:
            result["kind"] = "once"
            if self.active:
                result["on_close"] = "核实已兑现后 finish --result done，确知未用结束选 unused"
        if not summary:
            result.update(self.keep, active=self.active)
            if self.carry:
                result["carry"] = self.carry
        if course is not None:
            trial = self.trials.get(course)
            if trial and summary:
                trial = {k: trial[k] for k in ("course", "status", "rev")}
            result["trial"] = trial
        return result


def replay(entry, rows, history=None, course=None):
    for _, rev, action, raw in rows:
        event = entry.apply(rev, action, json.loads(raw))
        if history is not None:
            if "course" not in event or event["course"] == course:
                history.append(event)
            elif course is None:
                history.append(dict(key=entry.key, rev=rev, action=action))


def transact(conn, args, writing):
    conn.execute("PRAGMA trusted_schema = OFF")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
    if conn.execute("PRAGMA user_version").fetchone()[0] != 0:
        raise ValueError("经验库版本未识别，保留原件，先检查迁移说明。")
    if (conn.execute("SELECT sql FROM sqlite_master").fetchall() != [(SCHEMA,)] or
            conn.execute("PRAGMA quick_check(1)").fetchone() != ("ok",)):
        raise ValueError("经验库结构异常或文件损坏")
    query = "SELECT key, rev, action, data FROM events"
    if args.action == "list":
        results = []
        rows = conn.execute(query + " ORDER BY key, rev")
        for key, group in groupby(rows, lambda row: row[0]):
            entry = Entry(key)
            replay(entry, group)
            if entry.active:
                results.append(entry.view(args.course, summary=True))
        return results

    entry = Entry(args.key)
    history = [] if args.action == "history" else None
    rows = conn.execute(query + " WHERE key = ? ORDER BY rev", (args.key,))
    replay(entry, rows, history, getattr(args, "course", None))
    if not writing:
        if not entry.rev:
            raise ValueError("条目不存在")
        return history if history is not None else entry.view(args.course)
    if entry.rev != args.rev:
        raise ValueError(f"版本冲突，当前版本为 {entry.rev}")
    # Reuse the existing keep/retire wire format. No automatic conversion of
    # old free-text promises. A regular method is never a finish target.
    action = args.action
    if action == "finish":
        if not entry.is_once or not entry.active:
            raise ValueError("finish 只适用于仍然有效的一次性约定")
        action = "retire"
        data = dict(source=OUTCOMES[args.result], quote=entry.keep["quote"])
    else:
        if entry.is_once:
            raise ValueError("一次性约定只能通过 finish 结束，不能追加课堂内容")
        if action == "once":
            action = "keep"
        elif not entry.rev and args.key == once_key(args.source):
            raise ValueError("单次约定的代号由 once 生成")
        data = {k: getattr(args, k) for k in ("source", *FIELDS[action])}
    if action == "feedback":
        for field in ("carry", "basis"):
            if getattr(args, field) is not None:
                data[field] = getattr(args, field)
    entry.apply(entry.rev + 1, action, data)
    conn.execute("INSERT INTO events VALUES (?, ?, ?, ?)",
                 (args.key, entry.rev, action, json.dumps(data, ensure_ascii=False)))
    conn.commit()
    return dict(key=args.key, rev=entry.rev, action=args.action)


def run(args):
    root = local_root(args.root)
    db = root / "library.sqlite3"
    if args.action == "list" and not regular(db):
        return []
    if not check_files(db):
        if args.action not in ("keep", "once") or args.rev != 0:
            raise ValueError("经验库不存在，首次保存请用 once 或 keep --rev 0")
        root.mkdir(parents=True, exist_ok=True)
        if local_root(args.root) != root:
            raise ValueError("目录目标发生变化")
        initialize(db)
        if not check_files(db):
            raise ValueError("未找到新建的经验库")
    writing = args.action in FIELDS or args.action in ("once", "finish")
    uri = db.as_uri() + ("?mode=rw" if writing else "?mode=ro")
    with closing(sqlite3.connect(uri, uri=True, isolation_level=None, timeout=10)) as conn:
        return transact(conn, args, writing)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        result = run(arguments())
    except (ValueError, OSError, RuntimeError, sqlite3.Error, OverflowError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
