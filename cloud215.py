"""One Gunicorn process with threads. Browser owns signed save snapshots."""
from pathlib import Path
import json, os, secrets, tempfile, subprocess, sys, threading, time, re, hmac, base64, zlib, traceback
ROOT=Path(__file__).resolve().parent
KEY=os.environ['SAVE_SECRET'].encode()
if len(KEY)<32: raise RuntimeError('SAVE_SECRET too short')
import custom223
from feedback228 import feedback
changes=json.dumps(json.loads((ROOT/'changelog.json').read_text(encoding='utf8')),ensure_ascii=False).replace('<',r'\u003c')
menu=json.dumps([custom223.fields,custom223.teams],ensure_ascii=False).replace('<',r'\u003c')
HTML=(ROOT/'cloud215.html').read_text(encoding='utf8').replace('/*MENU223*/null',menu).replace('/*TOOLS223*/',(ROOT/'tools223.js').read_text(encoding='utf8')).replace('/*CHANGES228*/[]',changes).encode()
games={}
lock=threading.Lock()
def sign(blob):
    return hmac.digest(KEY,blob.encode(),'sha256').hex()
def pack(raw):
    blob=base64.b64encode(zlib.compress(raw)).decode()
    return sign(blob)+blob
def unpack(value):
    sig,blob=value[:64],value[64:]
    if not hmac.compare_digest(sig,sign(blob)): raise ValueError()
    return zlib.decompress(base64.b64decode(blob))
class Game:
    def __init__(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.proc=None
        self.last=time.monotonic()
        self.rev=secrets.token_hex(12)
        self.data={}
        self.busy=True
    def close(self):
        if self.proc:
            self.proc.kill()
            self.proc.wait()
            self.proc.stdin.close()
            self.proc.stdout.close()
            self.proc=None
        self.tmp.cleanup()
    def step(self,d):
        op=d['op']
        if op=='get' or (self.data and self.rev!=d.get('rev')):return
        if not self.proc:
            if op!='start':raise ValueError()
            nick=str(d.get('nick','')).strip() or 'Rookie'
            mode=int(d.get('mode',1))
            if len(nick)>32 or not nick.isprintable() or mode not in (1,2,3):raise ValueError()
            path=''
            if d.get('slot'):
                if not re.fullmatch('live20_[a-z0-9_]{8}',d['slot']):raise ValueError()
                path=self.root/d['slot']/'live.json'
                raw=unpack(d['save'])
                path.parent.mkdir()
                path.write_bytes(raw)
            cmd=dict(custom={} if path else custom223.validate(d.get('custom',{})),nick=nick,mode=mode,resume=str(path))
            env=dict(os.environ,CS_SAVE_ROOT=str(self.root),PYTHONHASHSEED='0')
            for secret in ('SAVE_SECRET','BREVO_API_KEY','BREVO_SENDER','FEEDBACK_TO'):env.pop(secret,None)
            self.proc=subprocess.Popen([sys.executable,'-u','web_v21.py','--worker'],cwd=ROOT,env=env,
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf8')
        elif self.data['stage']=='page' and op=='next':cmd=op
        elif self.data['stage'] in ('spin','confirm','end') and re.fullmatch(r'|r|a|b [1-9][0-9]{0,6}',op):cmd=op
        else:raise ValueError()
        timer=threading.Timer(100,self.proc.kill)
        timer.start()
        try:
            self.proc.stdin.write(json.dumps(cmd)+'\n')
            self.proc.stdin.flush()
            data=json.loads(self.proc.stdout.readline())
        finally:timer.cancel()
        if data['stage']=='error':raise RuntimeError('worker failed')
        raw=(self.root/data['slot']/'live.json').read_bytes()
        if data['stage']=='done':
            report=Path(json.loads(raw)['archive']).resolve()
            if report.is_relative_to(self.root):
                data['report']=base64.b64encode(report.read_bytes()).decode()
        else:data['save']=pack(raw)
        self.rev=secrets.token_hex(12)
        self.data=dict(data,rev=self.rev)

def home(message=''):
    return dict(stage='home',saves={},message=message)
def release_idle_locked():
    now=time.monotonic()
    for key,game in list(games.items()):
        if not game.busy and now-game.last>=180:
            games.pop(key).close()

def api(d):
    sid=d['sid']
    if not re.fullmatch('[0-9a-f]{64}',sid):raise ValueError()
    with lock:
        release_idle_locked()
        g=games.get(sid)
        if g and g.busy:return dict(stage='error',message='上一操作处理中，请稍后刷新。')
        if d['op']=='home':
            if g and d.get('rev')!=g.rev:
                return dict(g.data,message='其他标签页已更新进度，请确认后再返回首页。')
            if g:games.pop(sid).close()
            return home()
        if not g:
            if d['op']!='start':return home('请从下方选择存档继续。' if d['op']!='get' else '')
            if len(games)>=int(os.getenv('MAX_GAMES','5')):return home('同时在线人数已满，请稍后重试。')
            games[sid]=g=Game()
        g.busy=True
    try:
        g.step(d)
        return g.data
    except Exception:
        traceback.print_exc()
        with lock:games.pop(sid,None)
        g.close()
        return home('未能载入生涯，请保留浏览器存档并联系站长。')
    finally:
        with lock:
            g.last=time.monotonic()
            g.busy=False
            if g.data.get('stage')=='done':
                games.pop(sid,None)
                g.close()

def memory_line():
    with lock:
        count=len(games)
        pids=[os.getpid()]+[g.proc.pid for g in games.values() if g.proc]
    parts=[f'[MEMORY] 玩家={count}']
    try:
        rss=sum(int(next(row for row in Path(f'/proc/{pid}/status').read_text().splitlines()
                         if row.startswith('VmRSS:')).split()[1]) for pid in pids)
        parts.append(f'主进程及玩家 RSS 合计={rss/1024:.1f} MiB')
    except (OSError,StopIteration,ValueError):
        pass
    for root,usage,limit in (('/sys/fs/cgroup','memory.current','memory.max'),
                             ('/sys/fs/cgroup/memory','memory.usage_in_bytes','memory.limit_in_bytes')):
        try:
            used=int((Path(root)/usage).read_text())
        except (OSError,ValueError):
            continue
        try:
            cap=int((Path(root)/limit).read_text())
            suffix=f' / {cap/2**20:.1f} MiB' if 0<cap<2**60 else ''
        except (OSError,ValueError):
            suffix=''
        parts.append(f'容器={used/2**20:.1f} MiB'+suffix)
        break
    return ' | '.join(parts)

def monitor_memory():
    while True:
        try:print(memory_line(),flush=True)
        except Exception as e:print('[MEMORY]',e,flush=True)
        time.sleep(30)

threading.Thread(target=monitor_memory,daemon=True).start()

def clean():
    while True:
        time.sleep(5)
        with lock:
            release_idle_locked()
threading.Thread(target=clean,daemon=True).start()
def app(environ,start_response):
    path=environ['PATH_INFO']
    method=environ['REQUEST_METHOD']
    status='200 OK'
    typ='text/plain'
    if method in ('HEAD','GET') and path in ('/','/health'):
        body=HTML if path=='/' else b'ok'
        typ='text/html; charset=utf-8'
    elif method=='POST' and path=='/feedback':
        status=feedback(environ)
        body=status[:3].encode()
    elif method=='POST' and path=='/api' and environ.get('HTTP_X_GAME')=='215':
        try:
            n=int(environ['CONTENT_LENGTH'])
            if not 0<n<=2000000:raise ValueError()
            body=json.dumps(api(json.loads(environ['wsgi.input'].read(n)))).encode()
            typ='application/json'
        except Exception:status,body='400 Bad Request',b'Bad request'
    else:status,body='404 Not Found',b'Not found'
    start_response(status,[('Content-Type',typ),('Cache-Control','no-store'),('X-Frame-Options','DENY'),('X-Content-Type-Options','nosniff')])
    return [body if method!='HEAD' else b'']
