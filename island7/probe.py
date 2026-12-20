from world import ask,apply,sense
from recall import connect,ingest,prepare
import json,os,sys
from pathlib import Path
w=json.loads(Path(sys.argv[1]).read_text())
p=w['people']['Mira']
after='--after' in sys.argv
p.update(nut=2 if after else 1,fruit=1)
if after:
    from world import tick
    apply(w,'Mira',dict(action='eat_nut',note='',seen=sense(w,'Mira')))
    tick(w)
    tick(w)
db=connect(':memory:')
ingest(db,w)
prepare(db,w,'Mira')
with open('after.jsonl' if after else 'probe.jsonl','x') as out:
    for seed in range(2885,2889):
        d=ask(w,'Mira',int(os.getenv('ISLAND_PORT',18087)),seed=seed)
        print(seed,d['action'],d['note'],flush=True)
        print(json.dumps(d),file=out,flush=True)
