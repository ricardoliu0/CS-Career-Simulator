import wheel20 as W
"""Major qualification diagnostic only. No match results or changes to V4 RNGs."""
from bisect import bisect_left
from collections import defaultdict,Counter
from pathlib import Path
from random import Random
import json,sqlite3,csv,tempfile

def curve(rows):
    """Pool adjacent rank blocks until cumulative success is nonincreasing."""
    grouped=defaultdict(list)
    for rank,success in rows:grouped[rank].append(int(success))
    blocks=[]
    for r,values in sorted(grouped.items()):
        blocks.append((r,len(values),sum(values)))
        while len(blocks)>1:
            a,n,s=blocks[-2]
            b,m,t=blocks[-1]
            if s*m>=t*n:break
            blocks[-2:]=[(b,n+m,s+t)]
    return [(r,s/n) for r,n,s in blocks]

def at(points,r):
    for end,p in points:
        if r<=end:return p
    return 0.

CIS=set('RU UA KZ BY UZ KG AM AZ MD TJ TM GE'.split())
def region(y,name,area,flags):
    cis=sum(f in CIS for f in flags)>=3
    if y==2021:
        if name in ('FURIA','paiN','GODSENT'):return 'NA'
        if cis or name in ('Virtus.pro','Entropiq'):return 'CIS'
    if cis or flags.count('TR')>=3:return 'EU'
    if y<=2021:
        return {'欧洲':'EU','北美洲':'NA','南美洲':'SA','亚洲':'AS','大洋洲':'OC'}.get(area,'other')
    return {'欧洲':'EU','北美洲':'AM','南美洲':'AM','亚洲':'AP','大洋洲':'AP'}.get(area,'other')

class Major:
    def __init__(self,root,seed):
        self.rng=Random(seed+711)
        self.events=defaultdict(list)
        self.quota={}
        self.entry={}
        self.zone={}
        self.ranks=defaultdict(list)
        self.templates={}
        self.previous={}
        self.audit=Counter()
        self.records=[]
        self.misses=defaultdict(Counter)
        self.gaps=Counter()
        self.names={}
        self.under=Counter()
        self.models={}
        self.count=defaultdict(Counter)
        self.bands=defaultdict(Counter)
        self.region_count=defaultdict(Counter)
        base=Path(__file__).resolve().parent
        data=sqlite3.connect((base/'major_v1.sqlite').as_uri()+'?mode=ro',uri=True)
        annual=sqlite3.connect((root/'annual_2016_2026/annual.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
        for y,k,name,area,flags,r,ids in annual.execute('select year,key,name,continent,flag_hints,rank_median,id_hints from team_seasons'):
            k=str(k)
            z=region(y,name,area,(flags or '').split('|'))
            self.names[y,k]=name
            self.zone[y,k]=z
            self.previous.setdefault(k,{})[y]=(name,area,(flags or '').split('|'))
            self.templates[y,k]={i for i in ids.split('|') if i.isdigit()}
            self.ranks[y,z].append((float(r),k))
            self.ranks[y,'World'].append((float(r),k))
        annual.close()
        for rows in self.ranks.values():rows.sort()
        for e,z,n,a,b,c in data.execute('select id,region,qualifier_field,s1,s2,s3 from quotas'):
            self.quota[e,z]=(n,a,b,c)
        for e,k,j,path in data.execute('select id,annual_key,entry,route from teams where annual_key is not null'):
            assert (e,k) not in self.entry
            self.entry[e,k]=(j,path)
        for e,y,mode in data.execute('select id,year,mode from events order by start'):
            self.events[y].append((e,mode))
            if mode in ('mrq','vrs'):continue
            legacy=mode in ('mainQ','minor')
            for (yr,z),rows in self.ranks.items():
                if yr!=y or (not legacy and (e,z) not in self.quota):continue
                sample=[]
                for r,k in rows:
                    j,path=self.entry.get((e,k),(0,''))
                    if legacy and path in ('Legend','Returning'):continue
                    sample.append((r,j))
                if legacy and z!='World' and (len(sample)<12 or sum(j>0 for _,j in sample)<2):continue
                self.models[e,z]=[curve((r,j>=stage) for r,j in sample) for stage in (1,2)]
        data.close()

    def identify(self,y,k,area):
        if (y,k) in self.zone:
            return self.zone[y,k],'年度库'
        # Continue the team's last known region, never the hero's nationality.
        prior=self.previous.get(k,{})
        last=max((yr for yr in prior if yr<y),default=None)
        name,flags='',[]
        if last is not None and prior[last][1]==area:
            name,_,flags=prior[last]
        return region(y,name,area,flags),'池外延续'

    def chances(self,e,mode,y,k,world,local,ids,z):
        legacy=mode in ('mainQ','minor')
        j,path=self.entry.get((e,k),(0,''))
        if legacy and path in ('Legend','Returning') and len(self.templates.get((y,k),set()).intersection(ids))>=3:
            return z,None,path,[float(j==i) for i in (1,2,3)]
        group=('World' if (e,z) not in self.models else z) if legacy else z
        if (not legacy and (e,group) not in self.quota) or z=='other':return z,None,'无赛区路径',[0.]*3
        if world is None or world>100:return z,None,'缺有效榜位',[0.]*3
        # Re-rank from the V5.1 world estimate in the corrected competition zone.
        # Remove own annual row first. Share tied VRS seats across the tied teams.
        rows=self.ranks[y,group]
        ahead=bisect_left(rows,(world,''))
        if any(team==k and r<world for r,team in rows[:ahead]):ahead-=1
        rank=1+ahead
        n,a,b,c=self.quota[e,'World' if legacy else group]
        if mode in ('vrs','mrq'):
            tied=1+sum(r==world and team!=k for r,team in rows)
            def share(start,width):
                return max(0,min(rank+tied-1,start+width)-max(rank-1,start))/tied
            early=share(c+b,n)*a/n if mode=='mrq' else share(c+b,a)
            return z,rank,'MRQ' if mode=='mrq' and early else 'VRS',[early,share(c,b),share(0,c)]
        if mode=='rmr' and rank>n:return z,rank,'RMR范围外',[0.]*3
        first,late=self.models[e,group]
        p=at(first,world)
        q=min(p,at(late,world)) if b else 0.
        return z,rank,mode+':'+group,[p-q,q,0.]

    def season(self,num,y,k,world,local,ids,core,age,settings,log,area):
        entries=[]
        for e,mode in self.events.get(y,()):
            z,source=self.identify(y,k,area)
            z,r,path,p=self.chances(e,mode,y,k,world,local,ids,z)
            overrides=settings.get('major_qualification',{}).get(e,{})
            locked=overrides.get('locked_stage')
            if locked is not None:
                if type(locked)!=int or not 0<=locked<=(1 if mode=='mainQ' else 3 if mode in ('mrq','vrs') else 2):
                    raise ValueError(f'{e}: invalid locked_stage')
                p=[float(locked==i) for i in (1,2,3)]
                path='已锁定'
            if not overrides.get('eligible',True):
                p=[0.]*3
                path='资格限制'
            assert min(p)>=0 and sum(p)<=1.0000001
            stats=self.count[e]
            stats['机会']+=1
            stats['未满16']+=age<16
            stats['缺路径']+=path in ('无赛区路径','缺有效榜位')
            base=sum(p)
            draw=None
            if core<3 and locked is None:
                stats['折损期望']+=.7*sum(p)
                p=[q*.30 for q in p]
            stats['期望']+=sum(p)
            if max(p)==1:stage=p.index(1)+1
            elif not sum(p):stage=0
            else:
                stats['抽签']+=1
                draw=u=W.number(e+' 资格',lambda v:next(('S'+str(i) for i in (1,2,3) if v<sum(p[:i])),'未入选'),tuple(sum(p[:i]) for i in (1,2,3)))
                stage=next((i for i in (1,2,3) if u<sum(p[:i])),0)
            stats[stage]+=1
            ranked=world is not None and world<=100
            missing=path in ('无赛区路径','缺有效榜位')
            if not ranked:
                self.audit['榜外机会']+=1
                self.audit['榜外缺路径']+=missing
            else:
                self.audit['榜内缺路径']+=missing
                if source=='池外延续':
                    self.audit['池外重返机会']+=1
                    self.audit['恢复路径']+=not missing
                    self.audit['恢复后入选']+=stage>0
                    stats['重返']+=1
                    stats['重返入选']+=stage>0
            band=bisect_left((10,20,30,50,100),world if world is not None else 101)
            self.bands[band][stage]+=1
            if age<16:self.under[stage]+=1
            if ranked and missing:self.gaps[area,source]+=1
            if ranked and missing or (band==0 and not stage):
                if missing:reason='缺路径'
                elif path in ('已锁定','资格限制'):reason='外部限制'
                elif draw is not None and sum(p)<=draw<base:reason='核心折损'
                elif path=='RMR范围外':reason='RMR范围外'
                elif path=='VRS':reason='VRS名额或并列'
                elif path=='MRQ':reason='MRQ抽签' if base else 'MRQ范围外'
                elif not base:reason='历史估计为零'
                else:reason='历史概率抽签'
                if band==0:self.misses[e][reason]+=1
                name=self.names.get((y,k))
                if name is None:
                    history=self.previous.get(k,{})
                    last=max((yr for yr in history if yr<y),default=None)
                    name=history[last][0] if last is not None else ''
                self.records.append((num,e,k,name,area,z,source,world,local,r,path,age,core,base,
                                     sum(p),draw,reason,int(missing),int(band==0)))
            self.region_count[z][stage]+=1
            if draw is None:W.show(e,'S'+str(stage) if stage else '未入选')
            if log:
                print(json.dumps(dict(career=num,year=y,key=k,stage='major_qualification',event=e,
                    area=z,zone_source=source,team_area=area,world=world,v51_region=local,rank=r,route=path,core=core,age=age,
                    probabilities=p,entry=stage),ensure_ascii=False),file=log)
            yield e,stage

    def report(self):
        print('Major资格 年份赛事 机会 落选 S1 S2 S3 入选率 期望入选 重返机会 重返入选')
        all_stats=Counter()
        for year in sorted(self.events):
            for e,_ in self.events[year]:
                s=self.count[e]
                assert sum(s[i] for i in range(4))==s['机会']
                all_stats.update(s)
                print(e,s['机会'],*(s[i] for i in range(4)),f"{(s['机会']-s[0])/max(1,s['机会']):.1%}",round(s['期望'],1),s['重返'],s['重返入选'])
        print('分档 机会 入选 入选率')
        for i,label in enumerate(('1-10','11-20','21-30','31-50','51-100','榜外')):
            s=self.bands[i]
            n=sum(s.values())
            print(label,n,n-s[0],f'{(n-s[0])/max(1,n):.1%}')
        assert all_stats['缺路径']==self.audit['榜内缺路径']+self.audit['榜外缺路径']
        assert self.audit['恢复后入选']<=self.audit['恢复路径']<=self.audit['池外重返机会']
        print('路径核查',*(f'{k}={self.audit[k]}' for k in ('榜外机会','榜外缺路径','榜内缺路径','池外重返机会','恢复路径','恢复后入选')))
        print('资格合计',*(f'{k}={round(all_stats[k],1)}' for k in ('机会','抽签','缺路径','未满16','折损期望','期望')),
              '实际',all_stats['机会']-all_stats[0])

        summary=Counter()
        for counts in self.misses.values():summary.update(counts)
        assert sum(summary.values())==self.bands[0][0]
        assert sum(self.gaps.values())==self.audit['榜内缺路径']
        print('TOP10落选原因',dict(summary))
        print('TOP10分届落选', {e:sum(c.values()) for e,c in sorted(self.misses.items())})
        print('榜内缺路径分布',dict(self.gaps))
        print('未满16机会/入选',sum(self.under.values()),sum(self.under.values())-self.under[0])
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8-sig',newline='',dir='.',
                prefix='major_audit_',suffix='.csv',delete=False) as out:
            writer=csv.writer(out)
            writer.writerow('生涯 赛事 队伍ID 队名 战队地区 资格赛区 地区来源 世界排名 V51区排名 资格排名 路径 年龄 核心人数 折损前概率 最终概率 原抽签值 原因 榜内缺路径 TOP10落选'.split())
            writer.writerows(self.records)
        print('明细文件',out.name)
