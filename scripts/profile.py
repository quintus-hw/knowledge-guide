"""Inspect or explicitly connect one client to a learner's local space."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import kg_profile as p
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(required=True, dest="action")
    hosts = (*p.kg_hosts.HOSTS, "shared")
    sub.add_parser("status").add_argument("--host", choices=hosts)
    init = sub.add_parser("init")
    init.add_argument("--host", choices=hosts, required=True)
    init.add_argument("--mode", choices=("session", "local"), required=True)
    init.add_argument("--use", nargs="+", choices=tuple(p.AREAS), default=[])
    init.add_argument("--space")
    init.add_argument("--library", help="existing library directory")
    init.add_argument("--replace", action="store_true")
    init.add_argument("--apply", action="store_true")
    sub.add_parser("audit").add_argument("directory")
    copy = sub.add_parser("copy-library")
    copy.add_argument("source")
    copy.add_argument("target")
    copy.add_argument("--apply", action="store_true")
    args = vars(ap.parse_args())
    method = args.pop("action")
    sys.stdout.reconfigure(encoding="utf8")
    try:
        out = {"status": p.status, "init": p.init, "audit": p.inspect_library,
               "copy-library": p.copy_library}[method](**args)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, sqlite3.Error) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
