"""Place next to simulate_first_team.py. Reads local CSV, writes a separate report."""
from pathlib import Path
import csv, argparse, io
from collections import defaultdict, Counter
from functools import lru_cache
from zipfile import ZipFile,ZIP_DEFLATED
from tempfile import TemporaryDirectory
from bisect import bisect_left, bisect_right
from random import Random
from itertools import combinations
import simulate_first_team as base
from simulate_first_team import ROOT, SEED, openings, LANG, COMM, WEIGHT, ISO, pick
def pools():
    original,_,lang,continents=base.pools()
    data={'原版':original,'A周榜':defaultdict(list),'A补充':defaultdict(list)}
    used=set()
    with Path(__file__).with_name('annual_pool.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            y=int(r['year']);names=r['lineup'].split('|')
            assert len(set(names))==len(names)==5
            keys=[(y,'club',r['name'].casefold()),(y,'key',r['key'])]
            for col,group in [('nick',names),('id',set(r['id_hints'].split('|'))-{'?'})]:
                keys.extend((y,col,k) for k in combinations(sorted(group),4))
            assert used.isdisjoint(keys),r
            used.update(keys)
            assert r['continent'] in continents and r['source'] in ('estimate','observed')
            row=(r['key'],r['nation'],r['continent'],bisect_left([10,20,50],float(r['rank_median'])),0)
            data['A补充'][y].append(row)
            if r['source']=='observed':data['A周榜'][y].append(row)
    for table in data.values():
        for y in range(2016,2026):assert len(set(v[1] for v in table[y]))>1
    return data,lang,continents
def test(n):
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
            teams[limit,y,tid]+=1
            keys=[('年份',str(y)),('合计','全部'),('国籍',country),('T位',pos),('招募档',['<65','65–<75','75–<85','≥85'][band])]
            for key in keys:
                c=stats[limit,*key]
                c['n']+=1
                c['forced']+=not num
                c['intl']+=intl
                c[tier]+=1
    lines=[f'N={n} 种子={SEED} 首年补偿={crit}','组 | 年份 | 队数 | 人数 | 无本国队% | 国际% | 前10% | 前20累计% | 21–50% | 51–100%']
    out=[]
    for tag in data:
        assert stats[tag,'合计','全部']['n']==n
        if n==100000 and tag=='原版':
            c=stats[tag,'合计','全部']
            assert [c[j] for j in range(4)]==[6199,21353,67129,5319], '原版未复现，请核对基础输入'
        for (group,kind,key),c in sorted(stats.items()):
            if group!=tag:continue
            assert c['n']==sum(c[j] for j in range(4))
            count=len(data[tag][int(key)]) if kind=='年份' else ''
            result=[tag,key,count,c['n']]+[round(100*x/c['n'],3) for x in (c['forced'],c['intl'],c[0],c[0]+c[1],c[2],c[3])]
            out.append([kind,*result])
            if kind in ('合计','年份'):lines.append(' | '.join(map(str,result)))
    dest=ROOT/'simulation';dest.mkdir(exist_ok=True)
    name=f'plan_a_{n}.zip'
    with TemporaryDirectory(dir=dest) as d:
        p=Path(d)/name
        with ZipFile(p,'w',ZIP_DEFLATED) as z:
            z.writestr('report.txt','\n'.join(lines).encode('utf-8-sig'))
            for file,h,records in [('summary.csv','类别 组 取值 队数 人数 无本国队% 国际% 前10% 前20累计% 21–50% 51–100%',out),('counts.csv','组 年份 队伍键 次数',([*k,v] for k,v in teams.items()))]:
                buf=io.StringIO();w=csv.writer(buf);w.writerow(h.split());w.writerows(records)
                z.writestr(file,buf.getvalue().encode('utf-8-sig'))
        p.replace(dest/name)
    print('\n'.join(lines))
    print('PLAN A OK |',dest/name)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--n',type=int,default=100000)
    a=p.parse_args()
    if a.n<=0:p.error('n must be positive')
    test(a.n)
