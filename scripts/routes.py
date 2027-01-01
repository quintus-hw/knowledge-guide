"""Read-only local section selector for Knowledge Guide, Python 3.9+.

One editable catalog and original Markdown, no embeddings or hidden conversations.
Exact selection never executes a command embedded in a document.
"""
import collections
import hashlib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 1
ID = re.compile(r"[A-Z][A-Z0-9-]{0,31}")
FILE = re.compile(r"[a-z-]{1,48}")
WIDTHS = {"lean": (2, 7000), "core": (4, 14500), "wide": (6, 23000), "survey": (9, 36000)}
# Independent file topics retain their existing lower-case names.
FIELDS = {"id","source","heading","title","tags","when","observe","skip","terms","related","basis","stamp"}
QUICK = re.compile(r"仅(?:报|翻译|查|要|给|问|需)|只(?:需|要|报|翻译|告诉|看一眼|查|给|写|返回|算|核对|输出)|不(?:用|要)?(?:推导|展开|讲课|解释)|先不讲|仅此|保留.{0,4}小数|直接给(?:出)?(?:数值|答案|命令)|just (?:give|calculate|translate)|number only")
CONT = re.compile(r"^(?:继续(?:吧|讲(?:解)?|上课)?|然后呢|接着(?:讲|上课)?|往下(?:讲)?|好|下一个|continue|go on)$")
def norm(t):
    return unicodedata.normalize('NFKC', t).lower().strip()
def clean(t):
    return re.sub(r"\s+", " ", norm(t))
def lexical(t):
    return re.sub(r"一对数|两对数|答对数|核对数|训练对数|配对数|对数据|相对数值|相对数量|绝对数量|绝对数值"," ", clean(t))
def terms(t):
    s=lexical(t)
    for m in re.finditer(r"[a-z][a-z0-9_-]{1,48}|[\u3400-\u9fff]{2,}",s):
        a=m.group()
        if a.isascii():
            yield a
        else:
            for j in range(len(a)-1):
                yield a[j:j+2]
def hit(s,term):
    term=clean(term)
    if term.isascii() and term[0].isalnum():
        return bool(re.search(r'(?<![a-z0-9_])'+re.escape(term)+r'(?![a-z0-9_])',s))
    return term in s
def digest(s):
    return hashlib.sha256(s.encode("utf8")).hexdigest()
def safe_text(root,rel):
    p=root/rel
    for q in (p,p.parent):
        if q.resolve()!=q or q.is_symlink() or getattr(q.lstat(),"st_file_attributes",0)&1024:
            raise ValueError("拒绝外部链接 "+str(rel))
    if not p.is_file() or p.stat().st_size>1024*1024:
        raise ValueError("不是有效的本地文本 "+str(rel))
    return p.read_text(encoding="utf-8-sig")
def topic(key):
    if not FILE.fullmatch(key):
        raise ValueError("非法主题")
    return safe_text(ROOT,"references/"+key+".md")
def headings(s):
    """Exact ATX headers. Code blocks do not introduce sections."""
    fence=None
    for j,line in enumerate(s.splitlines(),1):
        if fence:
            if re.fullmatch(r" {0,3}"+re.escape(fence[0])+"{"+str(len(fence))+",}"+r"\s*",line):
                fence=None
            continue
        m=re.match(r"^ {0,3}(\x60{3,}|~{3,})",line)
        if m:
            fence=m[1]
            continue
        m=re.match(r"^(#{1,6})\s+",line)
        if m:yield j,len(m[1]),line
def slug(heading):
    return re.sub(r"[^\w -]","",heading.lstrip('# ').lower()).replace(' ','-')
def section(s,title):
    hs=list(headings(s))
    found=[h for h in hs if h[2]==title]
    if len(found)!=1 or sum(slug(h[2])==slug(title) for h in hs)!=1:
        raise ValueError("标题缺失或不唯一 "+title)
    a,depth,_=found[0]
    lines=s.splitlines(keepends=True)
    b=next((j-1 for j,d,_ in hs if j>a and d<=depth),len(lines))
    body=''.join(lines[a-1:b])
    if not ''.join(body.splitlines()[1:]).strip():
        raise ValueError("空案例 "+title)
    return a,b,body
def unique(kv):
    d={}
    for k,v in kv:
        if k in d:raise ValueError("索引字段重复 "+k)
        d[k]=v
    return d
def assertdata(ok,msg):
    if not ok:raise ValueError(msg)
def key_id(token):
    k=token[5:] if token.startswith('case-') else token
    if not re.fullmatch('[A-Za-z][A-Za-z0-9-]{0,31}',k):
        raise ValueError("案例代号应为字母或数字，先看 --cases")
    return k.upper()
class Catalog:
    def __init__(self, narrow=None):
        d=json.loads(safe_text(ROOT,'casebook.json'),object_pairs_hook=unique)
        assertdata(isinstance(d,dict) and d.get('schema')==VERSION and isinstance(d.get('cards'),list),'索引版本不符')
        self.cards={};self.docs={};self.spans={};self.bodies={}
        for c in d['cards']:
            assertdata(isinstance(c,dict) and set(c)==FIELDS,'条目字段不全')
            for k in FIELDS:
                v=c[k]
                if k in ('tags','terms','related'):
                    assertdata(isinstance(v,list) and (k=='related' or len(v)>0) and all(isinstance(b,str) and b.strip() for b in v) and len(set(v))==len(v),'无效索引列表 '+k)
                else:
                    assertdata(isinstance(v,str) and 0<len(v.strip())<=600 and '\n' not in v,'无效字段 '+k)
            i=c['id']
            assertdata(ID.fullmatch(i) and i not in self.cards and FILE.fullmatch(c['source']),'代号重复或非法 '+i)
            assertdata(re.fullmatch('[0-9a-f]{64}',c['stamp']),'校验标记无效 '+i)
            self.cards[i]=c
        assertdata(bool(self.cards),'索引为空')
        for i,c in self.cards.items():
            assertdata(i not in c['related'] and all(k in self.cards for k in c['related']),'关联代号不存在 '+i)
        taken=set()
        if narrow is not None:
            for i in narrow:self.require(i)
        for i,c in self.cards.items():
            if narrow is not None and i not in narrow:continue
            name=c['source']
            if name not in self.docs:self.docs[name]=topic(name)
            a,b,part=section(self.docs[name],c['heading'])
            assertdata(digest(part)==c['stamp'],i+' 正文有变动，请复查边界并更新目录')
            span=(name,a,b)
            assertdata(span not in taken,'相同段落有多个主编号 '+i)
            taken.add(span)
            self.spans[i]=span;self.bodies[i]=part
    def require(self,i):
        if i not in self.cards:raise ValueError("未知案例 "+i+"，请查 --cases")
        return self.cards[i]
    def get(self,i):
        self.require(i)
        return self.bodies[i]
    def info(self,i):
        c=self.require(i);name,a,b=self.spans[i]
        return dict(id=i,title=c['title'],path='references/'+name+'.md',lines=[a,b],
                    bytes=len(self.bodies[i].encode('utf8')),tags=c['tags'],when=c['when'],
                    observe=c['observe'],skip=c['skip'],related=c['related'],basis=c['basis'],
                    sha256=c['stamp'])
    def aligned(self,i,j):
        f,a,b=self.spans[i];g,u,v=self.spans[j]
        return f==g and max(a,u)<=min(b,v)
    def map(self):
        rows=['# 案例地图','自动从 casebook.json 和原文生成。标题直达原段，编号供 prepare.py 与 reader.py 使用。行号只供本版核对。按问题找一处，在下半页看它会改变哪个判断。无需按目录逐篇读。','','## 快速找材料','','| 编号 | 当下的问题 | 能力 | 原文 |','|---|---|---|---|']
        for i,c in self.cards.items():
            v=self.info(i);a,b=v['lines']
            rows.append('| ['+i+'](#'+i.lower()+') | '+c['title']+' | '+'、'.join(v['tags'])+' | [原段 '+str(a)+'–'+str(b)+']('+v['path']+'#'+slug(c['heading'])+') |')
        rows+=['','## 选读提示','']
        for i,c in self.cards.items():
            v=self.info(i)
            link='['+c['title']+']('+v['path']+'#'+slug(c['heading'])+')'
            rows+=['### '+i,'',link+'　·　'+c['basis'],'',c['when']+' **'+c['observe']+'** '+c['skip'],'','相邻　'+'、'.join('['+j+'](#'+j.lower()+')' for j in c['related']),'']
        return '\n'.join(rows).rstrip()+'\n'
def get_case(token):
    i=key_id(token)
    return Catalog([i]).get(i)

# Trigger on a teaching operation or an expressed difficulty. No stored student profile.
# Each entry names a judgement and alternative works. Alternatives are ordered only for equal context.
SIGNALS = (
 ('动作的来由','起点','为什么要 为什么需要 凭什么 目的 为什么还要 什么用 干嘛 设计条件 设计目标 应该 需求 约束 意义 我们希望 怎么得到的 何必 局限 为什么这样 为什么这样设计 motivation rationale','H2 FIRST WHY RAIN B'),
 ('找出一般关系','一般','具体数字 数值 数字 算例 例子 特例 举例 只有两 两三个 推广 一般 普遍 任意 换成 换一 改变规模 玩具模型 所有情况 多个位置 整条 维度 系数 梯度设计 设计结构 数学推导 简化模型 构造 数学关系 generalize generalisation symbolic','M2 GEN N FORM'),
 ('函数从哪里来','构造','推导 构造 选式 连乘 函数 概率比 倍数 关系 为什么这么 设计 为什么用 数学公式 机制 数学 开始讲 这个要求 什么思路 损失 证明 代价 推出 derivative proof','GEN H2 ENERGY RAIN FORM'),
 ('选式与计分','对数','自然对数 连乘 倍率 对数 负对数 logarithm ln log','LAW FIRST'),
 ('从记录到整体','抽样','期望 采样 样本 这次 这一次 抽到 频率 抽完 选中 分布估计 次数 抽样 期望值 expectation sampling','N COUNT BASE TASTE'),
 ('各自占多少','权重','平均 分母 份额 均值 权重 加权 几份 几次 计数 行数 减去基线','COUNT ENERGY N BASE'),
 ('谁会变化','更新','导数 梯度 训练过程 哪些量 固定 更新 反向传播 反传 可导 求导 函数值 参与训练 怎么训练 实际训练 算法流程 程序流程 手算参数 bp sgd backward detach softmax gradient','PROC M1 N GRAD'),
 ('区分能与一定','反例','反例 反过来 也会 也可能 一定 可能不 恰好 碰巧 凑巧 常数 抵消 等于零 为零 为0 保证 证据 对照 能证明 不成立 否定 质疑 适用条件 counterexample','BASE ENERGY TEST TASTE PAPER'),
 ('找到断点','断点','不懂 没懂 完全没有懂 不知道 这句话 这一步 一对数 意味 什么是 代表什么 这里开始 什么意思 怎么连 说不清 只懂 讲慢 听不懂 不明白 卡住 混淆 讲什么 误解 这回 脱节 断点 理解不了 不会用 对不上','E2 D3 D2 E1 REVIEW TASTE'),
 ('恢复原来的问题','接续','接回来 打断 之前的 续课 续讲 继续 接着 回到 回来 插问 停点 教案 复用 恢复 压缩 交接 接手 中断 重新备课 再讲 resume continue','BACK PLAN REVIEW RAIN'),
 ('读图','图','投影片 图示 课件图 图中 图里 坐标 横纵 看图 这张 图上 框图 箭头 曲线 两条线 幻灯片 原图 截图 图片 三条线 ppt slide','SEE D1 D2 F'),
 ('让学生自己判断','考查','出题 先别告诉 自己来 自己做 留给我 别把第一步 提示 不要答案 让我试 提醒一次 选择题 练习 代表性 考试 期末 模考 自测 闭卷 practice quiz','TEST PRACTICE EXAM COURSE'),
 ('执行顺序','操作','逐行 菜单 实验操作 伪代码 执行过程 先后顺序 操作步骤 代码调试 pseudocode','M1 PROC H3 LAB'),
 ('核对证据','证据','论文 结论证据 作者 比较实验 硬件 实验结果 等价 统计结果 对照组 paper claim','PAPER LAB VOICE'),
 ('整体与安排','组织','总览 大纲 复习规划 整门课 排课 进度 教学计划 考纲 课程结构 备考','COURSE C EXAM STYLE'),
 ('讲到哪里停','边界','先不展开 只准备 别开始 暂停 停一下 换任务 等一等 结束上课 先不继续','A2 I A3'),
)
def intent(direct):
    """Only the student's current request can close a lesson or request a literal lookup."""
    brief=re.sub(r'^(?:(?:好(?:的|啊|哒)?|那|咱们|我们|嗯+|请|行)[,，、。~!！ ]*)+', '',direct)
    if re.fullmatch(r'好(?:啊|哒)?|收到|嗯+|谢谢|好的|对|明白了|可以|知道了|辛苦了|ok|thanks',direct):
        return 'short'
    if CONT.fullmatch(direct) or CONT.fullmatch(re.sub(r'(?:吧|呀|啊|呢)$','',brief)):
        return 'resume'
    explain=re.search(r'为什么|为啥|怎么(?:会|来的|得到|回事|理解|解释|推|做)|讲清|讲讲|讲解一下|为何|凭什么|如何理解|思路|推导一下|解释一下|原理|怎样|教我|不明白|没有懂|没懂|证明|含义|机制|意义|直觉',direct)
    if explain:return ''
    if len(direct)<=70 and re.search(r'(?:先|就|到这|今天|现在|暂时|可以|直接|谢谢[,， ]*)(?:先|就|请|暂时)?(?:停(?:一停|一下|在|了|吧|这里)?|暂停|结束(?:了|吧|上课)?|下课|收课|不用继续)|(?:先|暂时)不(?:往下讲|继续|讲了|学了)|讲到这(?:里)?(?:吧|就好)?$',direct):
        return 'short'
    if QUICK.search(direct) and not re.search('只要.{1,20}(?:就|都|便|能)',direct):
        return 'short'
    if len(direct)<=52 and re.search(r'(?:英文|中文)?(?:全称|缩写|拼写|拼音|单位|读音|英文名|中文名)(?:是|叫|怎么(?:写|读))?(?:什么|啥|哪个|几|多少|来着|怎么写|怎么读)?(?:呢|呀|啊|来着)?$',direct):
        return 'short'
    # Recognize an arithmetic expression followed by a question. The bare name of a
    # concept (e.g. "对数") and a request to explain a method are not literal lookups.
    if re.search(r'\d',direct):
        q=re.sub(r'^(?:请问|帮我|求一下|计算一下|算一下|计算|请计算|请算|求|算) *','',direct)
        q=re.sub(r'(?:的值|(?:约|大概)?(?:等于|是)?(?:多少|几)|约等于|近似值|结果|≈|=|\?)+$','',q.strip()).strip()
        expr=re.sub(r'(?:ln|log(?:10|2)?|exp|sqrt|sin|cos|tan|pi|对数|取|乘以?|除以?|加|减|π|根号)','',q)
        if len(q)<160 and re.fullmatch(r'[\s\d.·×÷+*/^=~≈()\-−%]+',expr) and (q!=direct or re.search(r'[*/×÷+]|(?:ln|log|exp)\s*[\d(]',q)):
            return 'short'
    return ''

def features(q,ctx,action,mode):
    # Keep text fragments separate. An earlier formula topic must not override today's "just calculate".
    direct=clean(q).strip('。！?.？…! ')
    if len(q)+len(ctx)+len(action)>12000:raise ValueError('请只给本轮问题和必要的上下文')
    now=intent(direct)
    if mode=='lookup' or (mode=='auto' and now=='short'):
        return 'short',[],[]
    if (not direct or now=='resume') and not clean(ctx+action):
        return 'need_context',[],[]

    # Terms like "一对数" retain their meaning for diagnosis but cannot trigger logarithm examples.
    spans=[norm(q),norm(action),norm(ctx)]
    picks=[];hits={}
    for label,tag,keys,ids in SIGNALS:
        for pos,part in enumerate(spans):
            s=lexical(part) if tag=='对数' else part
            matched=[k for k in keys.split() if hit(s,k)]
            if matched:
                wt=(3.0,2.6,1.1)[pos]
                hits[tag]=(wt,label,max(matched,key=len),ids.split())
                break
    total=lexical(" ".join(spans))
    if ('接续' in hits) and len(hits)>1 and not re.search('打断|插问|恢复|压缩|接回|停点|续课|交接|被打断|接手|中断|回到',total) and (hits['接续'][0]<2 or hits['接续'][2] in ('继续','续讲','接着','之前的','再讲','continue')):
        del hits['接续']
    if mode=='lesson' or re.search('备课|讲解|慢一点|没学过|初学|开始学|从头学|入门|教我',total):
        if re.search(r'数学|概率|推导|分布|函数|公式|散度|算法|优化|损失|梯度|\\[a-z]+|mlp|ppo|(?<![a-z])kl(?![a-z])|loss|math|训练目标|强化学习',total):
            for label,tag,_,options in SIGNALS[:3]:
                hits.setdefault(tag,(2.15,label,'原理课',options.split()))
        elif '图' not in hits and '接续' not in hits:
            hits.setdefault('起点',(1.4,'学生起点','系统学习',['A1','FIRST','B']))
    if re.search('梯度|求导|证明|选式|机制|训练目标|数学关系|损失',total) and re.search('来源|构造|为什么|系数|怎么算|推导|设计|目标',total):
        for label,tag,_,options in SIGNALS[:3]:
            hits.setdefault(tag,(1.8,label,'原理与构造',options.split()))
    if re.search(r'(?:你(?:刚才)?(?:说|解释|讲)|刚才讲|回答).{0,50}(?:我(?:想|在)?问|我要问|我关心|问的是)|(?:答非所问|没[有]?回答我的|讲偏了|我问的(?:却|其实)|我(?:想|在)?问.{0,20}(?:而你|你却))',direct):
        hits['断点']=(3.2,'前一个解释答到哪一层','提问对象变了',['E2','E1','REVIEW','M2'])
    if '一般' in hits and re.search('换一组|例子|两步|反例|凑巧|恰好|试了|只在',total):
        hits.setdefault('反例',(1.7,'检查证明边界','由例推广',['ENERGY','BASE','TEST']))
        hits.setdefault('构造',(1.75,'换条件后仍成立吗','拿掉特例',['GEN','LAW','N','ENERGY']))
    if '抽样' in hits and '更新' in hits:
        hits.setdefault('一般',(1.7,'哪一份随参数变','样本求导',['N','M2']))
    if '一般' in hits and re.search('讲|学习|证明|初学|课|一般化|一般结构|特殊例子|规模|简化模型|玩具模型|举例|换成|换一组|数值例子',total):
        hits.setdefault('简化',(1.95,'简化后能否回到原规模','从一处到整体',['M2','N']))
    if '起点' in hits and re.search('引入|为什么要|为什么需要|为什么还|设计|选式|为什么这样|凭什么|惩罚|正则|怎么得到',total):
        hits.setdefault('构造',(1.7,'这一步为什么要加','增加条件',['H2','FIRST','WHY','FORM']))
    # Prefer concrete student issue over generic vocabulary in the background.
    for t in sorted(hits,key=lambda a:-hits[a][0]):
        val,why,token,opt=hits[t]
        picks.append(dict(tag=t,weight=val,why=why,signal=token,options=opt))
    return 'route',picks,[x for x in ('问题','动作','上下文') if spans[('问题','动作','上下文').index(x)]]
def words(parts):
    useless=set('这个 什么 怎么 还是 我的 我们 你说 学生 讲解 如何 那个 这样 已经 现在 不要 之后 前面 这里 但是 所以 因为 不是 为什么 备课 知道 想要 这个 一个 一下 例子 这种 还有 的是 之前 情况 起来 原来 那么 不是 可以 一点 一直 觉得 没有 讲了 时候 能不 的话 里面 能否'.split())
    weights={}
    for v,s in parts:
        for t in terms(s):
            if t not in useless:weights[t]=max(weights.get(t,0),v)
    return weights
def rank(cat,query,ctx='',action='',stage=4,width='core',budget=None,mode='auto',covered=None):
    if stage not in range(1,5) or width not in WIDTHS or mode not in ('auto','lesson','lookup'):
        raise ValueError("未知模式")
    size,default=WIDTHS[width]
    budget=default if budget is None else budget
    if not (0<=budget<=1000000):raise ValueError('正文预算应在 0 至 1000000 字节')
    covered=[key_id(j) for j in (covered or [])]
    for i in covered:cat.require(i)
    state,goals,_=features(query,ctx,action,mode)
    ret=dict(status=state,stage=stage,width=width,budget=budget,used=0,selected=[],candidates=[],covered=covered,goals=goals if stage==4 else [],pending=[])
    if state!='route':return ret
    parts=[(1.,query),(.93,action),(.43,ctx)]
    # An ambiguous count in the question can have a mathematical homonym in a correction.
    collision=bool(re.search('一对数|两对数|答对数|训练对数|核对数|对数据|配对数',clean(query)))
    if stage==4 and collision and not re.search(r'对数|取log|logarithm|ln\b',lexical(query+' '+action)):
        goals=[g for g in goals if g['tag']!='对数' and not (g['tag']=='构造' and g['weight']<2)]
        parts[-1]=(.43,re.sub('(?:自然)?对数(?:函数)?','',ctx))
    pairs=[(w,lexical(t)) for w,t in parts]
    wordset=words(parts)
    ranked={}
    if stage!=4:goals=[]
    for i,c in cat.cards.items():
        title=lexical(c['title'])
        hints=lexical(' '.join([c['when'],c['observe']]))
        body=lexical(cat.get(i)) if stage>=3 else ''
        evidence=[];score=0.
        if any(norm(p).upper()==i for w,p in parts):
            score+=60;evidence.append('编号')
        if stage>=2:
            flags={}
            for term in c['terms']:
                for level,piece in pairs:
                    if hit(piece,term):
                        flags[term]=max(flags.get(term,0),level*(4+min(5,len(term))))
            for term in sorted(flags,key=lambda t:-flags[t])[:3]:
                score+=flags[term];evidence.append(term)
        for field,content,mult,cap in [('题名',title,3,3),('导读',hints if stage>=2 else '',1.6,3),('正文',body,1.1,4)]:
            matches=[t for t in wordset if hit(content,t)]
            matches.sort(key=lambda t:(-wordset[t],-len(t),t))
            if matches:
                evidence.append(field+'·'+','.join(matches[:2]))
                score+=mult*sum(wordset[t] for t in matches[:cap])
        if score>=1.08:ranked[i]=[score,evidence,[]]
    for g in goals:
        for j,i in enumerate(g['options']):
            if i not in cat.cards:continue
            record=ranked.setdefault(i,[0.,[],[]])
            record[0]+=g['weight']*(2.4-0.24*j)
            record[2].append(g['tag'])
            record[1].append(g['why']+'·'+g['signal'])
    # The first pass has seen the full index. One-hop neighbours only add candidates, never obligations.
    if stage==4:
        if not goals:
            ranked={k:v for k,v in ranked.items() if v[0]>=3.0}
        top=sorted(ranked,key=lambda k:(-ranked[k][0],k))[:4]
        for i in top:
            for j in cat.cards[i]['related']:
                if j not in ranked:ranked[j]=[0.6,['邻近·'+i],[]]
    order=sorted(ranked,key=lambda k:(-ranked[k][0],k))
    candidates=[]
    for i in order:
        rec=cat.info(i);score,hints0,g=ranked[i]
        rec.update(score=round(score,2),evidence=hints0,facets=g)
        candidates.append(rec)
    ret['candidates']=candidates
    if not candidates:ret['status']='no_match'
    wanted={g['tag']:g['weight'] for g in goals}
    done=set(t for g in goals for i in covered if i in g['options'] for t in [g['tag']])
    prior=set(t for i in covered for t in cat.cards[i]['tags'])
    sel=[]
    while len(sel)<size:
        options=[]
        for o in candidates:
            i=o['id']
            if any(cat.aligned(i,j) for j in sel+covered):continue
            if stage==4 and width!='survey' and not o['facets'] and o['score']<2.5:continue
            if o['bytes']>budget-ret['used']:continue
            new=[g for g in o['facets'] if g not in done]
            bonus=0
            if stage==4:
                more=set(o['tags'])-prior
                if not new and sel and width!='survey' and (not more or o['score']<2.5):continue
                if not new and width in ('core','lean') and (wanted or len(sel)>=2):continue
                bonus=10*sum(wanted[g] for g in new)+1.6*len(more)
                if not new and not more and width!='survey':continue
                if not new and o['score']<2.5 and width!='survey' and wanted:continue
                if '编号' not in o['evidence']:
                    bonus-=min(10,o['bytes']/1250)
                    if o['bytes']>budget*.60 and len(wanted)>1:bonus-=8
            options.append((bonus+o['score'],o,new))
        if not options:break
        _,o,new=max(options,key=lambda x:x[0])
        sel.append(o['id'])
        ret['selected'].append(dict(o,added=new))
        ret['used']+=o['bytes']
        done.update(o['facets']);prior.update(o['tags'])
    ret['pending']=[g for g in wanted if g not in done]
    if not sel and candidates:ret['status']='covered_or_limited'
    return ret
def brief(v):
    return f"{v['id']}　{v['title']} ｜ {v['path']} L{v['lines'][0]}–{v['lines'][1]} ｜ {v['bytes']} B"
def guide(v):
    return (brief(v)+'\n  '+v['when']+' '+v['observe']+'\n  '+v['skip']+' 相邻 '+' '.join(v['related'])+
            '\n  取原段　python -I -B -S scripts/reader.py read '+v['id'])
def describe(r):
    fixed={'short':'短问，按题面直接核对即可。','need_context':'尚缺具体停点。沿当前对话续上，或用 --context 传入已确认的停点。','no_match':'没有足够线索。先看 --cases，或补一个学生要完成的动作。'}
    if r['status'] in fixed:return fixed[r['status']]
    out=['候选 '+str(len(r['candidates']))+'，选读建议 '+str(len(r['selected']))+f" 段，正文 {r['used']} / {r['budget']} 字节。仅含导读，没有代替原文。"]
    for v in r['selected']:
        why='、'.join(v['added']) or '、'.join(v['evidence'][:2])
        out.append('〔'+why+'〕 '+guide(v))
    rest=[i['id'] for i in r['candidates'] if i['id'] not in [x['id'] for x in r['selected']]+r['covered']]
    if rest:out.append('还可查 '+' '.join(rest[:10])+(' …' if len(rest)>10 else ''))
    if r['pending']:out.append('当前组合仍未覆盖 '+'、'.join(r['pending'])+'。按需要单取相关段，或调整阅读预算。')
    if not r['selected']:out.append('已读范围或预算不允许再取，不截断正文。')
    return '\n\n'.join(out)
