"""Offline checks for Codespaces. All career files stay in temporary directories."""
import json,os,random,subprocess,sys,tempfile,zipfile
from pathlib import Path
import roles240 as R
import live_engine as E
import wheel20 as W

ROOT=Path(__file__).resolve().parent

def rules():
    x=[900]*11
    x[3]=990
    assert R.chance(False,x,[(3,950,990,True)]) is None
    x[3]=1000
    assert R.chance(False,x,[(3,990,1000,True)])
    assert R.chance(False,x,[(3,1000,1000,True)]) is None
    rng=random.Random(240)
    opening=('突破','大区主防')
    t,c,w,s,cap=E.convert(False,x,opening,900,700,rng)
    assert t==c=='主狙' and s==960 and s<=cap<=1000
    x[3]=810
    assert R.chance(True,x,[(3,900,810,False)])
    assert E.convert(True,x,opening,cap,700,rng)[:2]==opening
    assert R.talent(600,1000,rng)==1000
    assert R.leadership(x,[(2,899,900,True)],200)
    assert R.leadership(x,[(2,899,900,True)],201) is None
    assert R.leadership(x,[(0,899,900,True)],0) is None
    before=x.copy()
    loss,level,risk=R.workload(x,w,0,1,True)
    assert (loss,level)==(35,'较重') and x==before
    assert R.workload(x,w,0,4,True)[0]<loss
    assert [R.incident(1,5,4,u) for u in (.06,.15,.8)]==[.1,.05,0]
    pools=[('market',{'a':(700,False,False,False)}),('gap',{'a':(710,False,False,False),'b':(720,True,True,False)})]
    assert R.merged(pools,set(),False,False)[1]=={'a':'market'}
    assert R.merged(pools,set(),True,True)[1]=={'b':'gap'}
    assert not R.merged(pools,{'b'},True,True)[0]
    W.state={'version':240}
    W.load_level=level
    profile=E.profile(x,900,960)
    assert profile['综合']=='S' and profile['指挥负荷']==level and '实战综合' not in profile
    notes=json.loads((ROOT/'changelog.json').read_text())[0]
    assert notes['version']=='1.0' and all(notes[k] for k in ('zh','tw','en'))

def replay(version):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'live.json'
        custom={'出生年份':'1997','出道年龄':'19','兼任指挥':'是','位置':'主狙','初始综合':'90','天赋':'S'}
        path.write_text(json.dumps(dict(version=version,custom=custom,id='Smoke',mode=1,history=[],pending=None)))
        def run():
            subprocess.run([sys.executable,'play_v20.py','--all','--resume',str(path)],cwd=ROOT,
                           env=dict(os.environ,CS_SAVE_ROOT=tmp,PYTHONHASHSEED='0'),check=True,
                           stdout=subprocess.DEVNULL,timeout=120)
            return json.loads(path.read_text())
        full=run()
        with zipfile.ZipFile(full['archive']) as z:
            data=json.loads(z.read('career.json'))
            report=z.read('career.txt').decode()
        assert '生涯档案' in report
        assert ('load' in data['seasons'][0])==(version==240)
        assert all(('load' in s)==(version==240 and s['lead'] and not s['idle']) for s in data['seasons'])
        assert all('after' not in s or s['after']<=s['after_cap'] for s in data['seasons'])
        assert full['version']==version
        history=full['history']
        # Resume with the final draw pending, then replay all confirmed draws.
        full.pop('archive')
        full.update(history=history[:-1],pending=history[-1])
        path.write_text(json.dumps(full))
        assert run()['history']==history
        assert run()['history']==history
        print('Replay OK',version,len(history))

if __name__=='__main__':
    rules()
    for version in (230,240):replay(version)
    print('V24.0 checks OK')
