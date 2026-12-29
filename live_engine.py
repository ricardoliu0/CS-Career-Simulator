from contextlib import nullcontext
import wheel20 as W
import roles240 as roles
from live_annual_top import AnnualTop
"""V5.1 + non-Major titles. Python 3.11+."""
from live_nonmajor_top import NonMajor
from live_major_progress import Major
import argparse
from bisect import bisect_left
from itertools import combinations
from statistics import mean
import gzip
from tempfile import mkdtemp
import csv
from pathlib import Path
from random import Random
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent/'cs_data'
import secrets, io, os
SEED = 0  # Legacy constructors only. Each live spin obtains fresh entropy in wheel20.
T = {'突破':(70,10,20),'自由':(55,10,35),'补枪':(60,15,25),'道具':(35,40,25)}
CT = {'大区主防':(50,20,30),'大区协防':(45,25,30),'小区主防':(60,15,25),'小区协防':(50,20,30)}

def openings(n):
    rng = Random(SEED)
    with (ROOT/'country_weights.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    continents={}
    countries=defaultdict(list)
    for r in rows:
        c=r['continent']
        continents[c]=float(r['continent_pct'])
        countries[c].append((r['country_or_region'],float(r['within_continent_pct'])))
    assert len(rows)==71 and abs(sum(continents.values())-100)<.001
    assert all(abs(sum(w for n,w in a)-100)<.001 for a in countries.values())
    def skill(rng):
        # Integer tenths. E 40–49.9, S 90–95.
        i=rng.choices(range(6),cum_weights=(10,95,395,785,985,1000))[0]
        return 400+100*i+rng.randrange(51 if i==5 else 100)
    for _ in range(n):
        custom=W.state.get('custom',{})
        c=next((k for k,items in countries.items() if custom.get('国籍') in dict(items)),None) or W.choose('大洲',continents,continents.values())
        country=custom.get('国籍') or W.choose('国籍',*zip(*countries[c]))
        attempts=0
        checks=0
        while True:
            attempts+=1
            def born(r):
                b=r.choices(range(3),(25,55,20))[0]
                return r.randint(*((1997,1999),(2000,2005),(2006,2010))[b])
            age_lock=int(custom.get('出道年龄',0))
            if '出生年份' in custom:birth=int(custom['出生年份'])
            elif age_lock:
                years=[b for b in range(1997,2011) if 2016<=b+age_lock<=2025]
                birth=W.choose('出生年份',years,[25/3 if b<2000 else 55/6 if b<2006 else 4 for b in years])
            else:birth=W.choose('出生年份',range(1997,2011),[25/3]*3+[55/6]*6+[20/5]*5) if W.v211() else W.roll('出生年份',born)
            weights=(2,9,24,34,24,7)
            if W.state['version']>=204:
                ages=[(a,w) for a,w in enumerate(weights,14) if 2016<=birth+a<=2025 and (not age_lock or a==age_lock)]
                if not ages:
                    W.show('没有可用出道年份，重新抽取出生年份')
                    continue
                remaining=sum(w for a,w in ages)
                W.show('出道年龄分布','  '.join(f'{a}岁 {w/remaining:.2%}' for a,w in ages))
                for age,weight in ages:
                    year=birth+age
                    if weight==remaining:
                        W.show(f'{year} · {age} 岁确定出道')
                        break
                    checks+=1
                    if W.test(f'{year} · {age} 岁出道',weight/remaining,'出道','未出道' if W.v211() else '继续下一年'):
                        break
                    remaining-=weight
                break
            # V20–V20.3 completed debut records retain their original draw sequence.
            for age,p in enumerate(weights,14):
                year=birth+age
                if not 2016<=year<=2025: continue
                checks+=1
                last=age==19 or year==2025
                W.last_debut=f'{year} · {age} 岁出道  {p/100:.2%}' if last else None
                if last:W.show('这是该出生年份最后一次出道机会')
                if W.test(f'{year} · {age} 岁出道',p/100,'出道','未出道'):
                    break
            else:
                W.show('未能出道，保留国籍，重新抽取出生年份。')
                continue
            break
        while True:
            fixed=any(k in custom for k in W.ATTR[:4])
            rifle='T 方位置' in custom or 'CT 方位置' in custom
            max_skill=min(950,999-100*'SABCD'.index(custom.get('天赋','S')))
            def draw_skill(r):
                while True:
                    value=skill(r)
                    if value<=max_skill:return value
            a,d,h,s=[int(custom['初始综合'])*10]*4 if '初始综合' in custom else [900-100*'SABCDE'.index(custom[attr]) if attr in custom else W.roll(attr,draw_skill,W.grade if W.v211() else lambda v:v/10,segments=W.grades([0 if i< 'SABCD'.index(custom.get('天赋','S')) else w for i,w in enumerate([15,200,390,300,85,10])])) for attr in W.ATTR[:4]]
            gap=s//100-a//100
            if custom.get('位置')=='主狙' or (not rifle and '位置' not in custom and gap>=0 and W.test('主狙判定',(20,35,50,65)[min(3,gap)]/100,'主狙','步枪')):
                t=ct='主狙'
                start=(20*a+5*d+15*h+60*s+50)//100
            else:
                fit=[(a*wa+d*wd+h*wh)/1000 for wa,wd,wh in T.values()]
                t=custom.get('T 方位置') or W.choose('T 方位置',T,[2**((v-max(fit))/5) for v in fit] if W.v211() else None); ct=custom.get('CT 方位置') or W.choose('CT 方位置',CT)
                def side(w):
                    return a*w[0]+d*w[1]+h*w[2]
                start=(3*side(T[t])+2*side(CT[ct])+250)//500
            if fixed or start>=500: break
            W.show('综合未达标，重新抽取基础能力')

        W.show('位置',t,ct,'综合',W.grade(start) if W.v211() else start/10)
        def talent(r):
            i=r.choices(range(5),(5,10,40,30,15))[0]
            edges=(0,.2,.4,.65,.85,1)
            return int(start+(1000-start)*r.uniform(edges[i],edges[i+1])+.5)
        if W.v211():
            # Integrate the original piecewise uniform roll across rounded grade boundaries.
            mass=Counter()
            edges=[start+(1000-start)*p for p in (0,.2,.4,.65,.85,1)]
            for lo,hi,q in zip(edges,edges[1:],(5,10,40,30,15)):
                for g in range(4,11):
                    overlap=max(0,min(hi,100*g+99.5)-max(lo,100*g-.5))
                    if overlap:mass[W.grade(min(999,g*100))]+=q*overlap/(hi-lo)
            if W.state['version']>=228 and '天赋' in custom:
                low=900-100*'SABCD'.index(custom['天赋'])
                high=1000 if low==900 else low+99
                def conditional(r):
                    while True:
                        v=talent(r)
                        if low<=v<=high:return v
                with W.batch('档内数值'):
                    cap=W.roll('天赋',conditional)
            else:
                cap=max(start,(900 if W.state.get('version',0)>=224 else 950)-100*'SABCD'.index(custom['天赋'])) if '天赋' in custom else W.roll('天赋',talent,lambda n:W.grade(min(n,999)),segments=W.grades([mass[g] for g in 'SABCDE']))
        else:cap=W.roll('天赋上限',talent,lambda v:v/10)
        assert 400<=start<=cap<=1000 and 14<=year-birth<=19
        yield year,age,country,t,start,cap,attempts,checks,ct,[a,d,h,s]


import sqlite3
from statistics import median
from functools import lru_cache
from bisect import bisect_right

CODES='RU DK PL SE UA FI FR DE BG PT RO BY CZ GB NO RS ES SK HU XK LV BE LT EE MK BA NL CH HR IE ME AT GR LU BR AR UY CL CO PE US CA MX GT CN KZ MN TR TH IL KR SG ID MY UZ PH VN AZ HK JO LB GE IQ KG PK PS TW TJ AU NZ ZA'.split()
NAMES='俄罗斯 丹麦 波兰 瑞典 乌克兰 芬兰 法国 德国 保加利亚 葡萄牙 罗马尼亚 白俄罗斯 捷克 英国 挪威 塞尔维亚 西班牙 斯洛伐克 匈牙利 科索沃 拉脱维亚 比利时 立陶宛 爱沙尼亚 北马其顿 波黑 荷兰 瑞士 克罗地亚 爱尔兰 黑山 奥地利 希腊 卢森堡 巴西 阿根廷 乌拉圭 智利 哥伦比亚 秘鲁 美国 加拿大 墨西哥 危地马拉 中国 哈萨克斯坦 蒙古 土耳其 泰国 以色列 韩国 新加坡 印度尼西亚 马来西亚 乌兹别克斯坦 菲律宾 越南 阿塞拜疆 中国香港 约旦 黎巴嫩 格鲁吉亚 伊拉克 吉尔吉斯斯坦 巴基斯坦 巴勒斯坦 中国台湾 塔吉克斯坦 澳大利亚 新西兰 南非'.split()
ISO=dict(zip(NAMES,CODES,strict=True))
COUNTRY={'AC': '阿森松岛', 'AD': '安道尔', 'AE': '阿拉伯联合酋长国', 'AF': '阿富汗', 'AG': '安提瓜和巴布达', 'AI': '安圭拉', 'AL': '阿尔巴尼亚', 'AM': '亚美尼亚', 'AN': '库拉索', 'AO': '安哥拉', 'AQ': '南极洲', 'AR': '阿根廷', 'AS': '美属萨摩亚', 'AT': '奥地利', 'AU': '澳大利亚', 'AW': '阿鲁巴', 'AX': '奥兰群岛', 'AZ': '阿塞拜疆', 'BA': '波斯尼亚和黑塞哥维那', 'BB': '巴巴多斯', 'BD': '孟加拉国', 'BE': '比利时', 'BF': '布基纳法索', 'BG': '保加利亚', 'BH': '巴林', 'BI': '布隆迪', 'BJ': '贝宁', 'BL': '圣巴泰勒米', 'BM': '百慕大', 'BN': '文莱', 'BO': '玻利维亚', 'BQ': '荷属加勒比区', 'BR': '巴西', 'BS': '巴哈马', 'BT': '不丹', 'BU': '缅甸', 'BV': '布韦岛', 'BW': '博茨瓦纳', 'BY': '白俄罗斯', 'BZ': '伯利兹', 'CA': '加拿大', 'CC': '科科斯（基林）群岛', 'CD': '刚果（金）', 'CF': '中非共和国', 'CG': '刚果（布）', 'CH': '瑞士', 'CI': '科特迪瓦', 'CK': '库克群岛', 'CL': '智利', 'CM': '喀麦隆', 'CN': '中国', 'CO': '哥伦比亚', 'CP': '克利珀顿岛', 'CQ': '萨克岛', 'CR': '哥斯达黎加', 'CS': '塞尔维亚', 'CU': '古巴', 'CV': '佛得角', 'CW': '库拉索', 'CX': '圣诞岛', 'CY': '塞浦路斯', 'CZ': '捷克', 'DD': '德国', 'DE': '德国', 'DG': '迪戈加西亚岛', 'DJ': '吉布提', 'DK': '丹麦', 'DM': '多米尼克', 'DO': '多米尼加共和国', 'DY': '贝宁', 'DZ': '阿尔及利亚', 'EA': '休达及梅利利亚', 'EC': '厄瓜多尔', 'EE': '爱沙尼亚', 'EG': '埃及', 'EH': '西撒哈拉', 'ER': '厄立特里亚', 'ES': '西班牙', 'ET': '埃塞俄比亚', 'EU': '欧洲混编', 'EZ': '欧元区', 'FI': '芬兰', 'FJ': '斐济', 'FK': '福克兰群岛', 'FM': '密克罗尼西亚', 'FO': '法罗群岛', 'FR': '法国', 'FX': '法国', 'GA': '加蓬', 'GB': '英国', 'GD': '格林纳达', 'GE': '格鲁吉亚', 'GF': '法属圭亚那', 'GG': '根西岛', 'GH': '加纳', 'GI': '直布罗陀', 'GL': '格陵兰', 'GM': '冈比亚', 'GN': '几内亚', 'GP': '瓜德罗普', 'GQ': '赤道几内亚', 'GR': '希腊', 'GS': '南乔治亚和南桑威奇群岛', 'GT': '危地马拉', 'GU': '关岛', 'GW': '几内亚比绍', 'GY': '圭亚那', 'HK': '中国香港', 'HM': '赫德岛和麦克唐纳群岛', 'HN': '洪都拉斯', 'HR': '克罗地亚', 'HT': '海地', 'HU': '匈牙利', 'HV': '布基纳法索', 'IC': '加纳利群岛', 'ID': '印度尼西亚', 'IE': '爱尔兰', 'IL': '以色列', 'IM': '马恩岛', 'IN': '印度', 'IO': '英属印度洋领地', 'IQ': '伊拉克', 'IR': '伊朗', 'IS': '冰岛', 'IT': '意大利', 'JE': '泽西岛', 'JM': '牙买加', 'JO': '约旦', 'JP': '日本', 'KE': '肯尼亚', 'KG': '吉尔吉斯斯坦', 'KH': '柬埔寨', 'KI': '基里巴斯', 'KM': '科摩罗', 'KN': '圣基茨和尼维斯', 'KP': '朝鲜', 'KR': '韩国', 'KW': '科威特', 'KY': '开曼群岛', 'KZ': '哈萨克斯坦', 'LA': '老挝', 'LB': '黎巴嫩', 'LC': '圣卢西亚', 'LI': '列支敦士登', 'LK': '斯里兰卡', 'LR': '利比里亚', 'LS': '莱索托', 'LT': '立陶宛', 'LU': '卢森堡', 'LV': '拉脱维亚', 'LY': '利比亚', 'MA': '摩洛哥', 'MC': '摩纳哥', 'MD': '摩尔多瓦', 'ME': '黑山', 'MF': '法属圣马丁', 'MG': '马达加斯加', 'MH': '马绍尔群岛', 'MK': '北马其顿', 'ML': '马里', 'MM': '缅甸', 'MN': '蒙古', 'MO': '中国澳门', 'MP': '北马里亚纳群岛', 'MQ': '马提尼克', 'MR': '毛里塔尼亚', 'MS': '蒙特塞拉特', 'MT': '马耳他', 'MU': '毛里求斯', 'MV': '马尔代夫', 'MW': '马拉维', 'MX': '墨西哥', 'MY': '马来西亚', 'MZ': '莫桑比克', 'NA': '纳米比亚', 'NC': '新喀里多尼亚', 'NE': '尼日尔', 'NF': '诺福克岛', 'NG': '尼日利亚', 'NH': '瓦努阿图', 'NI': '尼加拉瓜', 'NL': '荷兰', 'NO': '挪威', 'NP': '尼泊尔', 'NR': '瑙鲁', 'NU': '纽埃', 'NZ': '新西兰', 'OM': '阿曼', 'PA': '巴拿马', 'PE': '秘鲁', 'PF': '法属波利尼西亚', 'PG': '巴布亚新几内亚', 'PH': '菲律宾', 'PK': '巴基斯坦', 'PL': '波兰', 'PM': '圣皮埃尔和密克隆群岛', 'PN': '皮特凯恩群岛', 'PR': '波多黎各', 'PS': '巴勒斯坦领土', 'PT': '葡萄牙', 'PW': '帕劳', 'PY': '巴拉圭', 'QA': '卡塔尔', 'QO': '大洋洲边远群岛', 'RE': '留尼汪', 'RH': '津巴布韦', 'RO': '罗马尼亚', 'RS': '塞尔维亚', 'RU': '俄罗斯', 'RW': '卢旺达', 'SA': '沙特阿拉伯', 'SB': '所罗门群岛', 'SC': '塞舌尔', 'SD': '苏丹', 'SE': '瑞典', 'SG': '新加坡', 'SH': '圣赫勒拿', 'SI': '斯洛文尼亚', 'SJ': '斯瓦尔巴和扬马延', 'SK': '斯洛伐克', 'SL': '塞拉利昂', 'SM': '圣马力诺', 'SN': '塞内加尔', 'SO': '索马里', 'SR': '苏里南', 'SS': '南苏丹', 'ST': '圣多美和普林西比', 'SU': '俄罗斯', 'SV': '萨尔瓦多', 'SX': '荷属圣马丁', 'SY': '叙利亚', 'SZ': '斯威士兰', 'TA': '特里斯坦-达库尼亚群岛', 'TC': '特克斯和凯科斯群岛', 'TD': '乍得', 'TF': '法属南部领地', 'TG': '多哥', 'TH': '泰国', 'TJ': '塔吉克斯坦', 'TK': '托克劳', 'TL': '东帝汶', 'TM': '土库曼斯坦', 'TN': '突尼斯', 'TO': '汤加', 'TP': '东帝汶', 'TR': '土耳其', 'TT': '特立尼达和多巴哥', 'TV': '图瓦卢', 'TW': '中国台湾', 'TZ': '坦桑尼亚', 'UA': '乌克兰', 'UG': '乌干达', 'UK': '英国', 'UM': '美国本土外小岛屿', 'UN': '联合国', 'US': '美国', 'UY': '乌拉圭', 'UZ': '乌兹别克斯坦', 'VA': '梵蒂冈', 'VC': '圣文森特和格林纳丁斯', 'VD': '越南', 'VE': '委内瑞拉', 'VG': '英属维尔京群岛', 'VI': '美属维尔京群岛', 'VN': '越南', 'VU': '瓦努阿图', 'WF': '瓦利斯和富图纳', 'WS': '萨摩亚', 'XA': '伪地区', 'XB': '伪双向语言地区', 'XK': '科索沃', 'YD': '也门', 'YE': '也门', 'YT': '马约特', 'YU': '塞尔维亚', 'ZA': '南非', 'ZM': '赞比亚', 'ZR': '刚果（金）', 'ZW': '津巴布韦', 'ZZ': '未知地区', '混编': '国际混编'}
COUNTRY.update(zip(CODES,NAMES))
def nation(k):return COUNTRY.get(k,k)

LANG={'很高':[35,40,19,5,1],'较高':[23,38,28,9,2],'中等':[12,28,36,19,5],'较低':[6,18,34,30,12],'很低':[3,10,27,37,23]}
COMM=[[55,45,0,0],[52,48,0,0],[42,53,5,0],[15,45,35,5],[4,21,45,30]]
WEIGHT=[[.2,1.8,23,75],[1,6,36,57],[4,15,46,35],[12,28,42,18]]
TIERS=['1–10','11–20','21–50','51–100']
def pick(items,weights,u):
    q=u*sum(weights)
    for item,w in zip(items,weights):
        q-=w
        if q<0: return item
    return items[-1]

# Run from the repository root. Read-only, annual_pool.csv fixes the draw order.
def pools():
    with (ROOT/'country_weights.csv').open(encoding='utf-8-sig') as f:
        w=list(csv.DictReader(f))
    path=ROOT/'annual_2016_2026'
    db=sqlite3.connect((path/'annual.sqlite').as_uri()+'?mode=ro',uri=True)
    scores={(y,str(i)):round(s*10) for y,i,s in db.execute('select year,player_id,score from player_year where score is not null')}
    rows={(y,k):(n,a,r,l,ids,aw,ig) for y,k,n,a,r,l,ids,aw,ig in db.execute('select year,key,nation,continent,rank_median,lineup,id_hints,awp,igl from team_seasons where debut_year_allowed=1')}
    db.close()
    data=defaultdict(list)
    with (path/'annual_pool.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            y,k=int(row['year']),row['key']
            if (y,k) not in rows:continue
            n,a,r,l,ids,aw,ig=rows.pop((y,k))
            assert 2016<=y<=2025
            data[y].append((k,n,a,bisect_left([10,20,50],float(r)),0))
            names=l.casefold().split('|')
            assert len(set(names))==5
            rosters[y,k]=(names.index(aw.casefold()) if aw else None,names.index(ig.casefold()),[scores.get((y,i)) if i.isdigit() else None for i in ids.split('|')])
            group=GROUPS[bisect_left([20,50],float(r))]
            raw=rosters[y,k][2]
            assert len(raw)==5 and len(names)==5
            if None not in raw:
                templates[group].append(tuple(sorted(raw,reverse=True)))
            meta[y,k]=(group,l.split('|'))
    assert not rows and len(rosters)==1706
    return {'正式':data},{x['country_or_region']:x['english_group'] for x in w},{x['continent']:float(x['continent_pct']) for x in w}

rosters={}
GROUPS=('1-20','21-50','51-100')
templates=defaultdict(list)
meta={}
fill_rng=Random(SEED+502)

@lru_cache(None)
def nearest(group,obs):
    # Match sorted observed scores to any subset of a complete team's slots.
    options=list(combinations(range(5),len(obs)))
    candidates=[]
    for t in templates[group]:
        error,idx=min((sum(abs(t[i]-v) for i,v in zip(indices,obs)),indices)
                      for indices in options)
        candidates.append((error,tuple(v for i,v in enumerate(t) if i not in idx)))
    candidates.sort(key=lambda pair:pair[0])
    cutoff=candidates[min(19,len(candidates)-1)][0]
    best=[rest for cost,rest in candidates if cost<cutoff]
    tied=[rest for cost,rest in candidates if cost==cutoff]
    return best,tied

@lru_cache(None)
def center(group):
    return mean(v for t in templates[group] for v in t)

def fill(raw,group,stream=None):
    if stream is None and None in raw:
        if W.v207():
            with W.batch('队友缺失评分补全'):
                return W.roll('补全',lambda r:fill(raw,group,r))
        return W.roll('队友缺失评分补全',lambda r:fill(raw,group,r),lambda values:' · '.join(str(v/10) for i,v in enumerate(values) if raw[i] is None))
    # Integer tenths. Scores are drawn anew for each independent career.
    obs=tuple(sorted((v for v in raw if v is not None),reverse=True))
    if len(obs)==5:return raw.copy()
    if not obs:
        rest=list(stream.choice(templates[group]))
    else:
        best,tied=nearest(group,obs)
        size=min(20,len(best)+len(tied))
        j=stream.randrange(size)
        sample=best[j] if j<len(best) else stream.choice(tied)
        # Same centering as team_score_trial.py, only for missing slots.
        shift=.75*(center(group)-mean(sample))
        rest=[max(0,min(950,round(v+shift))) for v in sample]
    stream.shuffle(rest)
    values=[rest.pop() if v is None else v for v in raw]
    assert not rest and all(a is None or a==b for a,b in zip(raw,values))
    return values

role=Random(SEED+500)
tie=Random(SEED+501)
aw_rng=Random(SEED+503)
LOWER_TENTHS=60  # (72.85-68)*5*48814/198547 = 5.96 points per missing slot
counts=Counter()
def record(aw,ig,s,lead,sniper,start,raw,names):
    c=Counter()
    c['n']+=1
    c['指挥']+=lead
    c['主狙']+=sniper
    c['兼任']+=lead and sniper
    rifles=[i for i in range(5) if i!=aw and (lead or i!=ig)]
    low=min(s[i] for i in rifles)
    weakest=[i for i in rifles if s[i]==low]
    forced=sniper and not lead and aw==ig
    dual=sniper and (forced or s[aw]-low>=100)
    drop=aw if sniper and not dual else W.choose('换谁' if W.v214() else '同分接替席位',weakest,display=lambda i:names[i] if W.v214() else i+1)
    assert (lead or drop!=ig) and (sniper or drop!=aw)
    c['同分抽签']+=len(weakest)>1 and drop!=aw
    c['双狙']+=dual
    c['指挥保护双狙']+=forced
    c['换原指挥']+=drop==ig
    c['换原主狙']+=drop==aw
    c['被换总分']+=s[drop]
    c['原队总分']+=sum(s)
    c['主角总分']+=start
    c['提升']+=start>s[drop]
    c['持平']+=start==s[drop]
    c[['<60','60–69.9','70–79.9','80–89.9','90+'][bisect_right([600,700,800,900],s[drop])]]+=1
    c['被换为模拟分']+=raw[drop] is None
    return c,drop,dual

summary=defaultdict(Counter)
SOCIAL=(.02,.15,.55,.85,.97)
def social_roll(label):
    g=W.state.get('custom',{}).get(label)
    if g:return (.01,.08,.35,.7,.91,.99)['SABCDE'.index(g)]
    if not W.v220():return W.number(label,lambda u:'B' if u<.55 else 'C',(.55,))
    return W.number(label,lambda u:'SABCDE'[bisect_right(SOCIAL,u)],SOCIAL)

def profile(x,skill,cap):
    load=[('指挥负荷',W.load_level)] if W.v240() and getattr(W,'load_level',None) else []
    return dict([('综合',W.grade(skill)),*load,('天赋',W.grade(min(999,cap))),*zip(W.ATTR,map(W.grade,x)),('忠诚',getattr(W,'loyalty','旧档未抽取'))])

def complete_attrs(x,tac,coop,v):
        x.extend([0]*7)
        grade=9-bisect_left((.005,.04,.14,.35,.74),tac)
        for ix,weights0 in [(4,(1,15,35,34,12,3)),(5,None),(6,(1,9,30,35,22,3)),(7,(1,9,30,35,22,3)),(8,(2,13,40,30,12,3) if W.v220() else (0,0,55,45,0,0)),(9,None),(10,None)]:
            def attr(r):
                g=r.choices(range(9,3,-1),weights0)[0] if weights0 else grade if ix==5 else 7 if (coop if ix==9 else v)<.55 else 6
                if W.v220() and ix in (9,10):g=9-bisect_right(SOCIAL,coop if ix==9 else v)
                return g*100+r.randrange(51 if g==9 else 100)
            g=W.state.get('custom',{}).get(W.ATTR[ix])
            if g:x[ix]=(900 if W.state.get('version',0)>=224 else 950)-100*'SABCDE'.index(g)
            elif W.v211() and weights0 is None:
                with W.batch('档内数值'):x[ix]=W.roll(W.ATTR[ix],attr)
            elif W.v211():x[ix]=W.roll(W.ATTR[ix],attr,W.grade,segments=W.grades(weights0))
            else:x[ix]=W.roll(W.ATTR[ix],attr,lambda n:n/10)

def debut(n,inputs):
    data,lang,continents=inputs
    @lru_cache(None)
    def choices(y,home,limit):
        local=defaultdict(list)
        foreign={}
        strong=False
        for tid,k,a,t,best in data[limit][y]:

            if k==home:
                local[t].append(tid)
                strong |= t<2
            else:
                foreign.setdefault(a,{}).setdefault(k,defaultdict(list))[t].append(tid)
        return local,foreign,sum(map(len,local.values())),strong
    rng=Random(SEED+400)
    special=Random(SEED+300)
    if any(not templates[g] for g in GROUPS):
        raise ValueError('有排名档没有完整模板')
    by_group=defaultdict(Counter)
    seq=0
    total=checks=first=crit=0
    for y,age,country,pos,start,cap,attempts,trials,ct,skills in openings(n):
        custom=W.state.get('custom',{})
        total+=attempts
        checks+=trials
        first+=attempts==1
        with (W.batch('隐藏特性') if W.v211() else nullcontext()):
            early=W.test('早熟',(0,5,10,20,35,50)[bisect_left((899,929,949,969,989),cap)]/100)
            if not any(k in custom for k in ['初始综合',*W.ATTR[:4]]) and early and start<750 and cap>=970 and W.test('首年暴击',.5):
                rate=W.roll('暴击比例',lambda r:r.randint(40,60),lambda v:f'{v}%')
                crit+=1
                start+=min(880-start,((cap-start)*rate+50)//100)
        group=lang[country]
        if W.v211():
            with W.batch('语言背景'):
                eng=0 if group=='常用英语*' else W.choose('英语档位',range(5),LANG.get(group,LANG['中等']))
            v=social_roll('沟通')
        else:
            eng=0 if group=='常用英语*' else W.choose('英语档位',range(5),LANG.get(group,LANG['中等']))
            v=W.number('沟通',lambda u:('良好' if u<.55 else '一般')+' · 语言档 '+str(pick(range(4),COMM[eng],u)))
        if W.v212():
            bounds=(.005,.04,.14,.35,.74)
            tac=(.002,.02,.09,.25,.5,.9)['SABCDE'.index(custom['战术'])] if '战术' in custom else W.number('战术',lambda v:'SABCDE'[bisect_left(bounds,v)],bounds)
            coop=social_roll('团队协作')
            complete_attrs(skills,tac,coop,v)
            if W.v220():W.loyalty=custom.get('忠诚') or W.choose('忠诚','SABCDE',[5,15,30,30,15,5])
        comm=pick(range(4),COMM[eng],v)
        band=bisect_right([3250,3750,4250],3*start+2*cap)
        home=ISO[country]
        for limit in data:
            local,foreign,num,strong=choices(y,home,limit)
            p=(60 if num==1 else 35 if num<=3 else 15)+(8,0,-12,-22)[comm]
            p+=(-8 if age<17 else 5 if age>=18 else 0)-5*strong
            p-=10 if y==2016 else 5 if y<=2020 else 0
            if '首队' in custom:
                tid=custom['首队']
                nation_id,tier=next((k,t) for key,k,a,t,_ in data[limit][y] if key==tid)
                intl=nation_id!=home
                pool={tier:[tid]}
            else:
                intl=not num or (bool(foreign) and W.test('签约方向',max(5,min(90,p))/100,'非本国战队' if W.v211() else '海外','本国战队' if W.v211() else '本土'))
                if intl:
                    a=W.choose('目的大洲',foreign,[continents[k] for k in foreign])
                    nations=foreign[a]
                    pool=nations[W.choose('战队地区',nations,display=nation if W.v212() else str)]
                else: pool=local
            slots=sorted(pool)
            weights=[WEIGHT[band][i]*(1.5 if not intl and i<2 else 1) for i in slots]
            if W.v211():
                choices_by_team=[(i,k,w/len(pool[i])) for i,w in zip(slots,weights) for k in pool[i]]
                if '首队' not in custom:tier,tid,_=W.choose('首队',choices_by_team,[t[2] for t in choices_by_team],lambda t:team_name(y,t[1]))
                if not W.v212():
                    bounds=(.005,.04,.14,.35,.74)
                    tac=(.002,.02,.09,.25,.5,.9)['SABCDE'.index(custom['战术'])] if '战术' in custom else W.number('战术',lambda v:'SABCDE'[bisect_left(bounds,v)],bounds)
                    coop=social_roll('团队协作')
            else:
                tier=W.choose('首队档位',slots,weights,lambda v:['TOP10','TOP20','TOP50','榜外或其他'][v])
                tid=W.choose('首队',pool[tier],display=lambda k:team_name(y,k))
                # Same communication roll for both language contexts.
                tac=W.number('战术档',lambda v:'SABCDE'[bisect_left((.005,.04,.14,.35,.74),v)])
                coop=W.number('团队协作档',lambda v:'B' if v<.55 else 'C')
            chance=.4 if tac<.005 else .22 if tac<.04 else .08 if tac<.14 else 0
            lead=custom['兼任指挥']=='是' if '兼任指挥' in custom else coop<.55 and (v<.55 if not intl else comm==0) and W.test('兼任指挥',chance)
            sniper=pos=='主狙'
            aw,ig,s=rosters[y,tid]
            counts[tier]+=1
            counts['国际']+=intl
            counts['指挥']+=lead
            counts['国际指挥']+=lead and intl
            counts['主狙']+=sniper
            counts['主狙兼指挥']+=sniper and lead
            counts['缺主狙']+=aw is None
            counts['缺分']+=None in s
            counts['两者缺']+=aw is None and None in s

            seq+=1
            raw=s
            group,names=meta[y,tid]
            s=fill(raw,group)
            temporary=aw is None
            if temporary:
                aw=W.choose('主狙席位',range(5),display=lambda i:i+1)
                counts['临时兼指挥']+=aw==ig
            g=by_group[group]
            g['before']+=sum(s)
            for j,value in enumerate(raw):
                if value is None:
                    if group=='51-100':
                        s[j]=max(0,s[j]-LOWER_TENTHS)
                    g['synthetic']+=s[j]
                else:
                    assert s[j]==value
                    g['known']+=value
            g['n']+=1
            g['missing']+=raw.count(None)
            g['score']+=sum(s)
            c,drop,dual=record(aw,ig,s,lead,sniper,start,raw,names)
            if hasattr(W,'news'):W.news('换谁',team_name(y,tid),W.state['id'],names[drop])

            yield y,age,home,start,cap,lead,sniper,tid,aw,ig,s,drop,comm,pos,ct,skills,early,tac,coop,v,intl
import json, sys
ft=sys.modules[__name__]
WEIGHTS=((1.5,1.4,1.2,1,.5,.1),(1,1.2,1.2,1,.7,.3),
         (.2,.5,.8,1,1,.7),(.05,.15,.4,.8,1,1),(.01,.05,.2,.5,1,1.2))
PROBS=(5,20,55,15,5)
def band(d):
    return 0 if d>=100 else 1 if d>=50 else 2 if d>-50 else 3 if d>-100 else 4

def read(p):
    return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)

def load_market(path):
    db=read(ft.ROOT/'annual_2016_2026'/'annual.sqlite')
    market=read(path)
    flags=defaultdict(set)
    roles=defaultdict(set)
    known=set()
    seen=set()
    origins={}
    actual={}
    teams=[]
    for y,k,r,n,ids,fs,line,aw,ig in db.execute(
        'select year,key,rank_median,nation,id_hints,flag_hints,lineup,awp,igl from team_seasons order by year,key'):
        k=str(k)
        ids=ids.split('|')
        origins[y,k]=n
        actual[y,k]={p: (name.casefold()==aw.casefold(),bool(ig and name.casefold()==ig.casefold()))
                     for p,name in zip(ids,line.split('|')) if aw and p.isdigit()}
        for p,f,name in zip(ids,(fs or '').split('|'),line.split('|')):
            if not p.isdigit(): continue
            seen.add((y,p))
            key=y,p
            if len(f)==2 and f.isalpha(): flags[key].add(f)
            if aw:
                known.add(key)
                if name.casefold()==aw.casefold(): roles[key].add('A')
            if ig and name.casefold()==ig.casefold(): roles[key].add('I')
        if y<2026: teams.append((y,k,float(r),n,ids))
    dest=defaultdict(set)
    for y,p,t in market.execute("select year,player_id,new_id from movements where screening!='core' and verification not in ('rejected','excluded')"):
        dest[y,p].add(t)
    blocked=set(market.execute("select year,player_id,new_id from movements where verification in ('rejected','excluded') or screening='core'"))
    pool=defaultdict(list)
    for y,p,s in market.execute("select year,player_id,score from candidates order by year,player_id"):
        if dest[y,p]: pool[y].append((p,round(s*10)))
    scores={(y,str(p)):round(v*10) for y,p,v in db.execute(
        'select year,player_id,score from player_year where score is not null')}
    # Annual presence is evidence of activity, never proof of contract status.
    seen.update((y,str(p)) for y,p in db.execute("select year,player_id from player_year") if str(p).isdigit())
    moves={(y,p) for y,p in market.execute("select year,player_id from movements")}
    first={}
    for y,p in seen | moves:
        first[p]=min(y,first.get(p,y))
    reserves=defaultdict(dict)
    audit=[]
    for y,p in sorted(known):
        if (y,p) not in scores: continue
        for z,kind in ((y,'new'),(y+1,'gap')):
            if not 2017<=z<=2026 or (z,p) in moves: continue
            if kind=='new' and first[p]!=z: continue
            if kind=='gap' and (z,p) in seen: continue
            role=roles[y,p]
            row=(scores[y,p],'A' in role,'I' in role,False)
            reserves[z,kind][p]=(row,flags[y,p])
            audit.append((z,p,kind,y,row[0]/10,row[1],row[2],'|'.join(sorted(flags[y,p]))))

    routes=defaultdict(list)
    for y,p,k,t,date in market.execute("select year,player_id,old_id,new_id,first_new from movements where screening!='core' and verification not in ('rejected','excluded') order by first_new"):
        routes[y,k,p].append(t)
    info={}
    yearly=defaultdict(list)
    for y,k,n,a,r,names,ids,aw,ig in db.execute('select year,key,nation,continent,rank_median,lineup,id_hints,awp,igl from team_seasons order by year,key'):
        k=str(k)
        names=names.casefold().split('|')
        info[y,k]=(n,a,float(r),ids.split('|'),names.index(aw.casefold()) if aw else None,names.index(ig.casefold()))
        yearly[y].append(k)
    db.close()
    market.close()
    annual=defaultdict(dict)
    if W.v208():
        for y,p in sorted(known):
            if (y,p) in scores:
                annual[y][p]=(scores[y,p],'A' in roles[y,p],'I' in roles[y,p],False)
    def candidates(z,k,n,ids):
        linked=k.isdigit() and (z,k) in origins
        market_rows={}
        for p,s in pool[z]:
            key=z,p
            if p in ids or key not in known: continue
            if n!='混编' and flags[key]!={n}: continue
            market_rows[p]=(s, 'A' in roles[key], 'I' in roles[key], linked and k in dest[key])
        extra={}
        if linked:
            for p,(a,b) in actual[z,k].items():
                if (z,p,k) in blocked: continue
                if p in ids or p in market_rows or (z,p) not in scores: continue
                if n!='混编' and flags[z,p]!={n}: continue
                extra[p]=(scores[z,p],a,b,False)
        backup=[]
        for kind in ('new','gap'):
            backup.append({p:row for p,(row,fs) in reserves[z,kind].items()
                           if p not in ids and p not in market_rows and p not in extra
                           and (n=='混编' or fs=={n})})
        expanded={p:row for p,row in annual[z].items()
                  if p not in ids and p not in market_rows and (n=='混编' or flags[z,p]=={n})}
        if W.v220():
            # Consider all active players, regardless of historical movement.
            market_rows.update(expanded)
            expanded={}
        if W.v240():
            for pool_rows in (market_rows,extra,*backup):
                for pid in list(pool_rows):
                    if (z,pid,k) in blocked:pool_rows.pop(pid)
        return market_rows,extra,backup,expanded
    return info,yearly,scores,routes,candidates

def overhaul_weight(major,cups):
    if major=='win':return .05
    if cups or major=='final':return .15
    if major=='semi':return .25
    return 1.

def departure_gap(gap, captain, modern):
    return gap*.3 if modern and captain and gap<0 else gap

def staying_ids(rows,gone):
    return {p for i,p,*_ in rows if i not in gone and p.isdigit()}

def departures(rows,major,cups):
    # All eligible subsets share a single wheel. Retirements are mandatory.
    fixed={i for i,p,dest,forced,rate in rows if forced}
    optional=[(i,rate/100) for i,p,dest,forced,rate in rows if not forced]
    outcomes=[(fixed,1.)]
    for i,prob in optional:
        outcomes=[pair for group,w in outcomes for pair in
                  ((group,w*(1-prob)),(group|{i},w*prob))]
    weights=[w*(overhaul_weight(major,cups) if len(group)==4 else 1)
             for group,w in outcomes]
    W.show('四名队友离队概率',f'{weights[-1]/sum(weights):.2%}')
    return W.choose('队友离队名单',[g for g,w in outcomes],weights,
                    lambda g:'、'.join(player_name(p) for i,p,*_ in rows if i in g) or '无人离队')

def replace(seats,old,aw,ig,rank,market,actual,rng,backup,expanded,outgoing,trophies=0,champ=False):
    """Return seat -> (player_id, score in tenths, source). Pass actual only for forced gaps.
    Both maps exclude original five and contain id -> (score, AWP, IGL, destination_hit).
    """
    w=WEIGHTS[bisect_left((5,20,50,100),rank)]
    used=set()
    out={}
    # AWP and rifle pools are disjoint. IGL is the restricted subset in each.
    order=[]
    for priority in sorted({(i!=ig,i not in aw) for i in seats}):
        group=sorted(i for i in seats if (i!=ig,i not in aw)==priority)
        if len(group)>1 and W.v211():
            with W.batch('补员顺序'):group=W.roll('顺序',lambda r:r.sample(group,len(group)))
        elif len(group)>1:group=W.roll('同优先级补员顺序',lambda r:r.sample(group,len(group)),lambda seq:[i+1 for i in seq])
        order.extend(group)
    for i in order:
        pools=(('market',market),('roster',actual),('new',backup[0]),('gap',backup[1]))
        if W.v240():
            rows,origins=roles.merged(pools,used,i in aw,i==ig)
            pools=(('merged',rows),)
        for source,rows in pools:
            bins=defaultdict(list)
            for p,(s,a,b,hit) in rows.items():
                if p in used or a!=(i in aw) or (i==ig and not b): continue
                col=sum(s<cut for cut in (900,850,800,750,700))
                weight=w[col]*(5 if hit else 1)
                if W.v220():
                    weight=w[col]*(1.3 if hit else 1)
                    if trophies or champ:
                        weight*=1+(min(6,trophies)*.1+.4*champ)*max(-.7,min(1,(s-750)/150))
                bins[band(s-old[i])].append((p,s,weight))
            if source=='market' and expanded:
                missing={0,1,2}.difference(bins)
                for p,(s,a,b,hit) in expanded.items():
                    if p in used or a!=(i in aw) or (i==ig and not b):continue
                    j=band(s-old[i])
                    if j not in missing:continue
                    col=sum(s<cut for cut in (900,850,800,750,700))
                    bins[j].append((p,s,w[col]))
            if not bins: continue
            keys=sorted(bins)
            if W.v207():
                total=sum(PROBS[h] for h in keys)
                W.show('补员档位概率', '  '.join(f'{h}档 {PROBS[h]/total:.1%}（{len(bins[h])}人）' for h in keys))
            if W.v212():W.show('即将替换',outgoing(i))
            masses=[PROBS[h] for h in keys]
            if W.v220():
                strength=min(1,trophies*.1+.4*champ)
                masses=[PROBS[h]*(1+strength*(.3,.25,.1,-.45,-.7)[h]) for h in keys]
            j=W.choose('补员档位',keys,masses,lambda h:['大幅补强','补强','平换','削弱','大幅削弱'][h] if W.v211() else h)
            items=bins[j]
            p,s,_=W.choose('补员',items,[row[2] for row in items],lambda t:player_name(t[0]))
            if W.v212():W.show('阵容变动',outgoing(i),'→',player_name(p))
            used.add(p)
            out[i]=(p,s,origins[p] if source=='merged' else 'annual' if source=='market' and p in expanded else source)
            break
    return out


def tier(rank):
    return bisect_left([10,20,50],rank)

def extra(r):
    # appearance, tactics, mentality, big events, attitude, teamwork, communication
    def draw(weights):
        band=r.choices(range(9,3,-1),weights)[0]
        return band*100+r.randrange(51 if band==9 else 100)
    return [draw(w) for w in [(1,15,35,34,12,3),(.5,3.5,10,21,39,26),
            (1,9,30,35,22,3),(1,9,30,35,22,3)]+[(0,0,55,45,0,0)]*3]


def weights(t,ct):
    if t=='主狙':
        return (20,5,15,60)
    return tuple((3*x+2*y)//5 for x,y in zip(T[t],CT[ct]))+(0,)


def score(x,w):
    return (x[0]*w[0]+x[1]*w[1]+x[2]*w[2]+x[3]*w[3]+50)//100


def risks(age):
    i=bisect_left((16,17,18,19,20,21,22,24,27,30),age)
    return (56,61,66,71,76,81,86,70,48,30,18)[i],(3,3,4,4,5,6,7,12,24,42,60)[i]


def amount(v):
    if v<.55: return min(30,10+int(v*21/.55))
    if v<.90: return min(50,31+int((v-.55)*20/.35))
    return min(99,51+int((v-.90)*49/.10))


# Tenths, uniform inclusive endpoints within each selected interval.
RANGES={'B':((30,60),(60,100),(100,150)),
        'C':((50,90),(90,140),(140,200)),
        'D':((70,120),(120,180),(180,250))}

def gain_size(tag,v,spans=None):
    if tag=='A': return amount(v)
    j=0 if v<.55 else 1 if v<.90 else 2
    lo,hi=(spans or RANGES[tag[0]])[j]
    q=(v-(0,.55,.90)[j])/(.55,.35,.10)[j]
    return min(hi,lo+int(q*(hi-lo+1)))


# All ages and seasons are 1-based game years. Values are integer tenths.
def season(x,w,base,cap,age,u,j,early,keep,record,idle,lead):
    age_factor=(140,130,115,100,90,75,60,40)[bisect_left((16,18,20,22,24,27,30),age)]
    career_factor=(180,150,125,100,85,65,50,40,30,20)[min(j,10)-1]
    # Only season one uses a wider lower growth band. Existing saves replay unchanged.
    growth_spans=((40,120),*RANGES['D'][1:]) if j==1 and W.state['version']>=213 else RANGES['D']
    rise,fall=risks(age)
    att=(x[8]-700)/10
    can_gain=any(v<1000 and (i>=4 or not w[i] or score(x,w)<cap) for i,v in enumerate(x))
    up=(can_gain or not W.v220()) and W.test('年终成长',(rise+.4*att)*(.5 if idle else 1)/100)
    if age>=23:
        tenure=(0,0,0,3,5,8,12,15,20)[min(j,9)-1]
        fall=(12,18,25,32,40,46,51,55,60,65,70)[min(age-23,10)]
        fall+=tenure*min(1,(age-22)/4)
    risk=max(0,min(10 if age<23 else 100,fall-.3*att))
    assert age>=23 or risk<=10
    if lead and age>=28: risk*=(.85 if age<=30 else .75 if age<=33 else .65)
    down=W.test('年终下滑',risk/100)
    nloss=int(down)*(1+int(down and age>=28 and W.test('额外下滑',.25)))
    options=base.copy()
    current=min(cap,score(x,w))
    moves=[]
    def change(gain,slot):
        nonlocal current
        weights=options.copy()
        for i in range(11):
            if (gain and x[i]>=1000) or (not gain and x[i]<=0):
                weights[i]=0
            if gain and i<4 and w[i]:
                if current>=cap: weights[i]=0
                elif cap-current<20: weights[i]*=.5
        total=sum(weights)
        if total<=0: return False
        i=W.choose('成长属性' if gain else '下滑属性',range(11),weights,lambda i:W.ATTR[i])
        options[i]=0
        before=x[i]
        boost=(150 if j==1 else 125) if early and j<=2 and i<4 and w[i] else 100
        if W.v211():
            def adjusted(delta):
                value=min(1000,before+delta) if gain else max(0,before-delta)
                if gain and i<4 and w[i]:
                    other=sum(x[k]*w[k] for k in range(4) if k!=i)
                    if (other+value*w[i]+50)//100>cap:
                        value=max(before,(100*cap+49-other)//w[i])
                    if keep<100:
                        excess=min((value-before)*w[i],max(0,other+value*w[i]-100*max(900,record)))
                        value-=(excess*(100-keep)+50*w[i])//(100*w[i])
                return value
            def change_at(u):
                return adjusted((gain_size('D',u,growth_spans)*age_factor*career_factor*boost+500000)//1000000 if gain else amount(u))
            spans=growth_spans if gain else ((10,30),(31,50),(51,99))
            masses=Counter()
            for (lo,hi),start_q,q in zip(spans,(0,.55,.90),(.55,.35,.1)):
                size=hi-lo+1
                for k in range(size):masses[W.grade(change_at(start_q+q*(k+.5)/size))]+=q/size
            if W.v212():
                W.show(W.ATTR[i],'当前',W.grade(before),'·',('仅有一个可达等第，实际变化仍在转动时抽取' if len(masses)==1 else '按实际变化后的等第展示'))
            x[i]=W.roll(W.ATTR[i]+(' · 成长后' if gain else ' · 下滑后'),lambda r:change_at(r.random()),W.grade,segments=[(g,masses[g]) for g in ['S+',*'SABCDE'] if masses[g]])
            current=min(cap,score(x,w))
            W.profile=profile(x,current,cap)
            W.show(W.ATTR[i],W.grade(before),'→',W.grade(x[i]),'综合',W.grade(current))
        else:
            delta=W.roll(W.ATTR[i]+' · 原始幅度',lambda r:(gain_size('D',r.random())*age_factor*career_factor*boost+500000)//1000000 if gain else amount(r.random()),lambda v:v/10)
            x[i]=min(1000,before+delta) if gain else max(0,before-delta)
            if i<4 and w[i]:
                if gain and score(x,w)>cap:
                    # Max increment that still rounds to no more than the talent cap.
                    other=sum(x[j]*w[j] for j in range(4) if j!=i)
                    x[i]=max(before,(100*cap+49-other)//w[i])
                if gain and keep<100:
                    # Only scale the feasible gain beyond the protected score.
                    raw=sum(x[k]*w[k] for k in range(4))
                    excess=min((x[i]-before)*w[i],max(0,raw-100*max(900,record)))
                    x[i]-=(excess*(100-keep)+50*w[i])//(100*w[i])
                    assert before<=x[i]<=1000
                current=min(cap,score(x,w))
            W.show(W.ATTR[i],before/10,'→',x[i]/10,'综合',current/10)
        moves.append((i,before,x[i],gain))
        return True
    if up:
        for step in range(5):
            if not change(True,7+2*step) or step==4: break
            chance=min(80,max(5,20+.2*(cap-current)+.06*(x[8]-700)))-15*step
            if not W.test('继续成长',max(0,chance)/100): break
    for j in range(nloss):
        change(False,17+2*j)
    assert 0<=current<=cap<=1000
    return current,risk,down,up,(rise+.4*att)*(.5 if idle else 1),moves


def bonus(x,w,target):
    # Raise all scoring skills evenly, capped at 100. Keep the actual skills
    # consistent with the overall rating for all subsequent seasons.
    if score(x,w)>=target: return
    lo,hi=0,1000
    while lo<hi:
        mid=(lo+hi)//2
        if score([min(1000,v+mid) for v in x[:4]],w)>=target: hi=mid
        else: lo=mid+1
    for i in range(4):
        if w[i]: x[i]=min(1000,x[i]+lo)
    assert score(x,w)==target


KEEP={'E':(100,100,100,100,100), 'F':(45,60,75,90,100), 'G':(20,35,55,80,100)}
TAGS=tuple(KEEP)
CUTS=(849,869,899,929)

def region(area):
    return {'北美洲':'美洲','南美洲':'美洲','大洋洲':'亚太','亚洲':'亚太'}.get(area,area)

def rating(values,factor):
    return sum(values)*factor/50

def bucket(r):
    return ('TOP10','TOP20','TOP50','TOP100','榜外')[bisect_left([10,20,50,100],r)]

def interpolate(xs,ys,x):
    i=bisect_left(xs,x)
    if i==0:return ys[0]
    if i==len(xs):return ys[-1]
    return ys[i-1]+(ys[i]-ys[i-1])*(x-xs[i-1])/(xs[i]-xs[i-1])

class Rankings:
    def __init__(self,info,scores):
        self.info=info
        self.count=Counter()
        self.groups=defaultdict(list)
        self.refs={}
        self.final_values={}
        with (ROOT.parent/'igl_awards.csv').open(encoding='utf-8-sig') as f:
            self.bonus={(int(r['year']),r['player_id']):float(r['multiplier']) for r in csv.DictReader(f)}
        for (y,k),(_,area,r,ids,_,ig) in sorted(info.items()):
            raw=[scores.get((y,p)) if p.isdigit() else None for p in ids]
            group=GROUPS[bisect_left([20,50],r)]
            vals=fill(raw,group,Random(f'v5/{y}/{k}'))
            if group=='51-100':
                vals=[max(0,v-LOWER_TENTHS) if a is None else v for a,v in zip(raw,vals)]
            power=rating(vals,self.bonus.get((y,ids[ig]),1))
            self.refs[y,k]=power
            self.final_values[y,k]=tuple(vals)
            for scope in ('world',region(area)):
                self.groups[y,scope].append((k,r,power))

    @lru_cache(None)
    def curve(self,y,scope,exclude):
        rows=[row for row in self.groups[y,scope] if row[0]!=exclude]
        medians=sorted(r for _,r,_ in rows)
        ranks=medians if scope=='world' else [1+bisect_left(medians,r) for r in medians]
        samples=defaultdict(list)
        for r,p in zip(ranks,sorted((p for _,_,p in rows),reverse=True)):
            samples[r].append(p)
        xs=list(samples)
        ys=[-mean(samples[r]) for r in xs]
        return medians,xs,ys

    @lru_cache(None)
    def cutoff(self,y):
        return sorted((v for _,_,v in self.groups[y,'world']),reverse=True)[99]

    def place(self,y,scope,k,hist,delta,power):
        medians,xs,ys=self.curve(y,scope,k if hist is not None else None)
        world=scope=='world'
        if world and hist is None and power<self.cutoff(y):
            return None,101
        if not xs:return None,None
        old=None if hist is None else hist if world else 1+bisect_left(medians,hist)
        if old is not None and abs(delta)<1e-8:return old,old
        target=-power if old is None else interpolate(xs,ys,old)-delta
        if target<ys[0]:new=1
        elif target>ys[-1]:new=101 if world else len(medians)+1
        else:new=interpolate(ys,xs,target)
        if old is not None:new=min(new,old) if delta>0 else max(new,old)
        return old,new

    def observe(self,num,y,k,area,ids,s,ig,tactics,baseline,log):
        c=self.count
        hero=ids[ig]=='hero'
        factor=(1,1.01,1.02,1.03)[bisect_right([850,900,950],tactics)] if hero else self.bonus.get((y,ids[ig]),1)
        power=rating(s,factor)
        ref=self.info.get((y,k))
        hist=ref[2] if ref else None
        original=self.refs.get((y,k)) if baseline is None else baseline
        delta=power-original if ref else None
        old,new=self.place(y,'world',k,hist,delta,power)
        value=s[ids.index('hero')]
        if value>=900:
            c['S在队']+=1
            c['S前十']+=new<=10
        if value<700:
            c['低于70']+=1
            c['低分入榜']+=new<=100
        zone=region(area)
        prior,local=self.place(y,zone,k,hist,delta,power)
        c['在队']+=1
        c[bucket(new)]+=1
        c['主角加成' if hero else '真实加成']+=factor>1
        if hist is None:
            c['池外']+=1
            c['重返']+=new<=100
        else:
            c['有基准']+=1
            c['升档' if bucket_index(new)<bucket_index(old) else '降档' if bucket_index(new)>bucket_index(old) else '同档']+=1
            assert (old-new)*delta>=-1e-7
            if abs(delta)<1e-8:assert old==new
        if local is None:c['赛区无对照']+=1
        else:
            c['赛区前三']+=local<=3
            c['赛区前十']+=local<=10
        if log:
            print(json.dumps(dict(career=num,year=y,key=k,stage='rank',strength=power,
                original=original,igl_factor=factor,history=old,world_estimate=new,
                tier=bucket(new),region=zone,region_before=prior,region_estimate=local),
                ensure_ascii=False),file=log)

        return new,local,power

    def report(self):
        c=self.count
        assert c['在队']==sum(c[t] for t in ('TOP10','TOP20','TOP50','TOP100','榜外'))
        for line in ('在队 TOP10 TOP20 TOP50 TOP100 榜外','有基准 升档 同档 降档 池外 重返',
                     '赛区前三 赛区前十 赛区无对照 真实加成 主角加成'):
            print(' '.join(f'{t}={c[t]}' for t in line.split()).replace('主角',W.state['id']))

def bucket_index(r):
    return bisect_left([10,20,50,100],r)


def destination_mass(groups,pref,home,comm,area,origin,continents,info,z,weight):
    # Marginalize the original tier -> home/foreign -> continent -> team tree.
    # Then sample the region first and the exact team conditionally.
    mass=defaultdict(dict)
    for g,teams in groups.items():
        local=[t for t in teams if info[z,t][0]==home]
        abroad=defaultdict(list)
        for t in teams:
            if info[z,t][0]!=home:abroad[info[z,t][1]].append(t)
        intl=(60 if len(local)==1 else 35 if len(local)<=3 else 15)+(8,0,-12,-22)[comm]
        p=0 if not abroad else 1 if not local else max(5,min(90,intl))/100
        def add(region,bucket,share):
            if not bucket or not share:return
            total=sum(weight(t) for t in bucket)
            for t in bucket:mass[region][t]=pref[g+1]*share*weight(t)/total
        add(nation(home)+' · 本国战队',local,1-p)
        weights={a:continents.get(a,1)*(1.3 if a in (area,origin) else 1) for a in abroad}
        for a in sorted(abroad):
            add(a+' · 非本国战队',abroad[a],p*weights[a]/sum(weights.values()))
    return mass

def convert(sniper,x,original,cap,start,r):
    if not sniper:pos=ct='主狙'
    elif original[0]!='主狙':pos,ct=original
    else:
        fit=[sum(a*b for a,b in zip(x,v))/1000 for v in T.values()]
        pos=r.choices(list(T),[2**((f-max(fit))/5) for f in fit])[0]
        ct=r.choice(list(CT))
    w=weights(pos,ct)
    value=score(x,w)
    newcap=roles.talent(start,value,r) if value>cap else cap
    assert value<=newcap<=1000 and newcap>=cap
    return pos,ct,w,value,newcap

def generate():
    from types import SimpleNamespace
    args=SimpleNamespace(n=1,inputs=None)
    inputs=pools()
    info,years,scores,routes,candidates=load_market(ROOT.parent/'transfer_market_v1.sqlite')
    rankings=Rankings(info,scores)
    global team_name,player_name
    major_test=Major(ROOT,SEED,rankings)
    fn=major_test.finals
    player_name=lambda p:fn.names.get(p,p)
    team_name=lambda y,k:fn.teams.get((y,k),fn.teams.get(k,k))
    nonmajor=NonMajor(SEED,rankings.groups,region)
    events={}
    retired={}
    hits=Counter()
    with Path(__file__).with_name('event_rules_v4.csv').open(encoding='utf-8-sig') as handle:
        for row in csv.DictReader(handle):
            window=int(row['window'])
            key=window,row['source']
            assert key not in events
            events[key]=row
            if row['target']: assert (window,row['target']) in info
            if row['action']=='退役': retired[row['player']]=window
    settings=json.loads(args.inputs.read_text(encoding='utf-8-sig')) if args.inputs else {}
    rng=Random(SEED+2)
    def chance(label,p): return W.test(label,p/100)
    def draw(label,items,weights): return W.choose(label,items,weights,lambda v:team_name(z,v) if label=='转会目的队' else {-1:'升档',0:'同档',1:'降档'}[v] if label=='转会档位' else (resolve(v,ids[v]) if W.v211() else v+1) if label=='调整席位' else v)
    C=Counter()
    log=io.StringIO()
    with (ROOT/'country_weights.csv').open(encoding='utf-8-sig') as f:
        origin={ISO[r['country_or_region']]:r['continent'] for r in csv.DictReader(f)}
    init=Random(SEED+100)
    details=Random(SEED+101)
    seasons=[]

    audit=Counter()
    annual_top=AnnualTop(SEED)
    growth=Random(SEED+200)
    for num,(y,age,home,skill,cap,lead,sniper,k,aw,ig,s,me,comm,pos,ct,x,early,tac,coop,v,intl) in enumerate(debut(args.n,inputs),1):
        background=W.state.get('custom',{}).get('出道原因') or W.choose('出道原因','热爱游戏 天赋出众 赚钱谋生 追名逐利 家境贫寒 朋友引荐 青训发掘'.split(),[22,16,10,8,8,6,30]) if W.v211() else W.choose('出道原因','热爱游戏 天赋出众 赚钱谋生 追名逐利 家境贫寒 朋友引荐 青训发掘 家庭熏陶'.split(),[30,22,16,8,8,7,6,3])
        n,area,r,ids,_,_=info[y,k]
        baseline=rating(s,rankings.bonus.get((y,ids[ig]),1))
        roster_year,roster_key=y,k
        ids=ids.copy()
        ids[me]='hero'
        s[me]=skill
        guns={aw}
        if sniper: guns.add(me)
        if lead: ig=me
        tenure=[1]*5
        idle=False
        if not W.v212():complete_attrs(x,tac,coop,v)
        penalty=(x[10]//100*100 if W.v220() else 700 if v<.55 else 600)-(700-100*comm)
        w=weights(pos,ct)
        options=[2 if wi else 1 for wi in w]+[.25,1,1,1,.25,.25,1]
        bonus(x,w,skill)
        assert score(x,w)==skill
        core=4
        igl_years=0
        W.load_level=None
        W.load_risk=0
        identity=dict(country=NAMES[CODES.index(home)],birth=y-age,debut=y,age=age,reason=background,cap=cap,initial=skill,attrs=list(x),early=early,pos=pos,ct=ct)
        W.profile=profile(x,skill,cap)
        if W.v220():identity['loyalty']=W.loyalty
        W.show('建档完成',identity['country'],y-age,'年出生',y,'年出道',background,'综合',W.grade(skill) if W.v211() else skill/10,'天赋',W.grade(min(999,cap)) if W.v211() else cap/10)
        reason='出道'
        joined=True
        protect=None
        path=[skill]
        bad=False
        C['首年指挥']+=lead
        for z in range(y+1,2028):
            # Optional inputs describe the preceding season and the coming window.
            e=settings.get(f'{num}/{z-1}',{})
            top=999
            rec=dict(year=z-1,age=age,idle=idle,reason=reason,ability=skill,attrs=list(x),cap=cap,lead=lead)
            if W.v240():
                loss,W.load_level,W.load_risk=0,None,0
                if lead and not idle:
                    igl_years+=1
                    loss,W.load_level,W.load_risk=roles.workload(x,w,penalty if intl else 0,igl_years,sniper)
                    rec['load']=W.load_level
                W.profile=profile(x,skill,cap)
            seasons.append(rec)
            W.start_profile=W.profile.copy()
            W.show('━━',z-1,age,'岁',reason,'休赛' if idle else team_name(z-1,k),W.grade(skill) if W.v211() else skill/10)
            if not idle:
                active=s.copy()
                fn=major_test.finals
                def resolve(i,p):
                    if p=='hero':return W.state['id']
                    if p=='?':return fn.original[roster_year,roster_key][i][1]
                    return fn.names.get((z-1,p),fn.names.get(p,'ID-'+p))
                roster=[dict(name=resolve(i,p),hero=i==me,role=pos if i==me else ('主狙' if i==aw else '步枪'),igl=i==ig) for i,p in enumerate(ids)]
                rec.update(team=fn.teams.get((z-1,k),fn.teams.get(k,k)),key=k,roster=roster,
                    followed=fn.names.get(protect,'') if reason=='跟随' else '')
                active[me]=max(1,skill-loss) if W.v240() else skill
                world,local,power=rankings.observe(num,z-1,k,area,ids,active,ig,x[5],baseline,log)
                W.show(bucket(world) if world is not None else '榜外',*[p['name']+(' / 指挥' if p['igl'] else '')+' / '+p['role'] for p in roster])
                if 'other_cups' in e:
                    raise ValueError('Remove other_cups from --inputs before using the non-Major module')
                if any(k0 in e for k0 in ('major','major_count','major_evp','mvp')):
                    raise ValueError('Remove manual major, major_count, major_evp and mvp from --inputs')
                award_offset=len(log.getvalue().splitlines())
                if W.v207():
                    titles,mvps,evps,elite_rows,ordinary=nonmajor.season(num,z-1,world,area,core,log,k,power,active,me)
                if W.v207() and hasattr(W,'news'):
                    for event,place in elite_rows.items():
                        if place not in ('未邀请','核心不足落选','入围出局'):W.news('超精',event,'未进淘汰赛' if place=='八强前' else place)
                best,yearly,major_rows=major_test.season(num,z-1,k,world,local,ids,core,age,e,log,area,me,aw,ig,pos,ct,roster_year,roster_key,active,power,x)
                if hasattr(W,'news'):
                    for event,place in major_rows.items():
                        if place!='未入选':W.news('Major',event.replace('_',' '),'未进淘汰赛' if place=='八强前' else place)
                if not W.v207():
                    titles,mvps,evps,elite_rows,ordinary=nonmajor.season(num,z-1,world,area,core,log,k,power,active,me)
                e=dict(e,other_cups=titles,major=best,major_count=yearly['win'],
                       mvp=['major']*yearly['MVP']+list(mvps),nonmajor_evp=evps,major_evp=yearly['EVP'])
                replaced_id,replaced_name=major_test.finals.original[roster_year,roster_key][me]
                audit['继承后在队年']+=int(k!=roster_key)
                rec.update(replaced=replaced_name if joined else '',major=major_rows,elite=elite_rows,
                           titles=titles+yearly['win'],mvp=len(mvps)+yearly['MVP'],evp=len(evps)+yearly['EVP'])
                W.show('年度冠军',rec['titles'],'MVP',rec['mvp'],'EVP',rec['evp'])
                season_prizes=[]
                champions=[ev.replace('_',' ')+' Major' for ev,v in major_rows.items() if v=='冠军']
                champions.extend(ev for ev,v in elite_rows.items() if v=='冠军')
                if W.modern() or (not W.fast and W.cursor>=len(W.history)):
                    for line in log.getvalue().splitlines()[award_offset:]:
                        item=json.loads(line)
                        if not isinstance(item,dict):continue
                        if item.get('stage')=='major_award':
                            season_prizes.append((item['award'],'major',item['event'].replace('_',' ')+' Major'))
                        if item.get('stage')=='nonmajor':
                            champions.extend(item['ordinary_titles'])
                            season_prizes.extend((v[1],v[0],key) for key,v in item['honors'].items())
                if W.v207():W.show('冠军 ·','、'.join(champions) or '无')
                for prize in ('MVP','EVP'):
                    if W.modern():
                        names=[row[2] for level in (('major','elite','S') if W.v207() else ('major','elite')) for row in season_prizes if row[:2]==(prize,level)]
                        if names or W.v207():W.show(prize,'·','、'.join(names) or '无')
                        continue
                    for level in ('major','elite','S'):
                        for row in season_prizes:
                            if row[0]==prize and row[1]==level:W.show(prize,'·',row[2])
                top,top_band,top_fixed,top_draw=annual_top.record(num,z-1,roster_year,roster_key,replaced_id,replaced_name,active[me],yearly,mvps,evps,ordinary,major_rows,elite_rows,log)
                rec['band']=top_band
                audit['在队年']+=1
                audit['替代ID待核']+=int(not replaced_id.isdigit())
                audit['Major参赛']+=sum(v!='未入选' for v in major_rows.values())
                audit['Major冠军']+=sum(v=='冠军' for v in major_rows.values())
                audit['普通冠军']+=ordinary
                audit['超精冠军']+=titles-ordinary
                audit['全部MVP']+=len(mvps)+yearly['MVP']
                audit['全部EVP']+=len(evps)+yearly['EVP']
                C['仅MajorMVP年']+=int(yearly['MVP']>0 and not mvps)
                C['年满28新增保护']+=int(age>=28 and not mvps and (best=='win' or yearly['MVP']>0))
            if W.modern() and z>2026:
                rec.update(switch=None,final_season=True)
                C['到2026年底']+=1
                break
            baseline=None
            if z-1==2023:
                C['经历切换']+=1
                bad=W.test('CS2 切换',.30,'不适应','适应')
                if bad:
                    C['不适应']+=1
                    for ix in (0,1,2,3,5,6,7): x[ix]=max(0,x[ix]-100)
                    cap=max(0,cap-100)
                    skill=min(cap,score(x,w))
            W.profile=profile(x,skill,cap)
            if z-1==2023 and bad and hasattr(W,'news'):
                W.news('切换影响','CS2 切换不适应',*[W.ATTR[i]+' '+W.grade(old_v)+' → '+W.grade(new_v) for i,(old_v,new_v) in enumerate(zip(rec['attrs'],x)) if W.grade(old_v)!=W.grade(new_v)])
            rec.update(switch=bad if z-1==2023 else None,pre=skill,pre_x=list(x))
            prior=skill
            high=max(path)
            season_no=z-y
            keep=KEEP['F'][bisect_left(CUTS,max(path[:4]))] if season_no>=4 and high<930 else 100
            skill,risk,down,up,up_pct,moves=season(x,w,options,cap,age,None,
                                   season_no,early,keep,high,idle,lead)
            if W.v240() and not idle:
                gun=roles.chance(sniper,x,moves)
                captain=None if lead else roles.leadership(x,moves,penalty if intl else 0)
                if gun or captain:
                    with W.batch('年终转型'):
                        if gun and W.roll('枪位转换',lambda r:r.random()<gun):
                            original=identity['pos'],identity['ct']
                            pos,ct,w,skill,cap=W.roll('转型能力',lambda r:convert(sniper,x,original,cap,identity['initial'],r))
                            sniper=not sniper
                            options=[2 if wi else 1 for wi in w]+[.25,1,1,1,.25,.25,1]
                            if sniper:guns.add(me)
                            else:
                                guns.discard(me)
                                if guns:aw=min(guns)
                            rec['role_change']='步枪 → 主狙' if sniper else f'主狙 → 步枪　T {pos} / CT {ct}'
                        if captain and W.roll('成长转指挥',lambda r:r.random()<captain):
                            lead=True
                            ig=me
                            rec['turn']=True
                W.role_notes=([rec['role_change']] if 'role_change' in rec else [])+(['下赛季接任主指挥'] if rec.get('turn') else [])
                for note in W.role_notes:W.show('年终转型',note)
            else:W.role_notes=[]
            W.before_profile=W.start_profile
            W.profile=profile(x,skill,cap)
            W.at_cap228=skill>=cap
            W.show('年终综合',W.grade(skill) if W.v211() else skill/10,'天赋',W.grade(min(999,cap)) if W.v211() else cap/10)
            rec.update(up=up,down=down,risk=risk,up_pct=up_pct,moves=moves,after=skill,after_x=list(x),after_cap=cap)
            path.append(skill)
            comm=max(0,min(3,7-(x[10]-penalty)//100))
            effective=max(0,x[10]-(penalty if intl else 0))
            eligible=min(x[2],x[5],x[9],effective)>=700
            attitude='EDCBAS'[max(0,min(5,x[8]//100-4))]
            if log: print(json.dumps(dict(career=num,year=z-1,attributes=x,overall=skill,cap=cap,
                communication=effective,lead=lead,idle=idle,age=age,role=pos,ct=ct),ensure_ascii=False),file=log)
            skill=e.get('skill',skill)
            s[me]=skill
            mates=[i for i in range(5) if i!=me]
            diff=0 if idle else skill-sum(s[i] for i in mates)/4
            if 'top' in e: top=e['top']  # explicit scenario override
            major=e.get('major','')
            win=major=='win'
            cups=e.get('other_cups',0)
            awards=e.get('mvp',[])
            decline=e.get('decline',prior-skill>=50)
            if age>=28:
                j=age-28
                base=[4,7,12,18][min(j,3)]+5*max(0,j-3)
                turn=[6,9,13,18][min(j,3)]+2*max(0,j-3)
                low=2 if diff<=-100 else int(diff<=-50 or decline)
                ret=max(1,min(65,base)+6*low-8*(top<=20)-4*bool(win or awards)-5*lead+15*idle)
                C['TOP退役保护']+=int(top<=20)
                C['28岁以上年']+=1
                if not lead and eligible and z<=2026: C['可转型年']+=1
                u=W.number('退役与转型',lambda v:'退役' if v*100<ret else '转指挥' if z<=2026 and not lead and e.get('eligible_igl',eligible) and v*100<min(90,ret+min(25,turn)+4*low+5*idle) else '继续',(ret/100,min(90,ret+min(25,turn)+4*low+5*idle)/100))*100
                rec['ret_pct']=ret
                if u<ret:
                    C['退役']+=1
                    break
                if z<=2026 and not lead and e.get('eligible_igl',eligible) and u<min(90,ret+min(25,turn)+4*low+5*idle):
                    lead=True
                    ig=me
                    rec['turn']=True
                    C['转指挥']+=1
            if z>2026:
                C['到2026年底']+=1
                break
            W.show('转会窗口',z)
            age+=1
            C['窗口']+=1
            old=k
            e=dict(e)
            event={} if idle else events.get((z,old),{})
            separate=W.state.get('version',20)>=206
            action=event.get('action')
            if action=='丹麦继承' and n!='DK': action=None
            if action in ('继承','丹麦继承'):
                e.setdefault('successor',event['target'])
                C['历史继承']+=1
            elif action=='解散':
                e.setdefault('disband',True)
                C['历史解散']+=1
            elif action=='国际化':
                C['历史国际化']+=1
            if action and (not event['player'] or event['player'] in ids):
                if separate:
                    who=player_name(event['player']) if event['player'] else ''
                    to=team_name(z,event['target']) if event.get('target') and action in ('转会','继承','丹麦继承') else ''
                    W.show('历史特殊事件',team_name(z-1,old),who,action,'→ '+str(to) if to else '')
                hits[event['events']]+=1
                if log: print(json.dumps(dict(career=num,window=z,event=event)),file=log)
            k=str(e.get('successor',k))
            disband=e.get('disband',False) and not idle
            current=info.get((z,k))
            if action=='国际化' and current:
                current=('混编',)+current[1:]
            with (nullcontext() if separate else W.batch(f'{z} 转会原因')):
                gone=set()
                friends=[]
                combined=False
                modern_window=W.state.get("version",0)>=230
                risks_by_seat=[]
                if not idle and not disband:
                    adj=-min(9,3*cups)+{'win':-12,'final':-8,'semi':-4,'early':5}.get(major,0)
                    for i in mates:
                        p=ids[i]
                        if not p.isdigit(): continue
                        dest=next((t for t in routes.get((z,old,p),[]) if t!=k and
                                   (r<=50 or ((z,t) in info and info[z,t][2]<=20))),None)
                        if action=='转会' and p==event['player']:
                            dest=event['target']
                            C['历史转会判定']+=1
                        forced=p in e.get('retired_ids',[]) or retired.get(p,9999)<=z
                        if forced:
                            dest=None
                            C['历史退役离队']+=1
                        missing=current and r<=50 and p not in current[3] and all(x.isdigit() for x in current[3])
                        if W.v220() or forced or dest or missing:
                            rate=min(95,max(35,(80 if dest else 70)+adj))
                            if W.v220() and not forced:
                                gap=departure_gap(s[i]-sum(s)/5,i==ig,modern_window)
                                rate=max(2,min(65,18+min(30,abs(gap)*.18)+adj))
                            risks_by_seat.append((i,p,dest,forced,rate))
                    combined=W.v208() and len(risks_by_seat)>3
                    if combined:
                        selected=departures(risks_by_seat,major,cups)
                    for i,p,dest,forced,rate in risks_by_seat:
                        if (i in selected if combined else forced or chance(fn.names.get(p,p)+' 离队',rate)):
                            gone.add(i)
                            if separate:
                                W.show(player_name(p),'退役' if forced else '离队',('→ '+str(team_name(z,dest))) if dest else '')
                            if not forced and dest and (z,dest) in info and p in info[z,dest][3] and (tenure[i]>=3 or s[i]==max(s[h] for h in mates) or i==ig):
                                friends.append((tenure[i]>=3,s[i],i==ig,0,dest,p))
                staying=staying_ids(risks_by_seat,gone) if modern_window else set()
                def available_team(t):
                    return staying.isdisjoint(info[z,t][3])
                friends=[f for f in friends if available_team(f[-2])]
                target=None
                protect=None
                reason='留队'
                if hasattr(W,'news') and gone:
                    W.news('窗口名单','可跟随：'+'、'.join(player_name(f[-1]) for f in friends) if friends else '无符合跟随条件的队友')
                if friends:
                    priority=max(f[:3] for f in friends)
                    long,_,_,_,t,p=W.choose('跟随对象',[f for f in friends if f[:3]==priority],display=lambda f:fn.names.get(f[-1],f[-1]))
                    if separate:W.show('可跟随',player_name(p),'→',team_name(z,t))
                    if chance('跟随',25 if long else 15):
                        target,protect,reason=t,p,'跟随'
                        if separate:W.show('跟随转会',player_name(p),'→',team_name(z,t))
                elif separate and gone:W.show('无符合跟随条件的队友')
                kicked=False
                seek=idle or disband
                if not seek and not target:
                    with (W.batch(f'{z} 常规转会') if separate and not W.v209() else nullcontext()):
                        rate=18+(60 if diff>=200 else 40 if diff>=150 else 22 if diff>=100 else 10 if diff>=50 else 25 if diff<=-100 else 12 if diff<=-50 else 0)
                        rate+=5*(age<=21 and cap>=800)+8*(age>=28 and decline)+6*bool(awards)-10*win-min(6,2*cups)
                        pct=max(3,min(100,rate))
                        if W.v220() and skill>=850 and skill-diff>=800:
                            pct*=dict(S=.35,A=.5,B=.7,C=.85,D=.95,E=1)[W.loyalty]
                        seek=W.test('常规转会 · 是否转会',pct/100,'转会','留队') if W.v209() else chance('主动转会',pct)
                        if seek:
                            with (W.batch(f'{z} 转会原因') if W.v209() else nullcontext()):
                                first=sum(v>s[me] for v in s)
                                standing=W.choose('同分队内顺位',range(first,first+s.count(s[me])),display=lambda v:v+1)
                                if standing>=3:
                                    j=0 if diff>=0 else 1 if diff>-50 else 2 if diff>-100 else 3
                                    prob=((15,35,60,80),(25,55,80,95))[standing-3][j]
                                    prob+=dict(S=-15,A=-10,B=-5,C=0,D=10,E=20)[e.get('attitude',attitude)]-20*lead
                                    kicked=chance('被踢',max(0,min(100,prob)))
                    if W.v212() and not seek and gone:W.show('常规转会留队，需先补齐空缺席位',len(gone))
                    if separate and not W.v209() and not seek:W.show('常规转会判定 · 留队')
            recruit_hit=None
            def destination(opts):
                nonlocal recruit_hit
                marks=[{ 'S':(90,2),'elite':(96,4),'major':(99,5)}[m] for m in awards]
                C['TOP招募判定']+=int(top<=20)
                if top<=20: marks.append((99,5) if top<=5 else (97,4) if top<=10 else (92,3))
                elite=[t for t in opts if info[z,t][2]<=20]
                if W.v220() and marks and elite:
                    if recruit_hit is None:
                        recruit_hit=chance('强队招募',max(p for p,_ in marks))
                    if recruit_hit:opts=elite
                elif elite and any(chance('缺员转队 · 强队招募' if W.v212() and reason=='缺员转队' else '强队招募',p) for p,_ in marks): opts=elite
                ratio=(.7,.85,.95,1)[bisect_left([20,23,26],age)]
                recruit=skill*ratio+cap*(1-ratio)+10*sum(b for _,b in marks)
                pref=(5,30,65) if kicked or diff<=-50 else (60,32,8) if diff>=50 or awards else (25,50,25)
                groups=defaultdict(list)
                for t in opts:
                    rank=info[z,t][2]
                    d=tier(rank)-tier(r)
                    groups[-1 if d<0 or (tier(r)==0 and rank<r) else int(d>0)].append(t)
                def weight(t):
                    d=tier(info[z,t][2])-tier(r)
                    cross=(1 if skill>=900 else .8 if skill>=850 else .6 if skill>=800 else .4) if d<=-2 else .4 if d>=2 else 1
                    return cross*WEIGHT[bisect_right([650,750,850],recruit)][tier(info[z,t][2])]
                if W.v212():
                    dist=destination_mass(groups,pref,home,comm,area,origin[home],inputs[2],info,z,weight)
                    region_choice=W.choose('转会地区',dist,[sum(v.values()) for v in dist.values()])
                    teams=dist[region_choice]
                    tiers={t:('升档','同档','降档')[g+1] for g,subset in groups.items() for t in subset}
                    def detail(t):
                        nationality,zone=info[z,t][:2]
                        return f'{team_name(z,t)} · {nation(nationality)} · {zone} · {tiers[t]}'
                    return W.choose('转会目的队',teams,teams.values(),detail)
                g=draw('转会档位',list(groups),[pref[x+1] for x in groups])
                opts=groups[g]
                local=[t for t in opts if info[z,t][0]==home]
                foreign=[t for t in opts if info[z,t][0]!=home]
                intl=(60 if len(local)==1 else 35 if len(local)<=3 else 15)+(8,0,-12,-22)[comm]
                if local and (not foreign or not (W.test('签约球队归属',max(5,min(90,intl))/100,'非本国战队','本国战队') if W.v211() else chance('海外转会',max(5,min(90,intl))))): opts=local
                elif foreign:
                    areas=sorted({info[z,t][1] for t in foreign})
                    a=draw('转会地区',areas,[inputs[2].get(x,1)*(1.3 if x in (area,origin[home]) else 1) for x in areas])
                    opts=[t for t in foreign if info[z,t][1]==a]
                return draw('转会目的队',opts,[weight(t) for t in opts])
            if seek:
                reason='复出' if idle else '解散' if disband else '被踢' if kicked else '主动'
                if W.modern():W.show('转会原因', '主动转会' if reason=='主动' else reason)
                refused=False
                if (disband or kicked) and top>20 and not awards:
                    risk=((1,5,15,35,55,75) if kicked else (1,3,10,25,45,65))[max(0,min(5,9-skill//100))]
                    risk*=(.4,.6,.8,1,1.3,1.6,2,2.5)[bisect_left([18,21,24,26,28,30,32],age)]
                    with W.batch(f'{z} 签约判定'):
                        refused=chance('拒绝签约',risk*(.7 if lead else 1))
                    if W.modern() and refused:W.show('未能签约，休赛')
                opts=[t for t in years[z] if t!=k and t!=old and info[z,t][2]<=100 and available_team(t)]
                if not refused and opts:
                    target=destination(opts)
                elif kicked or disband or idle:
                    idle=True
                    C['休赛']+=1
                    if log: print(json.dumps([num,z,reason,'idle']),file=log)
                    continue
                else: reason='留队'
            for attempt in range(2):
                joined=target is not None
                if joined:
                    k=target
                    n,area,r,base,aw,ig=info[z,k]
                    roster_year,roster_key=z,k
                    ids=base.copy()
                    raw=[scores.get((z,p)) if p.isdigit() else None for p in ids]
                    group=GROUPS[bisect_left([20,50],r)]
                    s=fill(raw,group)
                    if group=='51-100': s=[max(0,v-60) if a is None else v for a,v in zip(raw,s)]
                    baseline=rating(s,rankings.bonus.get((z,ids[ig]),1))
                    if aw is None: aw=W.choose('主狙席位',range(5),display=lambda i:i+1)
                    rifles=[i for i in range(5) if i!=aw and (lead or i!=ig) and ids[i]!=protect]
                    low=min(s[i] for i in rifles)
                    take_aw=sniper and ids[aw]!=protect and (lead or aw!=ig) and s[aw]-low<100
                    def replaced(i):return major_test.finals.original[roster_year,roster_key][i][1]
                    if not (W.v214() and take_aw):
                        me=W.choose('换谁' if W.v214() else '接替席位',[i for i in rifles if s[i]==low],display=replaced if W.v214() else lambda i:i+1)
                    if take_aw:me=aw
                    if hasattr(W,'news'):W.news('换谁',team_name(z,k),W.state['id'],replaced(me))
                    guns={aw}
                    if sniper: guns.add(me)
                    if lead: ig=me
                    excluded=ids.copy()
                    ids[me]='hero'
                    s[me]=skill
                    mates=[i for i in range(5) if i!=me]
                    tenure=[0]*5
                    gone=set()
                    idle=False
                else:
                    excluded=ids.copy()
                    if current: n,area,r=current[:3]
                    else: C['池外延续']+=1
                    for i in mates:
                        s[i]=scores.get((z,ids[i]),s[i])
                if W.v240() and not guns:
                    with W.batch('主狙交接'):
                        aw=W.roll('主狙接任',lambda r:r.choice(sorted(gone) or mates))
                    guns={aw}
                C['强制席']+=len(gone)
                trophies,champ=e.get('destination_results',{}).get(k,[0,False]) if joined else (cups+e.get('major_count',int(win)),win)
                j=bisect_left([2,4,6],trophies)
                prob=((45,32,18,8) if champ else (35,32,30,25)) if joined else ((80,65,35,15) if champ else (70,65,60,50))
                wanted=0
                if combined and not joined:
                    wanted=len(gone)
                elif gone and W.v220() and not joined:
                    wanted=len(gone)
                elif gone or chance('阵容调整',prob[j]):
                    start=max(1,len(gone))
                    roster_weights=[91,5,3,1] if joined else [70,25,4,1]
                    if W.v208():
                        roster_weights[-1]*=overhaul_weight(('win' if champ else '') if joined else major,trophies)
                    wanted=draw('调整人数',range(start,5),roster_weights[start-1:])
                changed={}
                if wanted:
                    reserved=major_test.finals.reserved(roster_year,roster_key,excluded) if '?' in excluded else set()
                    if roster_key=='10567' and '2241' in reserved:C['SAW排重窗口']+=1
                    m,h,b,expanded=candidates(z,k,n,excluded)
                    if joined and staying:
                        for pool in (m,h,*b,expanded):
                            for pid in staying:pool.pop(pid,None)
                    if reserved:
                        removed=reserved.intersection(set(m)|set(h)|set(b[0])|set(b[1])|set(expanded))
                        C['昵称实际排重窗口']+=bool(removed)
                        for pool in (m,h,*b,expanded):
                            for pid in removed:pool.pop(pid,None)
                    for pid,when in retired.items():
                        if when<=z:
                            for pool in (m,h,*b,expanded): pool.pop(pid,None)
                    def take(seats,forced):
                        result=replace(seats,s,guns,ig,r,m,h if forced else {},rng,b if forced or W.v240() else [{},{}],expanded,lambda index:resolve(index,ids[index]),trophies,champ)
                        for p,_,_ in result.values():
                            for pool in (m,h,*b,expanded): pool.pop(p,None)
                        changed.update(result)
                    take(gone,True)
                    if len(changed)<len(gone):
                        C['待补窗口']+=1
                        C['缺席']+=len(gone)-len(changed)
                        if log: print(json.dumps([num,z,k,'pending',sorted(gone-changed.keys())]),file=log)
                        assert not joined and attempt==0
                        opts=[t for t in years[z] if t not in (old,k) and info[z,t][2]<=100 and available_team(t)]
                        if not opts:
                            if W.v212():W.show('原队未能补齐五人阵容，暂无其他战队可选')
                            reason='无队休赛'
                            C['无队休赛']+=1
                            C['休赛']+=1
                            idle=True
                            break
                        if W.v212():W.show('缺员转队 · 原队未能补齐五人阵容，重新寻找战队')
                        reason='缺员转队'
                        target=destination(opts)
                        continue
                    optional=[i for i in mates if i not in gone and ids[i]!=protect]
                    while optional and len(changed)<wanted:
                        i=draw('调整席位',optional,[1+sum(s[h]>s[i] for h in optional) for i in optional])
                        optional.remove(i)
                        take([i],False)
                    C['取消席']+=wanted-len(changed)
                break
            if idle: continue
            intl=n!=home
            if joined and skill>=900:
                C['S签约']+=1
                C['S签约历史前十']+=r<=10
            C[reason]+=1
            for i,(p,v,src) in changed.items():
                ids[i],s[i],tenure[i]=p,v,0
                C[src]+=1
            if roster_key=='10567' and roster_year in (2020,2021) and ids[3]=='?':
                assert '2241' not in ids, (num,z,k,ids)
            tenure=[t+1 for t in tenure]
            core=5-int(joined)-len(changed)
            C['核心不足']+=core<3
            C['完整']+=1
            assert len(ids)==5 and ids[me]=='hero' and (ig==me)==lead and guns
            assert len({p for i,(p,_,_) in changed.items()})==len(changed)
            if log:
                print(json.dumps([num,z,reason,k,ids,s,sorted(guns),ig,core,.3 if core<3 else 1,changed],ensure_ascii=False),file=log)
        peak=max(path)
        C['峰值和']+=peak
        for cut in (850,900,930,950): C[str(cut//10)+'+']+=peak>=cut
    trace=[json.loads(line) for line in log.getvalue().splitlines() if line.strip()]
    return dict(seed=None,mode=W.modes[W.mode-1],identity=identity,seasons=seasons,retired=bool(C['退役'])),trace
