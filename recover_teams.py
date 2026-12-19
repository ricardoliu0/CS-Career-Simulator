"""Offline historical candidate audit. Python 3.11+, standard library."""
from collections import Counter,defaultdict
from datetime import date
from pathlib import Path
from statistics import median
from zipfile import ZipFile,ZIP_DEFLATED
import csv,io,sqlite3,re,math,tempfile,argparse
def norm(x):return ' '.join(x.casefold().split())
def day(x):return date.fromisoformat(x[:10]).toordinal()
def year(d):return date.fromordinal(d).year
def tier(r):return '1-30' if r<=30 else '31-50' if r<=50 else '51-100'
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def unique(s):return next(iter(s)) if len(s)==1 else None
def audit(root,aux):
    known=defaultdict(dict);truth=defaultdict(dict);names={};aliases=defaultdict(set)
    people=defaultdict(set);flags=defaultdict(Counter);nickids=defaultdict(set)
    with db(root/'cs_history.sqlite') as h:
        for d,i,n,r in h.execute("select snapshot_date,team_id,team_name,rank from team_week order by snapshot_date"):
            if not 2015<=int(d[:4])<=2025:continue
            t=day(d);y=year(t)
            if r<=30:
                known[t][i]=r;aliases[y,norm(n)].add(i); names[y,i]=n
            if r<=100:truth[t][i]=r
        for d,i,p,n,k in h.execute("select snapshot_date,team_id,player_id,nickname,country_code from roster_week where snapshot_date<'2026-01-01'"):
            y=int(d[:4]);people[y,i].add(norm(n));nickids[norm(n)].add(p)
            if k:flags[p][k]+=1
    def team(y,n):
        a=norm(n)
        if a=='ninjas in pyjamas':a='nip'
        t=unique(aliases[y,a]) or 'name:'+a
        names.setdefault((y,t),n.strip())
        return t
    games=[];seen=set();old={};lineups=defaultdict(Counter);display={};nickflags=defaultdict(Counter)
    def addline(y,t,ns):
        z=tuple(sorted(norm(n) for n in ns))
        if len(set(z))==5 and all(z):lineups[y,t][z]+=1
    with ZipFile(root/'map_sources/tedtay.zip') as z:
        def read(name):
            path=next(k for k in z.namelist() if k.endswith('/scraped_data/'+name+'.csv'))
            with z.open(path) as f,io.TextIOWrapper(f,encoding='utf-8-sig') as g:
                for r in csv.DictReader(g):yield r['game_link'].split('/mapstatsid/')[1].split('/')[0],r
        for mid,r in read('historic_games_list'):
            d=day(r['date_ymd']);y=year(d)
            if y<2015 or mid in seen:continue
            seen.add(mid)
            try:s,b=[int(r['team'+k+'_rounds'].strip(' ()')) for k in '12']
            except ValueError:continue
            a,c=[team(y,r['team'+k]) for k in '12']
            if a==c or s==b or min(s,b)<0:continue
            games.append((d,a,c,s>b));old[mid]=(y,a,c)
        blocks=[]
        for mid,r in read('game_data_rh'):
            if mid not in old:continue
            y,a,c=old.pop(mid)
            if y<2016:continue
            x,z2=[tuple(norm(r[f'team{k}_p{i}_name']) for i in range(1,6)) for k in '12']
            if len(set(x+z2))==10 and all(x+z2):blocks.append((y,a,c,x,z2))
    source=next((root/'map_sources').glob('cs2_336abcb66b.sqlite'))
    with db(source) as h:
        tn=dict(h.execute('select hltv_id,name from teams'))
        pn=dict(h.execute('select hltv_id,name from players'))
        per=defaultdict(list)
        for m,g,t,p in h.execute('select match_id,map_name,team_id,player_id from player_match_stats'):
            per[m,g,t].append(p)
        for d,m,g,a,b,s,r in h.execute("select m.date,m.hltv_id,g.map_name,m.team1_id,m.team2_id,g.team1_score,g.team2_score from matches m join maps g on g.match_id=m.hltv_id where m.date between '2023-10-04' and '2025-12-31'"):
            if not g or g=='Default' or a==b or None in (s,r,a,b) or min(s,r)<0 or s==r or (m,g) in seen:continue
            seen.add((m,g));d=day(d);y=year(d);games.append((d,a,b,s>r))
            for t in (a,b):
                names.setdefault((y,t),tn.get(t,str(t)))
                ids=per[m,g,t]
                if len(ids)==5 and all(p in pn for p in ids):
                    addline(y,t,[pn[p] for p in ids])
                    for p in ids:nickids[norm(pn[p])].add(p)
    del per
    # Use prior maps only, with 90-day recency and a regressed opponent win rate.
    games.sort(key=lambda g:g[0]);start=end=0
    weekly=[];pred=defaultdict(list);actual=defaultdict(list);obs=defaultdict(list)
    for d in sorted(known):
        y=year(d)
        if y<2016:continue
        while end<len(games) and games[end][0]<d:end+=1
        while start<end and games[start][0]<d-90:start+=1
        G=defaultdict(list)
        for dt,a,b,w in games[start:end]:
            if year(dt)!=y and (isinstance(a,str) or isinstance(b,str)):continue
            u=2**((dt-d)/50)
            G[a].append((b,w,u));G[b].append((a,not w,u))
        n={a:sum(u for b,w,u in rows) for a,rows in G.items()}
        strength={a:0 for a in G}
        for _ in range(6):
            strength={a:sum(u*((1 if w else -1)+.86*strength[b]) for b,w,u in v)/(n[a]+5) for a,v in G.items()}
        scores={}
        for a,v in G.items():
            if a in known[d] or len(v)<5:continue
            exposure=sum(u*(1+2*w) for b,w,u in v if b in known[d])
            scores[a]=strength[a]+.155*math.log1p(n[a])+.155*math.log1p(exposure)
        ranked=sorted(scores,key=lambda t:(-scores[t],str(t)))[:70]
        for t,r in known[d].items():obs[y,t].append(r)
        for r,t in enumerate(ranked,31):
            pred[y,t].append(r)
            weekly.append([date.fromordinal(d),t,names.get((y,t),str(t)),r,len(G[t]),round(scores[t],5)])
        for t,r in truth[d].items():actual[y,t].append(r)
    # No membership, country or roster from hidden rows used in prediction.
    stats=defaultdict(Counter)
    for d,t,_,r,_,_ in weekly:
        if d.year!=2025:continue
        R=truth[d.toordinal()].get(t,999)
        c=stats['周榜'];c['p']+=1;c['hit']+=R<=100;c['same']+=R<=100 and tier(r)==tier(R)
    stats['周榜']['a']=sum(30<r<=100 for d,z in truth.items() if year(d)==2025 for r in z.values())
    valid=[]
    for cutoff in (1,2,3,5):
        p={t:median(v) for (y,t),v in pred.items() if y==2025 and (y,t) not in obs and len(v)>=cutoff}
        a={t:median(v) for (y,t),v in actual.items() if y==2025 and (y,t) not in obs}
        common=p.keys() & a.keys()
        stats[f'全年≥{cutoff}期']=Counter(p=len(p),a=len(a),hit=len(common),same=sum(tier(p[i])==tier(a[i]) for i in common))
        if cutoff==1:
            for t in sorted(set(p)|set(a)):
                valid.append([t,tn.get(t,''),len(pred.get((2025,t),[])),p.get(t,''),a.get(t,''),len(actual.get((2025,t),[]))])
    auxrank=defaultdict(set)
    if (aux/'Aokua_match_tables.sqlite').exists():
        with db(aux/'Aokua_match_tables.sqlite') as h:
            for d,a,b,r,s in h.execute("select start_date,team_a,team_b,rank_a,rank_b from matches where rank_a is not null or rank_b is not null"):
                y=int(d[:4])
                for t,v in ((a,r),(b,s)):
                    if v and 31<=v<=100:auxrank[y,team(y,t)].add((d,v))
    if (aux/'Aokua_players.csv').exists():
        with (aux/'Aokua_players.csv').open(encoding='utf-8-sig') as f:
            for r in csv.reader(f):
                if not r[0][:4].isdigit():continue
                y=int(r[0][:4]);t=team(y,r[2]);k=norm(r[1])
                people[y,t].add(k)
                if r[4]:nickflags[y,t,k][r[4]]+=1
    for _ in range(3):
        votes=defaultdict(Counter);pending=[]
        for y,a,b,x,z in blocks:
            def hits(t):return len(people[y,t].intersection(x)),len(people[y,t].intersection(z))
            ax,az=hits(a);bx,bz=hits(b)
            left=ax>=3 and ax-az>=2 or bz>=3 and bz-bx>=2
            right=az>=3 and az-ax>=2 or bx>=3 and bx-bz>=2
            if left==right:pending.append((y,a,b,x,z));continue
            if right:x,z=z,x
            for t,ns in ((a,x),(b,z)):
                addline(y,t,ns);votes[y,t].update(ns)
        for k,c in votes.items():people[k].update(n for n,v in c.items() if v>=3)
        blocks=pending
    maps=defaultdict(Counter)
    for d,a,b,w in games:
        y=year(d)
        for t,o,win in ((a,b,w),(b,a,not w)):
            c=maps[y,t];c['maps']+=1;c['wins']+=win
            if (y,o) in obs:c['vs30']+=1;c['w30']+=win
    lines=['2025 隐藏31–100名 | 预测 | 实际 | 命中 | 查准% | 召回% | 命中中同档%']
    for k,c in stats.items():
        p,a,h=c['p'],c['a'],c['hit']
        lines.append(f"{k} | {p} | {a} | {h} | {h/p:.1%} | {h/a:.1%} | {c['same']/h:.1%}")
    cm=Counter((float(v[3])<=50,float(v[4])<=50) for v in valid if v[2]>=3 and v[4])
    lines.append(f"≥3期命中队中，实际31–50判对{cm[True,True]}/{cm[True,True]+cm[False,True]}，实际51–100判对{cm[False,False]}/{cm[False,False]+cm[True,False]}")
    rows=[];lines.append('年份 | 新候选线索 | ≥3期估计 | 有比赛排名 | 唯一主阵容')
    for y in range(2016,2025):
        pool={t for yy,t in set(pred)|set(auxrank) if yy==y and (yy,t) not in actual}
        cnt=Counter()
        for t in sorted(pool,key=str):
            k=y,t;v=pred.get(k,[]);r=auxrank[k];c=maps[k];L=lineups[k].most_common(2)
            unique5=bool(L and (len(L)==1 or L[0][1]>L[1][1]))
            cnt['rank']+=bool(r);cnt['3']+=len(v)>=3;cnt['5']+=unique5
            ns=L[0][0] if unique5 else ()
            def flag(n):
                f=nickflags[y,t,n] or flags[unique(nickids[n])]
                return f.most_common(1)[0][0] if f else '?'
            rows.append([y,t,names.get(k,''),len(v),median(v) if v else '',tier(median(v)) if v else '',len({d for d,v0 in r}),median([q for d,q in r]) if r else '',c['maps'],c['wins'],c['vs30'],c['w30'],'|'.join(ns),'|'.join(map(flag,ns)),L[0][1] if L else 0,'unique' if unique5 else 'tie' if L else 'missing'])
        lines.append(f"{y} | {len(pool)} | {cnt['3']} | {cnt['rank']} | {cnt['5']}")
    # Flag potential duplicate identities without automatically merging rosters.
    index=defaultdict(set)
    for (y,t),v in lineups.items():
        if not v:continue
        if (y,t) in actual or (y,t) in pred or (y,t) in auxrank:
            for nick in v.most_common(1)[0][0]:index[y,nick].add(t)
    review=[]
    for row in rows:
        y,t=row[:2]
        if row[3]<3 or row[-1]!='unique' or row[-2]<5 or row[-3].count('?')>2:continue
        overlap=Counter(v for nick in row[-4].split('|') for v in index[y,nick] if v!=t)
        related=' | '.join(sorted(str(v)+' '+names.get((y,v),'') for v,n in overlap.items() if n>=4))
        review.append(row+[related])
    lines.append(f'优先核对{len(review)}条，其中同年另有四人以上重合{sum(bool(v[-1]) for v in review)}条')
    return weekly,valid,rows,lines,review
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent/'cs_data')
    p.add_argument('--aux',type=Path)
    a=p.parse_args()
    aux=a.aux or a.root/'map_sources'
    weekly,valid,rows,lines,review=audit(a.root,aux)
    lines.append('附加资料 '+str([n for n in ('Aokua_match_tables.sqlite','Aokua_players.csv') if (aux/n).exists()]))
    print('\n'.join(lines))
    dest=a.root/'recovery'
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as d:
        out=Path(d)/'recovery_v1.zip'
        with ZipFile(out,'w',ZIP_DEFLATED) as z:
            for name,h,table in [('weekly_estimates','date key name estimated_rank recent_maps score',weekly),('check_2025','id team predicted_weeks pred_median true_median true_weeks',valid),('leads','year key name estimated_weeks estimated_median estimated_band match_rank_dates match_rank_median maps wins maps_vs_annual_top30 wins_vs_annual_top30 lineup country_hints lead_maps status',rows)]:
                if name=='leads':
                    reviewbuf=io.StringIO();rw=csv.writer(reviewbuf);rw.writerow(h.split()+['overlap4']);rw.writerows(review)
                    z.writestr('review.csv',reviewbuf.getvalue().encode('utf-8-sig'))
                buf=io.StringIO();w=csv.writer(buf);w.writerow(h.split());w.writerows(table)
                z.writestr(name+'.csv',buf.getvalue().encode('utf-8-sig'))
            z.writestr('report.txt','\n'.join(lines).encode('utf-8-sig'))
            z.writestr('README.txt',NOTE.encode('utf-8-sig'))
        out.replace(dest/out.name)
    print('RECOVERY OK',dest/out.name)
NOTE="""首队历史补全 v1，内部核对。所有估计均非官方名次，禁止直接当作真实榜单。未修改正式表。
每个榜单日保留已知前30，取此前90日逐图，按50天半衰期衰减。至少5图，迭代6次对手强度修正胜负，另计活跃和对前30表现。分数系数为试验值。第31至100位按分数填充，不足则留空。未排除解散队。
2025周榜按队ID和日期核对。年度仅比较全年未进前30者，实榜至少出现一次，预测分别要求1、2、3、5期。按各自上榜名次中位数分31–50与51–100。年度命中与周榜命中不同。check_2025空格表示该侧无数据。
leads 排除当年已在可见前100的队伍，另纳入有比赛排名31–100记录的队名。match_rank只取该范围的记录，非全年均值。name: 前缀为规范化名称，不能当作真实ID。别名、同名、换壳及跨来源重复待复核。2023年7月14日至10月3日缺口，旧队名不跨年滚动。2024已有部分完整榜，线索只补未出现过的队。
旧来源按已知队员至少3人且两侧命中相差至少2人推断方向，双方冲突排除，以同队3图以上重复出现的名字扩充匹配，共3轮。新来源按ID。unique仅表示已匹配图中最常见五人无并列，未必是实际主力。国籍提示为同队年昵称对应来源国家，缺失则用全期唯一昵称ID对应常见旗帜，?未知；仅供核对，不参与估计。vs_annual_top30为对当年曾进前三十队伍的图数。未核实位置、IGL、解散和合约。
review是leads子集，估计至少3期，唯一领先五人组至少5图，至少三条国籍提示。overlap4为同年其他队最常见五人中重合至少四人的线索（并列取首个），仅提示人工复核。
输入 cs_history.sqlite（julienc91/hltv-ranking），map_sources 下 tedtay.zip 与 cs2_336abcb66b.sqlite（沿用项目固定版本）。可选 --aux 指向解压后的 CS_Source_Data 目录。附加数据 Aokua/csgopred，Zixuan Tang，2026，CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ ，本表进行筛选、汇总和昵称匹配。无附件时仍输出预测和2025验证，早期阵容与比赛排名证据会减少。"""
if __name__=='__main__':main()
