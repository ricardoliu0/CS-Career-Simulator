"""第四版第 48 条：用第三方逐图记录交叉检查周榜。Python 3.9+，无需安装依赖。
把本文件放在 annual_teams.py 旁边，运行 python3 check_map_lineups.py。
不访问 HLTV、不上传数据，不改动已有的核心库或候选名单。
"""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import io
import re
import shutil
import sqlite3
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent / 'cs_data'
CACHE = BASE / 'map_sources'
OUT = BASE / 'map_check'
REV = 'ce8a5f242a768c5698f8068828eeedc4fc134db1'
REPO = 'tedtay/CS-GO-Pro-Matches-Comprehensive-Dataset'
HASH = {
    'historic_games_list.csv': 'f1db508f0db9311ecd58b83b3477baada1dec1a535fff751569778c6afdc42d9',
    'game_data_rh.csv': 'c48c793845b64331c3dd2aaad08d004ba29cac0fb7bc2734fde41012e1a2d258',
}


def clean(s):
    return ' '.join(s.split()).casefold()


def checked(z):
    files = {}
    for key, expected in HASH.items():
        names = [n for n in z.namelist() if n.endswith('/scraped_data/' + key)]
        if len(names) != 1 or z.getinfo(names[0]).file_size > 90_000_000:
            raise ValueError('源文件结构异常 ' + key)
        h = hashlib.sha256()
        with z.open(names[0]) as f:
            for block in iter(lambda: f.read(1024 * 1024), b''):
                h.update(block)
        if h.hexdigest() != expected:
            raise ValueError('源文件校验失败 ' + key)
        files[key] = names[0]
    return files


def get_archive():
    CACHE.mkdir(exist_ok=True)
    dest = CACHE / 'tedtay.zip'
    if not dest.exists():
        print('正在从 GitHub 下载逐图资料（约 60 MB），首次运行可能需要几分钟…', flush=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            p = Path(tmp) / 'download.zip'
            with urlopen(f'https://codeload.github.com/{REPO}/zip/{REV}', timeout=180) as src, p.open('wb') as f:
                shutil.copyfileobj(src, f)
            with ZipFile(p) as z:
                checked(z)
            p.replace(dest)
    return dest


def read_maps(z, path, key):
    data, duplicates = {}, 0
    with z.open(path) as src, io.TextIOWrapper(src, encoding='utf-8-sig', newline='') as text:
        reader = csv.reader(text)
        header = next(reader)
        fields = (['date_ymd','team1','team2','map_name_short','event_name'] if key.startswith('historic')
                  else [f'team{side}_p{i}_name' for side in (1, 2) for i in range(1, 6)])
        indices = [header.index(f) for f in fields]
        link = header.index('game_link')
        for row in reader:
            mid = int(re.search(r'/mapstatsid/(\d+)', row[link]).group(1))
            value = tuple(row[i].strip() for i in indices)
            if mid in data:
                if data[mid] != value:
                    raise ValueError(f'同一地图 ID 内容冲突 {mid}')
                duplicates += 1
            data[mid] = value
    print(f'{key} | 唯一地图 ID {len(data):,}，重复行 {duplicates:,}')
    return data


def read_annual(name):
    with (BASE / 'annual' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def references():
    annual = {(int(r['year']), int(r['team_id'])): r for r in read_annual('annual_teams')
              if 2016 <= int(r['year']) <= 2025}
    week = defaultdict(set)
    for row in read_annual('weekly_lineups'):
        if row['is_leader'] == '1':
            week[int(row['year']), int(row['team_id'])].add(tuple(sorted(map(int, row['player_ids'].split('|')))))
    names, players = defaultdict(set), defaultdict(set)
    db = sqlite3.connect((BASE / 'cs_history.sqlite').as_uri() + '?mode=ro', uri=True)
    try:
        for y, tid, name in db.execute('SELECT DISTINCT substr(snapshot_date,1,4),team_id,team_name FROM team_week'):
            names[int(y), clean(name)].add(tid)
        for y, tid, pid, nick in db.execute('SELECT DISTINCT substr(snapshot_date,1,4),team_id,player_id,nickname FROM roster_week'):
            players[int(y), tid, clean(nick)].add(pid)
    finally:
        db.close()
    for year in range(2016, 2024):
        if names.get((year,"nip")) == {4411}:
            names[year, "ninjas in pyjamas"].add(4411)
    return annual, week, names, players


def write(folder, name, fields, rows):
    with (folder / (name + '.csv')).open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(fields.split())
        w.writerows(rows)


def run(folder):
    annual, week, names, players = references()
    with ZipFile(get_archive()) as z:
        files = checked(z)
        meta, boxes = [read_maps(z, files[k], k) for k in HASH]
        license_path = next(n for n in z.namelist() if n.endswith('/LICENSE.txt'))
        (folder / 'source_LICENSE.txt').write_bytes(z.read(license_path))
    if not boxes.keys() <= meta.keys():
        raise ValueError('部分地图没有比赛日期。')
    sample_end = max(v[0] for v in meta.values())
    combos = defaultdict(Counter)
    missing = Counter()
    orientation = Counter()
    orientations_by_map = defaultdict(set)
    display = {}
    unresolved = Counter()
    bounds = {}
    with (folder / 'map_evidence.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow('date mapstatsid event map team_id team opponent status player_names inferred_ids orientation hits_first hits_second'.split())
        for mid, (day, a, b, game_map, event) in meta.items():
            y = int(day[:4])
            if not 2016 <= y <= 2023:
                continue
            blocks = (boxes[mid][:5], boxes[mid][5:]) if mid in boxes else ((), ())
            assignments = []
            for side, (team, opp) in enumerate(((a, b), (b, a))):
                ids = names.get((y, clean(team)), set())
                if len(ids) != 1:
                    unresolved[y, team] += 1
                    continue
                tid = next(iter(ids))
                k = (y, tid)
                if k not in annual:
                    continue
                # Compare both nickname blocks independently. Never assume team1 denotes block 1.
                def hits(block):
                    return len({next(iter(pool)) for nick in block
                                for pool in [players.get((y,tid,clean(nick)),set())] if len(pool)==1})
                scores = [hits(b) for b in blocks]
                winner = int(scores[1] > scores[0])
                accepted = max(scores) >= 3 and abs(scores[0]-scores[1]) >= 2
                assignments.append((tid,side,team,opp,winner,accepted,scores))
            conflict = len(assignments)==2 and all(x[5] for x in assignments) and assignments[0][4]==assignments[1][4]
            for tid,side,team,opp,winner,accepted,scores in assignments:
                k = (y,tid)
                accepted = accepted and not conflict
                nicks = blocks[winner] if accepted else ()
                raw = tuple(clean(n) for n in nicks)
                direction = ('as_listed' if side == winner else 'reversed') if accepted else 'unknown'
                if accepted:
                    orientations_by_map[mid].add(direction)
                orientation[direction] += 1
                label = ' / '.join(nicks)
                inferred = ''
                if len(set(raw)) != 5 or any(n in ('','-','?','unknown','n/a') for n in raw):
                    missing[k] += 1
                    state = 'side_conflict' if conflict else ('no_box' if mid not in boxes else ('invalid_five' if nicks else 'unclear_side'))
                else:
                    pool = [players.get((y,tid,n),set()) for n in raw]
                    mapped = tuple(sorted(next(iter(p)) for p in pool if len(p) == 1))
                    if len(set(mapped)) == 5:
                        inferred = '|'.join(map(str,mapped))
                        group = ('inferred', mapped)
                    else:
                        group = ('names_only', tuple(sorted(raw)))
                    state = group[0]
                    combos[k][group] += 1
                    display[k,group] = label
                    s,e = bounds.get((k,group),(day,day))
                    bounds[k,group] = min(s,day),max(e,day)
                writer.writerow([day,mid,event,game_map,tid,team,opp,state,label,inferred,direction,*scores])
    if any(len(v)>1 for v in orientations_by_map.values()):
        raise ValueError("同一地图双方归属矛盾，需要复核。")
    print("按战队侧计数 | 原顺序",orientation['as_listed'],"反向",orientation['reversed'],"未判定",orientation['unknown'])
    full, groups, stats = [], [], defaultdict(Counter)
    for k, row in annual.items():
        y, tid = k
        freq = combos[k]
        best = max(freq.values(), default=0)
        winners = [g for g in freq if freq[g] == best]
        lead = winners[0] if len(winners)==1 else None
        for g, n in freq.most_common():
            groups.append([y,tid,row['last_name'],g[0],display[k,g],
                           '|'.join(map(str,g[1])) if g[0]=='inferred' else '',n,*bounds[k,g],int(n==best)])
        if y > 2023:
            state = 'outside_source'
        elif not winners:
            state = 'no_linked_five'
        elif not lead:
            state = 'map_tie'
        elif lead[0] != 'inferred':
            state = 'check_names'
        elif not week[k]:
            state = 'no_weekly_five'
        elif len(week[k]) > 1:
            state = 'one_of_ties' if lead[1] in week[k] else 'outside_ties'
        elif lead[1] not in week[k]:
            state = 'different'
        else:
            state = 'agree'
        stats[y][state] += 1
        count = sum(freq.values())
        margin = best - (freq.most_common(2)[1][1] if len(freq)>1 else 0)
        full.append([y,tid,row['last_name'], 'none' if y>2023 else 'partial' if y==2023 else 'calendar_span',
                     state,row['status'],row['candidate_names'],row['lead_weeks'],
                     display[k,lead] if lead else '',best if count else '',count if y<=2023 else '',
                     missing[k] if y<=2023 else '',len(winners) if count else '',
                     '|'.join(map(str,lead[1])) if lead and lead[0]=='inferred' else '',margin if count else ''])
    write(folder,'comparison','year team_id team source_span result weekly_status weekly_names weekly_lead_weeks map_leader_names lead_maps linked_maps missing_or_invalid_maps tied_map_leaders inferred_leader_ids lead_margin',full)
    write(folder,'map_lineups','year team_id team identity player_names inferred_ids maps first_date last_date is_map_leader',groups)
    write(folder,'unlinked_teams','year source_team map_sides',
          [[y,team,n] for (y,team),n in unresolved.most_common()])
    fields = 'agree different one_of_ties outside_ties map_tie check_names no_weekly_five no_linked_five outside_source'
    write(folder,'summary','year teams '+fields,[[y,sum(s.values()),*[s[f] for f in fields.split()]] for y,s in sorted(stats.items())])
    if sum(sum(c.values()) for c in combos.values()) != sum(g[6] for g in groups):
        raise ValueError('地图数量核对失败')
    for lo,hi in [(2016,2022),(2023,2023)]:
        counts = sum((stats[y] for y in range(lo,hi+1)),Counter())
        period = str(lo) if lo == hi else f'{lo}–{hi}'
        print(f'{period} | 共 {sum(counts.values())} 个战队赛季 | 有五人组 {sum(counts.values())-counts["no_linked_five"]} | 两种唯一候选一致 {counts["agree"]} | 不同 {counts["different"]}')
    print(f'MAP CHECK OK | 数据截至 {sample_end}，缺逐图名单的地图 ID 共 {len(meta)-len(boxes):,} 个（全来源）。')
    (folder/'README.md').write_text(NOTES,encoding='utf8')


NOTES = f"""# 年度五人组交叉核查

来源为 https://github.com/{REPO}/tree/{REV} 下 scraped_data 的两张表。周榜和战队 ID 来自 setup_cs.py 生成的数据库。结果仅用于项目内部核对。按地图 ID 去重，用源表日期按自然年分组，比赛双方各计一次。不筛对手强度。2023 年只到 7 月 13 日，2024–2025 年无数据。2016–2022 年跨全年，仍可能漏图。

- comparison.csv 逐队对照。先看 result 为 different 的行。weekly_lead_weeks 为周榜出现期数，lead_maps 为来源中最多同场图数，linked_maps 是该队能组成五人的地图数，missing_or_invalid_maps 是已匹配队名但缺少有效五人或无法判断归属的图数，lead_margin 为第一组领先第二组的图数（仅一组时对零计算）。并列保留全部候选，不填唯一名单。
- map_lineups.csv 保留全部组合与图数，map_evidence.csv 给出单图证据，可按 mapstatsid 复查。unlinked_teams.csv 包含周榜未收录的低排名队伍和可能的别名，不能一律判为错误。
- summary.csv 的结果互斥。agree 表示两种唯一候选相同，different 表示不同，one_of_ties 表示命中周榜并列组合之一，outside_ties 表示与周榜所有并列组合不同。map_tie 是同场图数并列，需再核对重大赛事。check_names 表示第一组的身份待核，no_weekly_five 表示缺周榜五人组，no_linked_five 表示无可关联的五人记录，outside_source 表示超出来源时间范围。
- 队名经大小写和空格归一化后在当年唯一才关联，另将 Ninjas in Pyjamas 与当年的 NIP（4411）对应。赛程的队伍顺序可能与逐图表不一致。用当年同队周榜昵称分别检查两侧，每侧只计算唯一对应的不同编号。较多的一侧至少命中 3 人且比另一侧多 2 人及以上时才采用，双方争用同一侧时两者均记为 side_conflict，未达标记为 unclear_side，不计入组合。hits_first 和 hits_second 为两侧命中数，reversed 表示按相反顺序关联。该筛选可能漏掉之前从未上周榜的阵容，结果是可匹配样本中的候选。五个昵称都能在同年同队唯一对应五个不同 ID 时，标为 inferred 并按推定编号合并。其余完整组合按五个昵称单独计数，标为 names_only。昵称顺序不对应 T 方分工。重名、别名、源表两侧顺序、缺图仍需复核。不能据此确定官方主阵容，不能用单图评分均值替代年度 TOP50 Rating。
- 本工具只重新生成 cs_data/map_check 中同名文件。手工复核请另存，缓存保存在 cs_data/map_sources。来源项目附带的许可文本见 source_LICENSE.txt，第三方数据再分发范围需另行核实。
"""

if __name__ == '__main__':
    if not (BASE/'annual'/'annual_teams.csv').exists():
        raise SystemExit('请先运行 python3 setup_cs.py 和 python3 annual_teams.py。')
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        run(Path(tmp))
        for item in Path(tmp).iterdir():
            item.replace(OUT / item.name)
    print('输出已保存到 cs_data/map_check/，原周榜文件未改动。')
