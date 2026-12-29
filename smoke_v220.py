"""Local V22 regression checks. No network or permanent saves."""
import csv, json
from pathlib import Path
import base64, io, os, secrets, zipfile
from collections import Counter

def main():
    os.environ['SAVE_SECRET']=secrets.token_hex(32)
    import cloud215 as cloud
    import wheel20 as W
    from live_annual_top import AnnualTop
    from live_major_series import perf_weights
    from live_nonmajor_top import NonMajor
    from unittest.mock import patch
    W.state={'version':222}
    with patch.object(W,'fixed') as fixed, patch.object(W,'show'):
        AnnualTop(0).record(1,2025,2025,'1','0','demo',900,
            Counter(MVP=2,win=2),['elite']*2+['S']*6,['S']*2,6,
            {'A':'冠军','B':'冠军'},{'A':'冠军'},None)
        fixed.assert_called_once_with('2025 年度排名','TOP1')
        groups={(y,'world'):[('test',1,75)] for y in range(2016,2027)}
        game=NonMajor(1,groups,{})
        honors=game.honors
        with Path(__file__).with_name('calendar_v4.csv').open(encoding='utf-8-sig') as data:
            events=[(int(r['season']),r['event']) for r in csv.DictReader(data) if r['evp']=='review']
        assert len(events)==9
        assert sum(honors.mvp_status[key]=='review' for key in events)==8
        assert all(honors.flags[event]==(True,True) for event in events)
        class AlwaysEVP:
            def random(self):return 0.
        for year,name in events:
            for won_mvp in (True,False):
                awards={}
                with patch.object(W,'test',return_value=won_mvp) as mvp, patch.object(
                    W,'roll',side_effect=lambda label,fn,*args,**kw:fn(AlwaysEVP())) as evp:
                    game.regular207(year,[name],1,1,.1,0,[900,800,760,740,700],0,awards)
                    assert mvp.call_count==1 and evp.call_count==int(not won_mvp)
                    assert awards[name][1]==('MVP' if won_mvp else 'EVP')
        W.state['version']=221
        old=NonMajor(1,groups,{}).honors
        assert all(old.flags[key]==(True,False) for key in events)
        W.state['version']=222
        print('9 场赛事 MVP / EVP 互斥及旧档规则通过')
    for rating,expected in [(900,.01),(950,.005),(1000,.0025)]:
        assert abs(perf_weights(rating,70)['E']-expected)<1e-10
    weights=perf_weights(900,85)
    assert abs(sum(weights.values())-1)<1e-9 and weights['S']>weights['E']
    for mode in (1,2,3):
        sid=secrets.token_hex(32)
        def request(op,**fields):
            return cloud.api(dict(op=op,sid=sid,**fields))
        d=request('start',nick='Rookie',mode=mode)
        assert d['stage']=='spin',d.get('message')
        d=request('a',rev=d['rev'])
        if d['stage']=='end':d=request('',rev=d['rev'])
        assert d['stage']=='done',d.get('message')
        assert sum(l=='忠诚' for _,l,v in d['hist'])==1
        assert any('年度排名' in l for _,l,v in d['hist'])
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(d['report']))) as z:
            assert z.testzip() is None
            last=json.loads(z.read('career.json'))['seasons'][-1]
        expected=['综合','天赋',*W.ATTR,'忠诚']
        if last['lead'] and not last['idle']:
            expected.insert(1,'指挥负荷')
            assert last.get('load') in ('轻度','中度','较重','重度'),last.get('load')
            assert d['attrs'].get('指挥负荷')==last['load'],d['attrs']
        assert list(d['attrs'])==expected,(mode,last['year'],last['lead'],last['idle'],expected,list(d['attrs']))
        print(W.modes[mode-1],'结算通过')
    assert not cloud.games
    print('V22.2 OK')

if __name__=='__main__':main()
