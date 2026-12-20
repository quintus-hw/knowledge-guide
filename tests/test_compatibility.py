"""Synthetic cold starts, old installs and release omissions. Never load a user's home."""
from pathlib import Path
from unittest.mock import patch
import copy
import os
import json
import sqlite3
import sys
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"tools")]
import adapters as a
import kg_compat as compat
import kg_profile as profile
import onboard
import project
import release
import upgrade as u


class Scenarios(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix="kg upgrade ")
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name).resolve()
        cm=patch.dict(os.environ,{"HOME":tmp.name,"USERPROFILE":tmp.name},clear=True)
        cm.start()
        self.addCleanup(cm.stop)
        self.space=profile.default()
        self.old=self.home/"old"
        self.base=self.home/"base"

    def local_build(self):
        for name in a.FILES:
            (self.base/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,self.base/name)
        entry=self.base/"SKILL.md"
        entry.write_text('---\nname: knowledge-guide\nmetadata:\n  version: "3.4.0"\n---\nLocal build.\n','utf8')
        shutil.copytree(self.base,self.old)

    def test_empty_onboarding_only_reads(self):
        self.assertEqual(onboard.inspect(host="codex")["install"]["route"],"first")
        self.assertEqual(onboard.inspect()["learner"]["state"],"first")
        self.assertEqual(list(self.home.iterdir()),[])

    def test_current_with_legacy_despite_linked_profile(self):
        self.local_build()
        profile.init("shared","local",["background"],apply=True)
        old=self.old/"references/learner-profile.md"
        old.write_text("private fixture A","utf8")
        before=self.space/"profile/learner-profile.md"
        before.write_text("private fixture B","utf8")
        report=onboard.inspect("codex",self.old,self.base)
        self.assertEqual(report["learner"]["state"],"review")
        self.assertEqual(report["install"]["route"],"conflict")
        self.assertNotIn("private fixture",str(report))
        q=Path(u.prepare(u.inspect(self.old,self.base,self.space))["review"])
        (q/"decisions.json").write_bytes(a.encode({"references/learner-profile.md":"move"}))
        with self.assertRaises(ValueError):
            u.apply(self.old,self.space,q)
        self.assertEqual(before.read_text("utf8"),"private fixture B")
        self.assertTrue(old.exists())
        profile.init("codex","session",[],apply=True)
        self.assertEqual(profile.status("codex",self.old)["state"],"session")

    def test_mixed_client_and_unknown_newer_release(self):
        self.local_build()
        entry=self.old/"SKILL.md"
        entry.write_text(entry.read_text().replace("3.4.0","90.0.0"),"utf8")
        facts=onboard.inspect(target=self.old,peers=[self.old])
        self.assertEqual(facts["install"]["route"],"review")
        self.assertIn("pause_shared_writes",facts["decisions"])
        with self.assertRaises(ValueError):
            u.inspect(self.old,None,self.space)
        self.assertFalse(self.space.exists())

    def test_folder_only_and_archived_document(self):
        self.local_build()
        extra = self.old/"my-notes"
        extra.mkdir()
        file = self.old/"references/learner-profile.md"
        original=b"personal demo"
        file.write_bytes(original)
        with patch.object(profile,"status",side_effect=AssertionError("access to learner profile")), \
             patch.object(profile,"default",side_effect=AssertionError("opened home")):
            report=onboard.inspect(target=self.old,base=self.base,installation_only=True)
        self.assertEqual(report["learner"]["state"],"not_checked")
        self.assertEqual(report["install"]["legacy"],["references/learner-profile.md"])
        self.assertIn("my-notes",report["install"]["other_top_level_keep_in_place"])
        self.assertNotIn(original.decode(),str(report))
        with self.assertRaises(ValueError):
            onboard.inspect(target=self.old,installation_only=True,audit=True)
        review=Path(u.prepare(u.inspect(self.old,self.base,self.space))["review"])
        (review/"decisions.json").write_bytes(a.encode({"references/learner-profile.md":"archive"}))
        saved=review/"local/references/learner-profile.md"
        saved.write_text("after review","utf8")
        with self.assertRaises(ValueError):
            u.apply(self.old,self.space,review)
        self.assertTrue(file.exists())
        saved.write_bytes(original)
        u.apply(self.old,self.space,review)
        self.assertFalse(file.exists())
        self.assertTrue(extra.exists())
        self.assertFalse((self.space/"profile/learner-profile.md").exists())
        self.assertEqual(saved.read_bytes(),original)
        u.restore(self.old,self.space,review,True)
        self.assertEqual(file.read_bytes(),original)

    def test_interrupted_rollback_and_next_changes(self):
        self.local_build()
        before=(self.old/"SKILL.md").read_bytes()
        f=self.old/"scripts/experience.py"
        f.write_bytes(b"# A reviewed local edit\n")
        q=Path(u.prepare(u.inspect(self.old,self.base,self.space))["review"])
        (q/"decisions.json").write_bytes(a.encode({"scripts/experience.py":"archive"}))
        u.apply(self.old,self.space,q)
        after=f.read_bytes()
        (self.old/"SKILL.md").write_bytes(before)
        f.write_bytes(b"later")
        with self.assertRaises(ValueError):
            u.restore(self.old,self.space,q,True)
        self.assertEqual(f.read_bytes(),b"later")
        f.write_bytes(after)
        self.assertEqual(u.restore(self.old,self.space,q,False)["files"],1)
        u.restore(self.old,self.space,q,True)
        self.assertEqual(u.restore(self.old,self.space,q,False)["files"],0)
        self.assertEqual(f.read_bytes(),b"# A reviewed local edit\n")
        self.assertEqual((self.old/"SKILL.md").read_bytes(),before)

    def test_future_library_header_never_opens_for_lesson(self):
        profile.init("shared","local",["library"],apply=True)
        db=self.space/"private/library.sqlite3"
        db.parent.mkdir(parents=True,exist_ok=True)
        profile.log.initialize(db)
        with sqlite3.connect(db) as conn:
            conn.execute("PRAGMA user_version=2")
        conn.close()
        before=db.read_bytes()
        state=profile.status("claude")
        self.assertTrue(state["library_review"])
        self.assertNotIn("library",state["paths"])
        self.assertEqual(state["state"],"review")
        self.assertEqual(before,db.read_bytes())

    def test_discovery_respects_external_owner(self):
        self.old.mkdir()
        (self.old/".skillkit.json").write_text("{}","utf8")
        self.assertEqual(onboard.inspect(target=self.old)["install"]["route"],"manager")
        with self.assertRaises(ValueError):
            u.inspect(self.old,None,self.space)

    def test_only_the_requested_course(self):
        self.old.mkdir()
        (self.old/"planning").mkdir()
        (self.old/"planning/INDEX.md").write_text("Private notes remain closed.","utf8")
        self.assertNotIn("course",onboard.inspect())
        result=onboard.inspect(course=self.old)
        self.assertNotIn('Private notes remain closed',str(result))
        self.assertEqual(result["course"]["route"],"markdown")
        self.assertFalse(self.space.exists())
        v=project.notes(self.old,"attach")
        project.notes(self.old,"attach",observed=v["fingerprint"],apply=True)
        self.assertEqual(onboard.inspect(course=self.old)["course"]["route"],"bookmark")

    def test_unknown_and_false_labels_blocked(self):
        self.local_build()
        for value in ['unknown','3.0.0-rc.9','4.0.0']:
            (self.old/'SKILL.md').write_text('---\nname: knowledge-guide\nmetadata:\n  version: "'+
                                               value+'"\n---\n','utf8')
            with self.assertRaises(ValueError):
                u.inspect(self.old,self.base,self.space)
        self.assertFalse(self.space.exists())

    def test_competing_provider_does_not_automerge(self):
        profile.init("shared","local",["library"],apply=True)
        self.assertEqual(onboard.inspect("codex",audit=True)["learner"]["format"],"absent")
        self.assertFalse((self.space/"private").exists())
        self.local_build()
        result=onboard.inspect("codex",peers=[self.old])
        self.assertIn("pause_shared_writes",result["decisions"])
        self.assertFalse((self.space/"private").exists())


class Maintenance(unittest.TestCase):
    def test_ordinary_documentation_and_new_scripts(self):
        files=release.payload()
        approved=json.loads(release.REVIEW.read_bytes())
        files["README.md"]+=b"\nA documentation-only fix.\n"
        release.check_review(files,approved)
        files["scripts/alternate.py"]=b"# unreviewed\n"
        with self.assertRaisesRegex(ValueError,"other_tools"):
            release.check_review(files,approved)

    def test_implementation_change_even_if_versions_unchanged(self):
        files=release.payload()
        files["scripts/experience.py"]+=b"\n# A change to persistent storage\n"
        with self.assertRaisesRegex(ValueError,"learner"):
            release.check_review(files,json.loads(release.REVIEW.read_bytes()))

    def test_missing_route_and_missing_writer(self):
        other=compat.registry()
        other["components"]["profile"]["changes"]=[]
        with self.assertRaises(ValueError):
            release.check_contracts(other,compat.sources())
        other=compat.registry()
        other["components"]["project"]["write"]=[]
        with self.assertRaises(ValueError):
            release.check_contracts(other,compat.sources())

    def test_no_unregistered_converters(self):
        contract={"current":"v3","read":["v3"],"changes":[
            dict(operation="unsafe_name",**{"from":"v1","to":"v3"})]}
        with self.assertRaises(ValueError):
            compat.migration_path(contract,"v1")
        contract["changes"]=[{"from":"v1","to":"v2","operation":"first"},
                             {"from":"v2","to":"v1","operation":"cycle"},
                             {"from":"v2","to":"v3","operation":"last"}]
        with patch.object(compat,"OPERATIONS",{"first","last","cycle"}):
            self.assertEqual(compat.migration_path(contract,"v1"),["first","last"])


if __name__=="__main__":
    unittest.main()
