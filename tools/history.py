"""Record only file digests from pinned public releases. Never run their code."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "compatibility"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def archive(repo, commit):
    if git(repo, "rev-parse", "--verify", commit + "^{commit}").decode().strip() != commit:
        raise ValueError("Expected pinned commit")
    data = git(repo, "archive", "--format=zip", commit)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        result = {}
        for name in z.namelist():
            if name.endswith("/"):
                continue
            if Path(name).is_absolute() or ".." in name.split("/") or "\\" in name:
                raise ValueError("Unexpected path")
            if name.startswith(("scripts/", "references/", "compatibility/")) or name in (
                    "SKILL.md", "README.md", "README.zh-CN.md", "INSTALL.md", "LICENSE"):
                result[name] = z.read(name)
        return result


def fingerprint(files):
    return {n: hashlib.sha256(v.replace(b"\r\n", b"\n")).hexdigest()
            for n, v in sorted(files.items())}


def catalog(repo):
    m = json.loads((REG/"manifest.json").read_bytes())
    return {v: fingerprint(archive(repo, pin)) for v, (pin, _) in m["history"].items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    data = catalog(args.repo)
    path = REG/"sources.json"
    if args.write:
        path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False)+"\n").encode())
    if data != json.loads(path.read_bytes()):
        raise SystemExit("History mismatch")
    print("Verified pinned releases:", ", ".join(data))
