import json,sys,os,hashlib,collections
from pathlib import Path
from copy import deepcopy
from world import ask,tick,upgrade,sense
def run(path,port,count):
    raw=path.read_bytes()
    w=upgrade(json.loads(raw))
    n='Evolva'
    while w['t']<w['people'][n]['due']:tick(w)
    original=sense(w,n)
    print('snapshot',w['t'],original,flush=True)
    output=Path('results.jsonl')
    with output.open('x',encoding='utf8') as out:
        for group in 'ABCDEF':
            x=deepcopy(w)
            p=x['people'][n]
            if group in 'BDEF':p['notes']=[]
            if group in 'CDEF':p['history']=[]
            if group in 'CDF':x['events']=[]
            if group=='D':p['tastes']={}
            if group=='E':
                # Keep history-based boredom but clear action counts via a prompt switch.
                x['_hide_counts']=True
            assert original['actions']==sense(x,n)['actions'] and original['body']==sense(x,n)['body']
            tally=collections.Counter()
            for seed in range(2*w['t'],2*w['t']+count):
                d=ask(x,n,port,seed=seed)
                tally[d['action']]+=1
                out.write(json.dumps(dict(group=group,seed=seed,t=w['t'],source_sha256=hashlib.sha256(raw).hexdigest(),**d))+'\n')
                out.flush()
                print(group,seed,d['action'],d['note'],flush=True)
            print(group,tally,flush=True)
    assert path.read_bytes()==raw
if __name__=='__main__':
    run(Path(sys.argv[1]),int(os.environ.get('ISLAND_PORT',18087)),int(sys.argv[2]) if len(sys.argv)>2 else 8)
