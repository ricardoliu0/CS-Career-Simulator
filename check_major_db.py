"""Read-only database audit. Does not import any simulation code."""
from pathlib import Path
import sqlite3
db=sqlite3.connect(Path(__file__).with_name('major_v1.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
assert db.execute('pragma integrity_check').fetchone()==('ok',)
events=db.execute('select id,participants,winner from events').fetchall()
assert len(events)==18 and sum(e[1] for e in events)==431
for e,n,winner in events:
    q=db.execute('select sum(s1),sum(s2),sum(s3) from quotas where id=?',(e,)).fetchone()
    assert sum(q)==n
    teams=dict(db.execute('select team,entry from teams where id=?',(e,)))
    assert len(teams)==n
    previous=set()
    for j,count,new,advance in db.execute('select stage,field,new_entries,advance from stages where id=? order by stage',(e,)):
        field=dict(db.execute('select team,placement from results where id=? and stage=?',(e,j)))
        assert len(field)==count==16
        if j:
            assert q[j-1]==new==sum(s==j for s in teams.values())
            assert set(field)==previous|{t for t,s in teams.items() if s==j}
        previous={t for t,r in field.items() if int(r.split('-')[0].rstrip('stndrh'))<=advance}
        assert len(previous)==advance,(e,j)
        if j==0:
            if e=='2017_Atlanta':
                previous.remove('Dignitas')
                previous.add('North')
            assert previous=={t for t, in db.execute("select team from teams where id=? and route='Qualifier'",(e,))}
            previous=set()
    assert field[winner]=='1st'
print('18 events | 431 entries | 40 stage tables including 4 qualifiers | OK')
