"""Run from project root. Optional argument = extracted 2026 CSV directory."""
import csv,sys
from pathlib import Path
from collections import defaultdict, Counter
from datetime import date
from statistics import median
from itertools import combinations
src=Path(sys.argv[1] if len(sys.argv)>1 else 'cs_data/export_2026')
out=Path('cs_data/lineups_2026')
out.mkdir(parents=True,exist_ok=True)
def read(name):
 with (src/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
  yield from csv.DictReader(f)
def save(name,rows):
 with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]))
  w.writeheader()
  w.writerows(rows)
def ids(v): return '|'.join(sorted(v,key=int))
def span(d): return (date.fromisoformat(max(d))-date.fromisoformat(min(d))).days if d else 0
T={r['team_id']:r['last_name'] for r in read('annual_teams') if r['year']=='2026'}
P={r['hltv_id']:r['name'] for r in read('players')}
R=defaultdict(list); W=defaultdict(dict); dates=set()
for r in read('team_week'):
 t=r['team_id']; d=r['snapshot_date']
 if '2026-01-01'<=d<='2026-12-14' and int(r['rank'])<=100:
  dates.add(d); R[t].append(int(r['rank']))
assert set(T)==set(R) and len(dates)==49
for r in read('weekly_lineups'):
 if r['year']=='2026' and r['last_seen']<='2026-12-14':
  W[r['team_id']][r['player_ids']]=r
M={r['hltv_id']:r for r in read('matches') if '2026-01-01'<=r['date']<='2026-08-28'}
S=defaultdict(lambda:defaultdict(list))
def key(r):return r['match_id'],r['map_name']
for r in read('player_match_stats'):
 if r['match_id'] in M:S[key(r)][r['team_id']].append(r['player_id'])
D=defaultdict(lambda:defaultdict(list)); total=valid=0
for r in read('maps'):
 m=M.get(r['match_id'])
 if not m:continue
 total+=1
 a,b=m['team1_id'],m['team2_id']; s=S[key(r)]
 x,y=int(r['team1_score'] or -1),int(r['team2_score'] or -1)
 if r['map_name'] in ('','Default') or a==b or min(x,y)<0 or x==y or set(s)!={a,b}:continue
 p=s[a]+s[b]
 if len(s[a])!=5 or len(s[b])!=5 or len(set(p))!=10 or any(i not in P or int(i)<=0 for i in p):continue
 valid+=1
 for t in (a,b):
  if t in T:D[t][ids(s[t])].append(m['date'])
def score(d):return len({x[:7] for x in d}),len(set(d)),len(d),span(d)
def ok(d):
 _,days,n,h=score(d)
 return days>=3 and n>=5 and h>=14
def names(k):return '|'.join(P[i].lower() for i in k.split('|')) if k else ''
A=[]; C=[]
for t,name in T.items():
 rank=median(R[t]); band=20 if rank<=20 else 50 if rank<=50 else 100
 w=max(W[t],key=lambda k:(int(W[t][k]['weeks']),W[t][k]['last_seen']),default='')
 q=[k for k,d in D[t].items() if ok(d)]
 best=max(q,key=lambda k:(score(D[t][k]),max(D[t][k])),default='')
 def last(k):return max(max(D[t].get(k,[]),default=''),W[t].get(k,{}).get('last_seen',''))
 pick=max(q,key=lambda k:(last(k),score(D[t][k])),default='')
 d=D[t].get(pick,[])
 row=dict(year=2026,key=t,name=name,rank_median=rank,weeks=len(R[t]),band=band,lineup=names(pick),id_hints=pick,maps=len(d),active_dates=len(set(d)),first=min(d,default=''),last=max(d,default=''),span_days=span(d))
 A.append(dict(**row,weekly=w,weekly_last=W[t].get(w,{}).get('last_seen',''),weekly_ok=w in q,map_leader=best,map_last=max(D[t].get(best,[]),default=""),map_last_seen=last(best),selected_last_seen=last(pick),qualified=len(q),different=bool(best and w and best!=w),status='pending' if pick else 'evidence',retained_key=''))
 for k in sorted(set(D[t])|set(W[t])):
  ds=D[t].get(k,[])
  C.append(dict(team_id=t,name=name,ids=k,lineup=names(k) if ds else W[t][k]['player_names'],months=score(ds)[0],days=len(set(ds)),maps=len(ds),span=span(ds),first=min(ds,default=''),last=max(ds,default=''),weeks=W[t].get(k,{}).get('weeks',0),week_last=W[t].get(k,{}).get('last_seen',''),qualified=k in q,chosen=k==pick))
print(total,valid,Counter((r['band'],bool(r['qualified'])) for r in A),Counter((r['different'],r['weekly_ok'],r['id_hints']==r['weekly']) for r in A))
def common(a,b,f):
 return set(a[f].split('|')) & set(b[f].split('|'))
def overlap(a,b):
 return max(len(common(a,b,f)) for f in ('lineup','id_hints'))>=4
A.sort(key=lambda r:(r['rank_median'],-r['span_days'],-r['active_dates'],-r['maps'],int(r['key'])))
K=[]; E=[]
for r in A:
 if not r['qualified']:continue
 hit=next((b for b in K if overlap(r,b)),None)
 if hit:
  r.update(status='overlap',retained_key=hit['key'])
 else:
  r.update(status='keep')
  K.append(r)
for a,b in combinations([r for r in A if r['qualified']],2):
 if overlap(a,b):
  E.append(dict(team1=a['name'],team2=b['name'],key1=a['key'],key2=b['key'],rank1=a['rank_median'],rank2=b['rank_median'],shared_ids=ids(common(a,b,'id_hints')),shared_names='|'.join(sorted(common(a,b,'lineup'))),first1=a['first'],last1=a['last'],first2=b['first'],last2=b['last'],status1=a['status'],status2=b['status'],event='待核实'))
print(Counter((r['band'],r['status']) for r in A))
assert not any(overlap(a,b) for a,b in combinations(K,2))
assert all(ok(D[r['key']][r['id_hints']]) and len(set(r['id_hints'].split('|')))==5 for r in K)
assert (total,valid,len(A))==(16461,16381,233)
save('representative_2026',[{k:r[k] for k in row} for r in K])
save('audit',A)
save('differences',[r for r in A if r['different']])
save('excluded',[r for r in A if r['status']!='keep'])
save('candidates',C)
save('potential_events',E)
# Late weekly rosters can suggest moves but cannot provide map eligibility.
links=[]
for r in A:
 if not r['weekly'] or r['weekly_ok']:continue
 for b in K:
  if r['key']==b['key']:continue
  shared=set(r['weekly'].split('|')) & set(b['id_hints'].split('|'))
  if len(shared)>=4:
   links.append(dict(weekly_team=r['name'],weekly_id=r['key'],weekly_last=r['weekly_last'],weekly_team_status=r['status'],retained_team=b['name'],retained_id=b['key'],shared_ids=ids(shared),event='仅周榜线索，待核实'))
if links:save('weekly_links',links)
for r in A:
 t=r['key']
 def priority(k):
  d=D[t][k]
  return (max(max(d),W[t].get(k,{}).get('last_seen','')),score(d))
 for k,d in D[t].items():
  if ok(d):assert priority(k)<=priority(r['id_hints'])
assert len(K)==183 and len(E)==12
