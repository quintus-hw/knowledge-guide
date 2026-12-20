"""Read-only routing before installation or upgrade. No old code, network, or full-disk search."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import adapters as a
import kg_compat as compat
import kg_profile as p
import upgrade

GUIDE = "compatibility/GUIDE.md"


def inventory(target, host=None, base=None, space=None, *, installation_only=False):
    spec = compat.registry()
    if not target.is_absolute() or target == target.parent or target == Path.home() or ".." in target.parts:
        raise ValueError("Select a dedicated local installation path.")
    info = {"target": str(target), "release": spec["version"], "writes": False}
    if target.resolve() != target or target.is_symlink() or target.drive.startswith("\\\\"):
        return dict(info, route="manager", next="不要改链接。请先确认真正的管理器和中央源。")
    if (target/".skillkit.json").exists():
        return dict(info, route="manager", next="原生受管副本。请从管理器的中央源升级。")
    if target.exists() and not target.is_dir():
        raise ValueError("Expected a directory")
    if not target.exists() or not any(target.iterdir()):
        return dict(info, route="first", next="说明只用本课、本机共享或限定客户端。可暂不建档。")
    version = compat.detect(target)
    info["installed"] = version
    if version == "missing":
        return dict(info, route="review", next="目标非空，未发现技能入口。保留现状，选独立新目录。")
    compat.validate_version(version, spec)
    info["formats"] = compat.routes(spec, version)
    central = (target/".skillkit-meta.json").exists()
    owner = "skillkit" if central else "manual"
    if not installation_only and host and target == a.skill(host):
        receipt = a.home(host)/"knowledge-guide/adapter.json"
        if p.safe(a.home(host), "knowledge-guide/adapter.json").exists():
            rec = a.parse(a.read(receipt))
            if rec.get("host") != host or rec.get("schema") != 1:
                raise ValueError("Check this client's adapter receipt before replacing it.")
            if rec.get("files"):
                owner = "adapter"
    info["owner"] = owner
    if version == spec["version"]:
        legacy = [n for n in p.LEGACY if p.safe(target,n).is_file()]
        changed = [n for n in a.FILES if compat.hash_at(target,n) != compat.hash_at(ROOT,n)]
        if changed or legacy:
            return dict(info, route="review", custom=changed, legacy=legacy,
                        next="同版本有改稿、缺件或残留旧档。保留副本后比较，勿覆盖。")
        return dict(info, route="current", next="沿用已确认选择。没有需要替换的技能正文。")
    plan = upgrade.inspect(target, base, space, installation_only=True) if installation_only else upgrade.inspect(
        target, base, space or p.default())
    info.update({k: plan[k] for k in ("baseline", "custom", "legacy")})
    known = compat.sources().get(version,{})
    owned = {Path(x).parts[0] for x in (*known, *a.FILES, *compat.DOCS)}
    extras = sorted(x.name for x in target.iterdir() if x.name not in owned and not x.name.startswith("."))
    if extras:
        info["other_top_level_keep_in_place"] = extras
    if plan["legacy"]:
        info["old_documents"] = "逐项确认迁出使用 move 或只在私人备份中封存 archive。若要求旧目录原样不动，请另装。"
    if plan["custom"]:
        info["local_edits"] = "Markdown 可审核后以 methods 保留讲法或 archive 封存。自改代码若仍需执行，单独移植。"
    if plan.get("conflicts"):
        return dict(info, route="conflict", conflicts=plan["conflicts"],
                    next="个人空间已有不同内容。保留两份，先让本人选择，不自动合并。")
    if plan["legacy"] or plan["custom"]:
        return dict(info, route="review",
                    next="先解释差异，征得同意再用 upgrade.py --prepare。保留本地原件，核对个人资料、讲法与代码。")
    if owner == "adapter":
        return dict(info, route="adapter", next="用新包 adapters.py install 预览原客户端，复核配置与权限。")
    if central:
        return dict(info, route="central", next="只更新 SkillKit 中央源，然后用管理器刷新和验证。")
    return dict(info, route="upgrade", next="可从新包运行 upgrade.py，先准备本机审核，再确认应用。")


def peer_summary(target, spec):
    # Only explicitly supplied installations, never infer who shares private data.
    result = {"path": str(target), "compatible": False}
    if not target.is_dir() or target.resolve() != target or target.drive.startswith("\\\\"):
        return dict(result, reason="unresolved")
    version = compat.detect(target)
    result["version"] = version
    if version not in spec["history"] and version != spec["version"]:
        return dict(result, reason="unknown")
    family = (spec["current_family"] if version == spec["version"]
              else spec["history"][version][1])
    features = spec["families"][family]
    affected = [n for n in ("library","profile","project","bookmark","classroom","hook")
                if n in features and features[n] != spec["components"][n]["current"]]
    expected = compat.sources().get(version)
    for rel in ("scripts/experience.py", "scripts/kg_profile.py", "scripts/project.py",
                "scripts/classroom.py", "scripts/kg_notes.py"):
        official = expected.get(rel) if expected else compat.hash_at(ROOT,rel)
        if compat.hash_at(target,rel) != official:
            affected.append(rel)
    return dict(result, compatible=not affected, review=affected)


def course_summary(folder):
    import project
    root = project.root_of(folder)
    found = project.locate(root)
    if found["ambiguous"]:
        return {"route":"choose", "next":"多个入口，先核对课程与授权。"}
    if str(root) in found["candidates"]:
        report = project.inspect(root,"check")
        issues = sorted(set(x["kind"] for x in report["issues"]))
        return dict(route="managed", revision=report["revision"], issues=issues,
                    next="核对旧入口后可预览 renew。" if "older_entry" in issues else "按课程记录接续，先查报告中的变化。")
    if str(root) in found["attached"]:
        project.open_project(root)
        return dict(route="bookmark", next="已有本机书签，沿用手写入口。")
    if (root/project.MARK).exists() or project.registry(root).exists():
        return dict(route="review", next="本机登记与目录不匹配。保留原件，不重新初始化。")
    if found["unregistered"]:
        return dict(route="markdown", next="可直接读旧笔记。书签、历史管理和压缩恢复各自确认。")
    return dict(route="manual", next="核对指定的课程根。可用 lesson.py discover 找普通笔记。")


def inspect(host=None, target=None, base=None, space=None, peers=(), course=None, audit=False,
            installation_only=False):
    spec = compat.registry()
    report = dict(writes=False, release=spec["version"], guide=GUIDE, decisions=[])
    action = report["decisions"]
    if installation_only and (not target or host or space or peers or course or audit):
        raise ValueError("--installation-only needs --target and optionally --base. Do not combine with home or course checks.")
    if target is None and host:
        target = a.skill(host)
    if target is None:
        report["install"] = dict(route="choose", next="请选择客户端或明确的旧目录。可只用解压包。")
    else:
        try:
            report["install"] = inventory(target, host, base, space, installation_only=installation_only)
        except (ValueError, RuntimeError, OSError, TypeError, KeyError) as e:
            report["install"] = dict(route="review", next=str(e))
        if report["install"]["route"] in ("review","conflict","manager"):
            action.append("preserve_installation")
    if installation_only:
        report["learner"] = {"state":"not_checked"}
        report["guidance"] = "只检查了指定安装。未读取个人空间、其他客户端或课程，不能据此声称旧资料为空。"
        return report
    try:
        # Never follow a client junction to discover unapproved documents.
        local = target if target and target.resolve() == target and not target.drive.startswith("\\\\") else ROOT
        state = p.status(host, local)
        lean = {k:state[k] for k in ("state","choice","needs_introduction","in_package","missing","library_review") if k in state}
        if state["state"] == "review" or state.get("in_package"):
            action.append("review_local_records")
        elif state["state"] == "first" or state.get("needs_introduction"):
            action.append("offer_introduction")
        if "library" in state.get("paths",{}):
            directory = Path(state["paths"]["library"])
            lean["format"] = compat.library_state(directory)
            if audit and lean["format"] != "absent":
                facts = p.inspect_library(directory)
                lean["verified"] = {field:facts[field] for field in ("events","active")}
        if space and space != p.default():
            action.append("confirm_custom_space")
        report["learner"] = lean
    except (ValueError, RuntimeError, OSError, KeyError, TypeError, sqlite3.Error):
        report["learner"] = {"state":"review"}
        action.append("preserve_personal_space")
    if peers:
        report["peers"] = [peer_summary(f, spec) for f in peers]
        if any(not x["compatible"] for x in report["peers"]):
            action.append("pause_shared_writes")
    if course:
        try:
            report["course"] = course_summary(course)
        except (ValueError, OSError, RuntimeError, KeyError, TypeError, sqlite3.Error, zlib.error):
            report["course"] = {"route":"review","next":"保留原始文件。先核实项目版本与路径。"}
        if report["course"]["route"] in ("choose","review"):
            action.append("preserve_course")
    report["guidance"] = "请解释建议、影响与备份位置。需要授权的部分先等用户决定。可以直接上临时课。"
    return report


def path(name):
    return Path(name).expanduser().absolute()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", choices=tuple(a.HOSTS))
    ap.add_argument("--target", type=path, help="Existing installation, or the intended installation directory")
    ap.add_argument("--installation-only",action="store_true",help="Never inspect home, client settings, peer or course")
    ap.add_argument("--base", type=path, help="Optional trusted baseline")
    ap.add_argument("--space", type=path, help="Proposed destination for approved legacy documents")
    ap.add_argument("--peer", type=path, action="append", default=[], dest="peers")
    ap.add_argument("--course", type=path, help="One authorized course folder")
    ap.add_argument("--audit-library", action="store_true", dest="audit",
                    help="With permission, replay the connected database in read-only mode")
    sys.stdout.reconfigure(encoding="utf8")
    try:
        print(json.dumps(inspect(**vars(ap.parse_args())), ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, sqlite3.Error) as exc:
        print(json.dumps({"writes":False, "error":str(exc)},ensure_ascii=False))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
