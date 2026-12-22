import wheel20 as W
"""Post-series narrative only. Round details are fictional, constrained by half scores."""
from random import Random
from collections import Counter
import json

TITLES={'H01':'一打五翻盘','H02':'1 HP 一打三','H03':'两秒五杀','H04':'两次手枪局全包',
        'H05':'烈火拆包','H06':'五人眼皮下偷包','H10':'踩火读秒下包','H11':'空中双杀',
        'H12':'跳起一穿二','H17':'经济局五杀翻盘'}

def options(g,i,mr):
    a=g['half'][i]
    b=(mr if g['ot'] else g['score'][i])-a
    name=g['map']
    out=[]
    if a+b:out.append('H03')
    if b:out.append('H02')
    if a and b:out.append('H04')
    if a+b>=1:
        out.extend({'Nuke':['H01'],'Overpass':['H05'],'Mirage':['H06'],
                    'Dust2':['H10'],'Cache':['H11'],'Inferno':['H17']}.get(name,()))
    if name=='Mirage' and g['ot'] and b:out.append('H12')
    return out

class Highlights:
    def __init__(self,seed):
        self.r=Random(f'highlights/v6/{seed}')
        self.c=Counter()
        self.examples=[]
    def record(self,num,e,pair,teams,wins,history,mr,log):
        c=self.c
        gap=min(2 if g['ot'] else abs(g['score'][0]-g['score'][1]) for g in history)
        p=15 if gap<=2 else 12 if gap<=4 else 9 if gap<=6 else 6 if gap<=9 else 3
        c[p]+=1
        if not W.test('名场面',p/100):return
        c['hit']+=1
        valid={}
        for i in (0,1):
            choices=[(j,options(g,i,mr)) for j,g in enumerate(history)]
            if any(o for j,o in choices): valid[i]=[(j,o) for j,o in choices if o]
        if not valid:
            c['skip']+=1
            return
        i=W.choose('名场面队伍',valid,display=lambda i:pair[i]['name'])
        j,opts=W.choose('名场面地图',valid[i],display=lambda t:history[t[0]]['map'])
        g=history[j]
        weights=[max(.8,min(1.2,1+.004*(v/10-75)+.15*(f-1))) for v,f in zip(teams[i],g['performance'][i],strict=True)]
        player=W.choose('名场面选手',pair[i]['players'],weights,lambda p:p['name'])
        # H12 is an AWP play. Other stories need no permanent role.
        eligible=[h for h in opts if h!='H12' or player['T'] in ('主狙','双狙')]
        h=W.choose('名场面类型',eligible,display=lambda h:TITLES[h])
        lost=wins[i]<wins[1-i]
        c[h]+=1
        c['away']+=i
        c['hero']+=int(player['id']=='hero')
        c['lost']+=int(lost)
        row=dict(stage='highlight',career=num,event=e,map_number=j+1,map=g['map'],score=g['score'],
                 teams=[t['name'] for t in pair],team=pair[i]['name'],player=player['name'],
                 player_id=player['id'],code=h,title=TITLES[h],runner_up=lost)
        if log:print(json.dumps(row,ensure_ascii=False),file=log)
        if len(self.examples)<3:
            self.examples.append(f"{num} {e} 图{j+1} {g['map']} {pair[i]['name']} {player['name']} {h} {TITLES[h]}")
    def report(self,total):
        c=self.c
        bands=(15,12,9,6,3)
        n=sum(c[h] for h in TITLES)
        assert sum(c[p] for p in bands)==total and n+c['skip']==c['hit']
        print('Major名场面',f"决赛={total} 触发={c['hit']} 期望={sum(c[p]*p for p in bands)/100:.2f} 记录={n} 跳过={c['skip']} {W.state['id']}={c['hero']} 对手队={c['away']} 亚军队={c['lost']}")
        print('概率档场次',*(f'{p}%={c[p]}' for p in bands))
        print(*(f'{h}={c[h]}' for h in TITLES))
        for ex in self.examples:print(ex)
        print('Major名场面结束')
