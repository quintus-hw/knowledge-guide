"""Print original teaching materials, navigate by section and suggest related reading. No network."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
def _module():
    p=ROOT/'scripts/routes.py'
    if p.resolve()!=p:raise ValueError('unexpected module path')
    spec=importlib.util.spec_from_file_location('routes',p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
routes=_module()
def catalog():
    source = routes.safe_text(ROOT,"SKILL.md")
    links = re.findall(r"\[([^\]]+)\]\(references/([a-z-]+)\.md\)", source)
    return {key: title for title, key in links}
def canonical(key):
    if key=='entry' or key in catalog():return key
    i=routes.key_id(key)
    return 'case-'+i.lower()
def assemble(requested,entries):
    ids=[routes.key_id(t) for t in requested if t not in entries]
    cat=routes.Catalog(ids) if ids else None
    pieces=[];seen=set();spans=[]
    for t in requested:
        if t in entries:
            body=routes.topic(t)
            interval=t,1,len(body.splitlines())
        else:
            i=routes.key_id(t)
            body=cat.get(i)
            interval=cat.spans[i]
        if interval in seen:continue
        if any(v[0]==interval[0] and max(v[1],interval[1])<=min(v[2],interval[2]) for v in spans):
            raise ValueError("请求包含重叠的整篇和片段，请保留其中一个。")
        seen.add(interval);spans.append(interval)
        if not body.strip():raise ValueError("内容为空")
        pieces.append(body.strip())
    return "\n\n---\n\n".join(pieces)
def emit(obj,output,as_json):
    print(json.dumps(obj,ensure_ascii=False,indent=2) if as_json else output.replace("\r\n","\n"))
def run(args=None):
    p=argparse.ArgumentParser(description="本地只读。主题小写，案例用大写代号。直接给 M2 N 取原文。导读不会替代原文。")
    g=p.add_mutually_exclusive_group()
    for flag in ('list','cases','check','map'):
        g.add_argument('--'+flag,action='store_true')
    g.add_argument('--guide',nargs='+',metavar='ID')
    g.add_argument('--related',metavar='ID')
    g.add_argument('--search',metavar='词语')
    g.add_argument('--route',metavar='当前问题')
    p.add_argument('--context',default='',help='已知起点或暂停处，非整段对话')
    p.add_argument('--activity',default='',help='下一段准备怎样教')
    p.add_argument('--mode',choices=['auto','lesson','lookup'],default='auto')
    p.add_argument('--width',choices=list(routes.WIDTHS),default='core')
    p.add_argument('--budget',type=int,help='选取正文 UTF-8 字节上限，不截断')
    p.add_argument('--seen',nargs='+',default=[],metavar='ID')
    p.add_argument('--limit',type=int,default=12,help='仅用于 --search')
    p.add_argument('--json',action='store_true')
    p.add_argument('topics',nargs='*')
    a=p.parse_args(args)
    op=next((k for k in ('list','cases','check','map','guide','related','search','route') if getattr(a,k) is not None and getattr(a,k) is not False),None)
    if op and a.topics:p.error('操作不能和位置参数混用')
    if op!='route' and (a.seen or a.mode!='auto' or a.budget is not None or a.width!='core' or a.context or a.activity):p.error('这些选项仅用于 --route')
    if op!='search' and a.limit!=12:p.error('--limit 仅用于 --search')
    if not 1<=a.limit<=200:p.error('--limit 应在 1 到 200 之间')
    entries=catalog()
    if not entries:p.error('入口中没有主题')
    if op=='list' or not op and not a.topics:
        emit(entries,'\n'.join(f'{k}: {title}' for k,title in entries.items()),a.json);return
    if not op:
        if a.json:p.error('原文请用位置参数，不接受 --json')
        print(assemble(a.topics,entries));return
    cat=routes.Catalog()
    if op=='map':
        if a.json:p.error('--map 输出 Markdown')
        print(cat.map(),end='');return
    if op=='check':
        if routes.safe_text(ROOT,'case-map.md')!=cat.map():raise ValueError('case-map.md 与目录不一致，请检查版本')
        for _,__,___,pool in routes.SIGNALS:
            for ident in pool.split():cat.require(ident)
        for k in entries:routes.topic(k)
        for v in cat.cards.values():
            if v['source'] not in entries:raise ValueError("案例没有对应整篇 "+v['id'])
        for item in ('SKILL.md','case-map.md'):
            for name,anchor in re.findall(r'\]\(((?:references/[a-z-]+\.md)?)#([^() ]+)\)',routes.safe_text(ROOT,item)):
                body=routes.safe_text(ROOT,name or item)
                if sum(routes.slug(t)==anchor for _,_,t in routes.headings(body))!=1:
                    raise ValueError('请检查标题链接 '+item+' '+name+'#'+anchor)
        emit(dict(ok=True,topics=len(entries),cases=len(cat.cards)),f"通过。{len(entries)} 个主题，{len(cat.cards)} 段，正文指纹、关联与地图一致。",a.json);return
    if op=='route':
        result=routes.rank(cat,a.route,a.context,a.activity,width=a.width,budget=a.budget,mode=a.mode,covered=a.seen)
        emit(result,routes.describe(result),a.json);return
    if op=='search':
        r=routes.rank(cat,a.search,stage=3,mode='lesson')
        result=r['candidates'][:a.limit]
        show='\n'.join(routes.brief(v)+'　'+'、'.join(v['evidence'][:3]) for v in result)
        emit(result,show or '没有找到。试试 --cases 或查一个具体教学动作。',a.json);return
    if op=='cases':
        vals=[cat.info(k) for k in cat.cards]
        emit(vals,'\n'.join(v['id']+'　'+v['title']+' ｜ '+'、'.join(v['tags']) for v in vals),a.json);return
    keys=cat.require(routes.key_id(a.related))['related'] if a.related else a.guide
    items=[cat.info(k) for k in dict.fromkeys(map(routes.key_id,keys))]
    emit(items,'\n\n'.join(map(routes.guide,items)),a.json)
def main():
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(encoding='utf8')
    try:run()
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        print('材料未加载。'+str(exc),file=sys.stderr)
        sys.exit(2)
if __name__=='__main__':main()
