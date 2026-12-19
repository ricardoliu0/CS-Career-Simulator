"""CS 生涯转盘 ｜ 私有仓库用的历史数据初始化工具（Python 3.9+，仅用标准库）。
在 Codespaces 仓库根目录运行 python3 setup_cs.py。只从 GitHub 下载固定版本的周榜。
不会访问 HLTV 或上传文件。含项目参考数据，公开仓库前请先分离数据与许可。
"""
from datetime import date
from pathlib import Path
import csv
import hashlib
import json
import re
import shutil
import sqlite3
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

REVISION = "63c4d184baaa62a07d8bea03971ddadccff6f6c2"
URL = "https://codeload.github.com/julienc91/hltv-ranking/zip/" + REVISION
EXPECTED_HASH = "d79ddfa2a8e715dfc2a6b103414e1e945d09380b883fb8eebb731204dffb24e2"
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "cs_data"
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE snapshots(snapshot_date TEXT PRIMARY KEY,year INT,team_count INT,rosters_with_5 INT,top50_listed INT,top100_listed INT,gap_days INT);
CREATE TABLE team_week(snapshot_date TEXT REFERENCES snapshots,team_id INTEGER,rank INTEGER,team_name TEXT,points INTEGER,rank_change INTEGER,listed_players INT,PRIMARY KEY(snapshot_date,team_id),UNIQUE(snapshot_date,rank));
CREATE TABLE roster_week(snapshot_date TEXT,team_id INTEGER,list_order INT,player_id INTEGER,nickname TEXT,country_code TEXT,PRIMARY KEY(snapshot_date,team_id,list_order),FOREIGN KEY(snapshot_date,team_id) REFERENCES team_week);
CREATE TABLE rating_check(year INT,player_id INT,nickname TEXT,rating_version TEXT,maps_vs_top50 INT,rating_vs_top50 REAL,source_url TEXT,PRIMARY KEY(year,player_id,rating_version));
CREATE TABLE roles_2024(steamid TEXT PRIMARY KEY,player_name TEXT,team_clan_name TEXT,map_count INT,role_t TEXT,role_overall TEXT,igl_hint TEXT);
CREATE TABLE country_weights(continent TEXT,country_or_region TEXT PRIMARY KEY,source_count INT,continent_pct REAL,within_continent_pct REAL,overall_pct REAL,english_group TEXT);
CREATE INDEX by_team ON team_week(team_id,snapshot_date);
CREATE INDEX by_player ON roster_week(player_id,snapshot_date);
CREATE VIEW yearly_coverage AS SELECT year,min(snapshot_date) first_snapshot,max(snapshot_date) last_snapshot,count(*) snapshots,min(team_count) min_depth,max(team_count) max_depth,sum(top50_listed) top50_weeks,sum(top100_listed) top100_weeks,sum(team_count) team_rows,sum(rosters_with_5) five_listed FROM snapshots GROUP BY year;
CREATE VIEW observed_top100 AS SELECT cast(substr(snapshot_date,1,4) as integer) AS year,team_id,min(snapshot_date) first_observed,max(snapshot_date) last_observed,min(rank) best_observed_rank,count(*) listed_weeks FROM team_week WHERE rank<=100 GROUP BY year,team_id;
"""
TABLES = {"snapshots": 583, "team_week": 43400, "roster_week": 210051,
          "roles_2024": 306, "rating_check": 8, "country_weights": 71}


def check(db):
    for name, expected in TABLES.items():
        count = db.execute("SELECT COUNT(*) FROM " + name).fetchone()[0]
        if count != expected:
            raise ValueError(f"{name} 应有 {expected} 行，实际 {count} 行。")
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("SQLite 完整性检查未通过。")


def read_weekly(db, archive):
    digest = hashlib.sha256()
    previous = None
    with ZipFile(archive) as z:
        for filename in sorted(z.namelist()):
            if not re.fullmatch(r"[^/]+/[0-9]{4}/[0-9]{4}-[0-9]{2}-[0-9]{2}\.json", filename):
                continue
            if z.getinfo(filename).file_size > 2_000_000:
                raise ValueError("周榜文件大小异常。")
            raw = z.read(filename)
            digest.update(raw)
            data = json.loads(raw)
            day = data["date"]
            current = date.fromisoformat(day)
            teams = data["teams"]
            size = len(teams)
            if Path(filename).stem != day or [t["rank"] for t in teams] != list(range(1, size+1)):
                raise ValueError("日期或名次不匹配 " + day)
            db.execute("INSERT INTO snapshots VALUES(?,?,?,?,?,?,?)", (
                day, current.year, size, sum(len(t["players"]) == 5 for t in teams),
                size >= 50, size >= 100, (current-previous).days if previous else None))
            previous = current
            for team in teams:
                tid = int(team["url"].split("/")[4])
                db.execute("INSERT INTO team_week VALUES(?,?,?,?,?,?,?)", (
                    day, tid, team["rank"], team["name"], team["points"],
                    team["change"], len(team["players"])))
                db.executemany("INSERT INTO roster_week VALUES(?,?,?,?,?,?)", (
                    (day, tid, i, int(p["url"].split("/")[4]), p["name"], p["country_code"])
                    for i, p in enumerate(team["players"], 1)))
    if digest.hexdigest() != EXPECTED_HASH:
        raise ValueError("周榜内容校验未通过，未保存。")


def main():
    if OUTPUT.exists():
        path = OUTPUT / "cs_history.sqlite"
        if not path.is_file():
            raise SystemExit("cs_data 已存在但缺少数据库。请先检查此目录，未覆盖任何文件。")
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            check(db)
            print("CS DATA OK | 已有数据库通过检查，未覆盖。")
        finally:
            db.close()
        return
    ignore = ROOT / ".gitignore"
    rule = "/cs_data/"
    if not ignore.exists() or rule not in ignore.read_text(encoding="utf-8").splitlines():
        with ignore.open("a", encoding="utf-8") as out:
            out.write("\n# Local CS database and exports\n" + rule + "\n/.cs-build-*/\n")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".cs-build-") as work:
        base = Path(work)
        archive = base / "weekly.zip"
        print("正在从 GitHub 获取周榜，请稍候…", flush=True)
        with urlopen(URL, timeout=120) as response, archive.open("wb") as handle:
            shutil.copyfileobj(response, handle)
        out = base / "data"
        out.mkdir()
        db = sqlite3.connect(out / "cs_history.sqlite")
        try:
            db.executescript(SCHEMA)
            with db:
                read_weekly(db, archive)
                for name, rows in REFERENCE.items():
                    placeholders = ",".join("?" for column in rows[0])
                    db.executemany(f"INSERT INTO {name} VALUES ({placeholders})", rows)
            check(db)
            print("年份 | 期数 | 覆盖至少 50 队的期数")
            for row in db.execute("SELECT year,snapshots,top50_weeks FROM yearly_coverage ORDER BY year"):
                print(*row, sep=" | ")
            for name in [*TABLES, "observed_top100", "yearly_coverage"]:
                result = db.execute("SELECT * FROM " + name)
                with (out / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow([col[0] for col in result.description])
                    writer.writerows(result)
        finally:
            db.close()
        (out / "README.md").write_text(NOTES, encoding="utf8")
        out.rename(OUTPUT)
    print("CS DATA OK | 583 期周榜，43,400 条战队记录，210,051 条队员记录")
    print("数据库已生成于 cs_data/cs_history.sqlite，暂未建立年度 TOP50 评分基准。")


NOTES = """# CS 生涯转盘 · 历史数据（内部核对）
周榜来源 https://github.com/julienc91/hltv-ranking/tree/63c4d184baaa62a07d8bea03971ddadccff6f6c2
2015-10-01 到 2026-12-14，共 583 期。提取队伍、选手编号和周榜字段。
2024-09-09 以前每期最多 30 队，缺失排名保持未知。周名单不能替代共同出场最多的五人组。
observed_top100 仅为曾观测到的队伍。yearly_coverage 记录覆盖度。list_order 无位置含义。
国籍权重来自第四版附录 C，单位为百分数。rating_check 仅含交接包 8 条样本，不可据此标准化。
roles_2024 源自 Jamie Packer 的 CS2 Playstyle & Roles Dataset (2024)，
标签来自 Harry Richards (@NER0cs) 的 Positions Database，采用 CC BY 4.0。
https://github.com/Jamie-Packer/cs2-playstyle-dataset-2024
https://creativecommons.org/licenses/by/4.0/
交接包选列并整理 IGL 线索，本脚本将它们导入 SQLite 和 CSV。Steam ID 按文本处理，勿当作 HLTV ID。
本脚本与数据只供项目内部核对。公开前请核实各来源的使用与分发权限。
"""
# 交接资料中的小表，明文保存，便于离线核对。
REFERENCE = {
    'rating_check': [
        [2016, 7131, 'BnTeT', '2.0', 13, 1.23, 'https://www.hltv.org/stats/players/7131/bntet?startDate=2016-01-01&endDate=2016-12-31'],
        [2023, 11893, 'ZywOo', '2.0', 128, 1.31, 'https://www.hltv.org/stats/players/11893/zywoo?startDate=2023-01-01&endDate=2023-12-31'],
        [2025, 21167, 'donk', '3.0', 157, 1.43, 'https://www.hltv.org/stats/players/21167/donk?startDate=2025-01-01&endDate=2025-12-31'],
        [2025, 11893, 'ZywOo', '3.0', 198, 1.34, 'https://www.hltv.org/stats/players/11893/zywoo?startDate=2025-01-01&endDate=2025-12-31'],
        [2025, 11816, 'ropz', '3.0', 198, 1.18, 'https://www.hltv.org/stats/players/11816/ropz?startDate=2025-01-01&endDate=2025-12-31'],
        [2025, 16693, 'flameZ', '3.0', 198, 1.13, 'https://www.hltv.org/stats/players/16693/flamez?startDate=2025-01-01&endDate=2025-12-31'],
        [2025, 18462, 'mezii', '3.0', 198, 1.09, 'https://www.hltv.org/stats/players/18462/mezii?startDate=2025-01-01&endDate=2025-12-31'],
        [2025, 7322, 'apEX', '3.0', 198, 0.93, 'https://www.hltv.org/stats/players/7322/apex?startDate=2025-01-01&endDate=2025-12-31'],
    ],
    'roles_2024': [
        ['76561198047876970', 'Djoko', '3DMAX', 30, 'Spacetaker', 'Fill', None],
        ['76561198168198200', 'Ex3rcice', '3DMAX', 30, 'Lurker', 'Flex', None],
        ['76561198179538505', 'Graviti', '3DMAX', 30, 'Spacetaker', 'Spacetaker', None],
        ['76561198031890115', 'Lucky', '3DMAX', 30, 'Lurker', 'Lurker', None],
        ['76561198045739761', 'Maka', '3DMAX', 30, 'AWPer', 'AWPer', None],
        ['76561198199343350', 'buda', '9z Globant', 35, None, None, None],
        ['76561198216891576', 'dgt', '9z Globant', 35, 'Lurker', 'Lurker', None],
        ['76561198319723208', 'HUASOPEEK', '9z Globant', 35, 'Spacetaker', 'Spacetaker', None],
        ['76561198370086461', 'MartinezSa', '9z Globant', 35, 'AWPer', 'AWPer', None],
        ['76561198242950384', 'max', '9z Globant', 35, 'Spacetaker', 'IGL', '1'],
        ['76561198263656468', 'CacaNito', 'Apeks', 4, None, None, None],
        ['76561198002708642', 'jkaem', 'Apeks', 4, 'Spacetaker', None, None],
        ['76561198153651861', 'nawwk', 'Apeks', 4, 'AWPer', 'AWPer', None],
        ['76561198192927541', 'sense', 'Apeks', 4, None, None, None],
        ['76561198016194159', 'STYKO', 'Apeks', 7, None, None, None],
        ['76561198004115516', 'cadiaN', 'Astralis', 45, 'Spacetaker', 'IGL', '1'],
        ['76561197987713664', 'dev1ce', 'Astralis', 64, 'AWPer', 'AWPer', None],
        ['76561198120557348', 'jabbi', 'Astralis', 64, 'Lurker', 'Lurker', None],
        ['76561198005107817', 'Staehr', 'Astralis', 64, 'Spacetaker', 'Flex', None],
        ['76561198022365638', 'stavn', 'Astralis', 64, 'Half-Lurker', 'Spacetaker', None],
        ['76561198276087202', 'ANNIHILATION', 'ATOX', 7, None, None, None],
        ['76561198120157641', 'dobu', 'ATOX', 7, 'Half-Lurker', None, None],
        ['76561198121512116', 'kabal', 'ATOX', 7, 'Lurker', None, None],
        ['76561198874507220', 'MiQ', 'ATOX', 7, 'Half-Lurker', None, None],
        ['76561198135998371', 'yami', 'ATOX', 7, None, None, None],
        ['76561198287546191', 'deko', 'Aurora', 4, None, None, None],
        ['76561198400646282', 'KENSI', 'Aurora', 4, None, None, None],
        ['76561198146202997', 'Lack1', 'Aurora', 4, None, None, None],
        ['76561198154904607', 'Norwi', 'Aurora', 4, None, None, None],
        ['76561198350362302', 'r3salt', 'Aurora', 4, 'Lurker', 'Lurker', None],
        ['76561198304115519', 'alex666', 'B8', 7, 'Spacetaker', None, None],
        ['76561198136488014', 'cptkurtka023', 'B8', 7, None, None, None],
        ['76561199149812353', 'esenthial', 'B8', 7, 'Lurker', None, None],
        ['76561198359519930', 'headtr1ck', 'B8', 7, 'AWPer', 'AWPer', None],
        ['76561198305036904', 'npl', 'B8', 7, 'Spacetaker', 'IGL', '1'],
        ['76561198067762481', 'ADDICT', 'Bad News Kangaroos', 5, None, None, None],
        ['76561198086803740', 'BRACE', 'Bad News Kangaroos', 5, None, None, None],
        ['76561198048350311', 'damyo', 'Bad News Kangaroos', 5, None, None, None],
        ['76561198024347602', 'hazr', 'Bad News Kangaroos', 5, None, None, None],
        ['76561198068506849', 'pz', 'Bad News Kangaroos', 5, None, None, None],
        ['76561198157151718', 'KaiR0N-', 'BetBoom Team', 15, None, None, None],
        ['76561198372023214', 'Magnojez', 'BetBoom Team', 15, 'Spacetaker', 'Spacetaker', None],
        ['76561198059714128', 'nafany', 'BetBoom Team', 15, None, None, None],
        ['76561198167785069', 's1ren', 'BetBoom Team', 15, 'Lurker', 'Lurker', None],
        ['76561198059614402', 'zorte', 'BetBoom Team', 15, 'AWPer', 'AWPer', None],
        ['76561198078771373', 'JDC', 'BIG', 34, 'Spacetaker', 'Spacetaker', None],
        ['76561198170631091', 'Krimbo', 'BIG', 34, 'Lurker', 'Lurker', None],
        ['76561198178801031', 'prosus', 'BIG', 17, None, None, None],
        ['76561198172837021', 'rigoN', 'BIG', 17, None, None, None],
        ['76561197980122997', 'syrsoN', 'BIG', 34, None, None, None],
        ['76561197961491680', 'tabseN', 'BIG', 34, 'Spacetaker', 'IGL', '1'],
        ['76561198029235071', 'Cryptic', 'BOSS', 6, None, None, None],
        ['76561198162408395', 'd4rty', 'BOSS', 6, None, None, None],
        ['76561198272723319', 'FaNg', 'BOSS', 6, None, None, None],
        ['76561198336814871', 'freshie', 'BOSS', 6, None, None, None],
        ['76561197984266377', 'PwnAlone', 'BOSS', 6, None, None, None],
        ['76561198045433304', 'Ax1Le', 'Cloud9', 18, 'Lurker', 'Flex', None],
        ['76561198146207066', 'Boombl4', 'Cloud9', 18, 'Spacetaker', 'IGL', '1'],
        ['76561198044045107', 'electroNic', 'Cloud9', 98, 'Spacetaker', 'IGL', '1'],
        ['76561198028292758', 'Hobbit', 'Cloud9', 18, None, None, None],
        ['76561198121220486', 'Perfecto', 'Cloud9', 18, None, None, None],
        ['76561198066693739', 'EliGE', 'Complexity Gaming', 66, 'Spacetaker', 'Spacetaker', None],
        ['76561198306519263', 'floppy', 'Complexity Gaming', 66, 'Half-Lurker', 'Flex', None],
        ['76561198191236195', 'Grim', 'Complexity Gaming', 66, 'Half-Lurker', 'Flex', None],
        ['76561198060367310', 'hallzerk', 'Complexity Gaming', 66, 'AWPer', 'AWPer', None],
        ['76561198021715100', 'JT', 'Complexity Gaming', 66, 'Spacetaker', 'IGL', '1'],
        ['76561198047198945', 'kraghen', 'ECSTATIC', 8, None, None, None],
        ['76561198070876270', 'Nodios', 'ECSTATIC', 8, None, None, None],
        ['76561198019990506', 'Patti', 'ECSTATIC', 8, None, None, None],
        ['76561198030545997', 'Queenix', 'ECSTATIC', 8, None, None, None],
        ['76561198102263776', 'salazar', 'ECSTATIC', 8, None, None, None],
        ['76561198041416993', 'dycha', 'ENCE', 20, 'Half-Lurker', 'Lurker', None],
        ['76561198010511021', 'gla1ve', 'ENCE', 38, 'Spacetaker', 'IGL', '1'],
        ['76561198260883606', 'Goofy', 'ENCE', 27, None, None, None],
        ['76561198050922008', 'hades', 'ENCE', 20, 'AWPer', 'AWPer', None],
        ['76561198076696741', 'Kylar', 'ENCE', 27, None, None, None],
        ['76561198971718392', 'Neityu', 'ENCE', 11, 'Lurker', 'Lurker', None],
        ['76561198128931118', 'podi', 'ENCE', 18, 'AWPer', 'AWPer', None],
        ['76561198052546265', 'Calyx', 'Eternal Fire', 64, 'Lurker', 'Lurker', None],
        ['76561197967432889', 'MAJ3R', 'Eternal Fire', 64, 'Spacetaker', 'IGL', '1'],
        ['76561198812513923', 'Wicadia', 'Eternal Fire', 64, 'Lurker', 'Flex', None],
        ['76561198083485506', 'woxic', 'Eternal Fire', 64, 'AWPer', 'AWPer', None],
        ['76561198044118796', 'XANTARES', 'Eternal Fire', 64, 'Spacetaker', 'Spacetaker', None],
        ['76561198201620490', 'broky', 'FaZe Clan', 152, 'AWPer', 'AWPer', None],
        ['76561198068422762', 'frozen', 'FaZe Clan', 152, 'Half-Lurker', 'Lurker', None],
        ['76561197989430253', 'karrigan', 'FaZe Clan', 152, 'Spacetaker', 'IGL', '1'],
        ['76561197997351207', 'rain', 'FaZe Clan', 152, 'Half-Lurker', 'Flex', None],
        ['76561197991272318', 'ropz', 'FaZe Clan', 152, 'Lurker', 'Lurker', None],
        ['76561198098346710', 'aliStair', 'FlyQuest', 36, None, None, None],
        ['76561198061801241', 'dexter', 'FlyQuest', 36, 'Spacetaker', 'IGL', '1'],
        ['76561197987212623', 'INS', 'FlyQuest', 36, 'Lurker', 'Flex', None],
        ['76561198072321716', 'Liazz', 'FlyQuest', 36, 'Lurker', 'Lurker', None],
        ['76561198052888143', 'Vexite', 'FlyQuest', 34, 'Spacetaker', 'Spacetaker', None],
        ['76561199772680703', 'Vexite', 'FlyQuest', 2, 'Spacetaker', 'Spacetaker', None],
        ['76561198035581101', 'afro', 'Fnatic', 16, None, None, None],
        ['76561198028458803', 'blameF', 'Fnatic', 9, 'Spacetaker', 'Spacetaker', None],
        ['76561198013295375', 'bodyy', 'Fnatic', 16, None, None, None],
        ['76561198031651584', 'KRIMZ', 'Fnatic', 16, 'Lurker', 'Lurker', None],
        ['76561198144926364', 'kyuubii', 'Fnatic', 7, 'Lurker', 'Flex', None],
        ['76561199046478501', 'MATYS', 'Fnatic', 16, 'Lurker', 'Flex', None],
        ['76561197962148507', 'NickelBack', 'FORZE', 9, None, None, None],
        ['76561198119088041', 'SELLTER', 'FORZE', 9, 'Lurker', 'IGL', '1'],
        ['76561198365697700', 'shalfey', 'FORZE', 9, 'Spacetaker', 'IGL', '1'],
        ['76561198171689321', 'smooya', 'FORZE', 9, None, None, None],
        ['76561198872013168', 'tN1R', 'FORZE', 9, 'Lurker', 'Lurker', None],
        ['76561198043769572', 'arT', 'FURIA', 11, 'Spacetaker', 'IGL', '1'],
        ['76561198067763828', 'chelo', 'FURIA', 74, 'Spacetaker', 'Spacetaker', None],
        ['76561197960690195', 'FalleN', 'FURIA', 74, 'AWPer', 'AWPer', None],
        ['76561198058500492', 'KSCERATO', 'FURIA', 74, 'Lurker', 'Lurker', None],
        ['76561199096031141', 'kye', 'FURIA', 9, 'Lurker', 'Flex', None],
        ['76561198118646644', 'skullz', 'FURIA', 82, 'Lurker', 'Flex', None],
        ['76561198164970560', 'yuurih', 'FURIA', 74, 'Spacetaker', 'Spacetaker', None],
        ['76561197998926770', 'HooXi', 'G2 Esports', 60, 'Spacetaker', 'IGL', '1'],
        ['76561198012872053', 'huNter', 'G2 Esports', 158, 'Lurker', 'Flex', None],
        ['76561198074762801', 'm0NESY', 'G2 Esports', 155, 'AWPer', 'AWPer', None],
        ['76561198080703143', 'malbsMd', 'G2 Esports', 98, 'Spacetaker', 'Spacetaker', None],
        ['76561197999825422', 'nexa', 'G2 Esports', 75, 'Lurker', 'Lurker', None],
        ['76561198041683378', 'NiKo', 'G2 Esports', 158, 'Spacetaker', 'Lurker', None],
        ['76561197982141573', 'Snax', 'G2 Esports', 100, 'Spacetaker', 'IGL', '1'],
        ['76561197999004010', 'Stewie2K', 'G2 Esports', 15, None, None, None],
        ['76561197960499780', 'TaZ', 'G2 Esports', 3, None, None, None],
        ['76561198002942763', 'acoR', 'GamerLegion', 6, None, None, None],
        ['76561198218879055', 'aNdu', 'GamerLegion', 11, None, None, None],
        ['76561198014259134', 'FL4MUS', 'GamerLegion', 12, 'Spacetaker', 'Spacetaker', None],
        ['76561198071910365', 'isak', 'GamerLegion', 32, 'Lurker', 'Lurker', None],
        ['76561198098344244', 'Keoz', 'GamerLegion', 6, None, None, None],
        ['76561198098071693', 'sl3nd', 'GamerLegion', 18, 'AWPer', 'AWPer', None],
        ['76561198316706174', 'Tauson', 'GamerLegion', 7, 'Half-Lurker', 'Flex', None],
        ['76561198155754447', 'volt', 'GamerLegion', 24, None, None, None],
        ['76561199009468655', 'ztr', 'GamerLegion', 7, 'Spacetaker', 'IGL', '1'],
        ['76561198799340122', 'degster', 'HEROIC', 69, 'AWPer', 'AWPer', None],
        ['76561198057282432', 'kyxsan', 'HEROIC', 113, 'Spacetaker', 'IGL', '1'],
        ['76561198053126645', 'NertZ', 'HEROIC', 113, 'Half-Lurker', 'Spacetaker', None],
        ['76561198073117127', 'nicoodoz', 'Heroic', 44, 'AWPer', 'AWPer', None],
        ['76561198160709585', 'sjuush', 'HEROIC', 113, 'Lurker', 'Flex', None],
        ['76561197996678278', 'TeSeS', 'HEROIC', 113, 'Half-Lurker', 'Spacetaker', None],
        ['76561198307171910', 'decenty', 'Imperial Esports', 24, 'Lurker', 'Lurker', None],
        ['76561197983031494', 'felps', 'Imperial Esports', 24, 'Half-Lurker', 'Spacetaker', None],
        ['76561198018027263', 'HEN1', 'Imperial Esports', 25, 'AWPer', 'AWPer', None],
        ['76561198800209567', 'noway', 'Imperial Esports', 24, 'Half-Lurker', 'Flex', None],
        ['76561197996370184', 'VINI', 'Imperial Esports', 24, 'Spacetaker', 'IGL', '1'],
        ['76561198365118288', 'try', 'Imperial Sportsbet', 11, 'AWPer', 'AWPer', None],
        ['76561197961610974', 'allu', 'JANO', 6, None, None, None],
        ['76561198065606574', 'HENU', 'JANO', 6, None, None, None],
        ['76561197962710908', 'jani', 'JANO', 6, None, None, None],
        ['76561198098536184', 'Juho', 'JANO', 6, None, None, None],
        ['76561198013172503', 'sx', 'JANO', 6, None, None, None],
        ['76561199024583803', '0SAMAS', 'JiJieHao', 1, None, None, None],
        ['76561198260959350', 'dennyslaw', 'JiJieHao', 1, None, None, None],
        ['76561198037812456', 'ISSAA', 'JiJieHao', 1, None, None, None],
        ['76561198019880552', 'Kjaerbye', 'JiJieHao', 1, None, None, None],
        ['76561198422389693', 'm1N1', 'JiJieHao', 1, None, None, None],
        ['76561199543652487', 'afufu', 'Lynn Vision Gaming', 7, None, None, None],
        ['76561198816731401', 'EmiliaQAQ', 'Lynn Vision Gaming', 11, 'Lurker', None, None],
        ['76561198402229798', 'Flying', 'Lynn Vision Gaming', 7, None, None, None],
        ['76561198360407641', 'Jee', 'Lynn Vision Gaming', 4, None, None, None],
        ['76561198880299543', 'Starry', 'Lynn Vision Gaming', 4, 'Half-Lurker', None, None],
        ['76561198107240040', 'westmelon', 'Lynn Vision Gaming', 11, 'Spacetaker', None, None],
        ['76561198137783463', 'z4kr', 'Lynn Vision Gaming', 11, 'AWPer', None, None],
        ['76561198337484196', 'Lake', 'M80', 11, 'Spacetaker', 'Spacetaker', None],
        ['76561198334814829', 'reck', 'M80', 26, 'Lurker', 'Lurker', None],
        ['76561198190463461', 's1n', 'M80', 26, 'Spacetaker', 'IGL', '1'],
        ['76561198064353169', 'slaxz-', 'M80', 26, 'AWPer', 'AWPer', None],
        ['76561198183003671', 'Swisher', 'M80', 26, 'Lurker', 'Flex', None],
        ['76561198855876580', 'brnz4n', 'MIBR', 21, None, None, None],
        ['76561198388056582', 'drop', 'MIBR', 30, 'Half-Lurker', 'IGL', '1'],
        ['76561198010496342', 'exit', 'MIBR', 30, 'Lurker', 'Lurker', None],
        ['76561198061423730', 'insani', 'MIBR', 30, 'Spacetaker', 'Spacetaker', None],
        ['76561198157388473', 'Lucaozy', 'MIBR', 9, 'Half-Lurker', 'Flex', None],
        ['76561197985565685', 'saffee', 'MIBR', 30, 'AWPer', 'AWPer', None],
        ['76561198060483793', 'br0', 'Monte', 54, 'Half-Lurker', 'Flex', None],
        ['76561198126171426', 'DemQQ', 'Monte', 23, 'Lurker', 'Flex', None],
        ['76561198344226986', 'Gizmy', 'Monte', 13, None, None, None],
        ['76561197980944787', 'hAdji', 'Monte', 3, None, None, None],
        ['76561198296417934', 'kRaSnaL', 'Monte', 23, None, None, None],
        ['76561198168401372', 'Ryu', 'Monte', 13, None, None, None],
        ['76561198040577200', 'sdy', 'Monte', 25, 'Half-Lurker', 'Spacetaker', None],
        ['76561198975452660', 'Woro2k', 'Monte', 23, None, None, None],
        ['76561198138828475', 'Brollan', 'MOUZ', 140, 'Lurker', 'Flex', None],
        ['76561198855375325', 'Jimpphat', 'MOUZ', 140, 'Lurker', 'Lurker', None],
        ['76561198150673360', 'siuhy', 'MOUZ', 140, 'Spacetaker', 'IGL', '1'],
        ['76561198355739212', 'torzsi', 'MOUZ', 140, 'AWPer', 'AWPer', None],
        ['76561198193174134', 'xertioN', 'MOUZ', 140, 'Spacetaker', 'Spacetaker', None],
        ['76561197968389863', 'adamS', 'Movistar KOI', 5, None, None, None],
        ['76561198417348056', 'dav1g', 'Movistar KOI', 5, None, None, None],
        ['76561198012987839', 'JUST', 'Movistar KOI', 5, None, None, None],
        ['76561197998197366', 'mopoz', 'Movistar KOI', 5, None, None, None],
        ['76561198047402862', 'stadodo', 'Movistar KOI', 5, None, None, None],
        ['76561198013243326', 'Aleksib', 'Natus Vincere', 144, 'Spacetaker', 'IGL', '1'],
        ['76561198246607476', 'b1t', 'Natus Vincere', 144, 'Lurker', 'Lurker', None],
        ['76561198050250233', 'iM', 'Natus Vincere', 144, 'Spacetaker', 'Spacetaker', None],
        ['76561198176878303', 'jL', 'Natus Vincere', 144, 'Lurker', 'Flex', None],
        ['76561199063068840', 'w0nderful', 'Natus Vincere', 144, 'AWPer', 'AWPer', None],
        ['76561198837117408', '1eeR', 'Nemiga Gaming', 5, 'Spacetaker', 'IGL', '1'],
        ['76561198951467648', 'khaN', 'Nemiga Gaming', 5, 'AWPer', 'AWPer', None],
        ['76561198889240025', 'riskyb0b', 'Nemiga Gaming', 5, 'Spacetaker', 'Spacetaker', None],
        ['76561198839305865', 'Xant3r', 'Nemiga Gaming', 5, 'Half-Lurker', 'Flex', None],
        ['76561198000984547', 'alex', 'Ninjas in Pyjamas', 24, None, None, None],
        ['76561198046799594', 'BluePho3nix', 'Ninjas In Pyjamas', 13, None, None, None],
        ['76561199132217533', 'maxster', 'Ninjas in Pyjamas', 24, None, None, None],
        ['76561198294381090', 'r1nkle', 'Ninjas in Pyjamas', 28, 'AWPer', 'AWPer', None],
        ['76561198034172415', 'REZ', 'Ninjas in Pyjamas', 15, 'Spacetaker', 'Spacetaker', None],
        ['76561198362964332', 'xKacpersky', 'Ninjas In Pyjamas', 24, 'Half-Lurker', 'Flex', None],
        ['76561198308827247', 'jocab', 'NIP', 4, None, None, None],
        ['76561198135415618', 'MisteM ', 'NIP', 4, None, None, None],
        ['76561198248953762', 'Buzz', 'OG', 5, None, None, None],
        ['76561198292598811', 'Chr1zN', 'OG', 5, None, None, None],
        ['76561198252434500', 'F1KU', 'OG', 5, None, None, None],
        ['76561198182168605', 'M1key', 'OG', 5, 'Spacetaker', 'Spacetaker', None],
        ['76561198350221098', 'MoDo', 'OG', 5, None, None, None],
        ['76561198015308884', 'biguzera', 'paiN Gaming', 49, 'Spacetaker', 'IGL', '1'],
        ['76561198385657675', 'kauez', 'paiN Gaming', 49, 'Lurker', 'Lurker', None],
        ['76561198074017668', 'lux', 'paiN Gaming', 49, 'Spacetaker', 'IGL', '1'],
        ['76561198061763596', 'n1ssim', 'paiN Gaming', 9, 'Lurker', 'Flex', None],
        ['76561198350342505', 'nqz', 'paiN Gaming', 49, 'AWPer', 'AWPer', None],
        ['76561198377335846', 'snow', 'paiN Gaming', 40, 'Lurker', 'Flex', None],
        ['76561198056206009', 'Aaron', 'PERA Esports', 10, None, None, None],
        ['76561198110839613', 'bibu', 'PERA Esports', 10, None, None, None],
        ['76561198161245944', 'Ciocardău', 'PERA Esports', 10, None, None, None],
        ['76561198238366860', 'dgl', 'PERA Esports', 10, None, None, None],
        ['76561198033533067', 'Porya', 'PERA Esports', 10, None, None, None],
        ['76561197986829261', 'innocent', 'Rebels', 3, None, None, None],
        ['76561198201462870', 'casey', 'Rebels Gaming', 8, None, None, None],
        ['76561198412400644', 'Flayy-', 'Rebels Gaming', 8, None, None, None],
        ['76561198252742076', 'kisserek', 'Rebels Gaming', 8, None, None, None],
        ['76561198883522068', 'olimp', 'Rebels Gaming', 8, None, None, None],
        ['76561198380323585', 'sNx', 'Rebels Gaming', 5, None, None, None],
        ['76561198039986599', 'coldzera', 'RED Canids', 12, None, None, None],
        ['76561198120491311', 'dav1deuS', 'RED Canids', 12, 'Half-Lurker', 'Spacetaker', None],
        ['76561198130490651', 'nython', 'RED Canids', 12, None, None, None],
        ['76561198218265253', 'venomzera', 'RED Canids', 12, None, None, None],
        ['76561198028656944', 'asap', 'Rooster', 7, None, None, None],
        ['76561198158971650', 'chelleos', 'Rooster', 7, None, None, None],
        ['76561198267298363', 'dangeR', 'Rooster', 7, None, None, None],
        ['76561198273089705', 'sliimey', 'Rooster', 7, None, None, None],
        ['76561198163780030', 'TjP', 'Rooster', 7, None, None, None],
        ['76561198410750263', 'jottAAA', 'Sangal 1XBET', 13, 'Lurker', 'Lurker', None],
        ['76561198104626893', 'LNZ', 'Sangal 1XBET', 13, 'Spacetaker', 'IGL', '1'],
        ['76561198110806694', 'SaMey', 'Sangal 1XBET', 13, 'AWPer', 'AWPer', None],
        ['76561198178209109', 'xfl0ud', 'Sangal 1XBET', 13, 'Spacetaker', 'Spacetaker', None],
        ['76561199137143905', 'yxngstxr', 'Sangal 1XBET', 13, 'Lurker', 'Flex', None],
        ['76561198190930470', 'Cabbi', 'Sashi Esport', 4, 'Half-Lurker', 'Spacetaker', None],
        ['76561197991000831', 'iceberg', 'Sashi Esport', 4, 'Spacetaker', 'IGL', '1'],
        ['76561198070459137', 'Kwezz', 'Sashi Esport', 4, None, None, None],
        ['76561198188347379', 'MistR', 'Sashi Esport', 4, None, None, None],
        ['76561198110563159', 'pudeHAT69', 'Sashi Esport', 4, None, None, None],
        ['76561197973757802', 'arrozdoce', 'SAW', 39, None, None, None],
        ['76561198262460262', 'ewjerkz', 'SAW', 39, 'Half-Lurker', 'Spacetaker', None],
        ['76561197997981170', 'MUTiRiS', 'SAW', 39, 'Spacetaker', 'IGL', '1'],
        ['76561197994395491', 'roman', 'SAW', 39, 'Half-Lurker', 'Flex', None],
        ['76561198065448360', 'story', 'SAW', 39, 'AWPer', 'AWPer', None],
        ['76561198317806758', '18yM', 'Steel Helmet', 2, None, None, None],
        ['76561198148008942', 'AE', 'Steel Helmet', 2, None, None, None],
        ['76561198069301890', 'captainMo', 'Steel Helmet', 2, None, None, None],
        ['76561198130248345', 'DD', 'Steel Helmet', 2, None, None, None],
        ['76561198185843605', 'xiaosaGe', 'Steel Helmet', 2, None, None, None],
        ['76561198139039223', 'BOROS', 'Team Falcons', 14, None, None, None],
        ['76561198004854956', 'Dupreeh', 'Team Falcons', 60, 'Spacetaker', 'Spacetaker', None],
        ['76561198165452027', 'maden', 'Team Falcons', 74, 'Half-Lurker', 'Flex', None],
        ['76561197983956651', 'Magisk', 'Team Falcons', 74, 'Lurker', 'Flex', None],
        ['76561197989423065', 'Snappi', 'Team Falcons', 74, 'Spacetaker', 'IGL', '1'],
        ['76561198309839541', 'SunPayus', 'Team Falcons', 74, 'AWPer', 'AWPer', None],
        ['76561197977105184', 'jks', 'Team Liquid', 57, 'Lurker', 'Flex', None],
        ['76561198001151695', 'NAF-FLY', 'Team Liquid', 85, 'Lurker', 'Lurker', None],
        ['76561198016255205', 'Twistzz', 'Team Liquid', 85, 'Spacetaker', 'IGL', '1'],
        ['76561198283989223', 'ultimate', 'Team Liquid', 57, 'AWPer', 'AWPer', None],
        ['76561198134401925', 'YEKINDAR', 'Team Liquid', 85, 'Spacetaker', 'Spacetaker', None],
        ['76561198045898864', 'chopper', 'Team Spirit', 120, 'Spacetaker', 'IGL', '1'],
        ['76561198386265483', 'donk', 'Team Spirit', 120, 'Spacetaker', 'Spacetaker', None],
        ['76561199063238565', 'magixx', 'Team Spirit', 120, 'Lurker', 'Flex', None],
        ['76561198081484775', 'sh1ro', 'Team Spirit', 120, 'AWPer', 'AWPer', None],
        ['76561198995880877', 'zont1x', 'Team Spirit', 120, 'Lurker', 'Lurker', None],
        ['76561199203563345', '910-', 'The Mongolz', 77, 'AWPer', 'AWPer', None],
        ['76561198959824088', 'bLitz', 'The Mongolz', 77, 'Spacetaker', 'IGL', '1'],
        ['76561198838822582', 'Mzinho', 'The Mongolz', 77, 'Lurker', 'Lurker', None],
        ['76561198920720017', 'Senzu', 'The Mongolz', 77, 'Spacetaker', 'Spacetaker', None],
        ['76561198966340160', 'Techno4K', 'The Mongolz', 77, 'Half-Lurker', 'Flex', None],
        ['76561198002051785', 'advent', 'TYLOO', 12, None, None, None],
        ['76561198364937038', 'JamYoung', 'TYLOO', 12, None, None, None],
        ['76561197976393269', 'Kaze', 'TYLOO', 12, 'AWPer', 'AWPer', None],
        ['76561198108796479', 'Mercury', 'TYLOO', 12, None, None, None],
        ['76561198800631215', 'zdr', 'TYLOO', 12, None, None, None],
        ['76561198080114546', 'fame', 'Virtus.Pro', 95, 'Lurker', 'Lurker', None],
        ['76561197995817501', 'FL1T', 'Virtus.Pro', 95, 'Half-Lurker', 'Flex', None],
        ['76561198036125584', 'Jame', 'Virtus.Pro', 95, 'AWPer', 'IGL', '1'],
        ['76561198000827804', 'mir', 'Virtus.Pro', 15, None, None, None],
        ['76561198222442504', 'n0rb3r7', 'Virtus.Pro', 95, 'Half-Lurker', 'Flex', None],
        ['76561197989744167', 'apEX', 'Vitality', 124, 'Spacetaker', 'IGL', '1'],
        ['76561197978835160', 'flameZ', 'Vitality', 124, 'Spacetaker', 'Spacetaker', None],
        ['76561197972242917', 'JACKZ', 'Vitality', 10, 'Lurker', 'Flex', None],
        ['76561197973140692', 'mezii', 'Vitality', 114, 'Lurker', 'Flex', None],
        ['76561198063336407', 'Spinx', 'Vitality', 124, 'Lurker', 'Lurker', None],
        ['76561198113666193', 'ZywOo', 'Vitality', 124, 'AWPer', 'AWPer', None],
        ['76561198184153575', 'JBa', 'Wildcard', 11, 'Lurker', 'Lurker', None],
        ['76561198408199043', 'phzy', 'Wildcard', 11, 'AWPer', 'AWPer', None],
        ['76561197975129851', 'Sonic', 'Wildcard', 14, 'Lurker', 'Spacetaker', None],
        ['76561197981849043', 'stanislaw', 'Wildcard', 14, 'Spacetaker', 'IGL', '1'],
        ['76561198342718168', 'susp', 'Wildcard', 11, 'Half-Lurker', 'Flex', None],
        ['76561197971316261', 'horvy', 'Wildcard Gaming', 3, None, None, None],
        ['76561198020474058', 'motm', 'Wildcard Gaming', 3, None, None, None],
        ['76561198153580037', 'SLIGHT', 'Wildcard Gaming', 3, 'AWPer', 'AWPer', None],
        ['76561198095896540', 'doc', 'YNG Sharks', 6, 'Spacetaker', 'Spacetaker', None],
        ['76561198154095163', 'drg', 'YNG Sharks', 6, None, None, None],
        ['76561198307734468', 'rdnzao', 'YNG Sharks', 6, 'Spacetaker', 'Flex', None],
        ['76561198137348442', 'supLex', 'YNG Sharks', 6, None, None, None],
        ['76561198453919902', 'togs', 'YNG Sharks', 6, None, None, None],
    ],
    'country_weights': [
        ['欧洲', '俄罗斯', 174, 59.0, 16.0, 9.44, '中等'],
        ['欧洲', '丹麦', 115, 59.0, 10.0, 5.9, '很高'],
        ['欧洲', '波兰', 108, 59.0, 10.0, 5.9, '较高'],
        ['欧洲', '瑞典', 94, 59.0, 8.0, 4.72, '很高'],
        ['欧洲', '乌克兰', 74, 59.0, 7.0, 4.13, '中等'],
        ['欧洲', '芬兰', 45, 59.0, 4.0, 2.36, '较高'],
        ['欧洲', '法国', 43, 59.0, 4.0, 2.36, '中等'],
        ['欧洲', '德国', 43, 59.0, 4.0, 2.36, '很高'],
        ['欧洲', '保加利亚', 29, 59.0, 3.0, 1.77, '较高'],
        ['欧洲', '葡萄牙', 28, 59.0, 2.0, 1.18, '很高'],
        ['欧洲', '罗马尼亚', 28, 59.0, 2.0, 1.18, '较高'],
        ['欧洲', '白俄罗斯', 25, 59.0, 2.0, 1.18, '中等'],
        ['欧洲', '捷克', 23, 59.0, 2.0, 1.18, '较高'],
        ['欧洲', '英国', 21, 59.0, 2.0, 1.18, '常用英语*'],
        ['欧洲', '挪威', 18, 59.0, 2.0, 1.18, '很高'],
        ['欧洲', '塞尔维亚', 17, 59.0, 2.0, 1.18, '较高'],
        ['欧洲', '西班牙', 17, 59.0, 2.0, 1.18, '中等'],
        ['欧洲', '斯洛伐克', 16, 59.0, 1.0, 0.59, '较高'],
        ['欧洲', '匈牙利', 13, 59.0, 1.0, 0.59, '较高'],
        ['欧洲', '科索沃', 13, 59.0, 1.0, 0.59, '中等*'],
        ['欧洲', '拉脱维亚', 13, 59.0, 2.0, 1.18, '较高'],
        ['欧洲', '比利时', 12, 59.0, 1.0, 0.59, '较高'],
        ['欧洲', '立陶宛', 12, 59.0, 1.0, 0.59, '较高'],
        ['欧洲', '爱沙尼亚', 10, 59.0, 1.0, 0.59, '中等*'],
        ['欧洲', '北马其顿', 8, 59.0, 1.0, 0.59, '中等*'],
        ['欧洲', '波黑', 5, 59.0, 1.0, 0.59, '中等*'],
        ['欧洲', '荷兰', 5, 59.0, 1.0, 0.59, '很高'],
        ['欧洲', '瑞士', 3, 59.0, 1.0, 0.59, '较高'],
        ['欧洲', '克罗地亚', 2, 59.0, 1.0, 0.59, '很高'],
        ['欧洲', '爱尔兰', 2, 59.0, 1.0, 0.59, '常用英语*'],
        ['欧洲', '黑山', 2, 59.0, 1.0, 0.59, '中等*'],
        ['欧洲', '奥地利', 1, 59.0, 1.0, 0.59, '很高'],
        ['欧洲', '希腊', 1, 59.0, 1.0, 0.59, '较高'],
        ['欧洲', '卢森堡', 1, 59.0, 1.0, 0.59, '中等*'],
        ['南美洲', '巴西', 173, 12.5, 76.0, 9.5, '较低'],
        ['南美洲', '阿根廷', 40, 12.5, 18.0, 2.25, '较高'],
        ['南美洲', '乌拉圭', 6, 12.5, 3.0, 0.375, '中等'],
        ['南美洲', '智利', 2, 12.5, 1.0, 0.125, '中等'],
        ['南美洲', '哥伦比亚', 1, 12.5, 1.0, 0.125, '较低'],
        ['南美洲', '秘鲁', 1, 12.5, 1.0, 0.125, '中等'],
        ['北美洲', '美国', 156, 11.0, 81.0, 8.91, '常用英语*'],
        ['北美洲', '加拿大', 32, 11.0, 17.0, 1.87, '多语言*'],
        ['北美洲', '墨西哥', 2, 11.0, 1.0, 0.11, '很低'],
        ['北美洲', '危地马拉', 1, 11.0, 1.0, 0.11, '较低'],
        ['亚洲', '中国', 48, 12.0, 22.0, 2.64, '较低'],
        ['亚洲', '哈萨克斯坦', 35, 12.0, 16.0, 1.92, '很低'],
        ['亚洲', '蒙古', 35, 12.0, 16.0, 1.92, '很低'],
        ['亚洲', '土耳其', 22, 12.0, 10.0, 1.2, '较低'],
        ['亚洲', '泰国', 15, 12.0, 7.0, 0.84, '很低'],
        ['亚洲', '以色列', 6, 12.0, 3.0, 0.36, '中等'],
        ['亚洲', '韩国', 6, 12.0, 3.0, 0.36, '中等'],
        ['亚洲', '新加坡', 6, 12.0, 3.0, 0.36, '多语言*'],
        ['亚洲', '印度尼西亚', 5, 12.0, 2.0, 0.24, '较低'],
        ['亚洲', '马来西亚', 4, 12.0, 2.0, 0.24, '较高'],
        ['亚洲', '乌兹别克斯坦', 4, 12.0, 2.0, 0.24, '很低'],
        ['亚洲', '菲律宾', 3, 12.0, 2.0, 0.24, '较高'],
        ['亚洲', '越南', 3, 12.0, 1.0, 0.12, '较低'],
        ['亚洲', '阿塞拜疆', 2, 12.0, 1.0, 0.12, '较低'],
        ['亚洲', '中国香港', 2, 12.0, 1.0, 0.12, '中等'],
        ['亚洲', '约旦', 2, 12.0, 1.0, 0.12, '很低'],
        ['亚洲', '黎巴嫩', 2, 12.0, 1.0, 0.12, '很低'],
        ['亚洲', '格鲁吉亚', 1, 12.0, 1.0, 0.12, '中等'],
        ['亚洲', '伊拉克', 1, 12.0, 1.0, 0.12, '很低'],
        ['亚洲', '吉尔吉斯斯坦', 1, 12.0, 1.0, 0.12, '很低'],
        ['亚洲', '巴基斯坦', 1, 12.0, 1.0, 0.12, '较低'],
        ['亚洲', '巴勒斯坦', 1, 12.0, 1.0, 0.12, '较低'],
        ['亚洲', '中国台湾', 1, 12.0, 1.0, 0.12, '中等*'],
        ['亚洲', '塔吉克斯坦', 1, 12.0, 1.0, 0.12, '很低'],
        ['大洋洲', '澳大利亚', 78, 5.0, 87.0, 4.35, '常用英语*'],
        ['大洋洲', '新西兰', 12, 5.0, 13.0, 0.65, '常用英语*'],
        ['非洲', '南非', 7, 0.5, 100.0, 0.5, '较高'],
    ],
}

if __name__ == "__main__":
    main()
