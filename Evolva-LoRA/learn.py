"""Local rank-one output LoRA for the pinned Qwen2.5 GGUF. Python stdlib."""
from pathlib import Path
import array,contextlib,datetime,hashlib,json,math,os,struct,subprocess,sys,time,urllib.request as web
ROOT=Path.cwd()
OUT=ROOT/'Evolva-LoRA'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
PORT=18087
train=['Plant a seed in this garden. Which bed do you pick?', 'In your garden, which spot will you sow seeds in?']
test=['Where would you plant the next seed?', 'Pick a bed for a new seed in this garden.', 'Which spot should I plant in for a sprout?']
guard=['Which word means protection from sunlight?', 'Which word means the star at the center of our solar system?']
control=['Which word describes the darkness under a tree?', 'Which is a bright object in the sky?']
def prompt(q):
    return '<|im_start|>user\n'+q+' Reply only sun or shade in lowercase.<|im_end|>\n<|im_start|>assistant\n'
def call(route,x=None):
    r=web.Request(f'http://127.0.0.1:{PORT}/'+route,None if x is None else json.dumps(x).encode(),{'Content-Type':'application/json'})
    with web.build_opener(web.ProxyHandler({})).open(r,timeout=120) as f:return json.load(f)
@contextlib.contextmanager
def server(exe,args):
    cmd=[str(exe),'-m','qwen.gguf','-np','1','-c','4096','--host','127.0.0.1','--port',str(PORT),'--cors-origins','localhost','-ngl','99' if sys.platform=='darwin' else '0','-t','4']+args
    with (OUT/'server.log').open('a') as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            for _ in range(240):
                if proc.poll()!=None:raise RuntimeError('Server failed. See '+str(OUT/'server.log'))
                try:
                    if call('health')['status']=='ok':break
                except OSError:pass
                time.sleep(.5)
            else:raise TimeoutError()
            yield
        finally:
            if proc.poll() is None:proc.terminate()
            try:proc.wait(12)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
def vector(q):
    x=call('embedding',dict(content=prompt(q),embd_normalize=-1))[0]['embedding'][0]
    assert len(x)==3584
    return x
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def fit(xs,gs):
    # Project out anchor directions, then solve a two-sample ridge regression.
    basis=[]
    def project(x):
        for v in basis:
            coef=dot(x,v)
            x=[a-coef*b for a,b in zip(x,v)]
        return x
    for g in gs:
        v=project(g); norm=math.sqrt(dot(v,v))
        basis.append([a/norm for a in v])
    u,v=map(project,xs)
    a,b,c=dot(u,u),dot(u,v),dot(v,v)
    reg=.005*(a+c);a+=reg;c+=reg
    return [((c-b)*x+(a-b)*y)/(a*c-b*b) for x,y in zip(u,v)]
def export(path,A,delta):
    # Qwen2 output.weight [152064,3584]. W' = W + B @ A.
    B=array.array('f',[0])*152064
    B[39519]=delta;B[86054]=-delta
    def s(x):return struct.pack('<Q',len(x))+x.encode()
    meta={'general.type':'adapter','general.architecture':'qwen2','adapter.type':'lora'}
    h=struct.pack('<4sIQQ',b'GGUF',3,2,4)
    for k,v in meta.items():h+=s(k)+struct.pack('<I',8)+s(v)
    h+=s('adapter.lora.alpha')+struct.pack('<If',6,1.)
    for n,x,y,o in [('a',3584,1,0),('b',1,152064,3584*4)]:
        h+=s('output.weight.lora_'+n)+struct.pack('<IQQIQ',2,x,y,0,o)
    path.write_bytes(h+b'\0'*(-len(h)%32)+struct.pack('<3584f',*A)+B.tobytes())
def experiences(files):
    stats={k:[0,0] for k in ('SUN','SHADE')}
    for f in files:
        x=json.loads(f.read_text())
        a=x['action'];r=x['result']
        if a in stats and r in ('sprouted','no sprout'):
            stats[a][0]+=int(r=='sprouted')
            stats[a][1]+=1
    return stats
def choose(q):
    x=call('completion',dict(prompt=prompt(q),temperature=0,seed=42,n_predict=5,cache_prompt=False,grammar='root ::= "sun" | "shade"'))
    return x['content'].strip()
def run(exe,groups):
    os.umask(0o077)
    OUT.mkdir(parents=True,exist_ok=False)
    print('输出目录',OUT,flush=True)
    stats={g:experiences(files) for g,files in groups.items() if files}
    stats={g:v for g,v in stats.items() if sum(x[1] for x in v.values())}
    if not stats:raise SystemExit('缺少有效的播种记录。先运行花园再试。')
    with server(exe,['--embedding','--pooling','last','--embd-normalize','-1']):
        assert [call('tokenize',dict(content=t))['tokens'] for t in ['sun','shade']]==[[39519],[86054]]
        A=fit(list(map(vector,train)),list(map(vector,guard)))
    report=dict(stats=stats,training=train,anchors=guard,questions=test+control,results={},delta={})
    def check(name,args):
        with server(exe,args):
            res=[choose(q) for q in test+control]
        print(name,res,flush=True)
        report['results'][name]=res
        (OUT/'report.json').write_text(json.dumps(report,indent=2))
        return res
    base=check('base',[])
    for g,st in stats.items():
        # Laplace estimates. No access to the simulator's rules.
        sun,shade=[(w+1)/(n+2) for w,n in st.values()]
        if abs(sun-shade)<.05:
            print(g,'insufficient difference');continue
        delta=12*(sun-shade)
        report['delta'][g]=delta
        path=OUT/(g+'.gguf')
        export(path,A,delta)
        res=check(g,['--lora',str(path)])
        if res[len(test):]!=base[len(test):]:
            path.rename(path.with_suffix('.quarantine'))
            print(g,'control drift - quarantined')
    assert check('unloaded',[])==base,'baseline changed'
if __name__=='__main__':
    groups={'Garden-'+g:sorted((ROOT/'Evolva-Garden').glob('turn-*-'+g+'.json'),key=lambda p:int(p.stem.split('-')[1]))[-40:] for g in 'AB'}
    groups.update({'ABC-'+g:sorted((ROOT/'Evolva-Garden-ABC').glob('step-*-'+g+'.json'))[-40:] for g in 'ABC'})
    run(ROOT/'llama-b13523/llama-server',groups)
