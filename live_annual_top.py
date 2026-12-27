import wheel20 as W
"""V15 scoring. 2026 is a three-season estimate with no historical player IDs."""
import csv,json
from collections import Counter,defaultdict
from pathlib import Path
from random import Random
from top_identity_v13 import replaced_id

POINTS={'冠军':95,'亚军':89,'四强':84,'八强':78,'八强前':68,'未入选':0,'未邀请':0,'核心不足落选':0,'入围出局':0}
BANDS=((1,'TOP1'),(2,'TOP2'),(3,'TOP3'),(7,'TOP4-7'),(11,'TOP8-11'),(15,'TOP12-15'),(20,'TOP16-20'))
def mean(rows):
    return sum(POINTS[v] for v in rows.values())/max(1,len(rows))

class AnnualTop:
    def __init__(self,seed):
        self.rng=Random(f'annual-v17/{seed}')
        self.lines=defaultdict(list)
        self.scales={}
        self.stats=defaultdict(Counter)
        with Path(__file__).with_name('top_lines_v17.csv').open(encoding='utf8') as f:
            for r in csv.DictReader(f):
                y=int(r['year'])
                self.scales[y]=tuple(float(r[k]) for k in ('mvp','evp','titles'))
                self.lines[y].append((r['pid'],float(r['score'])))
        for y in range(2016,2027):
            a=self.lines[y]
            assert len(a)==21 and all(a[i][1]>=a[i+1][1] for i in range(20))

    def record(self,num,y,ry,rk,raw,nick,skill,major,mvps,evps,cups,majors,elite,log):
        pid=replaced_id(dict(roster_year=ry,roster_key=rk,replaced_id=raw,replaced_name=nick))
        cuts=[score for p,score in self.lines[y] if not p or p!=pid]
        assert len(cuts)>=20
        if W.modern():
            # Interpolate the increments, then preserve descending cutoffs.
            for rank in range(3,21):
                delta=1+(rank-3)/8 if rank<=11 else 2+(rank-11)/9
                cuts[rank-1]+=delta
            for j in range(18,-1,-1):
                cuts[j]=max(cuts[j],cuts[j+1])
        m,e,t=self.scales[y]
        def weight(tag,other):
            return major[tag]*1.6+other.count('elite')*1.3+other.count('S')
        z=30*min(1,weight('MVP',mvps)/m)+10*min(1,weight('EVP',evps)/e)+10*min(1,cups/t)
        z+=.2*(skill/10)+.1*mean(elite)
        z=z*95/80 if y==2020 else z+.15*mean(majors)
        lines={str(i):cuts[i-1] for i in (1,2,3,7,11,15,20)}
        def result(u):
            return next((b for i,b in BANDS if z+5*u>=cuts[i-1]),'榜外')
        dominant=W.v220() and major['MVP']>=2 and major['win']>=2 and len(mvps)+major['MVP']>=8
        if dominant:z=max(z,cuts[0])
        draw=5*(W.number(f'{y} 年度排名'+('（估算）' if y==2026 else ''),result,[(c-z)/5 for c in cuts]) if any(z<c<z+5 for c in cuts) else 0)
        if W.v220() and not any(z<c<z+5 for c in cuts):
            W.fixed(f'{y} 年度排名',result(0))
        W.show('年度排名',result(draw/5))
        score=z+draw
        audit=f'基础 {z:.2f} + 浮动 {draw:.2f} = {score:.2f}   第3/7/11/20线 '+ ' / '.join(f'{cuts[i-1]:.2f}' for i in (3,7,11,20))
        W.show(audit)
        band=next((b for i,b in BANDS if score>=cuts[i-1]),'榜外')
        # Only the thresholds consumed by recruitment and retirement, no exact rank.
        tier=next((i for i in (5,10,20) if score>=cuts[i-1]),999)
        assert (tier<=20)==(band!='榜外')
        for key in (y,'合计'):
            c=self.stats[key]
            c['n']+=1
            c[band]+=1
            for i in (1,3,20):
                c[i]+=int(score>=cuts[i-1])
                c['exp',i]+=min(1,max(0,(z+5-cuts[i-1])/5))
        if log:
            print(json.dumps(dict(stage='annual_top',career=num,year=y,estimated=y==2026,
                audit=audit,lines=lines,fixed=z,draw=draw,band=band,removed=len(cuts)==20),ensure_ascii=False),file=log)
        return tier,band,z,draw

    def report(self,total,C):
        assert self.stats['合计']['n']==total
        print('年度TOP 年份 在队 TOP20率 TOP3率 TOP1率 入榜/期望 第一/期望')
        for y in [*range(2016,2027),'合计']:
            c=self.stats[y]
            n=c['n']
            assert sum(c[b] for _,b in BANDS)+c['榜外']==n
            print('2026估算' if y==2026 else y,n,*(f'{c[i]/max(n,1):.2%}' for i in (20,3,1)),
                  *(f"{c[i]}/{c['exp',i]:.1f}" for i in (20,1)))
        print('年度联动 招募判定次数',C['TOP招募判定'],'退役保护年',C['TOP退役保护'])
        print('年度TOP结束')
