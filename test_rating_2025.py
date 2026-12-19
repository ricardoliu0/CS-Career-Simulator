"""Offline diagnostic only. Run after extend_map_lineups.py. No baseline is written."""
import csv
from bisect import bisect_left
from collections import Counter, defaultdict
from datetime import date
from math import isfinite
from statistics import mean
from extend_map_lineups import BASE, COMMIT, check_file, read_only, write


def main():
    source = BASE / 'map_sources' / ('cs2_' + COMMIT[:10] + '.sqlite')
    evidence = BASE / 'map_extension' / 'evidence.csv'
    if not source.is_file() or not evidence.is_file():
        raise SystemExit('请先运行 python3 extend_map_lineups.py')
    check_file(source)
    with read_only(BASE / 'cs_history.sqlite') as db:
        refs = db.execute('SELECT player_id,nickname,rating_version,maps_vs_top50,rating_vs_top50 FROM rating_check WHERE year=2025 ORDER BY player_id').fetchall()
        ranks = {(d,t):r for d,t,r in db.execute("SELECT snapshot_date,team_id,rank FROM team_week WHERE snapshot_date >= '2024-12-01'")}
    dates = sorted({d for d,_ in ranks})
    ids = {r[0] for r in refs}
    if not ids:
        raise ValueError('缺少 2025 核对样本')
    with read_only(source) as db:
        sql = """SELECT s.match_id,s.map_name,s.team_id,s.player_id,s.rating,g.team1_score+g.team2_score
                 FROM player_match_stats s JOIN maps g USING(match_id,map_name)
                 JOIN matches m ON m.hltv_id=s.match_id
                 WHERE m.date BETWEEN '2025-01-01' AND '2025-12-31' AND s.player_id IN (""" + ','.join('?' for _ in ids) + ')'
        raw = {}
        for mid,game,team,pid,rating,rounds in db.execute(sql,tuple(ids)):
            key = mid,game,team,pid
            if key in raw:
                raise ValueError(f'重复记录 {key}')
            raw[key] = rating, rounds
    samples = defaultdict(list)
    unknown, stale = Counter(), Counter()
    seen = set()
    with evidence.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            day = r['date']
            if day[:4] != '2025' or r['status'] != 'ok':
                continue
            i = bisect_left(dates, day)-1
            rank = ranks.get((dates[i],int(r['opponent_id']))) if i>=0 else None
            for pid in ids.intersection(map(int,r['player_ids'].split('|'))):
                key = int(r['match_id']),r['map'],int(r['team_id']),pid
                if key in seen:
                    raise ValueError(f'重复地图 {key}')
                seen.add(key)
                if rank is None:
                    unknown[pid] += 1
                elif 1 <= rank <= 50:
                    rating, rounds = raw[key]
                    if rating is None or not isfinite(rating) or rounds<=0:
                        raise ValueError(f'数据异常 {key}')
                    samples[pid].append((rating,rounds))
                    stale[pid] += (date.fromisoformat(day)-date.fromisoformat(dates[i])).days>7
    print('选手 | 图数/参考 | 参考 Rating | 逐图平均 | 回合加权 | 排名未知 | 榜单超过7天')
    rows, errors = [], []
    for pid,name,version,target,ref in refs:
        data = samples[pid]
        n = len(data)
        if not n:
            raise ValueError(f'{name} 无可核对地图')
        a = mean(v for v,_ in data)
        b = sum(v*w for v,w in data)/sum(w for _,w in data)
        print(f'{name} | {n}/{target} | {ref:.2f} | {a:.4f} | {b:.4f} | {unknown[pid]} | {stale[pid]}')
        if n==target and not unknown[pid]:
            errors.append((abs(a-ref),abs(b-ref)))
        rows.append([pid,name,version,target,n,ref,round(a,6),round(b,6),round(a-ref,6),round(b-ref,6),unknown[pid],stale[pid]])
    if errors:
        print('图数匹配且无未知排名的样本',len(errors),'人，平均绝对误差（逐图、加权）',*(f'{mean(x):.5f}' for x in zip(*errors)))
    out = BASE / 'rating_test'
    out.mkdir(exist_ok=True)
    write(out,'sample_2025','player_id nickname reference_version reference_maps maps reference_rating mean_by_map weighted_by_round map_minus_ref weighted_minus_ref unknown_rank_maps stale_top50_maps',rows)
    print('RATING TEST OK | cs_data/rating_test/sample_2025.csv，仅供核验，未建立评分基准。')


if __name__ == '__main__':
    main()
