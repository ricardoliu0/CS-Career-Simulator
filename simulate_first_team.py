"""First team candidate pilot. Offline, Python 3.11+, standard library only."""
import argparse
from bisect import bisect_left
from zipfile import ZipFile, ZIP_DEFLATED
from tempfile import TemporaryDirectory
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
def rows(path):
    with (ROOT/path).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def pools():
    countries=rows('country_weights.csv')
    assert set(ISO)=={r['country_or_region'] for r in countries}
    geo={ISO[r['country_or_region']]:r['continent'] for r in countries}
    for area,codes in [('亚洲','AE IR SA SY TM LK IN'),('欧洲','IS MD IT SI'),('非洲','DZ TN'),('北美洲','PA'),('南美洲','VE')]:
        geo.update(dict.fromkeys(codes.split(),area))
    lang={r['country_or_region']:r['english_group'] for r in countries}
    continents={r['continent']:float(r['continent_pct']) for r in countries}
    ranks=defaultdict(list)
    flags=defaultdict(Counter)
    with sqlite3.connect((ROOT/'cs_history.sqlite').as_uri()+'?mode=ro',uri=True) as db:
        for d,t,r in db.execute('SELECT snapshot_date,team_id,rank FROM team_week WHERE rank<=100'):
            ranks[int(d[:4]),t].append(r)
        for d,t,p,k in db.execute('SELECT snapshot_date,team_id,player_id,country_code FROM roster_week ORDER BY snapshot_date'):
            if k: flags[int(d[:4]),t,p]['GB' if k=='WLS' else k]+=1
    data=defaultdict(list)
    audit=[]
    for r in rows('annual/annual_teams.csv'):
        y,t=int(r['year']),int(r['team_id'])
        if not 2016<=y<=2025: continue
        rr=ranks[y,t]
        assert min(rr)==int(r['best_rank'])
        rank=median(rr)
        tier=bisect_left([10,20,50],rank)
        base=[y,t,r['last_name'],min(rr),rank,TIERS[tier],r['status']]
        if r['status']!='unique':
            audit.append(base+['','','','跳过阵容未定'])
            continue
        ids=list(map(int,r['candidate_ids'].split('|')))
        assert len(set(ids))==len(ids)==5
        codes=[next(iter(flags[y,t,p].most_common(1)),('?',0))[0] for p in ids]
        if any(k not in geo for k in codes):
            audit.append(base+['|'.join(codes),'','','跳过地区不明'])
            continue
        nation,count=Counter(codes).most_common(1)[0]
        areas=Counter(geo[k] for k in codes)
        area=max(sorted(areas),key=areas.get)
        if count<3: nation='混编'
        data[y].append((t,nation,area,tier,min(rr)))
        audit.append(base+['|'.join(codes),nation,area,'候选'])
    assert len({(r[0],r[1]) for r in audit})==len(audit)
    for y in range(2016,2026):
        if not data[y]: raise ValueError(f'{y} 没有可用阵容，请核对输入')
    return data,audit,lang,continents

def pick(items,weights,u):
    q=u*sum(weights)
    for item,w in zip(items,weights):
        q-=w
        if q<0: return item
    return items[-1]

def test(n):
    data,audit,lang,continents=pools()
    @lru_cache(None)
    def choices(y,home,limit):
        local=defaultdict(list)
        foreign={}
        strong=False
        for tid,k,a,t,best in data[y]:
            if best>limit: continue
            if k==home:
                local[t].append(tid)
                strong |= t<2
            else:
                foreign.setdefault(a,{}).setdefault(k,defaultdict(list))[t].append(tid)
        return local,foreign,sum(map(len,local.values())),strong
    rng=Random(SEED+400)
    special=Random(SEED+300)
    stats=defaultdict(Counter)
    teams=Counter()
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
        for limit in ([100,30] if y==2025 else [100]):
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
            teams[limit,y,tid]+=1
            keys=[('年份',str(y)),('合计','全部'),('国籍',country),('T位',pos),('招募档',['<65','65–<75','75–<85','≥85'][band])] if limit==100 else [('年份','2025仅留曾进前30队')]
            for key in keys:
                c=stats[key]
                c['n']+=1
                c['forced']+=not num
                c['intl']+=intl
                c[tier]+=1
    lines=[f'N={n} 种子={SEED} 首年补偿={crit}',f'出生信息共抽{total}次，单次成功{n/total:.3%}，首抽成功{first/n:.3%}，合格年龄逐年判断{checks}次，平均每次判断成功{n/checks:.3%}',
           '年份 | 候选队数 | 新人 | 无本国候选% | 国际% | TOP10% | 11–20% | 21–50% | 51–100%']
    out=[]
    for (kind,key),c in sorted(stats.items()):
        assert sum(c[i] for i in range(4))==c['n'] and c['forced']<=c['intl']
        result=[c['n']]+[round(100*c[k]/c['n'],3) for k in ('forced','intl',0,1,2,3)]
        out.append([kind,key,*result])
        if kind in ('合计','年份'):
            count=(len(data[int(key)]) if key.isdigit() else sum(t[-1]<=30 for t in data[2025]) if kind=='年份' else '—')
            lines.append(' | '.join(map(str,[key,count,*result])))
    assert stats['合计','全部']['n']==n
    if n==100000:
        assert crit==1164 and stats['年份','2016']['n']==15977, '旧样本未复现，请核对输入'
    lines.append('仅为候选队分配。阵容未定、国籍不明及历史缺榜不算签约失败。')
    note="""第四版第14、16、17条候选池试算。每人独立一局，抽到出道年后分配意向队，未模拟签约或退役。
单次出生成功率按出生档及年份重抽次数计算。首抽成功按人数计算。逐年判断按当年仍合格且未出道者计算。14–19岁统一候选，地区下限待补。
F组开局保留原随机顺序，招募暂用首季补偿后的分数。英语常用组暂免抽，多语言及未覆盖组用中等。18岁起加5。未加未核实的预算系数。
当年曾入前100，取周榜唯一主要五人候选。每人用该队该年最常见旗帜，至少三人同国算本国，其余混编按洲内独立类别参与国际路线。洲按人数最多，平手按名称排序。国际路线先抽有队大洲，再等概率抽该洲国家或混编类，之后按招募权重抽档，档内等概率。允许同洲国际队。
实力档暂用当年前100内可见名次中位数，含年内后续信息，仅供历史池试算。早期缺榜会高估强队比例。2025对照仅删除从未进前30的队，固定其余阵容与档位，隔离候选数量变化，未重算截断后名次。
未核实T位置、IGL交接、地区资格和替代者。无本国候选可能源于数据缺失。各百分比的分母为该行新人总数。名单仅供统计核对。"""
    dest=ROOT/'simulation'
    dest.mkdir(exist_ok=True)
    name=f'first_team_{n}.zip'
    with TemporaryDirectory(dir=dest) as d:
        p=Path(d)
        for f,h,records in [('distribution','类别 分组 人数 无本国候选% 国际% TOP10% 11–20% 21–50% 51–100%',out),
              ('pool','年份 队ID 队名 最佳排名 排名中位数 档位 阵容状态 五人旗帜 国家组 大洲 处理',audit),
              ('team_counts','候选上限 年份 队ID 分配次数',([*k,v] for k,v in sorted(teams.items())))]:
            with (p/(f+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
                w=csv.writer(fp); w.writerow(h.split()); w.writerows(records)
        (p/'report.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
        (p/'README.txt').write_text(note,encoding='utf-8-sig')
        with ZipFile(p/name,'w',ZIP_DEFLATED) as z:
            for f in sorted(p.iterdir()):
                if f.name!=name: z.write(f,f.name)
        (p/name).replace(dest/name)
    print('\n'.join(lines))
    print('FIRST TEAM OK | cs_data/simulation/'+name)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--n',type=int,default=100000)
    args=parser.parse_args()
    if args.n<1: parser.error('n must be positive')
    test(args.n)
