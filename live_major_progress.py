import wheel20 as W
"""Major progression diagnostic: one draw per qualified entry, isolated final series."""
import csv,json,sqlite3
from collections import Counter,defaultdict
from pathlib import Path
from random import Random
from bisect import bisect_left
from live_major_qualification import Major as Qualifier

BASE=Path(__file__).resolve().parent
OUT=('S1出局','S2出局','S3出局','八强止步','四强止步','决赛')
from live_major_final import Finals
from live_major_maps import Maps
from live_major_series import Series
from live_major_awards import Awards
class Major(Qualifier):
    def __init__(self,root,seed,ranking):
        super().__init__(root,seed)
        self.awards=Awards(seed)
        self.link=Counter()
        self.maps=Maps(seed)
        self.series=Series(seed,ranking)
        self.finals=Finals(root,seed,ranking)
        self.results_rng=Random(seed+712)
        self.results=defaultdict(Counter)
        with (BASE/'major_rates_v2.csv').open(encoding='utf-8-sig') as f:
            self.rates=[(r['band'],[float(r[c]) for c in ('three','two','one','quarter','semi')]) for r in csv.DictReader(f)]
        assert len(self.rates)==7
        db=sqlite3.connect((BASE/'major_v1.sqlite').as_uri()+'?mode=ro',uri=True)
        self.last=dict(db.execute('select id,max(stage) from stages group by id'))
        self.adv={(e,j):a for e,j,a in db.execute('select id,stage,advance from stages where stage>0')}
        db.close()

    def weights(self,e,entry,rate):
        last=self.last[e]
        assert 1<=entry<=last<=3
        remaining=1.
        weights=[0.]*6
        for j in range(entry,last+1):
            p=rate[2-last+j]
            scale=.95 if e.startswith('2017_') or e=='2018_Boston' else 1.05 if e.startswith('2026_') and j==3 else 1.
            p=.5+(p-.5)*scale
            if self.adv[e,j]==9:
                p=9*p/(9*p+7*(1-p))
            weights[j-1]=remaining*(1-p)
            remaining*=p
        weights[3]=remaining*(1-rate[3])
        weights[4]=remaining*rate[3]*(1-rate[4])
        weights[5]=remaining*rate[3]*rate[4]
        assert min(weights)>=0 and abs(sum(weights)-1)<1e-10
        return weights

    def season(self,num,y,k,world,local,ids,core,age,settings,log,area,me,aw,ig,pos,ct,roster_year,roster_key,active,power,x):
        entries=super().season(num,y,k,world,local,ids,core,age,settings,log,area)
        yearly=Counter()
        major_rows={}
        for e,entry in entries:
            if not entry:
                major_rows[e]='未入选'
                continue
            i=bisect_left((3,5,10,20,30,50),world if world is not None else 101)
            band,rate=self.rates[i]
            remaining=self.last[e]-entry+1
            weights=self.weights(e,entry,rate)
            outcome=W.choose(e+' 晋级',range(6),weights,lambda i:OUT[i])
            if outcome==5:
                pair=self.finals.select(num,y,e,k,world,ids,me,aw,ig,pos,ct,log,roster_year,roster_key)
                for side in pair:
                    W.show(side['name'],side['band'],*[p['name']+' / '+p['T']+(' / 指挥' if p['IGL'] else '') for p in side['players']])
                W.show(W.state['id'],'CT 位',ct)
                plan=self.maps.plan(num,e,pair,log)
                if not plan:raise ValueError((num,e,'地图计划为空',pair))
                wins,hist=self.series.play(num,y,e,pair,plan,active,power,me,x,log)
                other=self.series.rank.final_values[y,pair[1]['key']]
                title=wins[0]>wins[1]
                yearly['win' if title else 'final']+=1
                award=self.awards.draw(num,e,4 if title else 3,weights,active,me,other,hist,log)
            elif outcome>=3:
                yearly['semi' if outcome==4 else 'quarter']+=1
                award=self.awards.draw(num,e,outcome-2,weights,active,me,None,None,log)
            major_rows[e]=('冠军' if title else '亚军') if outcome==5 else ('四强' if outcome==4 else '八强' if outcome==3 else '八强前')
            if outcome>=3:yearly[award]+=1
            elif outcome==0:yearly['S1']+=1
            for group in ('合计',band,f'剩{remaining}阶段',e):
                row=self.results[group]
                row[outcome]+=1
                row['expected']+=weights[5]
            if log:
                print(json.dumps(dict(career=num,year=y,key=k,event=e,stage='major_progress',
                    entry=entry,rank=world,outcome=OUT[outcome],weights=dict(zip(OUT,weights))),ensure_ascii=False),file=log)
        best=next((tag for tag in ('win','final','semi','quarter') if yearly[tag]),
                  'early' if yearly['S1']>=2 else '')
        c=self.link
        c['在队年']+=1
        c[best or 'neutral']+=1
        c['双冠年']+=int(yearly['win']==2)
        c['冠军']+=yearly['win']
        c['MVP']+=yearly['MVP']
        c['EVP']+=yearly['EVP']
        c['独立MVP年']+=int(yearly['MVP']>0 and not yearly['win'])
        if log:
            print(json.dumps(dict(stage='major_year',career=num,year=y,best=best,counts=yearly)),file=log)
        return best,yearly,major_rows

    def report(self):
        super().report()
        for e in self.last:
            assert sum(self.results[e][j] for j in range(6))==sum(self.count[e][j] for j in (1,2,3))
        print('Major晋级 分组 参赛 S1出局 S2出局 S3出局 八强止步 四强止步 决赛 八强率 决赛率 期望决赛数')
        for label in ['合计',*[b for b,_ in self.rates],'剩3阶段','剩2阶段','剩1阶段','2026_Singapore']:
            row=self.results[label]
            vals=[row[j] for j in range(6)]
            n=sum(vals)
            print(label,n,*vals,f'{sum(vals[3:])/max(n,1):.2%}',f'{vals[5]/max(n,1):.2%}',round(row['expected'],2))
        print('Major晋级结束')
        self.finals.report(self.results['合计'][5])
        self.maps.report(self.finals.stats['配对'])
        self.series.report(self.finals.stats['配对'],self.maps.c['图位'])
        self.awards.report(self.results['合计'],self.series.c['win'])

        c=self.link
        assert c['冠军']==self.series.c['win']==c['win']+c['双冠年']
        for tag in ('MVP','EVP'):assert c[tag]==self.awards.rows[0][tag]
        assert c['在队年']==sum(c[k] for k in ('win','final','semi','quarter','early','neutral'))
        print('Major联动',*(f'{k}={c[k]}' for k in ('在队年','冠军','MVP','EVP','双冠年','独立MVP年')))
        print('年度最佳 冠军 亚军 四强 八强 两次S1出局 其他',*(c[k] for k in ('win','final','semi','quarter','early','neutral')))
