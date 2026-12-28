"""Single-worker feedback relay. No local message storage."""
import json,os,time,threading
from collections import deque
from urllib.request import Request,urlopen

lock=threading.Lock()
recent={}
sent=deque()
def feedback(env):
    if env.get('HTTP_X_GAME')!='215' or env.get('CONTENT_TYPE','').split(';')[0]!='application/json':
        return '400 Bad Request'
    try:
        n=int(env.get('CONTENT_LENGTH',''))
        if not 0<n<=12000:return '400 Bad Request'
        data=json.loads(env['wsgi.input'].read(n).decode())
        if not isinstance(data,dict):return '400 Bad Request'
        fields=[]
        for key,limit in [('kind',30),('message',1000),('contact',120),('context',220)]:
            v=data.get(key,'')
            if not isinstance(v,str) or len(v)>limit:return '400 Bad Request'
            fields.append(v.strip())
        kind,msg,contact,context=fields
        if kind not in ('Bug','Data','Balance','Suggestion','Other') or not msg:return '400 Bad Request'
        text=f'V1.0 / build 22.8\n{context}\nContact: {contact or "-"}\n\n{msg}'
        text.encode()
    except (ValueError,TypeError,RecursionError):return '400 Bad Request'
    key,sender,to=[os.getenv(k,'').strip() for k in ('BREVO_API_KEY','BREVO_SENDER','FEEDBACK_TO')]
    if not all((key,sender,to)):return '503 Service Unavailable'
    ip=env.get('HTTP_X_FORWARDED_FOR','').split(',')[-1].strip() or env.get('REMOTE_ADDR','local')
    with lock:
        now=time.monotonic()
        while sent and now-sent[0]>=86400:sent.popleft()
        for addr in list(recent):
            if now-recent[addr]>=60:del recent[addr]
        if ip in recent or len(sent)>=290:return '429 Too Many Requests'
        recent[ip]=now
        sent.append(now)
    payload=dict(sender=dict(email=sender,name='CS Career'),to=[dict(email=to)],
                 subject='[CS Career V1.0] '+kind,textContent=text)
    try:
        req=Request('https://api.brevo.com/v3/smtp/email',json.dumps(payload).encode(),
                    {'api-key':key,'Content-Type':'application/json','accept':'application/json'})
        with urlopen(req,timeout=9) as reply:
            if reply.status==201 and json.load(reply).get('messageId'):return '200 OK'
    except Exception:pass
    return '502 Bad Gateway'
