import wheel20 as W
from collections import Counter,defaultdict
from random import Random
import json

EVP={1:[22,10,4,1,0],2:[53,31,14,5,2],3:[72,54,32,14,6],4:[80,68,46,23,10]}
def tied(scores,v,table):
    a=sum(s>v for s in scores)
    n=scores.count(v)
    return sum(table[a:a+n])/n

class Awards:
    def __init__(self,seed):
        self.r=Random(f'awards/v7/{seed}')
        self.rows=defaultdict(Counter)

    def draw(self,num,e,place,w,s,me,other,hist,log):
        v=s[me]
        f=None
        pm=0
        eligible=False
        if place>=3:
            avg=[sum(g['performance'][0][i] for g in hist)/len(hist) for i in range(5)]
            f=avg[me]
            adj=[min(1.3,max(.7,1+.6*(a-sum(avg)/5))) for a in avg]
            if place==4:
                a,b=sorted(s,reverse=True)[:2]
                table=[45,32,13,7,3] if a-b<20 else [75,13,7,3,2] if a-b>=80 else [65,18,9,5,3]
                z=[tied(s,t,table)*adj[i] for i,t in enumerate(s)]
                pm=z[me]/sum(z)
            elif other is not None and len(other)==5 and None not in other:
                gap=v-max([t for i,t in enumerate(s) if i!=me]+list(other))
                if gap>0:
                    eligible=True
                    pm=min(.2,min(.2,.10+gap/1000)*adj[me])
        pre=[sum(w[:3]),w[3],w[4],w[5]]
        steps=max(0,place-pre.index(max(pre)))
        bonus=min(10,5*steps)
        ev=tied(s,v,[a+bonus*(1 if i<2 else .5) for i,a in enumerate(EVP[place])])
        ev+=8 if v>=900 else 4 if v>=800 else 0 if v>=700 else -5 if v>=600 else -10
        if f is not None:ev+=8 if f>=1.30-1e-10 else -8 if f<.85-1e-10 else 0
        pe=(1-pm)*min(.95,max(0,ev/100))
        assert 0<=pm<=pm+pe<=1 and (place==4 or pm<=.2)
        W.show(e,'个人荣誉',f'MVP {pm:.2%} · EVP {pe:.2%} · 无奖 {1-pm-pe:.2%}')
        u=W.number(e+' 荣誉',lambda v:'MVP' if v<pm else 'EVP' if v<pm+pe else '无奖',(pm,pm+pe)) if pm+pe else 0
        award='MVP' if u<pm else 'EVP' if u<pm+pe else 'none'
        for k in (0,place):
            c=self.rows[k]
            c['n']+=1
            c[award]+=1
            c['m']+=pm
            c['e']+=pe
            c['eligible']+=eligible
        if log:print(json.dumps(dict(stage='major_award',career=num,event=e,place=place,award=award,pm=pm,pe=pe,avg=f),ensure_ascii=False),file=log)

        return award

    def report(self,results,champ):
        print('Major荣誉 名次 人次 MVP 期望M EVP 期望E 无奖')
        for k,name in enumerate(('合计','八强止步','四强止步','亚军','冠军')):
            c=self.rows[k]
            assert c['n']==[sum(results[j] for j in (3,4,5)),results[3],results[4],results[5]-champ,champ][k]
            assert c['n']==c['MVP']+c['EVP']+c['none']
            print(name,c['n'],c['MVP'],round(c['m'],2),c['EVP'],round(c['e'],2),c['none'])
        print('败方MVP资格',self.rows[3]['eligible'])
        print('Major荣誉结束')
