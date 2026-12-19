
"""Late breakthrough pilot. Offline, Python 3.11+, standard library only."""
import argparse
from bisect import bisect_left
from zipfile import ZipFile, ZIP_DEFLATED
from tempfile import TemporaryDirectory
import csv
from pathlib import Path
from random import Random
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent/'cs_data'
SEED = 20261219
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
    def skill():
        # Integer tenths. E 40–49.9, S 90–95.
        i=rng.choices(range(6),cum_weights=(10,95,395,785,985,1000))[0]
        return 400+100*i+rng.randrange(51 if i==5 else 100)
    for _ in range(n):
        c=rng.choices(list(continents),list(continents.values()))[0]
        country=rng.choices(*zip(*countries[c]))[0]
        while True:

            b=rng.choices(range(3),(25,55,20))[0]
            birth=rng.randint(*((1997,1999),(2000,2005),(2006,2010))[b])
            for age,p in enumerate((2,9,24,34,24,7),14):
                year=birth+age
                if 2016<=year<=2025 and rng.randrange(100)<p:
                    break
            else:
                continue
            break
        while True:
            a,d,h,s=[skill() for _ in range(4)]
            gap=s//100-a//100
            if gap>=0 and rng.randrange(100)<(20,35,50,65)[min(3,gap)]:
                t=ct='主狙'
                start=(20*a+5*d+15*h+60*s+50)//100
            else:
                t=rng.choice(tuple(T)); ct=rng.choice(tuple(CT))
                def side(w):
                    return a*w[0]+d*w[1]+h*w[2]
                start=(3*side(T[t])+2*side(CT[ct])+250)//500
            if start>=500: break

        i=rng.choices(range(5),(5,10,40,30,15))[0]
        edges=(0,.2,.4,.65,.85,1)
        u=rng.uniform(edges[i],edges[i+1])
        cap=int(start+(1000-start)*u+.5)
        assert 500<=start<=cap<=1000 and 14<=year-birth<=19
        yield birth,year,t,ct,[a,d,h,s],start,cap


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

def gain_size(tag,v):
    if tag=='A': return amount(v)
    j=0 if v<.55 else 1 if v<.90 else 2
    lo,hi=RANGES[tag[0]][j]
    q=(v-(0,.55,.90)[j])/(.55,.35,.10)[j]
    return min(hi,lo+int(q*(hi-lo+1)))


# All ages and seasons are 1-based game years. Values are integer tenths.
def season(x,w,base,cap,age,u,j,early,keep,record):
    age_factor=(140,130,115,100,90,75,60,40)[bisect_left((16,18,20,22,24,27,30),age)]
    career_factor=(180,150,125,100,85,65,50,40,30,20)[min(j,10)-1]
    rise,fall=risks(age)
    att=(x[8]-700)/10
    up=u[0]*100<rise+.4*att
    if age>=23:
        tenure=(0,0,0,3,5,8,12,15,20)[min(j,9)-1]
        fall=(12,18,25,32,40,46,51,55,60,65,70)[min(age-23,10)]
        fall+=tenure*min(1,(age-22)/4)
    risk=max(0,min(10 if age<23 else 100,fall-.3*att))
    assert age>=23 or risk<=10
    down=u[1]*100<risk
    nloss=int(down)*(1+int(age>=28 and u[2]<.25))
    options=base.copy()
    current=min(cap,score(x,w))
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
        pick=u[slot]*total
        for i,weight in enumerate(weights):
            pick-=weight
            if pick<0: break
        options[i]=0
        before=x[i]
        delta=amount(u[slot+1])
        if gain:
            boost=(150 if j==1 else 125) if early and j<=2 and i<4 and w[i] else 100
            delta=(gain_size('D',u[slot+1])*age_factor*career_factor*boost+500000)//1000000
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
        return True
    if up:
        for step in range(5):
            if not change(True,7+2*step) or step==4: break
            chance=min(80,max(5,20+.2*(cap-current)+.06*(x[8]-700)))-15*step
            if u[3+step]*100>=max(0,chance): break
    for j in range(nloss):
        change(False,17+2*j)
    assert 0<=current<=cap<=1000
    return current,risk,down


def retirement(age):
    if age<28: return 0
    if age<=31: return (4,7,12,18)[age-28]
    return min(65,18+5*(age-31))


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


def pct(k,n):
    return round(k*100/n,3) if n else ''


def save(p,name,headers,rows):
    with (p/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(headers.split())
        writer.writerows(rows)


LEVELS=(850,900,930,950,970,1000)
KEEP={'E':(100,100,100,100,100), 'F':(45,60,75,90,100), 'G':(20,35,55,80,100)}
TAGS=tuple(KEEP)
CUTS=(849,869,899,929)
def capture(c,peak,first,near,f93,pre5,start,final,added):
    c['n']+=1
    c['peak']+=peak
    c['start']+=start
    c['final']+=final
    c['added']+=added
    c['first']+=first
    c['near']+=near
    c['near5']+=near<=5
    c['near8']+=near<=8
    c['early93']+=f93<=2
    c['late93']+=6<=f93<99
    c['late8']+=9<=f93<99
    c['below']+=pre5<850
    c['latejump']+=pre5<850 and peak>=930
    for v in LEVELS:
        c[v]+=peak>=v


def line(c):
    n=c['n']
    return [n]+[round(c[k]/(10*n),3) for k in ('start','peak','final','added')]+[
        pct(c[v],n) for v in LEVELS]+[round(c[k]/n,3) for k in ('first','near')]+[
        pct(c[k],n) for k in ('near5','near8','early93','late93','late8')]+[
        pct(c['early93'],c[930]),pct(c['late93'],c[930]),c['below'],pct(c['latejump'],c['below'])]


def main(n):
    init=Random(SEED+100)
    rng=Random(SEED+200)
    special=Random(SEED+300)
    groups=defaultdict(Counter)
    seasons=defaultdict(Counter)
    paired=defaultdict(Counter)
    ages=defaultdict(Counter)
    stage=Counter()
    late=defaultdict(Counter)
    bands=('<85','85–<87','87–<90','90–<93','≥93')
    early_count=qualified=crits=0
    print(f'截至2026 | {n:,}人，三组共同抽签',flush=True)
    for idx,(birth,year,t,ct,skills,start,talent) in enumerate(openings(n),1):
        age=year-birth
        profile=skills+extra(init)
        w=weights(t,ct)
        assert score(profile,w)==start
        base=[2 if wi else 1 for wi in w]+[.25,1,1,1,.25,.25,1]
        bad=rng.random()<.30
        draws=[]
        while True:
            draws.append([rng.random() for _ in range(21)])
            if rng.random()*100<retirement(age+len(draws)-1): break
        draws=draws[:2027-year]
        length=len(draws)
        # Separate stream leaves the previous paired generation intact.
        p=(0,5,10,20,35,50)[bisect_left((899,929,949,969,989),talent)]
        early=special.randrange(100)<p
        ticket=special.randrange(100)<50
        rate=special.randint(40,60)
        eligible=early and start<750 and talent>=970
        crit=eligible and ticket
        early_count+=early
        qualified+=eligible
        crits+=crit
        for tag in TAGS:
            x=profile.copy()
            cap=talent
            added=0
            if crit:
                added=min(880-start,((talent-start)*rate+50)//100)
                bonus(x,w,start+added)
            cur=start+added
            # First-year boost precedes first competition; 2023 switch later.
            path=[cur]
            for j,u in enumerate(draws,1):
                now=age+j-1
                if year+j-1==2023 and bad:
                    for i in (0,1,2,3,5,6,7): x[i]=max(0,x[i]-100)
                    cap=max(0,cap-100)
                    cur=min(cap,score(x,w))
                before=cur
                record=max(path)
                keep=100
                if j>=4 and record<930:
                    keep=KEEP[tag][bisect_left(CUTS,max(path[:4]))]
                cur,risk,down=season(x,w,base,cap,now,u,j,early,keep,record)
                path.append(cur)
                ac=ages[tag,now]
                ac['n']+=1
                ac['risk']+=risk
                ac['max']=max(ac['max'],risk)
                ac['trigger']+=down
                ac['loss']+=cur<before
                a=seasons[tag,j]
                a['n']+=1
                a['sum']+=cur
                a['delta']+=cur-before
                a['loss']+=cur<before
                a['up']+=cur>before
            if tag=='E':
                opening=path[:4]
            else:
                assert path[:4]==opening
            if length>=8:
                m3=max(path[:4])
                c=late[tag,bisect_left(CUTS,m3)]
                c['n']+=1
                c['new']+=m3<930 and max(path[4:9])>=930
            peak=max(path)
            first=max(1,path.index(peak))
            near=max(1,next(i for i,v in enumerate(path) if v>=peak-20))
            f93=next((max(1,i) for i,v in enumerate(path) if v>=930),99)
            pre5=max(path[:6]) if length>5 else 1001
            assert peak<=talent
            keys=[('总计','全部'),('季数','6+' if length>5 else '2–5'),
                  ('出道年',str(year)),('位置',t),('初始能力下界',str(start//50*5)),
                  ('早熟抽签','早熟' if early else '普通'),('暴击抽签','命中' if crit else '未中')]
            if length>=8: keys.append(('季数','8+'))
            for key in keys:
                capture(groups[tag,*key],peak,first,near,f93,pre5,start,cur,added)
            stage[tag,first,near]+=1
            for horizon in (8,11):
                if length<horizon: continue
                for j in (2,3,5,8,11):
                    if j>horizon: continue
                    b=paired[tag,horizon,j]
                    b['n']+=1
                    m=max(path[:j+1])
                    b['sum']+=m
                    for v in LEVELS[:4]: b[v]+=m>=v
        if idx%max(1,n//10)==0: print(f'{idx:,}/{n:,}',flush=True)
    lines=[f'N={n} seed={SEED} 早熟抽中={early_count} 符合暴击资格={qualified} 三组各自暴击人数={crits}',
           'E 对照，F 温和限制，G 较强限制。前三季峰值分档对应的增量保留百分比  '+str(KEEP),
           '组 | 人群 | 样本 | 平均峰值 | ≥85% | ≥90% | ≥93% | ≥95% | 前两季曾到93% | 第6季起首次到93%']
    for tag in TAGS:
        assert groups[tag,'总计','全部']['n']==n
        for key in [('总计','全部'),('季数','6+'),('暴击抽签','命中')]:
            c=groups.get((tag,*key))
            if c:
                r=line(c)
                lines.append(' | '.join(map(str,[tag,key[1]]+[r[k] for k in (0,2,5,6,7,8,15,16)])))
    lines.append('同一批满11季的人，按第2/5/8/11季末累计达到93的百分比')
    for tag in TAGS:
        b=[paired.get((tag,11,j)) for j in (2,5,8,11)]
        if all(b): lines.append(tag+' | '+' | '.join(str(pct(c[930],c['n'])) for c in b))
    lines.append('至少8季者，第5季末前已进入距观察峰值2分以内的比例')
    for tag in TAGS:
        c=groups.get((tag,'季数','8+'))
        if c: lines.append(f"{tag} | {pct(c['near5'],c['n'])}%")
    lines.append('23岁前单人单年最大下滑触发概率 %.2f%%'%max(c['max'] for (tag,a),c in ages.items() if a<23))
    if n==100000:
        control=groups['E','总计','全部']
        ok=[control[k] for k in (850,900,930)]==[51347,24964,12041] and crits==1164
        v=[late['E',i]['new'] for i in range(4)]
        ok=ok and [v[0],v[1]+v[2],v[3]]==[997,1704,1665]
        lines.append('原E组关键人数复现检查 '+('通过' if ok else '不一致，请核对输入和环境'))
    lines.append('三组开局和前三季逐人一致。仅统计至少8季者，以下比较第4–8季首次达93。')
    for tag in TAGS:
        v=[late[tag,i]['new'] for i in range(4)]
        lines.append(f"{tag} | 共{sum(v)}人，前三季低于90者{sum(v[:3])}人，占比{pct(sum(v[:3]),sum(v))}%")
    rows=[]
    lines.append('至少观察8季 | 前3季峰值 | 人数 | 第4–8季首次达93人数 | 组内比例% | 占所有第4–8季首达者%')
    for tag in TAGS:
        total=sum(late[tag,i]['new'] for i in range(len(bands)))
        assert total==paired[tag,8,8][930]-paired[tag,8,3][930]
        for i,band in enumerate(bands):
            c=late[tag,i]
            row=[tag,band,c['n'],c['new'],pct(c['new'],c['n']),pct(c['new'],total)] if i<4 else [tag,band,c['n'],'','','']
            rows.append(row)
            lines.append(' | '.join(map(str,row)))
    dest=ROOT/'simulation' 
    dest.mkdir(exist_ok=True)
    fname=f'breakthrough_{n}.zip'
    with TemporaryDirectory(dir=dest) as tmp:
        folder=Path(tmp)
        save(folder,'first_three.csv','组 前三季峰值 人数 第4至8季首次达93人数 组内比例 占第4至8季首达者比例',rows)
        save(folder,'groups.csv','组 类别 分组 人数 初始均值 峰值均值 末年均值 首年补偿均值 达85 达90 达93 达95 达97 达100 首次达峰季均值 首次距峰2分季均值 前5季近峰 前8季近峰 前两季达93 第6季起首次93 第9季起首次93 达93者中前两季首达占比 达93者中第6季起首达占比 前5季从未85且观察满6季人数 其中后来达93比例',
             ([*k,*line(c)] for k,c in sorted(groups.items())))
        save(folder,'same_players.csv','组 至少观察季数 截止第几季 人数 累计平均峰值 达85 达90 达93 达95',
             ([*k,c['n'],round(c['sum']/10/c['n'],3)]+[pct(c[v],c['n']) for v in LEVELS[:4]] for k,c in sorted(paired.items())))
        save(folder,'age.csv','组 年龄 人次 平均下滑触发概率 最大下滑触发概率 实际触发率 综合自然下降率',
             ([*k,c['n'],round(c['risk']/c['n'],4),round(c['max'],4),pct(c['trigger'],c['n']),pct(c['loss'],c['n'])] for k,c in sorted(ages.items())))
        save(folder,'seasons.csv','组 季序 人数 末均分 自然净变化 自然上涨率 自然下降率',
             ([*k,c['n'],round(c['sum']/10/c['n'],3),round(c['delta']/10/c['n'],3),pct(c['up'],c['n']),pct(c['loss'],c['n'])] for k,c in sorted(seasons.items())))
        save(folder,'peak_timing.csv','组 首次达峰季 首次接近峰值季 人数',([*k,v] for k,v in sorted(stage.items())))
        (folder/'report.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
        (folder/'README.txt').write_text("""第四版试算，观察到2026或提前退役。比例单位均为%，空值无分母。三组使用同一批人，原天赋不变。
E复现上轮。F、G在第4季起，若以往峰值不足93，仅对超出90和历史峰值两者较高值的技术增量打折。按每次实际可加的分项计算，分项取至0.1。首次季末达到93后次季解除。未改变天赋和抽签。
前三季峰值依次为低于85、85至不足87、87至不足90、90至不足93、至少93。F保留45/60/75/90/100%，G保留20/35/55/80/100%。超过门槛的大步成长也按同一方式处理。当前分数反馈可影响后续连抽概率。
三组均沿用E。E从23岁到33岁基础依次为12/18/25/32/40/46/51/55/60/65/70%，以后70%。年限加成沿用D，23至26岁依次计入25/50/75/100%，以后全计。三组保持态度修正。
first_three仅统计至少观察8季者，前三季含开局，以第8季为统一截止点。已达93者无首次突破机会，相关列留空。前三季分组逐人一致。分数不等于HLTV年榜排名。
每组23岁前下滑基础概率3/3/4/4/5/6/7%，只按原态度调整，最高10%。这是自然下滑触发率上限，版本切换独立。
三组均为第4/5/6/7/8/9+季加3/5/8/12/15/20个百分点。态度修正后截入0–100%。
三组成长幅度职业系数1.8/1.5/1.25/1/.85/.65/.5/.4/.3/.2，第10季后保持.2。首次成长概率无职业年限加成。
天赋90/93/95/97/99分以上分段对应早熟率5/10/20/35/50%，只抽一次。三组前两季参与综合的技术成长幅度乘1.5/1.25。
三组的早熟者若初始综合<75且天赋≥97，有50%在首季比赛前提前兑现40%–60%差距，最多补至88。同步提高参与综合的分项，本次不占年末名额。
三组的早熟和暴击分组按相同潜在抽签标记，便于配对。三组同人同额补偿。初始综合列均指补偿前。未改变天赋、首次成长概率、原有技术抽取权重。
峰值取首年比赛前和各年末最高值。首次接近峰值指距观察峰值不超过2分。首年比赛前和首年末均算第1季。首次93统计包含阈值本身。
终端前两季和第6季起首次93比例分母均为相应组全体。same_players表在各观察长度内保持分母固定。年龄、赛季的自然变化排除版本扣分和首年补偿。
固定位置、正常参赛、母语沟通、基础年龄退役率。无战队与赛事，能力分不代表荣誉或名气。2023年切换、30%不适应沿用上轮。""",encoding='utf-8-sig')
        files=list(folder.iterdir())
        with ZipFile(folder/fname,'w',ZIP_DEFLATED) as z:
            for file in files: z.write(file,file.name)
        (folder/fname).replace(dest/fname)
    print('\n'.join(lines))
    print('BREAKTHROUGH OK | cs_data/simulation/'+fname)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--n',type=int,default=100000)
    args=parser.parse_args()
    if args.n<1: parser.error('n must be positive')
    main(args.n)
