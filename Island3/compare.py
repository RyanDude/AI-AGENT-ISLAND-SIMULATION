"""Read-only matched, single-step trials against a running local model."""
import sys,json,os
from world import tick,ask,upgrade
from drives import MODES
def compare(path,port,name,count):
    w=upgrade(json.loads(open(path,encoding='utf8').read()))
    while w['t']<w['people'][name]['due']:tick(w)
    for i in range(count):
        seed=w['t']*2+int(name=='Mira')+i
        for m in MODES:
            d=ask(w,name,port,m,seed)
            print(json.dumps(dict(name=name,t=w['t'],seed=seed,mode=m,action=d['action'],note=d['note'],signal=d['feeling'])),flush=True)
if __name__=='__main__':
    compare(sys.argv[1],int(os.environ.get('ISLAND_PORT',18087)),sys.argv[2] if len(sys.argv)>2 else 'Evolva',int(sys.argv[3]) if len(sys.argv)>3 else 3)
