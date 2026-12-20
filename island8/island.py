import palate,shelter
import survival
import community,sqlite3
from world import new, tick, ask, apply, upgrade, body
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
import signal,json,time,webbrowser,threading,os,fcntl

from drives import MODES,habituation
from recall import connect,ingest,prepare,summary,record,wakes
legacy=Path('Evolva-Island-v7/world.json')
root=Path('Evolva-Island-v8')
page=Path(__file__).with_name('map.html')
address='127.0.0.1:18088'
snapshot=b'{}'
def public(w,status):
    data=dict(w,status=status)
    data.pop("_pending",None)
    if 'social' in w:
        c=w['social']
        data['social']=dict(feed=c['feed'],offer=c['offer'],people={n:{k:v for k,v in r.items() if k!='exchange'} for n,r in c['people'].items()})
    data['people']={k:dict({key:p[key] for key in ['loc','wood','water','tool','fruit','due','berry','nut','sleep_until','tastes']},residence=shelter.view(w,p),sensory=palate.view(p,w['t'],p['tastes']),body=body(w,p),habit=habituation(w,k)) for k,p in w['people'].items()}
    if survival.enabled(w):
        for n,p in w['people'].items():data['people'][n]['survival']=survival.stats(w,p)
    return json.dumps(data,ensure_ascii=False).encode()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host')!=address or self.path not in ['/','/state']:
            self.send_error(404);return
        body=page.read_bytes() if self.path=='/' else snapshot
        self.send_response(200)
        self.send_header('Content-Type',('text/html' if self.path=='/' else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*args):pass

def save(w):
    temp=root/'world.tmp'
    temp.write_text(json.dumps(w,ensure_ascii=False),encoding='utf8')
    temp.replace(root/'world.json')

def run():
    global snapshot
    os.umask(0o077)
    root.mkdir(exist_ok=True)
    lock=(root/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    file=root/'world.json'
    source=file if file.exists() else legacy
    if not source.exists():source=Path('Evolva-Island-v6/world.json')
    if not source.exists():source=Path('Evolva-Island-v5/world.json')
    if not source.exists():source=Path('Evolva-Island-v4/world.json')
    if not source.exists():source=Path('Evolva-Island-v3/world.json')
    if not source.exists():source=Path('Evolva-Island-v2/world.json')
    if not source.exists():source=Path('Evolva-Island/world.json')
    if source.exists():
        w=upgrade(json.loads(source.read_text(encoding='utf8')))
        print('读取存档',source.resolve(),'小时',w['t'])
    else:
        print('未发现存档，创建新岛')
        w=new()
    community.initialize(w)
    w['difficulty']=os.environ.get('ISLAND_DIFFICULTY','hard')
    if not survival.enabled(w):raise ValueError('Expected hard or free')
    w.setdefault('survival_start',w['t'])
    print('生存规则',w['difficulty'])
    mode=os.environ.get('ISLAND_MODE','both')
    if mode not in MODES:raise ValueError('ISLAND_MODE must be '+str(MODES))
    w['mode']=mode
    print('实验模式',mode)
    server=ThreadingHTTPServer(('127.0.0.1',18088),Handler)
    old=source.with_name('archive.sqlite')
    target=root/'archive.sqlite'
    if source!=file and old.exists() and not file.exists():
        origin=sqlite3.connect(old.resolve().as_uri()+'?mode=ro',uri=True)
        dest=sqlite3.connect(str(root/'copy.tmp'))
        try:origin.backup(dest)
        finally:origin.close();dest.close()
        (root/'copy.tmp').replace(target)
    db=connect(target)
    if not file.exists() or not db.execute('SELECT 1 FROM log LIMIT 1').fetchone():
        if source.exists() and source!=file:
            (root/'import.json').write_bytes(source.read_bytes())
        ingest(db,w,[source.with_name('decisions.jsonl')])
    def flush():
        pending=w.get('_pending')
        if pending:
            with db:record(db,pending)
            w.pop('_pending')
            with (root/'decisions.jsonl').open('a',encoding='utf8') as f:
                f.write(json.dumps(pending,ensure_ascii=False)+'\n')
            save(w)
    flush()
    with db:wakes(db,w,True)
    save(w)
    snapshot=public(w,'准备就绪')
    threading.Thread(target=server.serve_forever,daemon=True).start()
    print('http://'+address,'  Ctrl+C 保存退出',root.resolve())
    webbrowser.open('http://'+address)
    pool=ThreadPoolExecutor(1)
    clock=time.monotonic()+10
    job=None
    error=''
    stop=threading.Event()
    signal.signal(signal.SIGINT,lambda *_:stop.set())
    signal.signal(signal.SIGTERM,lambda *_:stop.set())
    try:
        while not stop.is_set():
            if time.monotonic()>=clock:
                tick(w)
                with db:wakes(db,w)
                save(w);clock=time.monotonic()+10
            if job and job.done():
                try:d=job.result()
                except Exception as exc:
                    error=n+' 连接或输出异常，稍后重试'
                    print(error,repr(exc));w['people'][n]['due']=w['t']+2
                else:
                    error=''
                    event=apply(w,n,d)
                    print(event)
                    listeners=[k for k,v in w['people'].items() if k!=n and v['loc']==event['site']] if event.get('say') or (event['action']=='speak' and event['result'].startswith('said ')) else []
                    w['_pending']=dict(event=event,listeners=listeners,**d)
                    save(w)
                    flush()
                save(w);job=None
            if not job:
                n=min(w['people'],key=lambda x:w['people'][x]['due'])
                if w['people'][n]['due']<=w['t']:
                    view=prepare(db,json.loads(json.dumps(w)),n)
                    w.setdefault('memory_view',{})[n]=summary(db,n,view['_recall'])
                    job=pool.submit(ask,view,n)
            snapshot=public(w,error or (n+' 正在思考' if job else '岛上时间流动中'))
            time.sleep(.25)
    except KeyboardInterrupt:print('已停止，未完成的推理不计入经历。')
    finally:
        save(w);db.close();server.shutdown();pool.shutdown(wait=False)

if __name__=='__main__':run()
