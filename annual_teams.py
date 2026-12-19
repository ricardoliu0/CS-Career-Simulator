"""年度队伍与周榜候选五人组。Python 3.9+，离线运行，只读 cs_history.sqlite。
在仓库根目录运行 python3 annual_teams.py。只更新 cs_data/annual/ 的生成文件。
"""
import csv
import sqlite3
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent / "cs_data"
SOURCE = BASE / "cs_history.sqlite"
OUTPUT = BASE / "annual"
NOTES = """# 年度队伍与候选阵容

来源是 setup_cs.py 建立的 cs_history.sqlite，周榜来自 https://github.com/julienc91/hltv-ranking/tree/rankings 。
这些表按周榜统计，不能用来代替年度同场地图数。按第四版第 48 条，年度主阵容认定需另外核实一起打图最多的完整五人组，并列时看重大赛事出场。周榜不能确认 T 方位置和 IGL。决赛按当届名单处理。

- annual_teams.csv 每年每个曾被观测到进入前 100 的队伍一行。year 与 team_id 联合标识。last_name 是年内最后一次出现的名称。first_top100、last_top100 和 top100_weeks 仅限进前 100 的记录。observed_weeks 与完整名单计数使用该队该年所有可见周榜，包括跌出前 100 后的记录。best_rank 是观测到的最好名次。top100_depth_weeks 统计当年列满 100 队的快照数。未观察到不等于不合格。
- weekly_lineups.csv 收录所有完整的五人组合。按选手编号排序，忽略页面顺序。is_leader=1 指观测次数最多的组合，并列全部保留。team 表中的唯一候选仅在独占第一时填入。单周只出现一次也保留，由 lead_weeks 标注样本量。first_seen 至 last_seen 之间可能断开。
- player_weeks.csv 保留各队当年每名选手上榜的起止日期及出现期数，包含不满五人的周记录。日期不是合同日期。昵称使用该队该年最后一次出现时的写法。
- yearly_summary.csv 列出每年收录范围及候选状态。2015 仅作开局参考，2016–2025 属于首次出道窗口，2026 只延续已有生涯。2024-09-09 以前每期最多 30 队，早期不能据此还原全部前 100 队。

status 三种取值为 unique（独占周榜第一）、tie（并列）、missing（没有完整五人组）。三类都还需要实际同场图数核验。所有 CSV 为 UTF-8。重复执行时会重新生成同名文件，人工校对结果请另存。
"""


def roster_fields(ids, names):
    return ["|".join(map(str, ids)), " / ".join(names[i] for i in ids)]


def collect(db):
    coverage = {yr: (n, full) for yr, n, full in db.execute(
        "SELECT year,snapshots,top100_weeks FROM yearly_coverage ORDER BY year")}
    target = {(yr, tid): (first, last, best, weeks)
              for yr, tid, first, last, best, weeks in db.execute("SELECT * FROM observed_top100")}
    teams, lineups, players = [], [], []
    years = defaultdict(Counter)
    query = """
        SELECT s.year,t.team_id,t.snapshot_date,t.team_name,t.rank,t.listed_players,
               r.player_id,r.nickname
        FROM team_week t JOIN snapshots s USING(snapshot_date)
        LEFT JOIN roster_week r USING(snapshot_date,team_id)
        ORDER BY s.year,t.team_id,t.snapshot_date,r.list_order
    """
    from itertools import groupby
    for key, rows in groupby(db.execute(query), lambda row: row[:2]):
        if key not in target:
            continue
        year, tid = key
        first, last, best, top_weeks = target[key]
        names, individual, combos = {}, defaultdict(list), defaultdict(list)
        seen, top_dates = [], []
        complete = 0
        for day, records in groupby(rows, lambda row: row[2]):
            week = list(records)
            team, rank, listed = week[0][3:6]
            seen.append(day)
            if rank <= 100:
                top_dates.append(day)
            members = {row[6]: row[7] for row in week if row[6] is not None}
            if len(members) != listed:
                raise ValueError(f"名单人数不符 {day} team_id={tid}")
            names.update(members)
            for pid in members:
                individual[pid].append(day)
            if len(members) == 5:
                combos[tuple(sorted(members))].append(day)
                complete += 1
        if (top_dates[0], top_dates[-1], len(top_dates)) != (first, last, top_weeks):
            raise ValueError(f"观测日期不符 {key}")
        high = max(map(len, combos.values()), default=0)
        leaders = [ids for ids, dates in combos.items() if len(dates) == high]
        status = "missing" if not leaders else "unique" if len(leaders) == 1 else "tie"
        years[year][status] += 1
        candidate = roster_fields(leaders[0], names) if status == "unique" else ["", ""]
        teams.append([year, tid, team, best, first, last, top_weeks, len(seen), complete,
                      len(combos), high, status, *candidate, *coverage[year]])
        for ids, dates in sorted(combos.items(), key=lambda item: (-len(item[1]), item[0])):
            lineups.append([year, tid, team, *roster_fields(ids, names), len(dates),
                            dates[0], dates[-1], int(len(dates) == high)])
        for pid, dates in sorted(individual.items()):
            players.append([year, tid, team, pid, names[pid], len(dates), dates[0], dates[-1]])
    if len(teams) != len(target):
        raise ValueError("有队伍未能关联到周榜。")
    teams.sort(key=lambda t: (t[0], t[3], t[1]))
    summary = []
    for y, scope in coverage.items():
        counts = years[y]
        summary.append([y, *scope, sum(counts.values()), counts["unique"], counts["tie"], counts["missing"]])
    return {
        "annual_teams": ("year team_id last_name best_rank first_top100 last_top100 top100_weeks observed_weeks complete_weeks lineup_count lead_weeks status candidate_ids candidate_names snapshots top100_depth_weeks", teams),
        "weekly_lineups": ("year team_id last_name player_ids player_names weeks first_seen last_seen is_leader", lineups),
        "player_weeks": ("year team_id last_name player_id nickname weeks first_seen last_seen", players),
        "yearly_summary": ("year snapshots top100_depth_weeks observed_teams unique_candidate tied_candidates missing_complete", summary),
    }


def main():
    if not SOURCE.is_file():
        raise SystemExit("未找到核心数据库。请将脚本放在 setup_cs.py 旁边并先运行 python3 setup_cs.py。")
    db = sqlite3.connect(SOURCE.as_uri() + "?mode=ro", uri=True)
    try:
        tables = collect(db)
    finally:
        db.close()
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as temp:
        for name, (header, rows) in tables.items():
            with (Path(temp) / (name + ".csv")).open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(header.split())
                writer.writerows(rows)
        (Path(temp) / "README.md").write_text(NOTES, encoding="utf-8")
        for f in Path(temp).iterdir():
            f.replace(OUTPUT / f.name)
    print("年份 | 周榜 | 列满100队的期数 | 观测队伍 | 唯一候选 | 并列 | 缺五人组")
    for row in tables["yearly_summary"][1]:
        print(*row, sep=" | ")
    counts = Counter(t[11] for t in tables["annual_teams"][1] if 2016 <= t[0] <= 2025)
    print(f"ANNUAL OK | 2016–2025 共 {sum(counts.values())} 个战队赛季，"
          f"唯一候选 {counts['unique']}，并列 {counts['tie']}，缺完整五人组 {counts['missing']}")
    print("结果在 cs_data/annual/。周榜候选仍需同场图数核验。")


if __name__ == "__main__":
    main()
