import wheel20 as W
"""Non-Major results only. Separate RNGs keep transfer/growth streams isolated."""
import csv
import json
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
from random import Random

BANDS=(10,20,30,50,100)
ENTER=(.90,.70,.45,.25,.10,0)
WIN=(.105,.03,.005,.0015,.0003,0)
# §30, one categorical draw, split finals 47:53
PLACEMENTS=((36,29,22,13),(57,25,13,5),(76,17,5.5,1.5),
            (76,17,5.5,1.5),(90,8,1.7,.3))
LABELS=('八强前','八强','四强','亚军','冠军')
DISPLAY=('未进淘汰赛',*LABELS[1:])
AREAS={'EU':('欧洲',),'NA':('北美洲',),'Americas':('北美洲','南美洲')}
BASE=Path(__file__).resolve().parent

from math import exp,comb
from statistics import mean
from bisect import bisect_right
from functools import lru_cache

def multiplier(power, opponents):
    # Project proportional weights onto bounds while preserving mean 1.
    values=[power,*opponents]
    center=mean(values)
    weights=[exp(.35*(v-center)) for v in values]
    low,high=.25,.40/(ENTER[0]*WIN[0])
    left,right=0,high/min(weights)
    for _ in range(45):
        mid=(left+right)/2
        if sum(min(high,max(low,w*mid)) for w in weights)<len(values):
            left=mid
        else:
            right=mid
    return min(high,max(low,weights[0]*mid))

# Fourth draft §§38,40. All skills are in tenths. Index 0 denotes pre-QF.
EVP=((),(22,10,4,1,0),(53,31,14,5,2),(72,54,32,14,6),(80,68,46,23,10))

@lru_cache(maxsize=50000)
def shares(place,skill,first,end,gap):
    champion=(45,32,13,7,3) if gap<20 else (75,13,7,3,2) if gap>=80 else (65,18,9,5,3)
    m=mean(champion[first:end]) if place==4 else 0
    grade=( -10,-5,0,4,8 )[bisect_right([600,700,800,900],skill)]
    # Before quarterfinals is modal for all four §30 baseline rows.
    boost=min(10,5*place)
    v=mean(min(95,max(0,EVP[place][j]+grade+boost*(1 if j<2 else .5))) for j in range(first,end))
    return m/100,v/100

class Honors:
    def __init__(self,seed):
        self.back=Random(seed+605)
        self.draw=Random(seed+606)
        self.flags={}
        self.mvp_status={}
        self.count=defaultdict(Counter)
        self.hist=Counter()

    def regular(self,y,name,won,entry,prob,i,scores,me,out):
        if not entry or not any(self.flags[y,name]):return
        if won:
            place=4
        else:
            # P(entered | no title). Joint runner-up mass equals title mass.
            def placement(r):
                if r.random()>=(entry-prob)/(1-prob):return -1
                if r.random()<prob/(entry-prob):return 3
                return r.choices((0,1,2),PLACEMENTS[i][:3])[0]
            place=W.roll(name+' · 参赛与名次',placement,lambda v:LABELS[v] if v>=0 else '未参赛')
            if place<0:return
        self.pick(y,name,'S',place,scores,me,out)

    def no_mvp(self,y,name):
        label='本届未设 MVP' if self.mvp_status[y,name]=='no' else 'MVP 待核实，本局不计'
        W.fixed(name+' · MVP',label)

    def pick(self,y,name,kind,place,scores,me,out):
        has_m,has_e=self.flags[y,name]
        if W.v220() and place==4 and not has_m:self.no_mvp(y,name)
        if not (has_m or has_e):return
        c=self.count[kind]
        c['参赛']+=1
        if not place:return
        c['八强及以上']+=1
        skill=scores[me]
        order=sorted(scores,reverse=True)
        first=order.index(skill)
        end=first+order.count(skill)
        m,v=shares(place,skill,first,end,order[0]-order[1])
        if not has_m:m=0
        if not has_e:v=0
        # No ten-player final roster: no runner-up MVP.
        u=W.number(name+' 荣誉',lambda u:'MVP' if u<m else 'EVP' if u<m+(1-m)*v else '无奖',(m,m+(1-m)*v)) if m or v else 0
        award='MVP' if u<m else 'EVP' if u<m+(1-m)*v else None
        c['期望M']+=m
        c['期望E']+=(1-m)*v
        if award:
            assert name not in out
            out[name]=(kind,award,LABELS[place])
            c[award]+=1
            if award=='MVP' and first:c['非队内第一MVP']+=1
            if award=='EVP' and place<4:c['非冠军EVP']+=1

    def finish(self,out):
        m=[k for k,a,_ in out.values() if a=='MVP']
        e=[k for k,a,_ in out.values() if a=='EVP']
        self.hist[min(len(m),5)]+=1
        self.hist['EVP年']+=bool(e)
        self.hist['有奖年']+=bool(out)
        return m,e

    def report(self,years):
        assert sum(self.hist[i] for i in range(6))==years
        for kind,title in [('S','普通'),('elite','超精')]:
            c=self.count[kind]
            assert c['MVP']+c['EVP']<=c['八强及以上']<=c['参赛']
            print(title+'荣誉',*(f'{k}={round(c[k],2)}' for k in
                ('参赛','八强及以上','MVP','期望M','EVP','期望E','非队内第一MVP','非冠军EVP')))
        print('赛季MVP 0/1/2/3/4/5+',*(self.hist[i] for i in range(6)),
              'EVP年',self.hist['EVP年'],'有奖年',self.hist['有奖年'])

bounds=(3,5,10,20,30,50)
names=['1-3','4-5','6-10','11-20','21-30','31-50','51+']
regular=[(78,55,34,19),(67,41,22,11),(55,28,13,5.5),(32,14,5,2.2),(19,6,1.8,.8),(11,2.5,.7,.25),(5,1,.2,.06)]
elite=[(76,55,33,19),(55,38,20,10),(38,25,11,5),(18.5,10.5,3.5,1)]
def band(r):return bisect_left(bounds,r)
def adjust(row,d):
    # Bounded, mean-neutral within the historical rank group.
    return [x*(1+d*(1-x/100)) for x in row]
def superrow(i,size):
    row=elite[bisect_left((3,5,8),i)]
    if size==16:return row
    assert size==12
    return [x+(100-x)*4*t/(1200-target+4*t) for x,t,target in zip(row,elite[-1],(600,400,200,100))]
for size in (12,16):
    assert all(abs(sum(superrow(i,size)[j]/100 for i in range(1,size+1))-v)<1e-7 for j,v in enumerate((6,4,2,1)))
def field(game,y,key,r,p,zone,rule,name,keep):
    d,g,eu,am,ap,t,b,m,n=rule
    teams=[(a,-v,str(k),game.zone.get((y,k))) for k,a,v in game.rows[y] if k!=key and a<=100]
    if r<=100:teams.append((r,-p,str(key),zone))
    teams.sort()
    selected=teams[:d+g]
    for z,count in zip(('欧洲','美洲','亚太'),(eu,am,ap)):
        selected.extend([v for v in teams[d+g:] if v[3]==z][:count])
    selected.extend([v for v in teams if v not in selected][:n-len(selected)])
    assert len(selected)==n
    def hero(v):return v[2]==str(key)
    if not any(map(hero,selected)):return '未邀请',None
    if keep<1 and not W.test(name+' 保留资格',keep):return '核心不足落选',None
    direct=selected[:d]
    if t:
        assert (t,b)==(16,8)
        # Pair opposite seeds. Each pair contributes exactly one qualifier.
        pool=sorted(selected[d:])
        idx=next((i for i,v in enumerate(pool) if hero(v)),None)
        if idx is not None and not W.test(name+' 入围',(.75,.60,.40,.25)[idx//4],'晋级','出局'):
            return '入围出局',None
        with W.batch('入围赛其他队伍'):
            flags=W.roll('入围结果',lambda rng:[rng.random()<(.75 if i<4 else .60) for i in range(8)])
        for i,flag in enumerate(flags):
            pair=(pool[i],pool[-1-i])
            direct.append(next(filter(hero,pair),pair[0 if flag else 1]))
    else:direct=selected
    assert len(direct)==m
    if not any(map(hero,direct)):return '入围出局',None
    pos=next(i for i,v in enumerate(sorted(direct),1) if hero(v))
    return '正赛',superrow(pos,m)

def ordinary_row(game,y,rank,power):
    i=band(rank)
    group=[v for _,r,v in game.rows[y] if r<=100 and band(r)==i]
    center=mean(group) if group else game.avg[y]
    amp=max([5]+[abs(v-center) for v in group])
    return adjust(regular[i],.35*max(-1,min(1,(power-center)/amp)))

class NonMajor:
    def __init__(self,seed,groups,region):
        self.honors=Honors(seed)
        self.normal=Random(seed+601)
        self.invite=Random(seed+602)
        self.result=Random(seed+603)
        self.play=Random(seed+604)
        self.region=region
        self.calendar=defaultdict(list)
        self.totals=defaultdict(Counter)
        self.hist=defaultdict(Counter)
        self.super=Counter()
        self.rows={}
        self.avg={}
        self.zone={}
        self.top={}
        with (BASE/'invites_v4.csv').open(encoding='utf-8-sig') as f:
            slots={r['date']:r for r in csv.DictReader(f)}
        with (BASE/'calendar_v4.csv').open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                y=int(r['season'])
                self.honors.mvp_status[y,r['event']]=r['mvp']
                self.honors.flags[y,r['event']]=(r['mvp']=='yes' or (W.v221() and r['mvp']=='review'),r['evp']=='yes' or (W.v222() and r['evp']=='review'))
                rule=None
                if r['mode']=='separate':
                    e=slots.pop(r['start_date'])
                    assert e['event']==r['event']
                    rule=tuple(int(e[k]) for k in 'direct global_extra eu americas apac playin advance main field'.split())
                    d,g,u,a,p,t,b,m,n=rule
                    assert d+g+u+a+p==n==int(r['field_size']) and n-t+b==m
                    assert (not t and not b) or (t==n-d and 0<b<t)
                self.calendar[y].append((r['event'],r['region_hint'],rule))
        assert not slots
        for y in self.calendar:
            self.rows[y]=sorted(groups[y,'world'],key=lambda r:(r[1],str(r[0])))
            self.top[y]={k:v for k,r,v in self.rows[y] if r<=10}
            self.avg[y]=mean(self.top[y].values())
            for z in ('欧洲','美洲','亚太','非洲'):
                for k,_,_ in groups.get((y,z),[]):self.zone[y,k]=z

    @lru_cache(maxsize=8192)
    def pool(self,y,k):
        return [(r,self.zone.get((y,j))) for j,r,_ in self.rows[y] if j!=k and r<=100]

    def route(self,y,k,rank,zone,rule):
        if rank>100:return None
        d,g,u,a,p,t,*_=rule
        if rank<=d:return '直邀'
        if rank<=d+g:return '入围' if t else '补邀'
        quota={'欧洲':u,'美洲':a,'亚太':p}.get(zone,0)
        if not quota:return None
        # V5.1 ranks are fractional. Remove the historical team before counting
        # non-invited regional rivals. Treat global cutoffs as rank thresholds.
        ahead=sum(d+g<r<rank and z==zone for r,z in self.pool(y,k))
        if ahead<quota:return '赛区入围' if t else '赛区补邀'
        return None

    def regular207(self,y,pool,n,wins,q,i,scores,me,awards):
        if W.v211() and 0<wins<len(pool):
            remaining=list(pool)
            drawn=[]
            for j in range(wins):
                event=W.choose(f'{y} 普通赛 · 夺冠赛事 {j+1}/{wins}',remaining)
                drawn.append(event)
                remaining.remove(event)
            champions=drawn if W.v214() else [e for e in pool if e not in remaining]
        else:
            champions=W.roll(f'{y} 普通赛 · 夺冠赛事',
                lambda r:sorted(r.sample(pool,wins),key=pool.index),'、'.join) if 0<wins<len(pool) else pool[:wins]
        if wins==len(pool):W.show('夺冠赛事','、'.join(champions))
        places=dict.fromkeys(champions,4)
        if n>wins:
            rest=[e for e in pool if e not in places]
            with W.batch(f'{y} 普通赛 · 其余参赛'):
                def others(r):
                    names=sorted(r.sample(rest,n-wins),key=pool.index)
                    if W.state['version']>=228:
                        a,b,c,d=self.regular_row
                        return dict(zip(names,r.choices(range(4),[100-a,a-b,b-c,c-d],k=len(names))))
                    return {e:3 if r.random()<q/(1-q) else r.choices(range(3),PLACEMENTS[i][:3])[0] for e in names}
                places.update(W.roll('其余参赛',others))
        W.show('普通赛参赛名单','、'.join(e for e in pool if e in places))
        skill=scores[me]
        order=sorted(scores,reverse=True)
        first=order.index(skill)
        end=first+order.count(skill)
        choices=[]
        c=self.honors.count['S']
        for name,place in places.items():
            has_m,has_e=self.honors.flags[y,name]
            if W.v220() and place==4 and not has_m:self.honors.no_mvp(y,name)
            if not (has_m or has_e):continue
            c['参赛']+=1
            if not place:continue
            c['八强及以上']+=1
            m,v=shares(place,skill,first,end,order[0]-order[1])
            if not has_m:m=0
            if not has_e:v=0
            c['期望M']+=m
            c['期望E']+=(1-m)*v
            if m and W.test(name+' · MVP',m,'MVP','未获 MVP'):
                awards[name]=('S','MVP',LABELS[place])
                c['MVP']+=1
                if first:c['非队内第一MVP']+=1
            elif v:choices.append((name,v))
        # One seed samples the count and its event assignment jointly.
        # Each eligible event retains its original conditional probability.
        W.show('普通赛 · 非 MVP 场次',n-len(awards),'其中有 EVP 资格',len(choices))
        if choices:
            dist=[1.]
            for _,prob in choices:
                dist=[a*(1-prob)+b*prob for a,b in zip(dist+[0],[0]+dist)]
            selected=W.roll(f'{y} 普通赛 · EVP 数量',
                lambda r:[e for e,v in choices if r.random()<v],len,segments=list(enumerate(dist)))
            for name in selected:
                awards[name]=('S','EVP',LABELS[places[name]])
                c['EVP']+=1
                if places[name]<4:c['非冠军EVP']+=1
        else:
            if n and hasattr(W,'news'):W.news('无普通EVP')
            W.show('普通赛 · EVP 数量 0')
        assert len(places)==n and sum(v==4 for v in places.values())==wins
        return {e:DISPLAY[v] for e,v in places.items()}

    def annual_regular(self,y,pool,entry,prob,i,scores,me,awards):
        def count(label,n,p):
            if not n or p<=0:return 0
            if p>=1:return n
            weights=[comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
            W.show(label,'  '.join(f'{k}次 {v:.2%}' for k,v in enumerate(weights) if v>=.00005))
            return W.choose(f'{y} 普通赛 · {label}',range(n+1),weights)
        n=count('参赛数',len(pool),entry)
        W.show('普通赛参赛',n,'/',len(pool))
        if not n:return {}
        q=prob/entry
        assert 0<=q<=.5
        wins=count('冠军数',n,q)
        if W.v207():return self.regular207(y,pool,n,wins,q,i,scores,me,awards)
        def sample(r,choices,k):
            return sorted(r.sample(choices,k),key=pool.index)
        with W.batch(f'{y} 普通赛 · 参赛及荣誉'):
            if wins==len(pool):champions=pool[:]
            elif wins:champions=W.roll(f'{y} 普通赛 · 夺冠赛事',lambda r:sample(r,pool,wins),'、'.join)
            else:champions=[]
            places={name:4 for name in champions}
            rest=[e for e in pool if e not in places]
            if n>wins:
                # Conditional on participation without a win, runner-up has mass q/(1-q).
                def others(r):
                    names=sample(r,rest,n-wins)
                    return [(e,3 if r.random()<q/(1-q) else r.choices(range(3),PLACEMENTS[i][:3])[0]) for e in names]
                places.update(W.roll(f'{y} 普通赛 · 其余参赛及名次',others,
                    lambda rows:'\n'.join(e+' · '+DISPLAY[v] for e,v in rows)))
            assert len(places)==n and sum(v==4 for v in places.values())==wins
            for name,place in places.items():
                self.honors.pick(y,name,'S',place,scores,me,awards)
        if W.modern():
            W.show('普通赛参赛名单','、'.join(e for e in pool if e in places))
            summary=['冠军 '+('、'.join(champions) or '无')]
            for prize in ('MVP','EVP'):
                names=[e for e in pool if e in awards and awards[e][1]==prize]
                summary.append(prize+' '+('、'.join(names) or '无'))
            W.show('普通赛荣誉',' | '.join(summary))
        return {e:DISPLAY[v] for e,v in places.items()}

    def season(self,num,y,rank,area,core,log,k,power,scores,me):
        i=bisect_left(BANDS,rank)
        keep=.30 if core<3 else 1.
        diff=power-self.avg[y]
        factor=multiplier(power,[v for j,v in self.top[y].items() if j!=k]) if not i else 1.
        prob=min(.40,ENTER[i]*WIN[i]*factor)*keep
        if W.state['version']>=228:
            self.regular_row=ordinary_row(self,y,rank,power)
            prob=ENTER[i]*keep*self.regular_row[3]/100
        stats=self.totals[i]
        stats['years']+=1
        award_rows={}
        ordinary=[]
        elite={}
        paths={}
        c=self.super
        merged=W.state.get('version',20)>=203
        results={}
        if merged:
            pool=[e for e,h,r in self.calendar[y] if not r and (h=='review' or area in AREAS[h])]
            results=self.annual_regular(y,pool,ENTER[i]*keep,prob,i,scores,me,award_rows)
            ordinary=[e for e in (results if W.v214() else pool) if results.get(e)=='冠军']
            stats['stations']+=len(pool)
            stats['expected']+=len(pool)*prob
        for name,hint,rule in self.calendar[y]:
            if merged and not rule:continue
            if not rule:
                if hint!='review' and area not in AREAS[hint]:continue
                stats['stations']+=1
                stats['expected']+=prob
                entry=ENTER[i]*keep
                # Old saves may already contain a title spin, even if unconfirmed.
                prior=W.history[W.cursor] if W.cursor<len(W.history) else W.state.get('pending')
                if prob and prior and prior['label']==f'{name} 冠军  {prob:.2%}':
                    won=W.test(name+' 冠军',prob,'夺冠','未夺冠')
                    if won:ordinary.append(name)
                    self.honors.regular(y,name,won,entry,prob,i,scores,me,award_rows)
                    continue
                if not W.test(name+' · 参赛资格',entry,'参赛','未参赛'):
                    continue
                # Both finalists had unconditional probability prob each.
                early_weights=PLACEMENTS[i][:3]
                remaining=entry-2*prob
                assert remaining>=0 and entry>0
                weights=[remaining*w/sum(early_weights) for w in early_weights]+[prob,prob]
                place=W.choose(name+' · 最终名次',range(5),weights,LABELS.__getitem__)
                if place==4:ordinary.append(name)
                self.honors.pick(y,name,'S',place,scores,me,award_rows)
                continue
            c['机会']+=1
            if W.state['version']>=228:
                status,row=field(self,y,k,rank,power,self.region(area),rule,name,keep)
                paths[name]=status
                if not row:
                    elite[name]=status
                    if status=='未邀请':W.show(name,status)
                    continue
                a,b,f,w=row
                idx=W.choose(name+' 名次',range(5),[100-a,a-b,b-f,f-w,w],DISPLAY.__getitem__)
                elite[name]=LABELS[idx]
                c[LABELS[idx]]+=1
                self.honors.pick(y,name,'elite',idx,scores,me,award_rows)
                continue
            path=self.route(y,k,rank,self.region(area),rule)
            paths[name]=path
            if not path:
                elite[name]='未邀请'; W.show(name,'未邀请')
                continue
            c['达线']+=1
            if keep<1 and not W.test(name+' 保留资格',keep):
                c['折损']+=1
                elite[name]='核心不足落选'
                continue
            c[path]+=1
            t,b=rule[5:7]
            if t and path!='直邀':
                if not W.test(name+' 入围',b/t,'晋级','出局'):
                    elite[name]='入围出局'
                    continue
                c['晋级']+=1
            early,qf,sf,final=PLACEMENTS[i]
            # Adjust finals odds only, retaining the 47/53 split and nonfinal ratios.
            place=W.choose(name+' 名次',LABELS,(early,qf,sf,final*.53*factor,final*.47*factor),lambda v:DISPLAY[LABELS.index(v)] if merged else v)
            elite[name]=place
            c[place]+=1
            self.honors.pick(y,name,'elite',LABELS.index(place),scores,me,award_rows)
        wins=sum(v=='冠军' for v in elite.values())
        n=len(ordinary)
        stats['cups']+=n
        stats['elite']+=wins
        for label in (['全部','TOP10',('<-2','-2~0','0~2','2~4','4+')[bisect_right([-2,0,2,4],diff)]] if not i else ['全部']):
            self.hist[label][min(n,6)]+=1
            self.hist[label]['cups']+=n
        mvps,evps=self.honors.finish(award_rows)
        if log:
            print(json.dumps(dict(career=num,year=y,stage='nonmajor',world=rank,core=core,
                strength=power,top_mean=self.avg[y],delta=diff,factor=factor,ordinary_p=prob,
                regular_results=results,honors=award_rows,ordinary_titles=ordinary,route=paths,super_elite=elite,other_cups=n+wins),
                ensure_ascii=False),file=log)
        return n+wins,mvps,evps,elite,n

    def report(self,years):
        assert sum(s['years'] for s in self.totals.values())==years
        print('档位 在队年 普通候选 普通冠军 期望冠军 超精冠军')
        for i,b in enumerate(('1-10','11-20','21-30','31-50','51-100','榜外')):
            s=self.totals[i]
            print(b,s['years'],s['stations'],s['cups'],round(s['expected'],2),s['elite'])
        print('普通赛 分组 年数 年均 0冠 1冠 2冠 3冠 4冠 5冠 6冠及以上')
        for label in ('全部','TOP10','<-2','-2~0','0~2','2~4','4+'):
            h=self.hist[label]
            counts=[h[j] for j in range(7)]
            n=sum(counts)
            print(label,n,round(h['cups']/n,3) if n else '-',*counts)
        c=self.super
        assert c['达线']==sum(c[k] for k in ('折损','直邀','补邀','赛区补邀','入围','赛区入围'))
        assert c['晋级']<=c['入围']+c['赛区入围']
        assert sum(c[k] for k in LABELS)==c['直邀']+c['补邀']+c['赛区补邀']+c['晋级']
        print('超精',*(f'{k}={c[k]}' for k in ('机会','达线','折损','直邀','补邀','赛区补邀','入围','赛区入围','晋级',*LABELS)))
        self.honors.report(years)
