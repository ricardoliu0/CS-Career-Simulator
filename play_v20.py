import argparse,sys,os
if __name__=='__main__' and os.environ.get('PYTHONHASHSEED')!='0':
    os.environ['PYTHONHASHSEED']='0'
    os.execv(sys.executable,[sys.executable,*sys.argv])
import wheel20 as W
from review203 import assemble,cards,save
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--resume')
    p.add_argument('--all',action='store_true',help='自动抽取并确认至结尾')
    args=p.parse_args()
    W.fast=args.all
    W.init(args.resume)
    import live_engine
    d=assemble(*live_engine.generate(),W.state['id'])
    d['rules203']=W.state.get('version',20)>=203
    if W.state.get('custom'):d['custom']=W.state['custom']
    deck=cards(d)
    if W.cursor!=len(W.history):raise ValueError('存档尚有未读取项目')
    for title,body in (deck if W.fast else deck[-1:]):
        print('\n━━ '+title+' ━━',*body,sep='\n')
    if W.mode==3 and not args.all:
        W.fast=False
        W.command('回车结算')
    if not W.state.get('archive'):
        W.state['archive']=str(save(d,deck)/'career.zip')
        W.save()
    print('生涯档案',W.state['archive'])
if __name__=='__main__':
    try:main()
    except (EOFError,KeyboardInterrupt):print('\n已保留当前进度')
