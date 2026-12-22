"""Run from the repository root. Read-only inputs. No simulation or automatic signings."""
import csv
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import mkdtemp

base = Path("cs_data")
annual = base / "annual_2016_2026/annual.sqlite"
history = base / "cs_history.sqlite"
export = base / "export_2026"
if not annual.is_file():
    raise SystemExit("请在仓库根目录运行，缺少 " + str(annual))
out = Path(mkdtemp(prefix="weekly_moves_", dir="."))
def connect(p):
    return sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)
def save(name, header, data):
    with (out/(name+".csv")).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(header.split())
        w.writerows(data)
def valid(s):
    return s.isascii() and s.isdecimal() and int(s)>0

db=connect(annual)
from datetime import date
from zipfile import ZipFile, ZIP_DEFLATED
roles=defaultdict(set)
names={}
clubs={}
for y,k,n,ids,line,aw,ig in db.execute("select year,key,name,id_hints,lineup,awp,igl from team_seasons"):
    clubs[y,str(k)]=n
    for p,nick in zip(ids.split("|"),line.split("|")):
        if not valid(p): continue
        names[y,p]=nick
        for tag,who in [('AWP',aw),('IGL',ig)]:
            if who and nick.strip().casefold()==who.strip().casefold():
                roles[y,p].add(tag)
db.close()
# Weekly observations are evidence only. Do not infer a contract from a snapshot.
weeks=defaultdict(list)
notes=[]
def ingest(rows,label):
    count=0
    for d,t,p in rows:
        d,t,p=str(d)[:10],str(t),str(p)
        if len(d)==10 and d[4]==d[7]=="-" and d[:4].isdigit() and valid(t) and valid(p):
            weeks[int(d[:4]),t,p].append(d)
            count+=1
    notes.append(label+"="+str(count))
def fields(cols):
    m={c.lower():c for c in cols}
    return [m.get(c) for c in ("snapshot_date","team_id","player_id")]
if history.is_file():
    h=connect(history)
    tables=[x[0] for x in h.execute("select name from sqlite_master where type in ('table','view')")]
    found=False
    for t in sorted(tables,key=lambda x:x.lower()!="roster_week"):
        if not any(a in t.lower() for a in ("week","roster","snapshot")):
            continue
        qt='"'+t.replace('"','""')+'"'
        cols=[c[1] for c in h.execute("pragma table_info("+qt+")")]
        if all(fields(cols)):
            ingest(h.execute("SELECT snapshot_date,team_id,player_id FROM "+qt),"历史"+t)
            found=True
            break
    if not found:
        notes.append("缺周阵容字段 "+",".join(tables)[:180])
        for t in tables:
            if "week" in t.lower() or "roster" in t.lower():
                notes.append(t+"="+",".join(c[1] for c in h.execute("SELECT * FROM pragma_table_info(?)",(t,)))[:120])
    h.close()
else:
    notes.append("缺cs_history.sqlite")
for filename in ("roster_week.csv","player_weeks.csv"):
    path=export/filename
    if not path.is_file():
        continue
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        cols=fields(reader.fieldnames or [])
        if all(cols):
            ingest(([row[c] for c in cols] for row in reader),"2026 "+filename)
            break
        notes.append(filename+"字段="+",".join(reader.fieldnames or [])[:120])
else:
    notes.append("2026周阵容不可用")
snap=defaultdict(set)
track=defaultdict(lambda:defaultdict(set))
for (y,t,p),dates in weeks.items():
    if 2016<=y<=2026:
        for d in set(dates):
            snap[t,d].add(p)
            track[y,p][d].add(t)
if set(range(2016,2027))-{y for y,p in track}:
    raise SystemExit("缺少年份，请回传 "+str(notes))
days={d:date.fromisoformat(d).toordinal() for t,d in snap}
rows=[]
groups=defaultdict(set)
for (y,p),history_by_date in sorted(track.items()):
    runs=[]
    for d,teams in sorted(history_by_date.items()):
        t=next(iter(teams)) if len(teams)==1 else '?'
        if not runs or runs[-1][0]!=t or days[d]-days[runs[-1][1][-1]]>21:
            runs.append((t,[]))
        runs[-1][1].append(d)
    for i,((a,x),(b,z)) in enumerate(zip(runs,runs[1:])):
        if a==b: continue
        end,start=x[-1],z[0]
        gap=days[start]-days[end]
        shared=max((len(snap[a,s]&snap[b,t]) for s in x[-3:] for t in z[:3]),default=0)
        if '?' in (a,b): reason='conflict'
        elif shared>=3: reason='core'
        elif min(len(x),len(z))<3 or min(days[v[-1]]-days[v[0]] for v in (x,z))<14: reason='short'
        elif any(t==a for t,_ in runs[i+2:]) or any(t==b for t,_ in runs[:i]): reason='return'
        elif gap>42: reason='gap'
        elif shared==2: reason='pair'
        elif min(len(snap[a,end]),len(snap[b,start]))<5: reason='partial'
        elif clubs.get((y,a)) and clubs[y,a]==clubs.get((y,b)): reason='alias'
        else: reason='candidate'
        groups[y,reason].add(p)
        rows.append([y,p,names.get((y,p),''),a,clubs.get((y,a),''),b,clubs.get((y,b),''),end,start,len(x),len(z),gap,shared,
                     '|'.join(sorted(roles[y,p])),reason,'pending',0])
header="year player_id nickname old_id old_team new_id new_team last_old first_new old_dates new_dates gap_days max_overlap role_hint screening verification eligible"
save("screened",header,rows)
save("candidates",header,(r for r in rows if r[-3]=='candidate'))
print("=== 回传开始 ===")
print(*notes,sep=" | ")
print("年 候选人数 有年度阵容记录 主狙提示 指挥提示 长间隔未入选")
for y in range(2016,2027):
    ps=groups[y,'candidate']
    print(y,len(ps),sum((y,p) in names for p in ps),sum('AWP' in roles[y,p] for p in ps),
          sum('IGL' in roles[y,p] for p in ps),len(groups[y,'gap']-ps))
print("变动条数",dict(Counter(r[-3] for r in rows)))
print("=== 回传结束 ===")
with ZipFile(out/'weekly_review.zip','w',ZIP_DEFLATED) as archive:
    for f in out.glob('*.csv'): archive.write(f,f.name)
print("核查包",out/'weekly_review.zip',"尚未启用候选")
