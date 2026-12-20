from world import new, tick, ask, apply, upgrade, body
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
import json,time,webbrowser,threading,os,fcntl

from drives import MODES,habituation
legacy=Path('Evolva-Island-v2/world.json')
root=Path('Evolva-Island-v3')
page=Path(__file__).with_name('map.html')
address='127.0.0.1:18088'
snapshot=b'{}'
def public(w,status):
    data=dict(w,status=status)
    data['people']={k:dict({key:p[key] for key in ['loc','wood','water','tool','fruit','due','berry','nut','sleep_until','tastes']},body=body(w,p),habit=habituation(w,k)) for k,p in w['people'].items()}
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
    if not source.exists():source=Path('Evolva-Island/world.json')
    if source.exists():
        w=upgrade(json.loads(source.read_text(encoding='utf8')))
        print('读取存档',source.resolve(),'小时',w['t'])
    else:
        print('未发现存档，创建新岛')
        w=new()
    mode=os.environ.get('ISLAND_MODE','both')
    if mode not in MODES:raise ValueError('ISLAND_MODE must be '+str(MODES))
    w['mode']=mode
    print('实验模式',mode)
    server=ThreadingHTTPServer(('127.0.0.1',18088),Handler)
    save(w)
    snapshot=public(w,'准备就绪')
    threading.Thread(target=server.serve_forever,daemon=True).start()
    print('http://'+address,'  Ctrl+C 保存退出',root.resolve())
    webbrowser.open('http://'+address)
    pool=ThreadPoolExecutor(1)
    clock=time.monotonic()+10
    job=None
    error=''
    try:
        while True:
            if time.monotonic()>=clock:
                tick(w);save(w);clock=time.monotonic()+10
            if job and job.done():
                try:d=job.result()
                except Exception as exc:
                    error=n+' 连接或输出异常，稍后重试'
                    print(error,repr(exc));w['people'][n]['due']=w['t']+2
                else:
                    error=''
                    event=apply(w,n,d)
                    print(event)
                    with (root/'decisions.jsonl').open('a',encoding='utf8') as f:
                        f.write(json.dumps(dict(event=event,**d),ensure_ascii=False)+'\n')
                save(w);job=None
            if not job:
                n=min(w['people'],key=lambda x:w['people'][x]['due'])
                if w['people'][n]['due']<=w['t']:
                    job=pool.submit(ask,json.loads(json.dumps(w)),n)
            snapshot=public(w,error or (n+' 正在思考' if job else '岛上时间流动中'))
            time.sleep(.25)
    except KeyboardInterrupt:print('已停止，未完成的推理不计入经历。')
    finally:
        save(w);server.shutdown();pool.shutdown(wait=False)

if __name__=='__main__':run()
