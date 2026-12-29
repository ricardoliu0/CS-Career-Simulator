def talent(start,floor,r):
    # Exact conditional distribution of rounded opening roll, including 100.0.
    if floor==1000 or start==1000:return 1000
    edges=[start+(1000-start)*p for p in (0,.2,.4,.65,.85,1)]
    bins=[];weights=[]
    for a,b,q in zip(edges,edges[1:],(5,10,40,30,15)):
        lo=max(a,floor-.5)
        if b>lo:
            bins.append((lo,b))
            weights.append(q*(b-lo)/(b-a))
    return int(r.uniform(*r.choices(bins,weights)[0])+.5)
def chance(sniper,x,moves):
    aim,_,_,scope=x[:4]
    up={i for i,b,a,g in moves if g and a>b}
    down={i for i,b,a,g in moves if not g and a<b}
    if sniper:
        if scope>=900 or aim<800 or aim//100<=scope//100 or not (0 in up or 3 in down):return
        q=((aim-800)/200+min(1,(aim-scope)/200))/2
        lo,hi=.1,.5
    else:
        if scope<900 or scope//100<=aim//100 or 3 not in up:return
        q=((scope-900)/100+min(1,(scope-aim)/200))/2
        lo,hi=.1,.5
    return lo+(hi-lo)*q

def leadership(x,moves,penalty):
    eff=max(0,x[10]-penalty)
    if min(x[2],x[5])<900 or min(x[9],eff)<700:return
    if not any(g and a>b and i in (2,5,9,10) for i,b,a,g in moves):return
    return .2+.55*((x[2]-900)/100+(x[5]-900)/100+(x[9]-700)/300+(eff-700)/300)/4

def workload(x,w,penalty,tenure,sniper):
    relief=sum(max(0,min(3,v//100-7)) for v in (x[2],x[9],max(0,x[10]-penalty)))*.05
    risk=(1-relief)*(1.3 if tenure==1 else 1 if tenure==2 else .85 if tenure==3 else .7)*(1.15 if sniper else 1)
    aim=max(4,8-tenure)
    loss=round(10*((w[0]*aim+w[3]*(aim-1))/100*(1-relief)))
    level='轻度' if loss<20 else '中度' if loss<30 else '较重' if loss<40 else '重度'
    return loss,level,risk

def incident(risk,bo,j,u):
    risk*=1.25 if bo==5 and j>=4 else 1
    return .10 if u<.05*risk else .05 if u<.20*risk else 0

def merged(pools,used,sniper,leader):
    rows,origins={},{}
    for source,pool in pools:
        for pid,row in pool.items():
            if pid in used or pid in rows or row[1]!=sniper or (leader and not row[2]):continue
            rows[pid]=row
            origins[pid]=source
    return rows,origins
