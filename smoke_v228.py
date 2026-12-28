"""Offline release checks. No email is sent."""
import io,json,os,random,secrets
from unittest.mock import patch
import feedback228 as F
import live_engine as E, wheel20 as W,live_nonmajor_top as N
from career_news import News

def main():
    os.environ['SAVE_SECRET']=secrets.token_hex(32)
    import cloud215 as cloud
    assert b'/*CHANGES228*/' not in cloud.HTML and b'github.com/' not in cloud.HTML
    def send():
        data=json.dumps(dict(kind='Bug',message='offline test',contact='',context='V1.0')).encode()
        env=dict(REQUEST_METHOD='POST',PATH_INFO='/feedback',CONTENT_TYPE='application/json',
                 HTTP_X_GAME='215',CONTENT_LENGTH=str(len(data)))
        env['wsgi.input']=io.BytesIO(data)
        return cloud.app(env,lambda *a:None)[0]
    with patch.dict(os.environ,BREVO_API_KEY='',BREVO_SENDER='test@example.org',FEEDBACK_TO='test@example.org'),patch.object(F,'urlopen') as mock:
        assert send()==b'503'
        os.environ['BREVO_API_KEY']='test-only'
        res=io.BytesIO(b'{"messageId":"offline"}')
        res.status=201
        mock.return_value=res
        assert send()==b'200' and send()==b'429' and mock.call_count==1
        F.recent.clear()
        mock.side_effect=OSError()
        assert send()==b'502'
    W.state=dict(version=228,id='test')
    W.fast=True
    W.history=[]
    rng=random.Random(228)
    W.roll=lambda label,fn,*a,**kw:fn(rng)
    for j,g in enumerate('SABCD'):
        W.state['custom']=dict.fromkeys(W.ATTR[:4],g)|{'天赋':g,'位置':'主狙'}
        rows=list(E.openings(100))
        lo=900-j*100
        assert all(r[4]==lo and lo<=r[5]<=(lo+99 if j else 1000) and r[-1]==[lo]*4 for r in rows)
        assert len(set(r[5] for r in rows))>1
    W.state['version']=224
    assert next(E.openings(1))[5]==500
    W.state=dict(version=228,id='test')
    news=News()
    news.add('无普通EVP')
    news.add('年度冠军',0,'MVP',0,'EVP',0)
    news.add('年度排名','榜外')
    assert '本年度没有符合 EVP 评选条件的普通赛事。' in news.rows[-1][2]
    W.at_cap228=True
    W.before_profile=W.profile={'综合':'S'}
    news.add('年终综合','S')
    assert '综合能力已达到天赋上限。' in news.rows[-1][2]
    E.pools()
    info,_,scores,*_=E.load_market(E.ROOT.parent/'transfer_market_v1.sqlite')
    rank=E.Rankings(info,scores)
    game=N.NonMajor(228,rank.groups,E.region)
    count=0
    for y,events in game.calendar.items():
        for name,hint,rule in events:
            if rule:
                count+=1
                for k,r,v in game.rows[y][:35]:
                    status,row=N.field(game,y,k,r,v,game.zone.get((y,k)),rule,name,1)
                    if row:assert 100>=row[0]>=row[1]>=row[2]>=row[3]>=0
    assert count==18
    from collections import Counter
    for row in N.regular:
        game.regular_row=row
        c=Counter()
        for _ in range(1500):
            results=game.annual_regular(2025,[e for e,h,r in game.calendar[2025] if not r],1,row[3]/100,0,[900,800,780,710,700],0,{})
            c.update(results.values())
        for j,v in enumerate(row,1):
            rate=sum(c[k] for k in N.DISPLAY[j:])/sum(c.values())
            assert abs(rate-v/100)<.016,(row,rate,v)
    print('V22.8 offline email, custom talent, notices, 18 super-elite events and 7 regular bands OK')
if __name__=='__main__':main()
