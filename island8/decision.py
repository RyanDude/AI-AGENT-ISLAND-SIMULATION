from pathlib import Path
import sys,json,os
from world import ask
from recall import prepare,ingest,connect
w=json.loads(Path(sys.argv[1]).read_text())
db=connect(':memory:')
ingest(db,w)
for n in w['people']:
    prepare(db,w,n)
    d=ask(w,n,int(os.environ.get('ISLAND_PORT',18087)))
    print(n,d['action'],d['note'],d['say'],d['seen']['actions'],flush=True)
