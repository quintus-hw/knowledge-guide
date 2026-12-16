"""Print selected teaching pieces in caller order. No network or writes."""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def catalog():
    source = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    links = re.findall(r"\[([^\]]+)\]\(references/([a-z-]+)\.md\)", source)
    return {key: title for title, key in links}


def assemble(requested, entries):
    pieces = []
    folder = (ROOT / "references").resolve()
    for key in dict.fromkeys(requested):
        if key not in entries:
            raise ValueError(f"未知代号：{key}。用 --list 查看。")
        path = (folder / f"{key}.md").resolve()
        if path.parent != folder:
            raise ValueError(f"路径越界：{key}")
        body = path.read_text(encoding="utf-8").strip()
        if not body:
            raise ValueError(f"内容为空：{key}")
        pieces.append(body)
    return "\n\n---\n\n".join(pieces)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="按教学难处打印选定原文，也可直接打开对应 Markdown。")
    parser.add_argument("--list", action="store_true", help="只列目录")
    parser.add_argument("topics", nargs="*")
    args = parser.parse_args()
    try:
        entries = catalog()
        if not entries:
            parser.error("找不到可用的教学作品。")
        if args.list and args.topics:
            parser.error("--list 不能与代号同用。")
        if args.list or not args.topics:
            print("\n".join(f"{key}: {title}" for key, title in entries.items()))
        else:
            print(assemble(args.topics, entries))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
