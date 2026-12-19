"""Run python3 extend_map_lineups.py after check_map_lineups.py. Standard library only."""
from bisect import bisect_left, bisect_right
import csv
import hashlib
import sqlite3
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from itertools import groupby
from pathlib import Path
from urllib.request import urlopen

from check_map_lineups import BASE, references, write

COMMIT = '336abcb66bb6f80ebea8be69f86bfb837ca43140'
REPO = 'No-user345/cs2-pro-predictor'
URL = f'https://raw.githubusercontent.com/{REPO}/{COMMIT}/cs2_predictor.db'
SHA = '176dbbb30a84fcd85d36f359aa4b7155ec3439865d33e05ea9b1a2eb5671ba26'
SIZE = 51945472
OUT = BASE / 'map_extension'
OLD = BASE / 'map_check' / 'map_lineups.csv'
YEARS = (2023, 2024, 2025)


def check_file(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(2**20), b''):
            h.update(data)
    if path.stat().st_size != SIZE or h.hexdigest() != SHA:
        raise ValueError(f'文件校验失败，请检查 {path}。未导入。')


def download():
    cache = BASE / 'map_sources'
    cache.mkdir(exist_ok=True)
    dest = cache / ('cs2_' + COMMIT[:10] + '.sqlite')
    if dest.exists():
        check_file(dest)
    else:
        print('正在从 GitHub 下载约 52 MB 的 SQLite 文件…', flush=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            p = Path(tmp) / 'source.db'
            with urlopen(URL, timeout=180) as response, p.open('wb') as f:
                for b in iter(lambda: response.read(2**20), b''):
                    if f.tell() + len(b) > SIZE:
                        raise ValueError('下载内容大小异常，未导入')
                    f.write(b)
            check_file(p)
            p.replace(dest)
    return dest


def key_ids(ids):
    return '|'.join(str(i) for i in sorted(ids))


def read_only(path):
    db = sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)
    db.execute('PRAGMA trusted_schema=OFF')
    db.execute('PRAGMA query_only=ON')
    return closing(db)


SQL = """
SELECT m.date,m.hltv_id,g.map_name,m.team1_id,m.team2_id,
       g.team1_score,g.team2_score,s.team_id,s.player_id
FROM matches m JOIN maps g ON g.match_id=m.hltv_id
LEFT JOIN player_match_stats s ON s.match_id=g.match_id AND s.map_name=g.map_name
WHERE m.date BETWEEN '2023-10-04' AND '2025-12-31'
ORDER BY m.date,m.hltv_id,g.map_name,s.team_id,s.player_id
"""


def audit_2025(folder):
    """Compare two possible publication cutoffs, without computing a rating."""
    with read_only(BASE / 'cs_history.sqlite') as db:
        ranks={(d,t):r for d,t,r in db.execute(
            "SELECT snapshot_date,team_id,rank FROM team_week WHERE snapshot_date>='2024-12-01'")}
        target=dict(db.execute('SELECT player_id,maps_vs_top50 FROM rating_check WHERE year=2025'))
    dates=sorted({d for d,t in ranks})
    people={21167:'donk',11893:'ZywOo',2131:'bondik'}
    controls=defaultdict(Counter)
    with (folder/'evidence.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            day=r['date']
            if day[:4]!='2025' or r['status']!='ok':
                continue
            for pid in set(map(int,r['player_ids'].split('|'))).intersection(people):
                for rule,locate in [('prior',bisect_left),('same_day_allowed',bisect_right)]:
                    idx=locate(dates,day)-1
                    c=controls[pid,rule]
                    rk=ranks.get((dates[idx],int(r['opponent_id']))) if idx>=0 else None
                    c['unknown' if rk is None else 'top50' if rk<=50 else 'outside']+=1
                    if idx>=0 and (date.fromisoformat(day)-date.fromisoformat(dates[idx])).days>7:
                        c['stale']+=1
    rows=[]
    for pid,nick in people.items():
        for rule in ('prior','same_day_allowed'):
            c=controls[pid,rule]
            total=c['top50']+c['outside']+c['unknown']
            rows.append([pid,nick,rule,total,c['top50'],c['outside'],c['unknown'],c['stale'],target.get(pid,'')])
    write(folder,'sample_2025','player_id player cutoff all_maps top50 outside unknown over_7_days reference_top50',rows)
    print('2025 试算（仅用比赛日前的周榜，全对手图数 → 对 TOP50 图数）')
    for pid,nick,rule,total,top,_,unknown,*rest in rows:
        if rule=='prior':
            print(f'{nick} | {total} → {top}，对手排名未知 {unknown} 图')


def run(folder, source):
    annual, weekly, _, _ = references()
    teams = {k: r for k,r in annual.items() if k[0] in YEARS}
    counts = defaultdict(Counter)
    old = Counter()
    labels = {}
    excluded = Counter()
    sums = defaultdict(Counter)
    # Only aggregate non-overlapping periods. Nickname-only lineups stay separate.
    with OLD.open(encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            if int(r['year']) != 2023:
                continue
            if r['last_date'] > '2023-07-13':
                raise ValueError('旧数据时间范围改变，需先重新核查重叠日期。')
            k = 2023, int(r['team_id'])
            ids = r['inferred_ids']
            group = ids or 'nick:' + r['player_names']
            n = int(r['maps'])
            counts[k][group] += n
            old[k,group] += n
            labels[k,group] = r['player_names']
    if not old:
        raise ValueError('缺少旧表中 2023 年的五人组。')
    rejects = Counter()
    with read_only(source) as db, (folder/'evidence.csv').open('w', encoding='utf-8-sig', newline='') as f:
        if db.execute('PRAGMA quick_check').fetchone() != ('ok',):
            raise ValueError('源数据库损坏。')
        players = dict(db.execute('SELECT hltv_id,name FROM players'))
        w = csv.writer(f)
        w.writerow('date match_id map team_id opponent_id status player_ids player_names in_annual'.split())
        for fields, rows in groupby(db.execute(SQL), key=lambda r:r[:7]):
            day, mid, game, a, b, sa, sb = fields
            year = date.fromisoformat(day).year
            c = sums[year]
            c['maps'] += 1
            sides = {a:[], b:[]}
            conflict = False
            for *_, team, pid in rows:
                if team is None and pid is None:
                    continue
                if team not in sides or not pid:
                    conflict = True
                else:
                    sides[team].append(pid)
            if not game or game == 'Default' or a == b or None in (sa,sb) or sa == sb or min(sa,sb)<0:
                status = 'invalid_map'
            elif conflict or set(sides[a]) & set(sides[b]):
                status = 'team_conflict'
            elif any(len(v)!=len(set(v)) for v in sides.values()):
                status = 'duplicate_player'
            elif any(len(v)!=5 for v in sides.values()):
                status = 'not_five_each'
            elif any(pid not in players or pid<=0 for v in sides.values() for pid in v):
                status = 'unknown_id'
            else:
                status = 'ok'
            c[status] += 1
            if status!='ok':
                rejects[year,status] += 1
            for tid, opp in ((a,b),(b,a)):
                k = year,tid
                ids = sorted(sides[tid])
                group = key_ids(ids)
                names = ' / '.join(players.get(pid) or str(pid) for pid in ids)
                w.writerow([day,mid,game,tid,opp,status,group,names,int(k in teams)])
                if k not in teams:
                    continue
                if status!='ok':
                    excluded[k]+=1
                    continue
                counts[k][group]+=1
                labels[k,group] = names
    detail, comparison, summary = [], [], []
    for k,r in sorted(teams.items()):
        year,tid=k
        prefix=[year,tid,r['last_name']]
        freq=counts[k]
        total=sum(freq.values())
        from_old=sum(old[k,g] for g in freq)
        best=max(freq.values(),default=0)
        leaders=[g for g,n in freq.items() if n==best]
        lead=leaders[0] if len(leaders)==1 else ''
        for g,n in freq.most_common():
            detail.append(prefix+[g if not g.startswith('nick:') else '',labels[k,g],old[k,g],
                                  n-old[k,g],n,int(n==best)])
        if not freq:
            state='no_data'
        elif not lead:
            state='map_tie'
        elif lead.startswith('nick:'):
            state='check_names'
        elif not weekly[k]:
            state='no_weekly_five'
        else:
            match=lead in {key_ids(ids) for ids in weekly[k]}
            if len(weekly[k])>1:
                state='one_of_ties' if match else 'outside_ties'
            else:
                state='agree' if match else 'different'
        c=sums[year]
        c['teams']+=1
        c['covered']+=int(total>0)
        c['new_source_teams']+=int(total>from_old)
        c[state]+=1
        comparison.append(prefix+['gap' if year==2023 else 'sample',state,r['candidate_names'],
                                  labels.get((k,lead),''),best or '',len(leaders),from_old,
                                  total-from_old,total,excluded[k]])
    write(folder,'comparison','year team_id team coverage result weekly_names map_leader_names lead_maps n_leaders early_maps new_maps linked_maps excluded_new_maps',comparison)
    write(folder,'lineups','year team_id team player_ids names early_maps new_maps maps is_leader',detail)
    write(folder,'exceptions','year reason maps',[[*key,v] for key,v in sorted(rejects.items())])
    fields='maps ok teams new_source_teams covered agree different map_tie no_weekly_five one_of_ties outside_ties check_names no_data'
    print('年份 | 新来源地图 | 双方完整五人 | 合并后有候选的战队赛季 | 与周榜唯一候选一致 | 不同')
    for year in YEARS:
        c=sums[year]
        summary.append([year]+[c[x] for x in fields.split()])
        print(f"{year} | {c['maps']:,} | {c['ok']:,} | {c['covered']}/{c['teams']} | {c['agree']} | {c['different']}")
    write(folder,'summary','year '+fields,summary)
    audit_2025(folder)
    (folder/'README.md').write_text(f"""# 年度阵容补充核对

仅供内部核验。数据源 https://github.com/{REPO}/tree/{COMMIT} 的 cs2_predictor.db
SHA-256 {SHA}。未运行第三方代码。原始数据库与衍生数据的再分发授权未确认。
周榜来自 setup_cs.py 和 annual_teams.py。旧资料来源、推断方式见 ../map_check/README.md。

- summary.csv 前两项按新来源的不同比赛编号和地图名计数。2023 年只新增 10 月 4 日起的数据。2024、2025 年有跨全年样本，未证实完整。ok 要求两队各五个不同且可查的选手编号，双方无重叠，并排除无效地图、比分及归属冲突。异常地图不计入双方，原因见 exceptions.csv。
- evidence.csv 为新来源的分队明细，一图两行。match_id 是比赛编号，不能与旧表的 mapstatsid 关联。队名和昵称可能变化，以编号为准。in_annual 表示是否属于现有年度候选池。保留其他战队的比赛证据，不据此自动扩大年度池。
- comparison.csv 比较已有战队赛季的两种候选。2023 年合并截至 7 月 13 日的旧样本和 10 月 4 日起的新样本。7 月 14 日至 10 月 3 日空缺。旧数据中可推定的五个编号参与合并，只有昵称的另列。early_maps、new_maps 分列两来源可用的图数。excluded_new_maps 是该队在新来源被排除的图数，不含数据源本身缺失的地图。
- lineups.csv 按五个选手编号的无序组合统计。is_leader=1 包括全部并列第一。地图数并列时需另查重大赛事，暂不决定。姓名顺序不代表分工。
- agree 和 different 仅比较双方各自唯一且能对应编号的候选。map_tie 为图数并列，no_weekly_five 为缺周榜完整五人组，one_of_ties 和 outside_ties 指是否命中周榜并列之一，check_names 为领先组合只有昵称，no_data 为无可用五人组。covered 包含任意可用五人组，不代表已确定主力。
- sample_2025.csv 单独试算三名选手的对手排名，不限制己方。prior 用比赛日前最近一期，same_day_allowed 允许使用比赛当天的榜单。两者都未核实发布时间。unknown 表示未找到对手排名，over_7_days 为榜单距比赛超过七天的图数，已含在各类中。reference_top50 引用已有核对样本。图数相同不保证地图集合或统计标准完全一致。
- 阵容统计涵盖全部对手。未计算年度对 TOP50 的 Rating、Z-score 或概率，不替代第四版的评分基准。
""",encoding='utf-8')


if __name__=='__main__':
    if not OLD.is_file():
        raise SystemExit('请先在同一目录运行 check_map_lineups.py。')
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        run(Path(tmp), download())
        for f in Path(tmp).iterdir():
            f.replace(OUT/f.name)
    print('EXTEND OK | 结果在 cs_data/map_extension/。2023-07-14 至 2023-10-03 仍缺数据。')
