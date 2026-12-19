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
    scores = {}
    for cutoff,pool in pools.items():
        ratings = {p:v['total']/v['rounds'] for p,v in pool.items() if v['maps']>=30}
        mu,sd = mean(ratings.values()),pstdev(ratings.values())
        z = {p:(v-mu)/sd for p,v in ratings.items()}
        peak = max(z.values())
        scores[cutoff] = {p:score(v,peak) for p,v in z.items()}
        print(f'TOP{cutoff} | 达到30图 {len(z)} 人 | 均值 {mu:.4f} | 总体标准差 {sd:.4f}')
    a,b = scores[30],scores[50]
    lost = b.keys()-a.keys()
    if a.keys()-b.keys():
        raise ValueError('样本不满足包含关系')
    diffs = [abs(a[p]-b[p]) for p in a]
    print(f'跌出基准 {len(lost)} 人（{len(lost)/len(b):.1%}），其中完全没有对 TOP30 比赛 {sum(p not in pools[30] for p in lost)} 人')
    print(f'共同样本能力分绝对变化 | 中位数 {median(diffs):.2f} | 平均 {mean(diffs):.2f} | 至少3分 {sum(v>=3 for v in diffs)} 人')
    print(f'对手排名未知 {unknown} 个战队侧记录，两组均不计入')
    out = BASE/'rating_test'
    out.mkdir(exist_ok=True)
    rows = []
    for p in sorted(b,key=lambda p:(-b[p],p)):
        rows.append([p,names[p],pools[30].get(p,{}).get('maps',0),pools[50][p]['maps'],
                     round(a[p],1) if p in a else '',round(b[p],1),
                     round(a[p]-b[p],2) if p in a else '', 'both' if p in a else 'below_30_maps'])
    write(out,'sensitivity_2025','player_id nickname maps30 maps50 test_score30 test_score50 delta_before_rounding status',rows)
    print('COMPARE OK | cs_data/rating_test/sensitivity_2025.csv，仅测试。缺分留空，未套用小样本回退。')


if __name__=='__main__':
    main()
