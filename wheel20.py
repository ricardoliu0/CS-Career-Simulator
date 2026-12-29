import json,sys,os,secrets,time,random
from pathlib import Path
from tempfile import mkdtemp
from itertools import accumulate
from bisect import bisect_right
ATTR='瞄准 道具 理解 狙击 颜值 战术 心态 大赛发挥 职业态度 团队协作 沟通'.split()
modes=['人生','无限','创造']
cursor=0
fast=False
def init(path):
    global file,state,history,mode
    if path:
        file=Path(path).resolve()
        state=json.loads(file.read_text(encoding='utf8'))
    else:
        nick=input('选手 ID › ').strip() or 'Rookie'
        if not nick.isprintable():raise SystemExit('昵称含控制字符')
        m=''
        while m not in ('1','2','3'):m=input('1 人生   2 无限   3 创造 › ').strip()
        root=Path(os.getenv('CS_SAVE_ROOT') or Path(__file__).resolve().parent/'careers')
        root.mkdir(exist_ok=True)
        file=Path(mkdtemp(dir=root,prefix='live20_'))/'live.json'
        state=dict(id=nick,mode=int(m),history=[],pending=None,version=240,custom=globals().get("new_custom",{}))
    # Fork unfinished V20.3 debut attempts only. Leave the source save intact.
    if state.get('version')==203:
        rows=state['history']
        pending=state.get('pending')
        after=rows[3:]+([pending] if pending else [])
        if (len(rows)>=3 and rows[2]['label']=='出生年份'
                and all('岁出道' in t['label'] and t.get('result')!='出道' for t in after)):
            file=Path(mkdtemp(dir=file.parent.parent,prefix='live204_'))/'live.json'
            state.update(version=204,history=rows[:3],pending=None)
            print('已另存新版进度，保留大洲、国籍与出生年份。原存档不变。')
    history=state['history']
    mode=state['mode']
    save()
    print(modes[mode-1]+'模式 · '+state['id'],'\n续玩命令  python play_v20.py --resume',file.relative_to(Path.cwd()) if file.is_relative_to(Path.cwd()) else file)
    os.environ['CS19_SEED']='0'
def save():
    tmp=file.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,ensure_ascii=False),encoding='utf8')
    tmp.replace(file)
from contextlib import contextmanager
_batch_rng=None
def v240():return globals().get("state",{}).get("version",0)>=240
def v222():return state.get('version',20)>=222
def v221():return globals().get('state',{}).get('version',221)>=221
def v220():return state.get('version',20)>=220

def fixed(label,result):
    return roll(label,lambda r:result,segments=[(result,1)])

def v214():return state.get('version',20)>=214

def v212():
    return state.get("version",20)>=212

def v211():
    return state.get('version',20)>=211

def grade(n):
    if n==1000:return "S+"
    return 'SABCDE'[max(0,min(5,9-int(n)//100))]

def ranges(display,cuts):
    pts=sorted({0.,1.,*(v for v in cuts if 0<v<1)})
    return [(str(display((a+b)/2)),b-a) for a,b in zip(pts,pts[1:])]

def grades(weights):
    return [(g,w) for g,w in zip('SABCDE',weights) if w>0]

def v209():
    return state.get("version",20)>=209

def v208():
    return state.get("version",20)>=208

def v207():
    return state.get('version',20)>=207

def modern():
    return state.get('version',20)>=205

@contextmanager
def batch(label):
    global fast,_batch_rng
    if not modern():
        yield
        return
    previous=fast
    try:
        fast=True
        _batch_rng=roll(label,lambda r:r,lambda r:'已结算')
        yield
    finally:
        _batch_rng=None
        fast=previous

def show(*args):
    if v211() and (any('%' in str(v) for v in args[1:]) or str(args[0]).startswith(('出道年龄分布','基础 '))):return
    if not fast and cursor>=len(history):print(*args)
def command(prompt):
    global fast
    if fast:return ''
    while True:
        back='  b 上一步 / b 编号' if mode==3 else ''
        k=input(prompt+back+'  a 到结尾  h 记录  q 保存退出 › ').lower().strip()
        if k=='a':
            fast=True
            return ''
        if k=='q':raise SystemExit
        if k=='h':
            for i,t in enumerate(history,1):
                if (v207() and t['label']=='队友缺失评分补全') or (v211() and t['result']=='已结算'):continue
                print(i,t['label'],t['result'])
            if mode==3:print('输入 b 编号 回到该项，例如 b 5')
        elif k.startswith('b') and mode==3:
            n=k[1:].strip()
            if not n:
                target=len(history)
                if not target and state['pending']:target=1
            elif n.isdecimal() and 1<=int(n)<=len(history):
                target=int(n)
                if input(f'从第 {target} 项重新抽取？输入 y 确认 › ').lower().strip()!='y':continue
            else:
                print('输入 b 返回上一步，或用 h 查看可用编号')
                continue
            if not target:
                print('已在第一项')
                continue
            del history[target-1:]
            state.pop('archive',None)
            state['pending']=None
            save()
            print('回到第',target,'项',flush=True)
            os.execv(sys.executable,[sys.executable,str(Path(__file__).with_name('play_v20.py')),'--resume',str(file)])
        else:return k
def roll(label,fn,display=str,preview=None,dual=False,segments=None,duo=None):
    global cursor
    if _batch_rng is not None:return fn(_batch_rng)
    label=str(label)
    if v214():label=label.replace('普通赛 ·','普通赛事 ·')
    if cursor<len(history):
        t=history[cursor]
        v=fn(random.Random(t['seed']))
        if t['label']!=label or t['result']!=str(display(v)):raise ValueError(f'存档与数据不一致，第 {cursor+1} 项')
        cursor+=1
        return v
    if not fast:print(f'\n◉ {cursor+1}  {label}')
    t=state['pending']
    while True:
        if not t or t=='again':
            if not t and command('回车转动')!='':continue
            t=dict(label=label,seed=secrets.randbits(128))
            state['pending']=t
            save()
            for j,i in enumerate('' if fast else '◐◓◑◒◐◓◑◒'):
                line=i+'  '+(str(preview(j))[:34] if preview else '转动中')
                if dual:line+='     |     '+'◒◑◓◐'[j%4]+'  转动中'
                print('\r'+line.ljust(45),end='',flush=True)
                time.sleep(.055)
        v=fn(random.Random(t['seed']))
        result=str(display(v))
        if label!=t['label'] or t.get('result',result)!=result:raise ValueError('未确认项与存档不一致')
        t['result']=result
        state['pending']=t
        save()
        if not fast:print('\r'+' '*72+'\r◆',result)
        if result=='未出道' and label==globals().get('last_debut') and not fast:
            print('最后一次出道失败。确认后重抽出生年份。'+('按 r 可重抽本年出道判定。' if mode>=2 else ''))
        k=command('回车确认'+('  r 重抽' if mode>=2 else ''))
        if k=='r' and mode>=2:
            t='again'
            continue
        if k=='':break
    history.append(t)
    state['pending']=None
    save()
    cursor+=1
    return v
def choose(label,items,weights=None,display=str):
    items=list(items)
    w=list(weights) if weights is not None else [1]*len(items)
    valid=[a for a,b in zip(items,w,strict=True) if b>0]
    if len(valid)==1 and not (v214() and label.endswith(' 禁图')) and not (v212() and label in ('补员','补员档位','调整席位','转会地区','转会目的队','首队','战队地区')):
        show(label,'·',display(valid[0]))
        return valid[0]
    parts=[(str(display(a)),weight) for a,weight in zip(items,w) if weight>0] if not fast and cursor>=len(history) else None
    return roll(label,lambda r:r.choices(items,w)[0],display,lambda j:display(valid[j%len(valid)]),segments=parts)
def test(label,p,yes='命中',no='未中'):
    return choose(label if v211() else f'{label}  {p:.2%}',[True,False],[p,1-p],lambda b:yes if b else no)
def number(label,display,cuts=()):
    return roll(label,lambda r:r.random(),display,segments=ranges(display,cuts) if cuts and v211() else None)
