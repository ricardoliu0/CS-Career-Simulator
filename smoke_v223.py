"""Run locally. Uses temporary sessions and never contacts the public service."""
import os, secrets, io, zipfile, base64, json
from custom223 import fields, teams, validate

def main():
    os.environ['SAVE_SECRET']=secrets.token_hex(32)
    import cloud215 as cloud
    assert len(fields['国籍'])==71 and sum(map(len,teams.values()))==1706
    for invalid in [{'国籍':'?'},{'出生年份':'1997','出道年龄':'14'},
                    {'初始综合':'90','天赋':'A'},{'首队':'999'},{'位置':'乱填'}]:
        try:validate(invalid)
        except ValueError:continue
        raise AssertionError(invalid)
    for year,age,rating,grade,role,lead in [(1997,19,95,'S','主狙','是'),(2010,15,50,'D','步枪','否')]:
        sid=secrets.token_hex(32)
        c={k:'A' for k in list(fields)[7:]}
        c.update(国籍='中国',出生年份=str(year),出道年龄=str(age),初始综合=str(rating),
                 天赋=grade,位置=role,兼任指挥=lead,首队=next(iter(teams[str(year+age)])))
        def req(op,**args):
            d=cloud.api(dict(op=op,sid=sid,**args))
            assert d['stage'] not in ('error',),d.get('message')
            return d
        d=req('start',mode=1,nick='Test',custom=c)
        assert d['custom']==c
        req('home',rev=d['rev'])
        resumed=req('start',slot=d['slot'],save=d['save'])
        assert resumed['custom']==c
        d=resumed
        while d['stage']=='page':d=req('next',rev=d['rev'])
        d=req('a',rev=d['rev'])
        assert d['stage']=='done',d.get('message')
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(d['report']))) as z:
            data=json.loads(z.read('career.json'))
        assert data['custom']==c
        a=data['identity']
        assert (a['birth'],a['age'],a['initial'],a['country'])==(year,age,rating*10,'中国')
        assert (a['pos']=='主狙')==(role=='主狙')
        assert a['attrs'][4:]==[850]*7 and a['loyalty']=='A'
        assert data['seasons'][0]['team']==teams[str(year+age)][c['首队']]
    print('V22.3 custom careers, validation, resume and reports OK')
if __name__=='__main__':main()
