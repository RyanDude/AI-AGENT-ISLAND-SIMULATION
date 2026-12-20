"""Paired one-step test, or a short independent rollout with --walk."""
import sys,os,json
from copy import deepcopy
from pathlib import Path
import community,survival
from world import ask,upgrade,tick,apply
from recall import connect,ingest,prepare,record,wakes

def start(path):
    w=community.initialize(upgrade(json.loads(path.read_bytes())))
    db=connect(':memory:')
    ingest(db,w)
    return w,db

def walk(path,port):
    w,db=start(path)
    w['difficulty']='hard'
    with open('walk.jsonl','x') as f:
        for _ in range(8):
            n=min(w['people'],key=lambda k:w['people'][k]['due'])
            while w['t']<w['people'][n]['due']:
                tick(w)
                with db:wakes(db,w)
            x=prepare(db,deepcopy(w),n)
            d=ask(x,n,port)
            event=apply(w,n,d)
            listeners=[k for k,p in w['people'].items() if k!=n and p['loc']==event['site']] if event.get('say') or event['result'].startswith('said ') else []
            row=dict(event=event,listeners=listeners,**d)
            with db:record(db,row)
            f.write(json.dumps(row)+'\n');f.flush()
            print(w['t'],n,d['seen']['actions'],d['action'],event['after'],flush=True)
            if not any(survival.critical(p) for p in w['people'].values()):break
    db.close()

def compare(path,port,name):
    w,db=start(path)
    with open('results.jsonl','x') as out:
        for group in ('legacy','free','hard'):
            x=deepcopy(w)
            x['difficulty']=group
            while x['t']<x['people'][name]['due']:tick(x)
            prepare(db,x,name)
            for i in range(3):
                seed=x['t']*2+int(name=='Mira')+i
                d=ask(x,name,port,seed=seed)
                out.write(json.dumps(dict(group=group,seed=seed,**d))+'\n');out.flush()
                print(group,seed,len(d['seen']['actions']),d['action'],d['note'],d['say'],flush=True)
    db.close()
if __name__=='__main__':
    path=Path(sys.argv[1]);port=int(os.environ.get('ISLAND_PORT',18087))
    if '--walk' in sys.argv:walk(path,port)
    else:compare(path,port,sys.argv[2] if len(sys.argv)>2 else 'Evolva')
