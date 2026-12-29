"""CS Career 19 • one new career or an offline replay of a saved archive."""
import argparse,os,json,csv,sys
from pathlib import Path
from collections import Counter
from datetime import datetime
from tempfile import mkdtemp
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
ATTR='瞄准 道具 理解 狙击 颜值 战术 心态 大赛发挥 职业态度 团队协作 沟通'.split()
REASON={'出道':'首次签约','留队':'继续效力','被踢':'被调整出首发后重新签约','解散':'原队解散后重新签约','跟随':'跟随离队队友','主动':'主动转会','复出':'休赛后复出','缺员转队':'原队无法补齐阵容，转投新队'}
def fmt(v):return grade(v)
def grade(v):return 'S+' if v==1000 else 'S' if v>=900 else 'A' if v>=800 else 'B' if v>=700 else 'C' if v>=600 else 'D' if v>=500 else 'E'
def attrs(x):return ['   '.join(f'{ATTR[j]} {fmt(x[j])}' for j in range(i,min(len(x),i+4))) for i in range(0,len(x),4)]
def ratio(pair):return f'{pair[0]}:{pair[1]}'
def assemble(data,trace,nick):
    sessions=data['seasons']
    byyear={r['year']:r for r in sessions}
    for r in sessions:r.update(events={},history=[])
    for t in trace:
        if not isinstance(t,dict):continue
        stage=t.get('stage')
        if 'window' in t and isinstance(t.get('event'),dict):
            if t['window'] in byyear:byyear[t['window']]['history'].append(t['event'].get('action',''))
        elif stage=='rank':
            byyear[t['year']]['rank']={k:t[k] for k in ('tier','world_estimate','region','region_estimate')}
        elif stage=='annual_top':
            byyear[t['year']]['ranking_detail']=t
        elif stage=='nonmajor':
            r=byyear[t['year']]
            r.update(regular_results=t.get('regular_results',{}),ordinary=t['ordinary_titles'],honors=t['honors'])
        elif stage in ('major_qualification','major_progress','final_pair','map_plan','major_series','major_award','highlight'):
            ev=t['event']
            info=byyear[int(ev[:4])]['events'].setdefault(ev,{})
            info[stage]={k:v for k,v in t.items() if k not in ('weights','probabilities')}
    data['id']=nick
    for r in sessions:
        if r['idle']:continue
        assert len(r['roster'])==5 and sum(m['hero'] for m in r['roster'])==1
        assert sum(m['igl'] for m in r['roster'])==1
        assert r['titles']==len(r['ordinary'])+sum(v=='冠军' for v in [*r['elite'].values(),*r['major'].values()])
        for e,result in r['major'].items():
            info=r['events'][e]
            if result in ('冠军','亚军'):
                f=info['major_series']
                assert sum(f['wins'])==len(f['maps']) and (f['wins'][0]>f['wins'][1])==(result=='冠军')
                assert [m['map'] for m in f['maps']]==info['map_plan']['maps'][:len(f['maps'])]
    return data

def cards(d):
    from live_major_series import performance
    name=d['id'];a=d['identity'];out=[]
    def page(title,*lines):out.append([title,[str(v) for v in lines if v!='']])
    def names(players):
        double=sum(p.get('role',p.get('T')) in ('主狙','双狙') for p in players)>1
        labels=[]
        for p in players:
            hero=p.get('hero') or p.get('id')=='hero'
            role=p.get('role') or p.get('T','步枪')
            if double and role in ('主狙','双狙'):role='双狙位'
            labels.append((name if hero else p['name'])+'［'+role+(' / 指挥' if p.get('igl') or p.get('IGL') else '')+'］')
        return ('双狙阵容  ·  ' if double else '')+'  ·  '.join(labels)
    def route(q):
        mode,_,area=(q.get('route') or '暂无资格路径').partition(':')
        zone={'EU':'欧洲','AM':'美洲','AS':'亚洲','AP':'亚太','NA':'北美','SA':'南美','World':'全球','OCE':'大洋洲','CIS':'独联体'}.get(area,area)
        label={'points':'赛区积分','rmr':'RMR 资格赛','mainQ':'线下预选赛','minor':'Minor 预选赛','Legend':'传奇组席位','Returning':'回归席位','MRQ':'MRQ 预选赛','VRS':'VRS 排名资格','RMR范围外':'未进入 RMR 范围','缺有效榜位':'没有有效排名'}.get(mode,mode)
        return (zone+' · ' if zone else '')+label
    page('建档  /  '+name,f"{a['country']}   ·   {a['birth']} 年出生   ·   {a['age']} 岁于 {a['debut']} 年出道",f"出道原因  {a['reason']}    T 方 {a['pos']}    CT 方 {a['ct']}")
    page('初始能力',f"综合 {fmt(a['initial'])}    天赋 {fmt(min(999,a['cap']))}",*attrs(a['attrs']),*(['忠诚  '+a['loyalty']] if 'loyalty' in a else []))
    prev=None;prev_key=None;stats=Counter();finals=[];teams=[];breaks=[];titles=[];awards=[];high=[];top=[];peak=0
    for r in d['seasons']:
        y=r['year'];head=f"{y}  /  {r['age']} 岁";reason=r['reason']
        if r['idle']:
            breaks.append(str(y));page(head+'  /  休赛',f'离队情况  {reason}，本年没有赛事或奖项。')
        else:
            stats['季']+=1;peak=max(peak,r['ability'])
            team=r['team'];rank=r['rank']
            action=REASON.get(reason,reason)
            if prev_key!=r['key'] and reason=='留队':action='阵容继承'
            if r['followed']:action+=' '+r['followed']
            if prev_key!=r['key']:teams.append(team)
            transition=f'{prev} → {team}' if prev is not None and prev_key!=r['key'] else team
            prev,prev_key=team,r['key']
            active=rank['world_estimate']
            world=rank['tier']
            local=rank['region_estimate']
            region='暂无对照' if not local else '前 3' if local<=3 else '第 4–10' if local<=10 else '第 11–20' if local<=20 else '第 21–50' if local<=50 else '前 50 之外'
            if local and active and active<=100 and local>active:
                region='前 10' if local<=10 else '前 20' if local<=20 else '前 50' if local<=50 else '前 50 之外' if active>50 else '独立估算，名次待核'
            page(head+'  /  '+transition,action+('    接替 '+r['replaced'] if r['replaced'] else ''),
                 *(['指挥负荷  '+r['load']] if r.get('load') else []),
                 '历史事件  '+'、'.join(r['history']) if r['history'] else '',
                 f"综合 {fmt(r['ability'])}    世界 {world}    {rank['region']}赛区（估算）{region}",
                 names(r['roster']))
            if 'regular_results' in r and d.get('rules203'):
                page(f'{y}  /  普通赛事','参赛  '+'、'.join(r['regular_results']) if r['regular_results'] else '未参赛')
            if r['elite']:
                page(f'{y}  /  超精',*[e+'  ·  '+('未进淘汰赛' if v=='八强前' else v) for e,v in r['elite'].items()])
            if not r['major']:page('Major  /  '+str(y),'本年未举办 Major。')
            for ev,result in r['major'].items():
                info=r['events'][ev];q=info['major_qualification'];title=ev.replace('_',' ')+' Major'
                entry=q['entry'];stats['参赛']+=bool(entry)
                detail=f"{route(q)}  ·  从 S{entry} 开始" if entry else f"{route(q)}  ·  未入选"
                award=info.get('major_award')
                note=''
                if award:
                    note='个人荣誉  '+{'none':'无奖'}.get(award['award'],award['award'])
                final=result in ('冠军','亚军')
                if entry and not final:detail+='  ·  '+info['major_progress']['outcome']
                page(title,detail+('  ·  晋级决赛' if final else ''),'' if final else note)
                if final:
                    stats['决赛']+=1
                    pair=info['final_pair'];foe=pair['away'];plan=info['map_plan'];f=info['major_series']
                    keys={r['key']:team,foe['key']:foe['name']}
                    page('决赛  /  '+team+' vs '+foe['name'],team+'  '+names(r['roster']),foe['name']+'  '+foe['band']+'  '+names(foe['players']),
                         '首禁  '+'  /  '.join(keys.get(k,k)+' 禁 '+m for k,m in plan['bans']),
                         f"BO{len(plan['maps'])}    "+' → '.join(plan['maps']))
                    wins=[0,0]
                    me=next(j for j,p in enumerate(r['roster']) if p['hero'])
                    for j,g in enumerate(f['maps'],1):
                        i=int(g['score'][0]<g['score'][1]);wins[i]+=1
                        page(f"图 {j}  /  {g['map']}",f"半场 {ratio(g['half'])}   终场 {ratio(g['score'])}"+(f"   加时 {g['ot']} 轮" if g['ot'] else ''),
                             f"{team}  {ratio(wins)}  {foe['name']}    个人表现 {performance(g['performance'][0][me])}",
                             g.get('load_event',''),
                             '下半场心态失守' if g['hero_second']<g['hero_first'] else '')
                    assert wins==f['wins']
                    event=title if str(y) in title else f"{y} · {title}"
                    finals.append(f"{event} · {team} {wins[0]} : {wins[1]} {foe['name']} · {result}")
                    if 'highlight' in info:
                        h=info['highlight'];who=name if h['player_id']=='hero' else h['player']
                        story=f"{title} · {h['map']} · [{h['team']}] {who} · {h['title']}"
                        high.append(story);page('名场面',story)
                    page(title+'  /  '+result,team+'  '+ratio(wins)+'  '+foe['name'],note)
                if result=='冠军':stats['Major冠军']+=1;titles.append(title)
                prize=info.get('major_award',{}).get('award')
                if prize in ('MVP','EVP'):
                    awards.append((y,title,prize));stats['Major'+prize]+=1
            for ev,v in r['elite'].items():
                if v=='冠军':titles.append(ev);stats['超精']+=1
            stats['普通']+=len(r['ordinary']);titles.extend(r['ordinary'])
            for ev,(_,prize,place) in r['honors'].items():awards.append((y,ev,prize))
            yr=[(e,v) for year,e,v in awards if year==y]
            majors={e.replace('_',' ')+' Major' for e in r['major']}
            yr.sort(key=lambda row:(row[1]!='MVP',0 if row[0] in majors else 1 if row[0] in r['elite'] else 2))
            assert [sum(v==t for e,v in yr) for t in ('MVP','EVP')]==[r['mvp'],r['evp']]
            cups=[e.replace('_',' ')+' Major' for e,v in r['major'].items() if v=='冠军']
            cups.extend(e for e,v in r['elite'].items() if v=='冠军')
            cups.extend(r['ordinary'])
            page(f'{y}  /  年度荣誉',f"冠军 {r['titles']}    MVP {r['mvp']}    EVP {r['evp']}","冠军 · "+("、".join(cups) or "无"),*[v+'  ·  '+e for e,v in yr],
                 '年度排名  '+r['band'],'')
            if r['band']!='榜外':top.append(f"{y} {r['band']}")
            stats['第一']+=r['band']=='TOP1'
        if r.get("final_season"):continue
        moves=[]
        if r['switch'] is not None:moves.append('CS2 切换  '+('不适应，综合 '+fmt(r['ability'])+' → '+fmt(r['pre']) if r['switch'] else '适应'))
        if r['switch']:
            moves.append('切换后  '+'  '.join(f'{ATTR[j]} {fmt(v)}→{fmt(w)}' for j,(v,w) in enumerate(zip(r['attrs'],r['pre_x'])) if v!=w))
            moves.append(f"天赋 {fmt(min(999,r['cap']))} → {fmt(min(999,r['after_cap']))}")
        for j,v,w,gain in r['moves']:moves.append(f"{ATTR[j]}  {fmt(v)} → {fmt(w)}")
        if not r['moves']:moves.append('本次年终成长与下滑没有改变属性。')
        elif r['pre']==r['after']:
            used={0,1,2,3} if a['pos']=='主狙' else {0,1,2}
            if not any(i in used and before!=after for i,before,after,_ in r['moves']):
                moves.append('本次变动没有改变参与位置评分的属性，因此综合不变。')
            elif r['after']==r['after_cap']:moves.append('综合已达到天赋。')
            else:moves.append('按位置加权并保留一位小数后，综合未变。')
        if 'loyalty' in a:
            old=[r['ability'],min(999,r['cap']),*r['attrs']]
            new=[r['after'],min(999,r['after_cap']),*r['after_x']]
            lines=[k+'  '+(fmt(v)+' → ' if fmt(v)!=fmt(w) else '')+fmt(w)
                   for k,v,w in zip(['综合','天赋',*ATTR],old,new)]
            page(f'{y}  /  年终变化',r.get('role_change',''),*lines,'忠诚  '+a['loyalty'],'下赛季接任主指挥' if r.get('turn') else '')
            continue
        page(f'{y}  /  年终变化',f"成长 {'命中' if r['up'] else '未中'}    下滑 {'命中' if r['down'] else '未中'}",
             *moves,f"综合 {fmt(r['ability'])} → {fmt(r['after'])}    天赋 {fmt(min(999,r['after_cap']))}",
             '下赛季接任主指挥' if r.get('turn') else '')
    last=d['seasons'][-1]
    ending=f"{last['year']} 年退役，{last['age']} 岁" if d['retired'] else f"截至 2026 年底未退役，{last['age']} 岁"+('（休赛）' if last['idle'] else '')
    if stats['第一']:remark=f"曾 {stats['第一']} 次登上世界第一。"
    elif stats['MajorMVP']:remark=f"曾拿到 {stats['MajorMVP']} 枚 Major MVP。"
    elif stats['Major冠军']:remark='已捧起 Major 奖杯。'
    elif stats['决赛']:remark='曾闯入 Major 决赛，距离捧杯只差一场胜利。'
    elif top:remark='凭借赛季表现跻身年度前二十。'
    elif titles:remark='留下了冠军纪录，还没有进入年度前二十。'
    else:remark='观察期内尚未夺冠。'
    active_years=[r for r in d['seasons'] if not r['idle']]
    best=max(active_years,key=lambda r:(r['ability'],r['titles']))
    peak_line=f"在队峰值 {fmt(peak)}  ·  {best['year']} 年 {best['team']}"
    switch=next((r for r in d['seasons'] if r['switch']),None)
    if switch:
        peak_line+=f"    CS2 切换后天赋 {fmt(min(999,switch['after_cap']))}"
    page('生涯档案  /  '+name,ending, ' → '.join(teams),
         f"在队 {stats['季']} 季    休赛 "+('、'.join(breaks) or '无'),peak_line,
         f"Major 参赛 {stats['参赛']}    决赛 {stats['决赛']}    冠军 {stats['Major冠军']}",
         *finals,
         f"冠军 {len(titles)}    普通 {stats['普通']}    超精 {stats['超精']}    Major {stats['Major冠军']}",
         *[f"{tag} {sum(v==tag for _,_,v in awards)}    其中 Major {stats['Major'+tag]}" for tag in ('MVP','EVP')],
         '年度入榜  '+(' · '.join(top) or '无'),f'名场面 {len(high)} 次（含队友及对手）',*high,remark)
    return out

def save(d,deck):
    import os
    directory=Path(os.getenv('CS_SAVE_ROOT') or ROOT/'careers')
    directory.mkdir(exist_ok=True)
    dest=Path(mkdtemp(prefix=datetime.now().strftime('%Y%m%d_%H%M%S_'),dir=directory))
    raw=json.dumps(d,ensure_ascii=False,indent=2)
    text='\n\n'.join('━━ '+title+' ━━\n'+'\n'.join(body) for title,body in deck)
    (dest/'career.json').write_text(raw,encoding='utf8')
    (dest/'career.txt').write_text(text,encoding='utf8')
    with ZipFile(dest/'career.zip','w',ZIP_DEFLATED) as f:
        for item in ('career.json','career.txt'):f.write(dest/item,item)
    return dest

