"""Isolated acceptance cases for the routing map, not tests of teacher cognition."""

from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_project import plan
import project as p
import kg_map


def course():
    data = plan()
    data["modules"]["writing"] = dict(
        title="写作",
        lesson="重读自己的原句。",
        evidence="自己把 always 换成 can。",
        next="换话题再看。",
        sources=["教材/一.txt"],
    )
    data["notes"] = {"standards": "# 评分方式\n换材料后不给提示。"}
    data["resources"]["独立.txt"].update(
        alias="卷乙", role="PRIVATE_QUESTION", status="UNSEEN_SOLUTION"
    )
    data["navigation"] = {
        "group:language": {"title": "文本理解", "summary": "定位、措辞和写作相连。"},
        "group:writing": {
            "parent": "group:language",
            "title": "书面表达",
            "summary": "论证和反例。",
        },
        "module:writing": {
            "parent": "group:writing",
            "summary": "能自主改写绝对表述，但仅观察到一次。",
        },
        "module:reading": {"parent": "group:language", "summary": "能借提示定位。"},
        "bridge:transfer": {
            "title": "读写联系",
            "summary": "写作中自己把 always 换成 can，回阅读可用这个例子，尚未验证阅读迁移。",
            "basis": ["module:reading", "module:writing"],
        },
    }
    return data


class Navigation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="project map ")
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {"USERPROFILE": tmp.name, "HOME": tmp.name})
        env.start()
        self.addCleanup(env.stop)
        self.root = Path(tmp.name).resolve() / "课"
        (self.root / "教材").mkdir(parents=True)
        (self.root / "教材/一.txt").write_text("original", "utf8")
        (self.root / "独立.txt").write_text("RESERVED_BODY", "utf8")

    def initial(self, data=None):
        return p.commit(self.root, "init", data or course(), apply=True)

    def save(self, rev, data, **kwargs):
        return p.commit(
            self.root, "save", data, at=rev, reason="review", apply=True, **kwargs
        )

    def test_map_originals_and_cross_discipline(self):
        self.initial()
        brief = p.brief(self.root)
        t = brief["overview"]["text"]
        self.assertEqual(t, (self.root / "planning/INDEX.md").read_text("utf8"))
        self.assertIn("always", t)
        self.assertIn("尚未验证", t)
        self.assertIn("卷乙", t)
        for text in ("RESERVED_BODY", "UNSEEN_SOLUTION", "PRIVATE_QUESTION"):
            self.assertNotIn(text, t)
        self.assertIn("maps/language/INDEX.md", t)
        self.assertIn("评分方式", t)
        self.assertIn("writing/INDEX.md", p.overview(self.root, "language")["text"])
        self.assertIn("自主改写", p.overview(self.root, "writing")["text"])
        self.assertEqual(p.inspect(self.root, "check", deep=True)["issues"], [])

    def test_change_stale_then_revisit(self):
        self.initial()
        self.assertFalse(
            self.save(1, {"modules": {"writing": {"next": "调整日期"}}})[
                "pending_review"
            ]
        )
        self.assertFalse(
            self.save(
                2,
                {"modules": {"writing": {"evidence": "  自己把  always 换成 can。 "}}},
            )["pending_review"]
        )
        changed = self.save(
            3, {"modules": {"writing": {"evidence": "其实是老师先给了替换词。"}}}
        )
        self.assertEqual(
            set(changed["pending_review"]),
            {"module:writing", "group:writing", "group:language", "bridge:transfer"},
        )
        t = p.overview(self.root)["text"]
        self.assertNotIn("always", t)
        self.assertIn("能借提示定位", p.overview(self.root, "language")["text"])
        self.assertIn(
            "review_summary",
            [x["kind"] for x in p.inspect(self.root, "check")["issues"]],
        )
        self.save(
            4,
            {
                "navigation": {
                    "module:writing": {"summary": "改写前得到提示。"},
                    "bridge:transfer": {"summary": "不能据此推断独立完成。"},
                }
            },
            reviewed=["group:writing", "group:language"],
        )
        self.assertEqual(p.brief(self.root)["pending_review"], [])
        self.assertIn("不能据此推断", p.overview(self.root)["text"])

    def test_external_change_suppresses_claim_before_save(self):
        self.initial()
        old = (self.root / "planning/INDEX.md").read_bytes()
        (self.root / "教材/一.txt").write_text("other evidence", "utf8")
        result = p.brief(self.root)
        self.assertNotIn("always", result["overview"]["text"])
        self.assertIn("bridge:transfer", result["pending_review"])
        self.assertTrue(p.overview(self.root)["check_sources"])
        self.assertEqual((self.root / "planning/INDEX.md").read_bytes(), old)
        self.assertIn(
            "module:writing",
            self.save(1, {}, refresh=["教材/一.txt"])["pending_review"],
        )

    def test_manual_two_page_merge_and_concurrent_change(self):
        self.initial()
        w = self.root / "planning/lessons/writing.md"
        n = self.root / "planning/notes/standards.md"
        data = (
            w.read_text("utf8")
            .replace("重读自己的原句。", "先看旧作。\n\n## 一个反例\n重读自己的原句。")
            .replace("\n", "\r\n")
        )
        w.write_bytes(data.encode())
        n.write_bytes(b"\xef\xbb\xbf# new notes\n\nnote\n")
        self.assertNotIn("always", p.brief(self.root)["overview"]["text"])
        rows = p.inspect(self.root, "check")["issues"]
        self.assertEqual(len(rows), 2)

        def approve():
            return p.commit(
                self.root,
                "adopt",
                at=1,
                page=[x["item"] for x in rows],
                observed=[x["observed"] for x in rows],
                reason="two approved manual changes",
                apply=True,
            )

        n.write_bytes(b"edited later")
        with self.assertRaises(ValueError):
            approve()
        self.assertEqual(n.read_bytes(), b"edited later")
        n.write_bytes(b"\xef\xbb\xbf# new notes\n\nnote\n")
        approve()
        self.assertEqual(w.read_bytes(), data.encode())
        self.assertEqual(n.read_bytes(), b"\xef\xbb\xbf# new notes\n\nnote\n")
        self.assertIn(
            "一个反例",
            p.inspect(self.root, "history", to=2)["modules"]["writing"]["lesson"],
        )
        self.assertIn("new notes", p.overview(self.root)["text"])

    def test_reject_navigation_cycles_and_phantom_links(self):
        for key, partial in (
            ("group:language", {"parent": "group:writing"}),
            ("module:reading", {"parent": "group:missing"}),
            ("bridge:transfer", {"basis": ["note:gone", "module:writing"]}),
            ("group:../other", {"title": "x", "summary": "y"}),
        ):
            d = course()
            d["navigation"].setdefault(key, {}).update(partial)
            with self.assertRaises(ValueError):
                self.initial(d)
            self.assertFalse(p.registry(self.root).exists())

    def test_paging_without_silent_loss_or_mixed_revisions(self):
        data = course()
        data["notes"].update({f"k{i}": "研究问题" * 35 + str(i) for i in range(80)})
        self.initial(data)
        receipt = p.brief(self.root)
        self.assertTrue(receipt["more"])
        n = receipt["overview"]["pages"]
        self.assertGreater(n, 1)
        parts = [p.overview(self.root, page=i + 1, at=1)["text"] for i in range(n)]
        self.assertEqual(
            "".join(parts), (self.root / "planning/INDEX.md").read_text("utf8")
        )
        self.assertTrue(all(len(x.encode("utf8")) <= kg_map.PAGE_SIZE for x in parts))
        self.save(1, {"goal": "新目标"})
        with self.assertRaises(ValueError):
            p.overview(self.root, page=2, at=1)

    def test_single_changed_user_file_not_owned(self):
        self.initial()
        file = self.root / "教材/一.txt"
        before = file.read_bytes()
        with self.assertRaises(ValueError):
            p.commit(
                self.root,
                "adopt",
                at=1,
                page="教材/一.txt",
                observed=p.digest(before),
                reason="no",
                apply=True,
            )
        self.assertEqual(file.read_bytes(), before)

    def test_no_auto_map_on_short_answer(self):
        self.assertFalse(p.locate(self.root)["candidates"])
        self.assertFalse((self.root / "planning").exists())
        self.assertFalse(p.registry(self.root).exists())


if __name__ == "__main__":
    unittest.main()
