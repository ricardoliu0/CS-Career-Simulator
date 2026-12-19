"""Fourth draft pilot, before regional restrictions and roster matching."""
import csv
from pathlib import Path
from random import Random
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent/'cs_data'
N = 100000
SEED = 20261219
T = {'突破':(70,10,20),'自由':(55,10,35),'补枪':(60,15,25),'道具':(35,40,25)}
CT = {'大区主防':(50,20,30),'大区协防':(45,25,30),'小区主防':(60,15,25),'小区协防':(50,20,30)}
PERIODS = ('1995–1999','2000–2005','2006–2010')
GRADES = 'EDCBAS'
YEAR_PCT = (15.98,13.20,12.05,11.70,11.43,10.58,8.53,6.32,5.30,4.92)

def main():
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
    counts=defaultdict(Counter)
    for g in ('初始能力','天赋上限'):
        counts[g].update(dict.fromkeys('SABCDE',0))
    for r in rows:
        counts['国籍或地区'][r['country_or_region']]+=0
    draws=rerolls=total=cap_sum=0
    def skill():
        # Integer tenths. E 40–49.9, S 90–95.
        i=rng.choices(range(6),cum_weights=(10,95,395,785,985,1000))[0]
        return 400+100*i+rng.randrange(51 if i==5 else 100)
    for _ in range(N):
        c=rng.choices(list(continents),list(continents.values()))[0]
        country=rng.choices(*zip(*countries[c]))[0]
        while True:
            draws+=1
            b=rng.choices(range(3),(25,55,20))[0]
            birth=rng.randint(*((1997,1999),(2000,2005),(2006,2010))[b])
            for age,p in enumerate((2,9,24,34,24,7),14):
                year=birth+age
                if 2016<=year<=2025 and rng.randrange(100)<p:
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
            rerolls+=1
        i=rng.choices(range(5),(5,10,40,30,15))[0]
        edges=(0,.2,.4,.65,.85,1)
        u=rng.uniform(edges[i],edges[i+1])
        cap=int(start+(1000-start)*u+.5)
        assert 500<=start<=cap<=1000 and 14<=year-birth<=19
        total+=start; cap_sum+=cap
        for k,v in [('大洲',c),('国籍或地区',country),('成功出生档',PERIODS[b]),
                    ('出道年',year),('出道年龄',age),('T位置',t),('CT位置',ct),
                    ('初始能力',GRADES[start//100-4]),('天赋上限',GRADES[min(cap//100-4,5)])]:
            counts[k][v]+=1
    dest=ROOT/'simulation'
    dest.mkdir(exist_ok=True)
    with (dest/'debut_100k.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['类别','取值','人数','占比(%)','出道年理论占比(%)'])
        for k,dist in counts.items():
            assert sum(dist.values())==N
            for v,n in sorted(dist.items()):
                w.writerow([k,v,n,n*100/N,YEAR_PCT[v-2016] if k=='出道年' else ''])
            if k!='国籍或地区':
                print(k,' '.join(f'{v} {n/N:.2%}' for v,n in sorted(dist.items())))
    diff=max(abs(counts['出道年'][y]*100/N-p) for y,p in enumerate(YEAR_PCT,2016))
    print(f'每人平均抽出生信息 {draws/N:.3f} 次，单次成功 {N/draws:.2%}，逐年与理论最大差 {diff:.3f} 个百分点')
    print(f'出道综合均值 {total/(10*N):.2f}，天赋均值 {cap_sum/(10*N):.2f}，综合E重抽 {rerolls} 次')
    print(f'DEBUT OK | {N} 人，种子 {SEED}，已保存 cs_data/simulation/debut_100k.csv')
    print('14–19 岁统一试算，不含地区限制、首队席位和职业成长。')

if __name__=='__main__':
    main()
