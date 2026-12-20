"""Read-only discovery, handoff and local-link checks for a course folder."""
import argparse
import hashlib
from pathlib import Path, PureWindowsPath
import re
import sys
from urllib.parse import unquote


FOLDERS = {"planning", "lessons", "notes", "教案", "学习计划", "教学进度"}
NAMES = {"lesson", "syllabus", "mastery", "state", "progress", "plan", "handoff", "continuity"}
HEADINGS = re.compile(r"^#{1,6}\s+\S.*", re.MULTILINE)
LINK_START = re.compile(r"\[[^\]\n]*\]\(")
DESTINATION = re.compile(
    r'\s*(?:<([^>\n]+)>|((?:[^\s()\\]|\\[()]|\([^()\n]*\))+))'
    r"""(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^()\n]*\)))?[ \t]*\)"""
)


def local(root, folder, name):
    path = Path(name)
    if not name or path.anchor or PureWindowsPath(name).anchor or ":" in name or "\x00" in name:
        raise ValueError(f"需要课程内的相对路径：{name}")
    resolved = (folder / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"课程外路径：{name}")
    return resolved


def discover(root):
    folders = [root]
    for folder in folders:
        for item in sorted(folder.iterdir()):
            if item.name.startswith(".") or item.is_symlink() or item.resolve() != item:
                continue
            if item.is_dir() and len(item.relative_to(root).parts) <= 2:
                if item.name.casefold() in FOLDERS:
                    folders.append(item)
            elif item.suffix.casefold() == ".md" and item.is_file():
                if folder != root or item.stem.casefold() in NAMES or re.search("进度|教案|续课|学习计划", item.stem):
                    yield item.relative_to(root).as_posix()


def link_warnings(root, path, text):
    for start in LINK_START.finditer(text):
        match = DESTINATION.match(text, start.end())
        if not match:
            line = text.count("\n", 0, start.start()) + 1
            yield f"第 {line} 行链接格式复杂，未核验，请手查"
            continue
        href = re.sub(r"\\([()])", r"\1", match.group(1) or match.group(2))
        if href.startswith(("#", "https://", "http://", "mailto:")):
            continue
        name = unquote(href.split("#")[0].split("?")[0])
        try:
            if not local(root, path.parent, name).is_file():
                yield f"未找到：{name}"
        except (ValueError, RuntimeError, OSError) as error:
            yield f"未解析：{error}"


def inspect_notes(root, paths, resume):
    problems = []
    for name in dict.fromkeys(paths):
        note = local(root, root, name)
        if note.suffix.casefold() != ".md" or not note.is_file():
            raise ValueError(f"请选择现有 Markdown 记录：{name}")
        if note.stat().st_size > 1024 * 1024:
            raise ValueError(f"记录较大，请直接分段核对：{name}")
        raw = note.read_bytes()
        text = raw.decode("utf-8-sig")
        print(f"{name}  sha256={hashlib.sha256(raw).hexdigest()}")
        if not text.strip():
            problems.append(f"{name}：空白记录")
        if resume:
            if len(text) > 4500:
                print("长记录，未展示全文。请按目录与原文定位当前段和交接处。")
                print("\n".join(HEADINGS.findall(text))[:1500])
                print("开头节选：\n" + text[:700] + "\n末尾节选：\n" + text[-900:])
            else:
                print(text)
        else:
            problems.extend(f"{name}：{message}" for message in link_warnings(root, note, text))
    for message in problems:
        print(message, file=sys.stderr)
    return int(bool(problems))


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="仅在指定课程目录内读记录；不判断学生掌握程度或自动改写。")
    parser.add_argument("action", choices=["discover", "resume", "check"])
    parser.add_argument("course", type=Path)
    parser.add_argument("notes", nargs="*")
    args = parser.parse_args()
    try:
        root = args.course.resolve(strict=True)
        if not root.is_dir() or root == Path(root.anchor) or root == Path.home().resolve():
            parser.error("请指定具体课程目录。")
        if args.action == "discover":
            if args.notes:
                parser.error("discover 只接受课程目录。")
            candidates = list(discover(root))
            print("\n".join(candidates) or "未命中常见名称；请核对项目自己的入口。")
            return 0
        if not args.notes:
            parser.error("先确认所属课程，再明确给出需要读取的记录路径。")
        return inspect_notes(root, args.notes, args.action == "resume")
    except (ValueError, RuntimeError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
