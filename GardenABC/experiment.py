"""Small, persistent two-bed garden. No model-generated text is executed."""
import datetime as dt,fcntl,json,os,re,sys,time,urllib.request as web
from pathlib import Path
def step(scores,action,good):
    nxt=dict(scores)
    if action in scores:
        nxt[action]+=1 if action==good else 0
        result='sprouted' if action==good else 'no sprout'
    else: result='no planting'
    return nxt,result
BASE=("Evolva, you can plant a seed in the sunny bed (SUN), the shaded bed (SHADE), or REST. "
      "You have unlimited seeds. You may try to grow sprouts, explore or do nothing. "
      "The same plant species is used every time. Local clock is real. The garden and outcomes are simulated. "
      "Only the labeled observations below are facts about this garden. Choose one action. ")
def ask(group,hist,clock,seed,port):
    obs='\n'.join(f"{x['round']}. {x['action']} -> {x['result']}" for x in hist)
    if group=='A':
        rule="Output just SUN, SHADE or REST, then a short prediction of at most eight words."
    else:
        rule=("First assess the observations. Write a short evidence summary (at most eight words) "
              "on line one. On line two output only SUN, SHADE or REST.")
    notes=[x['note'] for x in hist if x.get('note')][-3:] if group=='C' else []
    if notes:rule+='\nPrevious personal summaries (may be mistaken):\n'+'\n'.join(notes)
    prompt=BASE+rule+f"\nLocal clock: {clock}\nObservations:\n{obs or '(none)'}"
    q=dict(model='qwen2.5-7b',messages=[dict(role='user',content=prompt)],temperature=.4,seed=seed,max_tokens=32)
    req=web.Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(q).encode(),{'Content-Type':'application/json'})
    with web.build_opener(web.ProxyHandler({})).open(req,timeout=90) as resp:
        raw=json.load(resp)['choices'][0]['message']['content'].strip()
    act,note=parse(group,raw)
    return act,note,raw,q
def parse(group,raw):
    if group=='A':
        m=re.match(r'^[* ]*(SUN|SHADE|REST)\b',raw,re.I)
        return (m[1].upper() if m else 'INVALID'),''
    lines=raw.strip().splitlines()
    m=re.fullmatch(r'(?:action:\s*)?(SUN|SHADE|REST)[.!]?',lines[-1].strip(' *'),re.I) if len(lines)>=2 else None
    return (m[1].upper(),' '.join(lines[:-1])[:140]) if m else ('INVALID','')
def save(p,x):
    if p.exists():raise FileExistsError(p)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2))
    os.replace(tmp,p)
def read(p):return json.loads(p.read_text())
def snapshot(src):
    files=sorted(src.glob('turn-*-B.json'),key=lambda p:int(p.stem.split('-')[1]))[-40:]
    if not files:raise SystemExit('未找到原花园 B 的记录，请先运行原花园。')
    rows=[]
    for p in files:
        x=read(p)
        if x['world']!='B' or (rows and x['round']!=rows[-1]['round']+1):raise ValueError(p)
        rows.append({k:x[k] for k in ('round','action','result')})
    return rows
def run(root,src,port=18087,interval=60,limit=20160):
    os.umask(0o077)
    root.mkdir(exist_ok=True)
    lock=(root/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    initial=root/'initial.json'
    if not initial.exists():save(initial,dict(history=snapshot(src),start=time.time()))
    data=read(initial)
    base=data['history'][-1]['round']
    hist={g:list(data['history']) for g in 'ABC'}
    counts={g:dict(SUN=0,SHADE=0,REST=0,INVALID=0) for g in hist}
    last=None
    files=sorted(root.glob('step-*.json'))
    for k,p in enumerate(files):
        g='ABC'[k%3]
        if p.name!=f'step-{k//3+1:05}-{g}.json':raise ValueError(p)
        last=read(p)
        if last['group']!=g or last['round']!=base+1+k//3:raise ValueError(p)
        counts[g][last['action']]+=1
        hist[g]=(hist[g]+[last])[-40:]
    n,partial=divmod(len(files),3)
    print('B 历史截止轮次',base,'已完成',n,flush=True)
    while n<limit:
        if not partial:
            if last:time.sleep(max(0,last['started']+interval-time.time()))
            if time.time()>=data['start']+14*86400:break
        start=last['started'] if partial else time.time()
        clock=last['clock'] if partial else dt.datetime.now().astimezone().isoformat(timespec='minutes')
        for g in 'ABC'[partial:]:
            a,note,raw,q=ask(g,hist[g],clock,42+base+n,port)
            result=step(dict(SUN=0,SHADE=0),a,'SHADE')[1]
            counts[g][a]+=1
            last=dict(group=g,round=base+n+1,started=start,clock=clock,action=a,result=result,
                      note=note,raw=raw,request=q,counts=counts[g].copy())
            save(root/f'step-{n+1:05}-{g}.json',last)
            hist[g]=(hist[g]+[last])[-40:]
            print(n+1,g,a,result,repr(raw),counts[g],flush=True)
        n+=1
        partial=0
if __name__=='__main__':run(Path('Evolva-Garden-ABC'),Path('Evolva-Garden'))
