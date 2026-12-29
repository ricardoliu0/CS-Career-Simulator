import wheel20 as W
from roles240 import incident
"""Isolated final diagnostic. No career writes. Ratings passed in tenths."""
from collections import Counter,defaultdict
from random import Random
from bisect import bisect_left
import json
from math import comb

def performance(v):
    return 'EDCBAS'[bisect_left((.69,.84,.99,1.14,1.29),v)]

from functools import lru_cache

@lru_cache(maxsize=512)
def performance_table(v,big,modern):
    # One table defines both the exact performance roll and each visible sector.
    shift=max(-.06,min(.06,(big-70)*.002))
    values=[]
    weights=[]
    for (lo,hi),mass in zip(((-65,-36),(-35,-16),(-15,15),(16,35),(36,85)),(.12-shift,.20,.36,.20,.12+shift)):
        for raw in range(lo,hi+1):
            values.append(round(max(.30,min(2.20,1+.004*(v/10-75)+raw/100)),2))
            weights.append(mass/(hi-lo+1))
    grades=list(map(performance,values))
    if modern and v>750:
        # Smooth transition from the original 75 rating to the 90+ consistency bonus.
        t=min(1,(v-750)/150)
        e_target=.01*2**((900-max(900,v))/50)*2**((70-big)/30)
        e_base=sum(w for g,w in zip(grades,weights) if g=='E')
        e_share=(1-t)*e_base+t*min(e_target,e_base)
        factors=dict(D=1-.55*t,C=1-.20*t,B=1+.08*t,A=1+.20*t,S=1+.32*t)
        rest=sum(w*factors[g] for g,w in zip(grades,weights) if g!='E')
        weights=[w*e_share/e_base if g=='E' else w*factors[g]*(1-e_share)/rest for g,w in zip(grades,weights)]
    result=Counter()
    for grade,w in zip(grades,weights):result[grade]+=w
    return tuple(values),tuple(weights),tuple(result.items())

def perf_weights(v,big):
    return Counter(dict(performance_table(v,big,W.v221())[2]))

def score_weights(a,b,goal,p):
    pending={(a,b):1.}
    end=Counter()
    while pending:
        new=Counter()
        for (i,j),mass in pending.items():
            if max(i,j)==goal or i==j==goal-1:end[f'{i}:{j}']+=mass
            else:
                new[i+1,j]+=mass*p
                new[i,j+1]+=mass*(1-p)
        pending=new
    return list(end.items())

from live_major_highlights import Highlights
class Series:
    def __init__(self,seed,ranking):
        self.r=Random(f'major/series/v5/{seed}')
        self.highlights=Highlights(seed)
        self.rank=ranking
        self.c=Counter()
        self.dist=defaultdict(Counter)
        self.examples={}

    def perf(self,v,big,r):
        if W.v221():
            values,weights,_=performance_table(v,big,True)
            return r.choices(values,weights)[0]
        shift=max(-.06,min(.06,(big-70)*.002))
        i=bisect_left((.12-shift,.32-shift,.68-shift,.88-shift),r.random())
        a,b=((-65,-36),(-35,-16),(-15,15),(16,35),(36,85))[i]
        return round(max(.30,min(2.20,1+.004*(v/10-75)+r.randint(a,b)/100)),2)

    def game(self,mr,teams,base,me,x,tac,order,pair,bo=3,index=1,map_name=""):
        r=self.r
        c=self.c
        c[mr]+=1
        mental,big=x[6]/10,x[7]/10
        f=[[0.]*5 for _ in range(2)]
        # Rifle subroles are pooled. Each player gets one independent roll.
        for seats in zip(*order,strict=True):
            label='  vs  '.join(pair[i]['players'][j]['name'] for i,j in enumerate(seats))
            pairs=None
            if W.v211():
                left,right=[perf_weights(teams[i][j],big if i==0 and j==me else 70) for i,j in enumerate(seats)]
                pairs=[(a+'  |  '+b,u*v) for a,u in left.items() for b,v in right.items()]
            values=W.roll(label,lambda r:[self.perf(teams[i][j],big if i==0 and j==me else 70,r) for i,j in enumerate(seats)],lambda a:'  |  '.join(performance(v) if W.v211() else f'{v:.2f}' for v in a),dual=True,segments=pairs,duo=[pair[i]['players'][j]['name'] for i,j in enumerate(seats)])
            for i,j in enumerate(seats):f[i][j]=values[i]
        d=tac[0]-tac[1]
        p=min(.6,.4+.005*abs(d))
        u=W.roll('双方指挥战术',lambda r:r.random(),lambda v:'无影响' if v>=p else pair[0 if v<p*min(.9,max(.1,.5+.01*d)) else 1]['name']+' 占优',dual=False,segments=[(pair[0]['name']+' 占优',p*min(.9,max(.1,.5+.01*d))),(pair[1]['name']+' 占优',p*(1-min(.9,max(.1,.5+.01*d)))),('无影响',1-p)])
        adv=None
        c['expected_igl']+=p
        if u<p:
            adv=0 if u<p*min(.9,max(.1,.5+.01*d)) else 1
            c['igl']+=1
        impairment=0
        notice=''
        if W.v240() and getattr(W,'load_risk',0):
            with W.batch('指挥负荷'):
                cost=W.roll('负荷判定',lambda r:incident(W.load_risk,bo,index,r.random()))
            if cost:
                notice='指挥过载' if cost==.10 else '指挥分心'
                if cost==.10 and adv==0:
                    adv=None
                    notice+=' · 己方战术优势失效'
                impairment=min(max(0,f[0][me]-.30),f[0][me]*cost)
                f[0][me]-=impairment
                W.show('指挥负荷',notice,map_name)
        def prob(loss):
            strength=[]
            for i in range(2):
                delta=sum(v*(f[i][j]-1) for j,v in enumerate(teams[i]))
                if i==0: delta-=teams[0][me]*loss
                power=base[i]+.025*delta
                assert power>0
                strength.append(power*(1+min(.08,tac[i]/1000) if i==adv else 1))
            return strength[0]**2/sum(a*a for a in strength)
        prob1=prob(0)
        a=W.roll('上半场',lambda r:sum(r.random()<prob1 for _ in range(mr)),lambda n:f'{n}:{mr-n}',segments=[(f'{k}:{mr-k}',comb(mr,k)*prob1**k*(1-prob1)**(mr-k)) for k in range(mr+1)])
        b=mr-a
        half=(a,b)
        loss=0
        if mental<70 and big<70 and 2*a<mr:
            c['eligible']+=1
            risk=min(.85,.3+.1*sum(max(0,6-int(v//10)) for v in (mental,big))+.15*(3*a<=mr))
            c['expected_break']+=risk
            if W.test('心态',risk,'失守','稳住'):
                c['break']+=1
                loss=max(0,min(.1-impairment,f[0][me]-.30)) if W.v240() else min(.1,f[0][me]-.30)
        p2=prob(loss)
        goal=mr+1
        ot=0
        while True:
            def half_score(r):
                left,right=a,b
                while max(left,right)<goal and (left,right)!=(goal-1,goal-1):
                    if r.random()<p2:left+=1
                    else:right+=1
                return left,right
            a,b=W.roll(f'加时 {ot}' if ot else '下半场',half_score,lambda t:f'{t[0]}:{t[1]}',segments=score_weights(a,b,goal,p2))
            if max(a,b)==goal:break
            ot+=1
            goal+=3
        assert max(a,b)==mr+1+3*ot and min(a,b)<=goal-2 and (not ot or min(a,b)>=goal-4)
        c['ot']+=int(ot>0)
        c['maps']+=1
        c['mapwin']+=int(a>b)
        start=f[0][me]
        f[0][me]=start-loss*(a+b-mr)/(a+b)
        return dict(half=half,score=(a,b),ot=ot,adv=adv,hero_first=start,
                    hero_second=round(start-loss,2),performance=f,**({"load_event":notice} if notice else {}))

    def play(self,num,y,e,pair,plan,active,power,me,x,log):
        key=y,pair[1]['key']
        base=(power,self.rank.refs[key])
        teams=(active,self.rank.final_values[key])
        tac=(x[5]/10 if pair[0]['players'][me]['IGL'] else 75,75)
        mr=15 if y<=2023 else 12
        bo=len(plan['maps'])
        need=bo//2+1
        wins=[0,0]
        order=[sorted(range(5),key=lambda j:t['players'][j]['T']!='主狙') for t in pair]
        history=[]
        for name in plan['maps']:
            W.show(e,name,'系列比分',*wins)
            g=self.game(mr,teams,base,me,x,tac,order,pair,bo,len(history)+1,name)
            g['map']=name
            history.append(g)
            a,b=g['score']
            wins[int(a<b)]+=1
            if hasattr(W,'news'):W.news('地图结果',name,f'{a}:{b}',f'系列赛 {wins[0]}:{wins[1]}')
            if max(wins)==need:break
        assert max(wins)==need and sum(wins)==len(history)
        if hasattr(W,'news'):W.news('决赛结果',e,pair[0]['name'],*wins,pair[1]['name'],'冠军' if wins[0]==need else '亚军')
        W.show('最终比分',*wins,'冠军' if wins[0]==need else '亚军')
        win=int(wins[0]==need)
        self.c['series']+=1
        self.c['win']+=win
        self.c['unused']+=bo-len(history)
        self.c['full']+=int(bo==len(history))
        gap=base[0]-base[1]
        band=('<-4','-4~-2','-2~0','0~2','2~4','4+')[sum(gap>=v for v in (-4,-2,0,2,4))]
        for label in (f'BO{bo}',band):
            row=self.dist[label]
            row['n']+=1
            row['win']+=win
            row[len(history)]+=1
        if bo not in self.examples:
            self.examples[bo]=f"{num} {e} {pair[0]['name']} {wins[0]}-{wins[1]} {pair[1]['name']} "+' '.join(
                f"{g['map']} {g['score'][0]}:{g['score'][1]}" for g in history)
        if log:
            print(json.dumps(dict(stage='major_series',career=num,event=e,wins=wins,
                 teams=[t['key'] for t in pair],maps=history),ensure_ascii=False),file=log)
        self.highlights.record(num,e,pair,teams,wins,history,mr,log)
        return wins,history

    def report(self,total,slots):
        c=self.c
        assert c['series']==total and c['maps']+c['unused']==slots and c[12]+c[15]==c['maps']
        assert sum(self.dist[k]['n'] for k in ('BO3','BO5'))==total
        print('Major逐图',f"决赛={total} 冠军={c['win']} 亚军={total-c['win']} 夺冠率={c['win']/max(total,1):.2%}")
        print(f"已打={c['maps']} 未打={c['unused']} MR15={c[15]} MR12={c[12]} 加时图={c['ot']} 单图胜={c['mapwin']} 打满={c['full']}")
        print(f"战术影响={c['igl']} 期望={c['expected_igl']:.1f} 心态判定={c['eligible']} 失守={c['break']} 期望={c['expected_break']:.1f}")
        print('分组 决赛 冠军 夺冠率 2图 3图 4图 5图')
        for k in ('BO3','BO5','<-4','-4~-2','-2~0','0~2','2~4','4+'):
            t=self.dist[k]
            print(k,t['n'],t['win'],f"{t['win']/max(1,t['n']):.2%}",*[t[j] for j in range(2,6)])
        for line in self.examples.values():print(line)
        print('Major逐图结束')
        self.highlights.report(total)
