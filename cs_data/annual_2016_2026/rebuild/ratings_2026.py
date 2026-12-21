"""Run after select_2026.py with same CSV directory argument. Imports rerun its checks."""
from select_2026 import *
from annual_ratings import rounded,score
from statistics import mean,pstdev
from bisect import bisect_left
import math,sqlite3,os
from check_map_lineups import write
dest=Path('cs_data/ratings_2026')
dest.mkdir(exist_ok=True)
def load(path):
 with open(path,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
prev={r['player_id']:r for r in load(os.getenv('PREVIOUS_CSV','cs_data/ratings/player_year.csv')) if r['year']=='2025'}
assert prev
rank={(r['snapshot_date'],r['team_id']):int(r['rank']) for r in read('team_week')}
days=sorted({d for d,t in rank})
nick={r['player_id']:r['nickname'] for r in sorted(read('roster_week'),key=lambda x:x['snapshot_date']) if '2026-01-01'<=r['snapshot_date']<='2026-12-14'}
rating={(key(r),r['team_id'],r['player_id']):r['rating'] for r in read('player_match_stats') if r['match_id'] in M}
data=defaultdict(Counter); audit=Counter()
for r in read('maps'):
 m=M.get(r['match_id'])
 if not m:continue
 a,b=m['team1_id'],m['team2_id'];s=S[key(r)]
 x,y=int(r['team1_score'] or -1),int(r['team2_score'] or -1)
 if r['map_name'] in ('','Default') or a==b or min(x,y)<0 or x==y or set(s)!={a,b}:continue
 p=s[a]+s[b]
 if len(s[a])!=5 or len(s[b])!=5 or len(set(p))!=10 or any(i not in P or int(i)<=0 for i in p):continue
 audit['valid_maps']+=1
 idx=bisect_left(days,m['date'])-1
 assert idx>=0
 for t,o in ((a,b),(b,a)):
  n=rank.get((days[idx],o))
  if not n or n>30:
   audit['outside' if n else 'unknown_sides']+=1
   continue
  audit['included_sides']+=1
  for i in s[t]:
   v=float(rating[key(r),t,i] or 'nan')
   if not math.isfinite(v) or v<0:
    audit['invalid_values']+=1
    continue
   nick.setdefault(i,P[i])
   data[i].update(maps=1,rounds=x+y,total=v*(x+y))
assert audit['valid_maps']==16381
est={i:c['total']/c['rounds'] for i,c in data.items()}
base=[v for i,v in est.items() if data[i]['maps']>=30]
mu,sd=mean(base),pstdev(base)
peak=(max(base)-mu)/sd
parts=[];final=[];count=Counter();leaders=[];refs=[]
for team in K:
 for pid in team["id_hints"].split("|"):
  if pid not in nick:audit["roster_only"]+=1;nick[pid]=P[pid]
for i in sorted(nick,key=int):
 c=data[i];n=c['maps'];ref=raw=None
 if n:
  z=(est[i]-mu)/sd;raw=score(z,peak)
  parts.append([2026,'modern',i,n,c['rounds'],est[i],z,raw,int(n>=30)])
 if n>=30:method='maps';value=raw
 else:
  if i in prev:
   method='previous';ref=float(prev[i]['score'])
   refs.append([i,nick[i],n,prev[i]['top_n'],ref])
  else:method='neutral';ref=75
  value=ref if not n else (n*raw+(30-n)*ref)/30
 v=rounded(value)
 grade=next(g for threshold,g in zip([90,80,70,60,50,0],'SABCDE') if v>=threshold)
 count['eligible' if n>=30 else 'small' if n else 'zero']+=1
 if n>=30:leaders.append((v,nick[i],i));count[grade]+=1
 final.append([2026,i,nick[i],30,n,raw,'',method,ref,v,grade,1])
best=max(leaders)
summary=[[2026,30,len(final)]+[count[k] for k in 'eligible small zero S A B C D E'.split()]+[best[1],best[0]]]
tables=[
 ('player_year','year player_id nickname top_n maps raw_score role_hint method reference score grade partial_year',final),
 ('distribution','year top_n total at_least_30 small zero S A B C D E leader leader_score',summary),
 ('rating_groups','year source top_n baseline_n mu sigma max_z',[[2026,'modern',30,len(base),mu,sd,peak]]),
 ('player_group','year source player_id maps rounds estimated_rating z raw_score in_baseline',parts),
 ('audit','year reason records',[[2026,k,v] for k,v in audit.items()]),
 ('references_2025','player_id nickname maps prior_top_n reference',refs)]
byid={r[1]:r for r in final}
slots=[[r['key'],r['name'],r['rank_median'],*byid[i]] for r in K for i in r['id_hints'].split('|')]
assert len(slots)==915
tables.append(('roster_scores','team_id team_name rank_median '+tables[0][1],slots))
db=sqlite3.connect(':memory:')
for table,fields,values in tables:
 write(dest,table,fields,values)
 types=['TEXT' if k in 'nickname source grade role_hint method leader reason team_name'.split() else 'REAL' if k in 'rank_median mu sigma max_z estimated_rating z raw_score reference score leader_score'.split() else 'INTEGER' for k in fields.split()]
 db.execute('CREATE TABLE '+table+'('+','.join(k+' '+t for k,t in zip(fields.split(),types))+')')
 db.executemany('INSERT INTO '+table+' VALUES('+','.join('?'*len(types))+')',values)
db.execute('CREATE UNIQUE INDEX one_season ON player_year(year,player_id)')
db.execute('CREATE UNIQUE INDEX one_group ON player_group(year,source,player_id)')
db.commit()
with sqlite3.connect(dest/'ratings.sqlite') as target:
 db.backup(target)
 assert target.execute('pragma integrity_check').fetchone()[0]=='ok'
print(summary,len(refs),Counter(r[10] for r in slots),len(set(r[4] for r in slots)),sorted(leaders,reverse=True)[:6],audit)
