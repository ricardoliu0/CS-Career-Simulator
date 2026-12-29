"""Single-user local interface. Keep the Codespaces forwarded port private."""
from pathlib import Path
import json,os,sys,secrets
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)

def worker():
    import wheel20 as W,play_v20,io,contextlib,builtins,traceback
    from career_news import News
    news=News()
    original=W.show
    def capture(*args):
        if args and W._batch_rng is None:news.add(*args)
        original(*args)
    W.show=capture
    W.news=news.add
    pipe=sys.stdout
    out=io.StringIO()
    feed=[]
    def send(data):
        print(json.dumps(data,ensure_ascii=False),file=pipe,flush=True)
    def read():
        line=sys.stdin.readline()
        if not line:raise SystemExit
        return json.loads(line)
    init=read() if sys.argv[-1]=='--worker' else dict(nick='',mode=1,resume=sys.argv[-1])
    W.new_custom=init.get('custom',{})
    answers=iter([init['nick'],str(init['mode'])])
    sys.argv=['play_v20.py']
    if init['resume']:sys.argv+=['--resume',init['resume']]
    def update():
        raw=out.getvalue()
        out.seek(0);out.truncate()
        for line in raw.splitlines():
            s=line.strip()
            if s and not s.startswith(('◉','◐','◓','◑','◒','◆','续玩命令','生涯档案 /')):
                if '%' not in s and not s.startswith(('出道年龄分布','基础 ')):
                    feed.append(s)
    def snapshot(stage,**kw):
        update()
        def visible(text):
            return '本届未计 MVP' if text=='MVP 待核实，本局不计' else text
        hist=[[i,t['label'],visible(t['result'])] for i,t in enumerate(W.history,1) if t['label']!='队友缺失评分补全' and t['result']!='已结算']
        def clean_text(v):
            for suffix in (' · 升档',' · 同档',' · 降档'):
                v=v.removesuffix(suffix)
            return v.replace('2026 年度排名（估算）','2026 年度排名')
        for row in hist:
            row[1]=clean_text(row[1])
            if row[1]=='转会目的队':
                row[2]=clean_text(row[2])
        if 'label' in kw:
            kw['label']=clean_text(kw['label'])
        if kw.get('label')=='转会目的队':
            kw['options']=[[clean_text(v),w] for v,w in kw.get('options',[])]
            kw['result']=clean_text(kw.get('result',''))
        def geometry(options):
            from math import fsum
            grouped={}
            for name,w in options:
                name=visible(str(name))
                if w>0:grouped[name]=grouped.get(name,0)+w
            total=fsum(grouped.values())
            return [[name,360*(w/total)] for name,w in grouped.items()]
        if stage in ('spin','confirm'):
            kw['result']=visible(kw.get('result',''))
            kw['options']=geometry(kw['options'])
            for wheel in kw['wheels']:wheel['options']=geometry(wheel['options'])
            if W.v221() and not kw['wheels'] and not kw['options']:
                raise ValueError('missing sector data: '+kw['label'])
        attrs=getattr(W,'profile',None)
        if not attrs:
            known={key:val for _,key,val in hist if key in W.ATTR+['天赋','忠诚']}
            preset=W.state.get('custom',{})
            known.update(preset)
            if '初始综合' in preset:
                for key in ['综合',*W.ATTR[:4]]:known[key]=W.grade(int(preset['初始综合'])*10)
            attrs={name:known.get(name,'—') for name in ['综合','天赋',*W.ATTR,'忠诚']}
        send(dict(custom=W.state.get('custom',{}),stage=stage,attrs=attrs,nick=W.state['id'],mode=W.mode,hist=hist,feed=feed[-500:] if stage in ("done","end") else [],news=news.rows[-180:],season=news.season,
                  slot=W.file.parent.name,step=len(hist)+1,**kw))
    ready=False
    def page():
        if ready and not W.fast and W.cursor>=len(W.history):
            snapshot('page',label=news.rows[-1][0],options=[],wheels=[],result='')
            read()
    news.notify=page
    def ask(prompt):
        nonlocal ready
        if sys._getframe(1).f_code==W.init.__code__:return next(answers)
        if '输入 y 确认' in prompt:return 'y'
        f=sys._getframe(1)
        if f.f_code!=W.command.__code__:raise RuntimeError('无法识别交互提示')
        stage='end' if '结算' in prompt else 'confirm' if '回车确认' in prompt else 'spin'
        roll=f.f_back
        options=[]
        label='生涯结算'
        if stage!='end':
            label=roll.f_locals['label']
            options=roll.f_locals.get('segments') or []
        merged={}
        for text,w in options:
            if w>0:merged[str(text)]=merged.get(str(text),0.)+float(w)
        duo=roll.f_locals.get('duo') if stage!='end' else None
        if not duo and ' vs ' in label and merged and all('|' in n for n in merged):
            duo=[x.strip() for x in label.split(' vs ',1)]
        wheels=[]
        if duo:
            result=(W.state.get('pending') or {}).get('result','')
            for i,name in enumerate(duo):
                marginal={}
                def outcome(text):
                    return text.split('|',1)[i].strip()
                for text,w in merged.items():
                    key=outcome(text)
                    marginal[key]=marginal.get(key,0.)+w
                parts=list(marginal.items())
                if set(marginal)<=set(['S+',*'SABCDE']):
                    parts=[(g,marginal[g]) for g in ['S+',*'SABCDE'] if g in marginal]
                wheels.append(dict(name=name,options=parts,result=outcome(result) if result else ''))
        snapshot(stage,label=label,options=list(merged.items()) if not duo else [],wheels=wheels,index=W.cursor+1,
                 result=(W.state.get('pending') or {}).get('result',''))
        cmd=read()
        ready=stage=='confirm' and cmd==''
        return cmd
    def restart(exe,args):
        os.execve(exe,[exe,'-u',__file__,'--worker',str(W.file)],os.environ)
    builtins.input=ask
    os.execv=restart
    with contextlib.redirect_stdout(out):
        try:
            play_v20.main()
            snapshot('done',label='生涯档案',result='已保存',options=[])
        except Exception:
            traceback.print_exc()
            send(dict(stage='error',message=traceback.format_exc()[-1600:]))

def server():
    import subprocess,threading,re
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    lock=threading.Lock()
    proc=None
    state={'stage':'home'}
    token=secrets.token_hex(16)
    revision=0
    def saves():
        slots={}
        for p in sorted(Path('careers').glob('live20_*/live.json'),key=lambda p:p.stat().st_mtime,reverse=True):
            if p.resolve()!=ROOT/p:continue
            try:
                v=json.loads(p.read_text())
                if v['version'] in (211,212,213,214,220,221,222,223,224,228,230,240) and not v.get('archive'):
                    slots[p.parent.name]=[v['id'],v['mode'],sum(t['result']!='已结算' for t in v['history']),v['version']]
            except (OSError,ValueError,KeyError,TypeError):continue
        return slots
    def close():
        nonlocal proc
        if proc:
            proc.stdin.close()
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:proc.terminate();proc.wait()
            proc.stdout.close()
            proc=None
    def action(d):
        nonlocal proc,state,revision
        op=d.get('op')
        if op=='get':return
        if d.get('rev')!=revision:return
        revision+=1
        if op=='home':
            close();state={'stage':'home'};return
        if op=='start' and state['stage']=='home':
            name=str(d.get('nick','')).strip() or 'Rookie'
            mode=int(d.get('mode',1))
            slot=d.get('slot','')
            if not name.isprintable() or len(name)>32 or mode not in (1,2,3) or (slot and slot not in saves()):raise ValueError('无效的选手或存档')
            proc=subprocess.Popen([sys.executable,'-u',__file__,'--worker'],env=dict(os.environ,PYTHONHASHSEED='0'),
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
            cmd=dict(nick=name,mode=mode,resume=f'careers/{slot}/live.json' if slot else '')
        elif proc and state['stage']=='page' and op=='next':cmd='next'
        elif proc and state['stage'] in ('spin','confirm','end') and isinstance(op,str) and re.fullmatch(r'|r|a|b [1-9][0-9]*',op):
            cmd=op
        else:raise ValueError('操作无效')
        proc.stdin.write(json.dumps(cmd)+'\n');proc.stdin.flush()
        msg=proc.stdout.readline()
        if not msg:raise RuntimeError('引擎已退出，请查看 Codespaces 终端。')
        state=json.loads(msg)
        if state['stage'] in ('done','error'):close()
    class Handler(BaseHTTPRequestHandler):
        def reply(self,data,typ='application/json; charset=utf-8'):
            self.send_response(200);self.send_header('Content-Type',typ)
            self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.path.split('?')[0]!='/':return self.send_error(404)
            self.reply(Path('career_v21.html').read_bytes().replace(b'__TOKEN__',token.encode()),'text/html; charset=utf-8')
        def do_POST(self):
            if self.path!='/api' or self.headers.get('X-Game')!=token:return self.send_error(403)
            with lock:
                nonlocal state
                try:
                    n=int(self.headers['Content-Length'])
                    if not 0<n<4096:return self.send_error(400)
                    action(json.loads(self.rfile.read(n)))
                except Exception as e:
                    close();state=dict(stage='error',message=str(e))
                data=dict(state,rev=revision)
                if state['stage']=='home':data['saves']=saves()
                self.reply(json.dumps(data).encode())
        def log_message(self,*args):pass
    with ThreadingHTTPServer(('127.0.0.1',8765),Handler) as http:
        print('CS CAREER V1.0  /  http://127.0.0.1:8765  ·  Codespaces Ports → 8765 → 在浏览器中打开',flush=True)
        try:http.serve_forever()
        except KeyboardInterrupt:pass
        finally:close()
if __name__=='__main__':
    if '--worker' in sys.argv:worker()
    else:server()
