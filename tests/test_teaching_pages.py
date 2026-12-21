"""Candidate assembly checks. Synthetic installations only; no model calls."""
import hashlib,json,os,re,shutil,sys,tempfile,unittest
from pathlib import Path as P
from unittest.mock import patch
ROOT=P(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'tools')]
import adapters, prepare, upgrade, kg_profile, release, classroom
class TeachingPages(unittest.TestCase):
    def test_pages_in_inventory(self):
        files=release.payload()
        for name in ['prepare','teach','portrait']:
            self.assertIn('references/'+name+'.md',files)
            self.assertIn(name,prepare.catalog())
        self.assertTrue({'formula','image','course','continuity','paper','process','rehearsal','office','recovery','library','growth'}<=prepare.catalog().keys())
        self.assertGreaterEqual(len(prepare.catalog()),30)
        for key in prepare.catalog():
            content=prepare.assemble([key,key],prepare.catalog())
            self.assertEqual(content,(ROOT/'references'/(key+'.md')).read_text('utf8').strip())
    def test_split_and_reentry(self):
        s=(ROOT/'SKILL.md').read_text('utf8')
        self.assertIn('## 重新认识这堂课',s)
        self.assertIn('references/prepare.md',s)
        self.assertIn('references/teach.md',s)
        self.assertIn('scripts/context.py',s)
        self.assertIn('本课',s)
        # The first useful decision is enough to prepare. Check the handoff and
        # both page destinations together, including interrupted preparation.
        self.assertIn('能开始有用的准备，就单独打开[备课篇](references/prepare.md)',s)
        self.assertIn('若还在商量，继续聊',s)
        self.assertIn('学生的邀请',s)
        self.assertLess(s.index('单独打开[备课篇]'), s.index('## 今天来听课了'))
        self.assertIn('teach.md',(ROOT/'references/prepare.md').read_text('utf8'))
        self.assertNotIn('## 把最费力的那一步讲出来',s)
        self.assertNotIn('## 把目录变成教案',s)
        self.assertEqual(''.join(classroom.pages(s)),s)
        for name in ('README.md','README.zh-CN.md'):
            self.assertIn('10.1207/s1532690xci2203_4',(ROOT/name).read_text('utf8'))
    def test_existing_filenames_need_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=P(tmp).resolve()
            with patch.dict(os.environ,dict(HOME=tmp,USERPROFILE=tmp),clear=True):
                old=d/'old'
                baseline=d/'clean'
                for name in adapters.FILES:
                    if name in ('references/prepare.md','references/teach.md','references/portrait.md'):continue
                    (baseline/name).parent.mkdir(exist_ok=True,parents=True)
                    shutil.copyfile(ROOT/name,baseline/name)
                (baseline/'SKILL.md').write_text('---\nname: knowledge-guide\nmetadata:\n  version: "3.4.0"\n---\nEarlier local build.\n',encoding='utf8')
                shutil.copytree(baseline,old)
                for n in ('prepare','teach','portrait'):(old/'references'/(n+'.md')).write_text('old user note '+n,encoding='utf8')
                before={p:p.read_bytes() for p in old.rglob('*') if p.is_file()}
                space=kg_profile.default()
                report=upgrade.inspect(old,baseline,space)
                self.assertTrue(set('references/'+k+'.md'for k in ['prepare','teach','portrait'])<=set(report['custom']))
                self.assertFalse(space.exists())
                self.assertTrue(all(x.read_bytes()==b for x,b in before.items()))
    def test_paths_and_local_refs(self):
        for p in [ROOT/'SKILL.md',ROOT/'references/teach.md',ROOT/'references/prepare.md',ROOT/'references/portrait.md']:
            data=p.read_text('utf8')
            for link in re.findall(r'\]\(([^)\s]+)\)',data):
                if link.startswith('https://'):continue
                file,_,frag=link.partition('#')
                target=p.parent/file if file else p
                self.assertTrue(target.is_file(),link)
                if frag:
                    hs=[re.sub(r'[^\w-]','',s) for s in re.findall('^#+ (.+)$',target.read_text('utf8'),re.M)]
                    self.assertIn(frag,hs,link)
if __name__=='__main__':unittest.main()
