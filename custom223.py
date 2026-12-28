"""Shared menu and validation for new web careers."""
import csv, sqlite3
from pathlib import Path
from contextlib import closing

root=Path(__file__).resolve().parent/'cs_data'
def rows(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

countries={r['country_or_region']:r['continent'] for r in rows(root/'country_weights.csv')}
annual=root/'annual_2016_2026'
with closing(sqlite3.connect((annual/'annual.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
    allowed=set(db.execute('SELECT year,key FROM team_seasons WHERE debut_year_allowed=1'))
teams={str(y):{} for y in range(2016,2026)}
for r in rows(annual/'annual_pool.csv'):
    if (int(r['year']),r['key']) in allowed:
        teams[r['year']][r['key']]=r['name']
fields={'国籍':list(countries),'出生年份':list(map(str,range(1997,2011))),
        '出道年龄':list(map(str,range(14,20))),'位置':['主狙','步枪'],'兼任指挥':['是','否'],
        'T 方位置':'突破 自由 补枪 道具'.split(),'CT 方位置':'大区主防 大区协防 小区主防 小区协防'.split(),
        '出道原因':'热爱游戏 天赋出众 赚钱谋生 追名逐利 家境贫寒 朋友引荐 青训发掘'.split(),
        **{k:list('SABCDE') for k in '瞄准 道具 理解 狙击'.split()},'天赋':list('SABCD'),
        **{k:list('SABCDE') for k in '颜值 战术 心态 大赛发挥 职业态度 团队协作 沟通 忠诚'.split()}}
def validate(c):
    if not isinstance(c,dict):raise ValueError()
    for k,v in c.items():
        if not isinstance(v,str) or (k!='首队' and v not in fields.get(k,())):raise ValueError()
    y=int(c.get('出生年份',0))+int(c.get('出道年龄',0))
    if '出生年份' in c and '出道年龄' in c and not 2016<=y<=2025:raise ValueError()
    if '首队' in c and c['首队'] not in teams.get(str(y),{}):raise ValueError()
    if c.get('位置')=='主狙' and ('T 方位置' in c or 'CT 方位置' in c):raise ValueError()
    if any('SABCDE'.index(c.get(k,'E'))<'SABCD'.index(c.get('天赋','S')) for k in '瞄准 道具 理解 狙击'.split()):raise ValueError()
    return c
