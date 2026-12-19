"""Offline provisional annual ratings, 2016-25. Run after extend_map_lineups.py."""
import csv, io, math, re, sqlite3, tempfile
from bisect import bisect_left
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from statistics import mean, pstdev, median
from zipfile import ZipFile
from check_map_lineups import BASE, checked, clean, references, write
from extend_map_lineups import COMMIT, check_file, read_only
from compare_top30_50 import score

def rows(name):
    with (BASE/name).open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def rounded(v):
    return float(Decimal(str(max(0,min(v,100)))).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP))

def cutoff(y):
    return 50 if y==2025 else 30

def build(out):
    _,_,teams,aliases=references()
    names={}
    roles=defaultdict(set)
    with read_only(BASE/'cs_history.sqlite') as db:
        ranks={(d,t):r for d,t,r in db.execute('select snapshot_date,team_id,rank from team_week')}
        for d,t,p,n in db.execute('select snapshot_date,team_id,player_id,nickname from roster_week order by snapshot_date'):
            y=int(d[:4])
            if 2016<=y<=2025:
                names[y,p]=n
        for n,team,role in db.execute('select player_name,team_clan_name,role_t from roles_2024 where role_t is not null'):
            tids=teams.get((2024,clean(team)),set())
            if len(tids)==1 and role and role.strip() not in ('-','Unknown'):
                ids=aliases.get((2024,next(iter(tids)),clean(n)),set())
                if len(ids)==1:
                    roles[2024,next(iter(ids))].add(role.strip())
    dates=sorted({d for d,t in ranks})
    audit=defaultdict(Counter)
    data=defaultdict(lambda:defaultdict(Counter))
    def eligible(day,opp):
        y=int(day[:4])
        idx=bisect_left(dates,day)-1
        rank=ranks.get((dates[idx],opp)) if idx>=0 else None
        if not rank:
            audit[y]['unknown_sides']+=1
        return rank and rank<=cutoff(y)
    def add(g,p,r,w):
        if not (math.isfinite(r) and r>=0 and w>0):
            audit[g[0]]['invalid_values']+=1
            return
        data[g][p].update(maps=1,rounds=w,total=r*w)
    print('正在核对早期地图、回合数与选手编号…',flush=True)
    wanted=defaultdict(list)
    for r in rows('map_check/map_evidence.csv'):
        day=r['date']; y=int(day[:4]); tid=int(r['team_id'])
        if r['status'] not in ('inferred','names_only'):
            audit[y]['invalid_sides']+=1
            continue
        opp=teams.get((y,clean(r['opponent'])),set())
        if not eligible(day,next(iter(opp)) if len(opp)==1 else None):
            continue
        nicks=tuple(map(clean,r['player_names'].split(' / ')))
        ids=[]
        for nick in nicks:
            pool=aliases.get((y,tid,nick),set())
            ids.append(next(iter(pool)) if len(pool)==1 else None)
        wanted[int(r['mapstatsid'])].append((y,nicks,ids))
    with ZipFile(BASE/'map_sources'/'tedtay.zip') as z:
        files=checked(z)
        def source(file):
            with z.open(files[file]) as raw,io.TextIOWrapper(raw,encoding='utf-8-sig') as f:
                rd=csv.reader(f); col={v:i for i,v in enumerate(next(rd))}
                for row in rd:
                    mid=int(row[col['game_link']].split('/mapstatsid/')[1].split('/')[0])
                    if mid in wanted:
                        yield mid,lambda k: row[col[k]]
        weights={}
        for mid,get in source('historic_games_list.csv'):
            nums=[re.fullmatch(r'\s*\(?(\d+)\)?\s*',get(f'team{i}_rounds')) for i in (1,2)]
            if all(nums):
                weights[mid]=sum(int(n[1]) for n in nums)
        for mid,get in source('game_data_rh.csv'):
            blocks={tuple(clean(get(f'team{s}_p{i}_name')) for i in range(1,6)):s for s in (1,2)}
            used=set()
            for y,nicks,ids in wanted.pop(mid):
                if nicks not in blocks or len(blocks)!=2 or not weights.get(mid):
                    audit[y]['invalid_sides']+=1
                    continue
                for i,p in enumerate(ids,1):
                    if not p or ids.count(p)!=1 or p in used:
                        audit[y]['unlinked_players']+=1
                        continue
                    used.add(p)
                    try: rating=float(get(f'team{blocks[nicks]}_p{i}_game_rating'))
                    except ValueError:
                        audit[y]['invalid_values']+=1
                        continue
                    add((y,'legacy'),p,rating,weights[mid])
    if wanted: raise ValueError('早期逐图表有缺失')
    print('正在按比赛日前的周榜筛选新来源…',flush=True)
    source_db=BASE/'map_sources'/('cs2_'+COMMIT[:10]+'.sqlite')
    check_file(source_db)
    take={}
    for r in rows('map_extension/evidence.csv'):
        day=r['date']; y=int(day[:4])
        if r['status']!='ok':
            audit[y]['invalid_sides']+=1
            continue
        ids=set(map(int,r['player_ids'].split('|')))
        if eligible(day,int(r['opponent_id'])):
            take[int(r['match_id']),r['map'],int(r['team_id'])]=y,ids
    with read_only(source_db) as db:
        nick=dict(db.execute('select hltv_id,name from players'))
        for mid,game,t,p,rating,w in db.execute('''select s.match_id,s.map_name,s.team_id,s.player_id,s.rating,g.team1_score+g.team2_score
            from player_match_stats s join maps g using(match_id,map_name)'''):
            k=mid,game,t
            if k in take:
                y,ids=take[k]; ids.remove(p)
                names.setdefault((y,p),nick[p])
                add((y,'modern'),p,rating,w)
    if any(ids for y,ids in take.values()): raise ValueError('新来源缺少评分行')
    groups=[]; parts=[]; combined=defaultdict(list)
    for (y,src),pool in sorted(data.items()):
        ratings={p:v['total']/v['rounds'] for p,v in pool.items()}
        base=[ratings[p] for p,v in pool.items() if v['maps']>=30]
        mu,sd=mean(base),pstdev(base)
        peak=(max(base)-mu)/sd
        groups.append([y,src,cutoff(y),len(base),mu,sd,peak])
        for p,v in sorted(pool.items()):
            z=(ratings[p]-mu)/sd
            value=score(z,peak)
            parts.append([y,src,p,v['maps'],v['rounds'],ratings[p],z,value,int(v['maps']>=30)])
            combined[y,p].append((v['maps'],value))
    final=[]; summary=[]; previous={}
    print('年份 | 对手 | 有效30图以上 | 1–29图 | 0图 | 最高分选手（满30图）')
    for y in range(2016,2026):
        current={}; refpool=defaultdict(list)
        for (yr,p),n in names.items():
            if yr!=y: continue
            pairs=combined[y,p]
            m=sum(a for a,b in pairs)
            raw=sum(a*b for a,b in pairs)/m if m else None
            tags=roles.get((y,p),set())
            role=next(iter(tags)) if len(tags)==1 else ''
            current[p]=(n,m,raw,role)
            if m>=30 and role: refpool[role].append(raw)
        result={}; leaders=[]; counts=Counter()
        for p,(n,m,raw,role) in sorted(current.items()):
            ref=None
            if m>=30:
                method='maps'; val=raw
            else:
                if p in previous: method,ref='previous',previous[p]
                elif refpool[role]: method,ref='role_proxy',median(refpool[role])
                else: method,ref='neutral',75
                val=ref if not m else (m*raw+(30-m)*ref)/30
            v=rounded(val);result[p]=v
            grade=next(g for limit,g in [(90,'S'),(80,'A'),(70,'B'),(60,'C'),(50,'D'),(0,'E')] if v>=limit)
            counts['eligible' if m>=30 else 'small' if m else 'zero']+=1
            if m>=30:
                leaders.append((v,n,p)); counts[grade]+=1
            final.append([y,p,n,cutoff(y),m,raw,role,method,ref,v,grade,int(y==2023)])
        previous=result
        best=max(leaders)
        summary.append([y,cutoff(y),len(current)]+[counts[x] for x in 'eligible small zero S A B C D E'.split()]+[best[1],best[0]])
        print(y,cutoff(y),counts['eligible'],counts['small'],counts['zero'],best[1],best[0],sep=' | ')
    tables=[
        ('player_year','year player_id nickname top_n maps raw_score role_hint method reference score grade partial_year',final),
        ('distribution','year top_n total at_least_30 small zero S A B C D E leader leader_score',summary),
        ('rating_groups','year source top_n baseline_n mu sigma max_z',groups),
        ('player_group','year source player_id maps rounds estimated_rating z raw_score in_baseline',parts),
        ('audit','year reason records',[[y,k,v] for y,c in sorted(audit.items()) for k,v in sorted(c.items())])]
    with sqlite3.connect(out/'ratings.sqlite') as db:
        for table,fields,values in tables:
            write(out,table,fields,values)
            types=['TEXT' if k in 'nickname source grade role_hint method leader reason'.split() else
                   'REAL' if k in 'mu sigma max_z estimated_rating z raw_score reference score leader_score'.split() else 'INTEGER' for k in fields.split()]
            db.execute('CREATE TABLE '+table+'('+','.join(k+' '+t for k,t in zip(fields.split(),types))+')')
            db.executemany('INSERT INTO '+table+' VALUES('+','.join('?'*len(types))+')',values)
        db.execute('CREATE UNIQUE INDEX one_season ON player_year(year,player_id)')
        db.execute('CREATE UNIQUE INDEX one_group ON player_group(year,source,player_id)')
    db.close()

if __name__=='__main__':
    dest=BASE/'ratings'
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as d:
        build(Path(d))
        for f in Path(d).iterdir(): f.replace(dest/f.name)
    print('RATINGS OK | cs_data/ratings/ratings.sqlite 和五张 CSV，均为估算。')
