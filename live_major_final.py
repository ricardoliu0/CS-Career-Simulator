import wheel20 as W
"""Opponent selection only. Does not resolve finals."""
import json, sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from bisect import bisect_left

LABELS=('冠军','亚军','四强','八强')
def band(rank):
    return ('1-3','4-5','6-10','11-20','21-30','31-50','51-100','榜外')[bisect_left((3,5,10,20,30,50,100),rank or 101)]

class Finals:
    def __init__(self,root,seed,ranking):
        self.rng=Random(seed+913)
        self.pool=defaultdict(list)
        self.stats=Counter()
        self.actual=Counter()
        self.expected=Counter()
        self.names={}
        self.original={}
        self.alias=defaultdict(set)
        self.bad=[]
        self.teams={}
        self.examples=[]
        db=sqlite3.connect((root/'annual_2016_2026/annual.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
        for y,k,name,line,ids in db.execute('select year,key,name,lineup,id_hints from team_seasons order by year'):
            self.original[y,str(k)]=list(zip(ids.split('|'),line.split('|')))
            self.teams[y,str(k)]=self.teams[str(k)]=name
            for p,n in zip(ids.split('|'),line.split('|')):
                if p.isdigit():
                    self.alias[n.casefold()].add(p)
                    self.names[y,p]=self.names[p]=n
        for y,p,n in db.execute('select year,player_id,nickname from player_year where nickname is not null order by year'):
            self.alias[n.casefold()].add(str(p))
            self.names[y,str(p)]=self.names[str(p)]=n
        db.close()
        db=sqlite3.connect(Path(__file__).with_name('major_final_v3.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
        for event,name,key,place,line,raw,aw,ig,r in db.execute('select * from playoff order by event,key'):
            y=int(event[:4])
            ids=raw.split('|')
            info=ranking.info[y,key]
            if ids!=info[3] or len(set(ids))!=5:
                raise ValueError((event,key,'年度阵容不匹配'))
            power=ranking.refs[y,key]
            assert power>0
            w={'1st':4,'2nd':3,'3rd':2,'4th':2,'3-4th':2,'5-8th':1}[place]
            self.pool[event].append((key,ids,power,w,name,r,info[4],info[5]))
        db.close()
        assert len(self.pool)==18 and all(sorted(t[3] for t in row)==[1,1,1,1,2,2,3,4] for row in self.pool.values())

    def side(self,y,key,name,r,ids,aw,ig,pos=None,ct=None):
        players=[]
        for i,p in enumerate(ids):
            n=(W.state['id'] if W.v209() else '主角') if p=='hero' else self.names.get((y,p),self.names.get(p))
            if not n:
                self.stats['缺昵称']+=1
                n='ID-'+p
            role=pos if p=='hero' else (('双狙' if pos=='主狙' else '主狙') if i==aw else '步枪')
            players.append(dict(id=p,name=n,T=role,IGL=i==ig))
            if p=='hero': players[-1]['CT']=ct
        return dict(key=key,name=name,band=band(r),players=players)

    def reserved(self,year,k,ids):
        # Same exclusions as final pairing, never assign an ambiguous numeric ID.
        reserved=set()
        for i,p in enumerate(ids):
            if p!='?':continue
            original,n=self.original[year,k][i]
            if original!='?':raise ValueError(('unknown seat',year,k,i,ids))
            if k=='10567' and year in (2020,2021) and i==3 and n.casefold()=='roman':
                reserved.add('2241')
            else:
                reserved.update(self.alias.get(n.casefold(),()))
        return reserved

    def select(self,num,y,event,k,world,ids,me,aw,ig,pos,ct,log,roster_year,roster_key):
        s=self.stats
        s['决赛']+=1
        # Private copy only. A retained seat belongs to its original roster year.
        ids=list(ids)
        blocked=set()
        unresolved=set()
        if '?' in ids:
            s['含问号']+=1
            for i,p in enumerate(ids):
                if p!='?': continue
                original,n=self.original[roster_year,roster_key][i]
                if original!='?' or not n or n=='?': continue
                if roster_key=='10567' and roster_year in (2020,2021) and i==3 and n.casefold()=='roman':
                    ids[i]='2241'
                    s['SAW身份恢复']+=1
                    continue
                choices=self.alias[n.casefold()]
                if len(choices)==1:
                    ids[i]=next(iter(choices))
                    s['唯一昵称席']+=1
                else:
                    # Never invent an HLTV number. Exclude all plausible matches.
                    token='nick:'+n.casefold()
                    ids[i]=token
                    self.names[token]=n
                    unresolved.add(token)
                    blocked.update(choices)
                    s['昵称代号席']+=1
        own=set(ids)
        reason=None
        if len(own)!=5 or ids[me]!='hero' or own.intersection(blocked) or any(not p.isdigit() for p in own-{'hero'}-unresolved):
            reason='己方ID异常'
        elif aw not in range(5) or ig not in range(5):
            reason='职责异常'
        valid=[]
        if not reason:
            for t in self.pool[event]:
                if t[0]==k: s['排除本队']+=1
                elif (own|blocked).intersection(t[1]): s['排除重人']+=1
                else: valid.append(t)
            if not valid: reason='无候选'
        if reason:
            s[reason]+=1
            if len(self.bad)<5: self.bad.append((num,event,k,roster_year,reason,ids))
            if log: print(json.dumps([num,event,k,'final_pending',reason,ids],ensure_ascii=False),file=log)
            raise ValueError(dict(career=num,event=event,team=k,original_year=roster_year,
                reason=reason,players=ids,conflicts=sorted(own & blocked),hero=me,awp=aw,igl=ig))
        s['候选']+=len(valid)
        a=sum(t[2] for t in valid)
        b=sum(t[3] for t in valid)
        probs=[.7*t[2]/a+.3*t[3]/b for t in valid]
        assert abs(sum(probs)-1)<1e-10
        for t,p in zip(valid,probs): self.expected[t[3]]+=p
        key,other,_,w,name,r,oa,oi=valid[0] if len(valid)==1 else W.choose(event+' 决赛对手',valid,probs,lambda t:t[4])
        assert k!=key and len(own.union(other))==10
        self.actual[w]+=1
        s['配对']+=1
        home=self.side(y,k,self.teams.get((y,k),self.teams.get(k,k)),world,ids,aw,ig,pos,ct)
        away=self.side(y,key,name,r,other,oa,oi)
        if len(self.examples)<2:
            def fmt(team):
                return team['name']+'('+team['band']+') '+' '.join(p['name']+('/狙' if p['T'] in ('主狙','双狙') else '')+('/指' if p['IGL'] else '') for p in team['players'])
            self.examples.append(f'{num} {event} {fmt(home)} vs {fmt(away)}')
        if log: print(json.dumps(dict(career=num,event=event,stage='final_pair',home=home,away=away,
            probabilities={t[0]:p for t,p in zip(valid,probs)}),ensure_ascii=False),file=log)
        return home,away

    def report(self,total):
        s=self.stats
        assert total==s['决赛']==s['配对']+sum(s[k] for k in ('己方ID异常','职责异常','无候选'))
        assert s['配对']==sum(self.actual.values())
        assert s['候选']+s['排除本队']+s['排除重人']==8*(s['配对']+s['无候选'])
        print('Major决赛配对',*(f'{k}={s[k]}' for k in '决赛 配对 候选 排除本队 排除重人 己方ID异常 职责异常 无候选 缺昵称'.split()))
        print('身份核查',*(f'{k}={s[k]}' for k in ('含问号','唯一昵称席','昵称代号席','SAW身份恢复')))
        for item in self.bad: print('待核',item)
        print('历史成绩 实际 期望')
        for i,label in enumerate(LABELS):
            print(label,self.actual[4-i],round(self.expected[4-i],2))
        for row in self.examples: print(row)
        print('Major决赛配对结束')
