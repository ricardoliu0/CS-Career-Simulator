"""Build one complete page per event, never one page per output line."""
import wheel20 as W
class News:
    def __init__(self):
        self.rows=[]
        self.season=self.year=self.bio=self.base=''
        self.moves=[]
        self.awards=[]
        self.window=[]
        self.notify=None
    def post(self,title,headline,*details):
        self.rows.append([title,headline,list(details)])
        if self.notify:self.notify()
    def add(self,*args):
        key,*v=map(str,args)
        line=' '.join(v)
        if key=='位置':
            self.post('选手位置',f'综合 {v[-1]}',f'T 方　{v[0]}',f'CT 方　{v[1]}')
        elif key=='换谁' and len(v)==3:
            self.post('接替选手',v[0],v[1]+' 接替 '+v[2])
        elif key=='建档完成':self.bio=line
        elif key=='━━' and len(v)==6:
            self.year,age,_,reason,team,self.base=v
            if reason=='主动':reason='主动转会'
            self.season=f'{self.year}  ·  {age} 岁  ·  {team}  ·  综合 {self.base}'
            self.start=f'{age} 岁　{reason}　综合 {self.base}'
            self.team=team
            if team=='休赛':self.post(self.year+' 赛季',team,self.start)
        elif (key.startswith('TOP') or key=='榜外') and len(v)==5 and all(' / ' in n for n in v):
            self.post(self.year+' 赛季',self.team+'  ·  '+key,*([self.bio] if self.bio else []),self.start,*v)
            self.bio=''
        elif v==['未邀请']:self.post('超精赛事',key,'未邀请')
        elif key[:4].isdigit() and '_' in key and len(v)==1 and v[0] in ('S1','S2','S3','未入选'):
            self.post('Major 资格',key.replace('_',' '),v[0])
        elif key=='指挥负荷':self.post(key,v[0],*v[1:])
        elif key=='决赛结果':
            self.post(v[0].replace('_',' ')+' Major 决赛',v[1]+'   '+v[2]+' : '+v[3]+'   '+v[4],v[5])
        elif key=='无普通EVP':self.no_evp=True
        elif key=='年度冠军':self.awards=[f'冠军 {v[0]}　 MVP {v[2]}　 EVP {v[4]}']
        elif key.rstrip(' ·') in ('冠军','MVP','EVP') and self.awards:
            self.awards.append(key.rstrip(' ·')+'　'+v[-1].replace('普通赛 ·','普通赛事 ·'))
        elif key=='年度排名' and self.awards:
            if getattr(self,'no_evp',False):
                self.awards.append('本年度没有符合 EVP 评选条件的普通赛事。')
                self.no_evp=False
            self.post(self.year+' 年度荣誉',self.awards[0],*self.awards[1:],'年度排名　'+line)
            self.awards=[]
        elif len(v)==5 and v[1]=='→' and v[3]=='综合':
            self.moves.append(key+' '+v[0]+' → '+v[2])
        elif key=='切换影响':self.moves.extend(v)
        elif key=='年终综合':
            before=W.before_profile
            lines=[k+'　'+(before[k]+' → ' if before[k]!=value else '')+value for k,value in W.profile.items()]
            lines[:0]=getattr(W,'role_notes',[])
            if getattr(W,'at_cap228',False):lines.append('综合能力已达到天赋上限。')
            self.post(self.year+' 年终变化',*lines)
            self.season=self.season.rsplit('综合 ',1)[0]+'综合 '+v[0]
            self.moves=[]
        elif key=='转会窗口':
            self.year=v[0]
            self.season=self.year+' 转会窗口'
            self.window=[]
        elif key=='历史特殊事件':self.post(self.year+' 历史事件',line)
        elif v and v[0] in ('离队','退役'):self.window.append((key+' '+line).strip())
        elif key=='窗口名单':
            if self.window:
                self.post(self.season,'队友变动',*self.window,line)
                self.window=[]
        elif key in ('转会原因','跟随转会'):self.post(self.season,key,line)
        elif key.startswith(('缺员转队','未能签约','原队未能补齐')):self.post(self.season,key)
