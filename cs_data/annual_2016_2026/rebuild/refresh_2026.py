"""2025 coverage sensitivity test. No network or baseline edits."""
import csv
from bisect import bisect_left
from collections import Counter, defaultdict
from math import isfinite
from statistics import mean, median, pstdev
from extend_map_lineups import BASE, COMMIT, check_file, read_only, write


def score(z, peak):
    return 75 + 7.5*z if z <= 2 else 90 + 5*(z-2)/max(1,peak-2)


def main():
    source = BASE / 'map_sources' / ('cs2_' + COMMIT[:10] + '.sqlite')
    check_file(source)
    with read_only(BASE / 'cs_history.sqlite') as db:
        ranks = {(d,t):r for d,t,r in db.execute(
            "SELECT snapshot_date,team_id,rank FROM team_week WHERE snapshot_date >= '2024-12-01'")}
    dates = sorted({d for d,t in ranks})
    wanted = {}
    unknown = 0
    with (BASE/'map_extension'/'evidence.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            day = r['date']
            if day[:4]!='2025' or r['status']!='ok':
                continue
            i = bisect_left(dates,day)-1
            rank = ranks.get((dates[i],int(r['opponent_id']))) if i>=0 else None
            if rank is None:
                unknown += 1
                continue
            if 1 <= rank <= 50:
                key = int(r['match_id']),r['map'],int(r['team_id'])
                if key in wanted:
                    raise ValueError('重复地图记录')
                wanted[key] = rank,set(map(int,r['player_ids'].split('|')))
    pools = {k:defaultdict(Counter) for k in (30,50)}
    sql = """SELECT s.match_id,s.map_name,s.team_id,s.player_id,s.rating,g.team1_score+g.team2_score
             FROM player_match_stats s JOIN maps g USING(match_id,map_name)
             JOIN matches m ON m.hltv_id=s.match_id WHERE m.date BETWEEN '2025-01-01' AND '2025-12-31'"""
    with read_only(source) as db:
        names = dict(db.execute('SELECT hltv_id,name FROM players'))
        for mid,game,team,pid,rating,rounds in db.execute(sql):
            key = mid,game,team
            if key not in wanted:
                continue
            rank,remaining = wanted[key]
            remaining.remove(pid)
            if rating is None or not isfinite(rating) or rounds<=0:
                raise ValueError(f'无效评分或回合数 {key}')
            for cutoff,pool in pools.items():
                if rank<=cutoff:
                    pool[pid].update(maps=1,rounds=rounds,total=rating*rounds)
    if any(ids for rank,ids in wanted.values()):
        raise ValueError('选手与逐图数据不一致')
    from annual_ratings import rounded
    import os,sys,subprocess,shutil
    pool=pools[30]
    est={p:v['total']/v['rounds'] for p,v in pool.items()}
    base=[v for p,v in est.items() if pool[p]['maps']>=30]
    mu,sd=mean(base),pstdev(base)
    peak=(max(base)-mu)/sd
    assert len(base)==253
    with (BASE/'ratings/player_year.csv').open(encoding='utf-8-sig') as f:
        history=list(csv.DictReader(f))
    prior={int(r['player_id']):float(r['score']) for r in history if r['year']=='2024'}
    out=BASE/'ratings_2026'
    out.mkdir(exist_ok=True)
    rows=[]
    for r in history:
        if r['year']!='2025':continue
        p=int(r['player_id'])
        n=pool[p]['maps']
        raw=score((est[p]-mu)/sd,peak) if n else 0
        val=raw if n>=30 else (n*raw+(30-n)*prior.get(p,75))/30
        rows.append([2025,p,30,rounded(val)])
    assert len(rows)==2680 and prior
    write(out,'reference_top30','year player_id top_n score',rows)
    subprocess.run([sys.executable,str(BASE.parent/'ratings_2026.py')],env=dict(os.environ,PREVIOUS_CSV=str(out/'reference_top30.csv')),check=True)
    shutil.make_archive(str(BASE.parent/'ratings_2026_TOP30'),'zip',out)
if __name__=='__main__':main()
