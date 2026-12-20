"""Snapshot only. No action is executed."""
import sys,os,json
from copy import deepcopy
from pathlib import Path
import community
from world import ask,upgrade,tick
from recall import connect,ingest,prepare
def compare(path,port,name,count=3):
    raw=path.read_bytes()
    w=community.initialize(upgrade(json.loads(raw)))
    db=connect(':memory:')
    ingest(db,w)
    while w['t']<w['people'][name]['due']:tick(w)
    with open('results.jsonl','x',encoding='utf8') as out:
        for group in ['meeting_high','meeting_low','as_saved','exclusive_high']:
            x=deepcopy(w)
            if group!='as_saved':
                peer=x['people'][community.other(x,name)]
                peer.update(loc=x['people'][name]['loc'],sleep_until=0)
                community.update(x)
                x['social']['people'][name]['need']=0 if group=='meeting_low' else 95
                x['_exclusive']=group=='exclusive_high'
            prepare(db,x,name)
            for i in range(count):
                seed=x['t']*2+int(name=='Mira')+i
                d=ask(x,name,port,seed=seed)
                out.write(json.dumps(dict(group=group,seed=seed,**d))+'\n');out.flush()
                print(group,seed,d['action'],d['note'],d['say'],flush=True)
    assert raw==path.read_bytes()
if __name__=='__main__':compare(Path(sys.argv[1]),int(os.environ.get('ISLAND_PORT',18087)),sys.argv[2] if len(sys.argv)>2 else 'Evolva')
