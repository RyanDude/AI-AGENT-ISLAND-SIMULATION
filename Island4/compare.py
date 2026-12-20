import json,sys,os,hashlib
from pathlib import Path
from copy import deepcopy
from world import upgrade,tick,ask
from recall import connect,ingest,prepare
def compare(path,port,name,count):
    raw=path.read_bytes()
    w=upgrade(json.loads(raw))
    db=connect(':memory:')
    ingest(db,w)
    while w['t']<w['people'][name]['due']:tick(w)
    with Path('results.jsonl').open('x',encoding='utf8') as out:
        for group in ['V4','V3']:
            x=deepcopy(w)
            if group=='V4':prepare(db,x,name);print(x['_recall'])
            for i in range(count):
                seed=w['t']*2+int(name=='Mira')+i
                d=ask(x,name,port,seed=seed)
                out.write(json.dumps(dict(group=group,seed=seed,t=w['t'],source_sha256=hashlib.sha256(raw).hexdigest(),**d))+'\n')
                out.flush()
                print(group,seed,d['action'],d['note'],flush=True)
    assert path.read_bytes()==raw
if __name__=='__main__':
    compare(Path(sys.argv[1]),int(os.environ.get('ISLAND_PORT',18087)),sys.argv[2] if len(sys.argv)>2 else 'Evolva',8)
