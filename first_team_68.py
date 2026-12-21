"""First team candidate pilot. Offline, Python 3.11+, standard library only."""
import argparse
from bisect import bisect_left
from itertools import combinations
from statistics import mean
import gzip
from tempfile import mkdtemp
import csv
from pathlib import Path
from random import Random
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent/'cs_data'
SEED = 20261219
T = {'突破':(70,10,20),'自由':(55,10,35),'补枪':(60,15,25),'道具':(35,40,25)}
CT = {'大区主防':(50,20,30),'大区协防':(45,25,30),'小区主防':(60,15,25),'小区协防':(50,20,30)}

def openings(n):
    rng = Random(SEED)
    with (ROOT/'country_weights.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    continents={}
    countries=defaultdict(list)
    for r in rows:
        c=r['continent']
        continents[c]=float(r['continent_pct'])
        countries[c].append((r['country_or_region'],float(r['within_continent_pct'])))
    assert len(rows)==71 and abs(sum(continents.values())-100)<.001
    assert all(abs(sum(w for n,w in a)-100)<.001 for a in countries.values())
    def skill():
        # Integer tenths. E 40–49.9, S 90–95.
        i=rng.choices(range(6),cum_weights=(10,95,395,785,985,1000))[0]
        return 400+100*i+rng.randrange(51 if i==5 else 100)
    for _ in range(n):
        c=rng.choices(list(continents),list(continents.values()))[0]
        country=rng.choices(*zip(*countries[c]))[0]
        attempts=0
        checks=0
        while True:
            attempts+=1
            b=rng.choices(range(3),(25,55,20))[0]
            birth=rng.randint(*((1997,1999),(2000,2005),(2006,2010))[b])
            for age,p in enumerate((2,9,24,34,24,7),14):
                year=birth+age
                if not 2016<=year<=2025: continue
                checks+=1
                if rng.randrange(100)<p:
                    break
            else:
                continue
            break
        while True:
            a,d,h,s=[skill() for _ in range(4)]
            gap=s//100-a//100
            if gap>=0 and rng.randrange(100)<(20,35,50,65)[min(3,gap)]:
                t=ct='主狙'
                start=(20*a+5*d+15*h+60*s+50)//100
            else:
                t=rng.choice(tuple(T)); ct=rng.choice(tuple(CT))
                def side(w):
                    return a*w[0]+d*w[1]+h*w[2]
                start=(3*side(T[t])+2*side(CT[ct])+250)//500
            if start>=500: break

        i=rng.choices(range(5),(5,10,40,30,15))[0]
        edges=(0,.2,.4,.65,.85,1)
        u=rng.uniform(edges[i],edges[i+1])
        cap=int(start+(1000-start)*u+.5)
        assert 500<=start<=cap<=1000 and 14<=year-birth<=19
        yield year,age,country,t,start,cap,attempts,checks


import sqlite3
from statistics import median
from functools import lru_cache
from bisect import bisect_right

CODES='RU DK PL SE UA FI FR DE BG PT RO BY CZ GB NO RS ES SK HU XK LV BE LT EE MK BA NL CH HR IE ME AT GR LU BR AR UY CL CO PE US CA MX GT CN KZ MN TR TH IL KR SG ID MY UZ PH VN AZ HK JO LB GE IQ KG PK PS TW TJ AU NZ ZA'.split()
NAMES='俄罗斯 丹麦 波兰 瑞典 乌克兰 芬兰 法国 德国 保加利亚 葡萄牙 罗马尼亚 白俄罗斯 捷克 英国 挪威 塞尔维亚 西班牙 斯洛伐克 匈牙利 科索沃 拉脱维亚 比利时 立陶宛 爱沙尼亚 北马其顿 波黑 荷兰 瑞士 克罗地亚 爱尔兰 黑山 奥地利 希腊 卢森堡 巴西 阿根廷 乌拉圭 智利 哥伦比亚 秘鲁 美国 加拿大 墨西哥 危地马拉 中国 哈萨克斯坦 蒙古 土耳其 泰国 以色列 韩国 新加坡 印度尼西亚 马来西亚 乌兹别克斯坦 菲律宾 越南 阿塞拜疆 中国香港 约旦 黎巴嫩 格鲁吉亚 伊拉克 吉尔吉斯斯坦 巴基斯坦 巴勒斯坦 中国台湾 塔吉克斯坦 澳大利亚 新西兰 南非'.split()
ISO=dict(zip(NAMES,CODES,strict=True))
LANG={'很高':[35,40,19,5,1],'较高':[23,38,28,9,2],'中等':[12,28,36,19,5],'较低':[6,18,34,30,12],'很低':[3,10,27,37,23]}
COMM=[[55,45,0,0],[52,48,0,0],[42,53,5,0],[15,45,35,5],[4,21,45,30]]
WEIGHT=[[.2,1.8,23,75],[1,6,36,57],[4,15,46,35],[12,28,42,18]]
TIERS=['1–10','11–20','21–50','51–100']
def pick(items,weights,u):
    q=u*sum(weights)
    for item,w in zip(items,weights):
        q-=w
        if q<0: return item
    return items[-1]

# Run from the repository root. Read-only, annual_pool.csv fixes the draw order.
def pools():
    with (ROOT/'country_weights.csv').open(encoding='utf-8-sig') as f:
        w=list(csv.DictReader(f))
    path=ROOT/'annual_2016_2026'
    db=sqlite3.connect((path/'annual.sqlite').as_uri()+'?mode=ro',uri=True)
    scores={(y,str(i)):round(s*10) for y,i,s in db.execute('select year,player_id,score from player_year where score is not null')}
    rows={(y,k):(n,a,r,l,ids,aw,ig) for y,k,n,a,r,l,ids,aw,ig in db.execute('select year,key,nation,continent,rank_median,lineup,id_hints,awp,igl from team_seasons where debut_year_allowed=1')}
    db.close()
    data=defaultdict(list)
    with (path/'annual_pool.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            y,k=int(row['year']),row['key']
            if (y,k) not in rows:continue
            n,a,r,l,ids,aw,ig=rows.pop((y,k))
            assert 2016<=y<=2025
            data[y].append((k,n,a,bisect_left([10,20,50],float(r)),0))
            names=l.casefold().split('|')
            assert len(set(names))==5
            rosters[y,k]=(names.index(aw.casefold()) if aw else None,names.index(ig.casefold()),[scores.get((y,i)) if i.isdigit() else None for i in ids.split('|')])
            group=GROUPS[bisect_left([20,50],float(r))]
            raw=rosters[y,k][2]
            assert len(raw)==5 and len(names)==5
            if None not in raw:
                templates[group].append(tuple(sorted(raw,reverse=True)))
            meta[y,k]=(group,names)
    assert not rows and len(rosters)==1706
    return {'正式':data},{x['country_or_region']:x['english_group'] for x in w},{x['continent']:float(x['continent_pct']) for x in w}

rosters={}
GROUPS=('1-20','21-50','51-100')
templates=defaultdict(list)
meta={}
fill_rng=Random(SEED+502)

@lru_cache(None)
def nearest(group,obs):
    # Match sorted observed scores to any subset of a complete team's slots.
    options=list(combinations(range(5),len(obs)))
    candidates=[]
    for t in templates[group]:
        error,idx=min((sum(abs(t[i]-v) for i,v in zip(indices,obs)),indices)
                      for indices in options)
        candidates.append((error,tuple(v for i,v in enumerate(t) if i not in idx)))
    candidates.sort(key=lambda pair:pair[0])
    cutoff=candidates[min(19,len(candidates)-1)][0]
    best=[rest for cost,rest in candidates if cost<cutoff]
    tied=[rest for cost,rest in candidates if cost==cutoff]
    return best,tied

@lru_cache(None)
def center(group):
    return mean(v for t in templates[group] for v in t)

def fill(raw,group):
    # Integer tenths. Scores are drawn anew for each independent career.
    obs=tuple(sorted((v for v in raw if v is not None),reverse=True))
    if len(obs)==5:return raw.copy()
    if not obs:
        rest=list(fill_rng.choice(templates[group]))
    else:
        best,tied=nearest(group,obs)
        size=min(20,len(best)+len(tied))
        j=fill_rng.randrange(size)
        sample=best[j] if j<len(best) else fill_rng.choice(tied)
        # Same centering as team_score_trial.py, only for missing slots.
        shift=.75*(center(group)-mean(sample))
        rest=[max(0,min(950,round(v+shift))) for v in sample]
    fill_rng.shuffle(rest)
    values=[rest.pop() if v is None else v for v in raw]
    assert not rest and all(a is None or a==b for a,b in zip(raw,values))
    return values

role=Random(SEED+500)
tie=Random(SEED+501)
aw_rng=Random(SEED+503)
LOWER_TENTHS=60  # (72.85-68)*5*48814/198547 = 5.96 points per missing slot
counts=Counter()
def record(aw,ig,s,lead,sniper,start,raw):
    c=Counter()
    c['n']+=1
    c['指挥']+=lead
    c['主狙']+=sniper
    c['兼任']+=lead and sniper
    rifles=[i for i in range(5) if i!=aw and (lead or i!=ig)]
    low=min(s[i] for i in rifles)
    weakest=[i for i in rifles if s[i]==low]
    forced=sniper and not lead and aw==ig
    dual=sniper and (forced or s[aw]-low>=100)
    drop=aw if sniper and not dual else tie.choice(weakest)
    assert (lead or drop!=ig) and (sniper or drop!=aw)
    c['同分抽签']+=len(weakest)>1 and drop!=aw
    c['双狙']+=dual
    c['指挥保护双狙']+=forced
    c['换原指挥']+=drop==ig
    c['换原主狙']+=drop==aw
    c['被换总分']+=s[drop]
    c['原队总分']+=sum(s)
    c['主角总分']+=start
    c['提升']+=start>s[drop]
    c['持平']+=start==s[drop]
    c[['<60','60–69.9','70–79.9','80–89.9','90+'][bisect_right([600,700,800,900],s[drop])]]+=1
    c['被换为模拟分']+=raw[drop] is None
    return c,drop,dual

summary=defaultdict(Counter)
def test(n,writer):
    data,lang,continents=pools()
    @lru_cache(None)
    def choices(y,home,limit):
        local=defaultdict(list)
        foreign={}
        strong=False
        for tid,k,a,t,best in data[limit][y]:

            if k==home:
                local[t].append(tid)
                strong |= t<2
            else:
                foreign.setdefault(a,{}).setdefault(k,defaultdict(list))[t].append(tid)
        return local,foreign,sum(map(len,local.values())),strong
    rng=Random(SEED+400)
    special=Random(SEED+300)
    if any(not templates[g] for g in GROUPS):
        raise ValueError('有排名档没有完整模板')
    by_group=defaultdict(Counter)
    seq=0
    total=checks=first=crit=0
    for y,age,country,pos,start,cap,attempts,trials in openings(n):
        total+=attempts
        checks+=trials
        first+=attempts==1
        early=special.randrange(100)<(0,5,10,20,35,50)[bisect_left((899,929,949,969,989),cap)]
        ticket=special.randrange(100)<50
        rate=special.randint(40,60)
        if early and ticket and start<750 and cap>=970:
            crit+=1
            start+=min(880-start,((cap-start)*rate+50)//100)
        group=lang[country]
        u,v,route,where,nat,level,team=[rng.random() for _ in range(7)]
        eng=0 if group=='常用英语*' else pick(range(5),LANG.get(group,LANG['中等']),u)
        comm=pick(range(4),COMM[eng],v)
        band=bisect_right([3250,3750,4250],3*start+2*cap)
        home=ISO[country]
        for limit in data:
            local,foreign,num,strong=choices(y,home,limit)
            p=(60 if num==1 else 35 if num<=3 else 15)+(8,0,-12,-22)[comm]
            p+=(-8 if age<17 else 5 if age>=18 else 0)-5*strong
            p-=10 if y==2016 else 5 if y<=2020 else 0
            intl=not num or (bool(foreign) and route*100<max(5,min(90,p)))
            if intl:
                a=pick(list(foreign),[continents[k] for k in foreign],where)
                nations=foreign[a]
                pool=nations[list(nations)[int(nat*len(nations))]]
            else: pool=local
            slots=sorted(pool)
            weights=[WEIGHT[band][i]*(1.5 if not intl and i<2 else 1) for i in slots]
            tier=pick(slots,weights,level)
            tid=pool[tier][int(team*len(pool[tier]))]
            # Same communication roll for both language contexts.
            tac,coop,roll=[role.random() for _ in range(3)]
            chance=.4 if tac<.005 else .22 if tac<.04 else .08 if tac<.14 else 0
            lead=coop<.55 and (v<.55 if not intl else comm==0) and roll<chance
            sniper=pos=='主狙'
            aw,ig,s=rosters[y,tid]
            counts[tier]+=1
            counts['国际']+=intl
            counts['指挥']+=lead
            counts['国际指挥']+=lead and intl
            counts['主狙']+=sniper
            counts['主狙兼指挥']+=sniper and lead
            counts['缺主狙']+=aw is None
            counts['缺分']+=None in s
            counts['两者缺']+=aw is None and None in s

            seq+=1
            raw=s
            group,names=meta[y,tid]
            s=fill(raw,group)
            temporary=aw is None
            if temporary:
                aw=aw_rng.randrange(5)
                counts['临时兼指挥']+=aw==ig
            g=by_group[group]
            g['before']+=sum(s)
            for j,value in enumerate(raw):
                if value is None:
                    if group=='51-100':
                        s[j]=max(0,s[j]-LOWER_TENTHS)
                    g['synthetic']+=s[j]
                else:
                    assert s[j]==value
                    g['known']+=value
            g['n']+=1
            g['missing']+=raw.count(None)
            g['score']+=sum(s)
            c,drop,dual=record(aw,ig,s,lead,sniper,start,raw)
            for label in ('合计','完整' if None not in raw else '补分',group):
                summary[label].update(c)
            if temporary:
                summary['临时主狙'].update(c)
            writer.writerow([seq,y,tid,group,pos,start/10,int(lead),int(intl),
                names[aw] if aw is not None else '',names[ig],
                '|'.join(names),'|'.join(str(v/10) for v in s),
                '|'.join('模拟' if v is None else '原库' for v in raw),
                names[drop],int(dual),'随机' if temporary else '原库'])
    assert seq==n==summary['合计']['n']
    assert summary['临时主狙']['n']==counts['缺主狙']
    if n==100000:
        assert [counts[i] for i in range(4)]==[3001,10187,37998,48814], '首队抽签与34d0484不一致'
    print('=== 回传开始 ===')
    print(f'34d0484 | N={n} | seed={SEED} | 出生抽取={total} | 年龄判断={checks} | 首年补偿={crit}')
    print('首队四档',*[counts[i] for i in range(4)],'国际',counts['国际'])
    print('主狙',counts['主狙'],'指挥',counts['指挥'],'兼任',counts['主狙兼指挥'],'国际指挥',counts['国际指挥'])
    print('需补分',counts['缺分'],'随机主狙',counts['缺主狙'],'其中兼指挥',counts['临时兼指挥'],'两者重叠',counts['两者缺'])
    for group in GROUPS:
        g=by_group[group]
        if g['n']:
            print(f"{group} 模板{len(templates[group])} 抽中{g['n']} 补分席位{g['missing']} 补后原队均分{g['score']/50/g['n']:.2f}")
            if group=='51-100':
                size=g['n']*5
                def avg(total,m):
                    return f'{total/10/m:.2f}' if m else '-'
                print('51-100 调整前',avg(g['before'],size),'原库席位均分',avg(g['known'],size-g['missing']),'模拟席位均分',avg(g['synthetic'],g['missing']))
    print('换人统计 | 样本 主角主狙 双狙 其中保护指挥 主角指挥 换原指挥 同分抽签 被换为模拟分 | 被换均分 主角均分 原队均分 新队均分 变化')
    for label in ('合计','完整','补分',*GROUPS,'临时主狙'):
        c=summary[label]
        m=c['n']
        if not m:continue
        assert c['换原指挥']<=c['指挥'] and c['双狙']+c['换原主狙']==c['主狙']
        old=c['原队总分']/50/m
        delta=(c['主角总分']-c['被换总分'])/50/m
        print(label,*(c[k] for k in ('n','主狙','双狙','指挥保护双狙','指挥','换原指挥','同分抽签','被换为模拟分')),
              '|',f"{c['被换总分']/10/m:.2f} {c['主角总分']/10/m:.2f} {old:.2f} {old+delta:.2f} {delta:+.3f}")
    c=summary['合计']
    print('被换者 <60 / 60 / 70 / 80 / 90+',*[c[k] for k in ('<60','60–69.9','70–79.9','80–89.9','90+')])
    print('提升 持平 下降',c['提升'],c['持平'],c['n']-c['提升']-c['持平'])
    print('=== 回传结束 ===')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--n',type=int,default=100000)
    args=parser.parse_args()
    if args.n<1:parser.error('n must be positive')
    parent=ROOT/'simulation'
    parent.mkdir(exist_ok=True)
    output=Path(mkdtemp(prefix='first_team_68_',dir=parent))/'draws.csv.gz'
    with gzip.open(output,'wt',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('trial year key group position start lead international awp igl lineup scores source replaced dual_awp awp_source'.split())
        test(args.n,writer)
    print('本地明细',output)
