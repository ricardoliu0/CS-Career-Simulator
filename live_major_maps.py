import wheel20 as W
"""Pre-series plan only. No score or winner RNG."""
import sqlite3,json
from pathlib import Path
from random import Random
from collections import Counter,defaultdict

class Maps:
    def __init__(self,seed):
        self.rng=Random(f'major/maps/v4/{seed}')
        db=sqlite3.connect(Path(__file__).with_name('major_maps_v4.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
        self.pool={e:(bo,m.split('|')) for e,bo,m in db.execute('select event,bo,maps from pools')}
        self.history=defaultdict(Counter)
        for e,k,m in db.execute('select event,team,map from bans'):
            self.history[e,k][m]+=1
        db.close()
        self.c=Counter()
        self.examples={}

    def plan(self,num,e,pair,log):
        if not pair:return
        bo,pool=self.pool[e]
        left=pool.copy()
        first=W.choose('先禁图',range(2),display=lambda i:pair[i]['name'])
        order=[first,1-first]
        bans=[]
        for i in order:
            key=pair[i]['key']
            hist=self.history[e,key]
            weights=[hist[m] for m in left]
            if sum(weights)>=2:
                m=W.choose(pair[i]['name']+' 禁图',left,weights)
                self.c['历史']+=1
            else:
                m=W.choose(pair[i]['name']+' 禁图',left)
                self.c['均匀']+=1
            bans.append((key,m))
            left.remove(m)
        maps=[]
        for j in range(bo):maps.append(W.choose(f'BO{bo} 第 {j+1} 图',[m for m in left if m not in maps]))
        unused=[m for m in left if m not in maps]
        sides=[pair[order[1-j%2]]['key'] for j in range(bo-1)]
        sides.append(W.choose('决胜图选边权',pair,display=lambda t:t['name'])['key'])
        assert len(set(pool))==7 and len(maps)==bo and len(set(maps+[b[1] for b in bans]+unused))==7
        self.c[bo]+=1
        self.c['图位']+=bo
        self.examples.setdefault(bo,f"{e} BO{bo} "+' / '.join(pair[i]['name']+'禁'+m for i,(_,m) in zip(order,bans))+' → '+' '.join(maps))
        row=dict(career=num,event=e,stage='map_plan',bans=bans,maps=maps,unused=unused,side_choice=sides)
        if log: print(json.dumps(row,ensure_ascii=False),file=log)
        return row

    def report(self,n):
        c=self.c
        assert c[3]+c[5]==n and c['历史']+c['均匀']==2*n and c['图位']==3*c[3]+5*c[5]
        print('Major地图计划',f"配对={n} BO3={c[3]} BO5={c[5]} 计划图位={c['图位']} 历史首Ban={c['历史']} 均匀首Ban={c['均匀']}")
        for example in self.examples.values(): print(example)
        print('Major地图结束')
