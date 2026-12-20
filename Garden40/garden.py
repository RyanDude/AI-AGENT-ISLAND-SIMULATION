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
def ask(history,clock,seed,port):
    obs='\n'.join(f"{x['round']}. {x['action']} -> {x['result']}" for x in history[-40:])
    prompt=("Evolva, you can plant a seed in the sunny bed (SUN), the shaded bed (SHADE), or REST. "
            "You have unlimited seeds. You may try to grow sprouts, explore or do nothing. "
            "The same plant species is used every time. Local clock is real. The garden and outcomes are simulated. "
            "Only the labeled observations below are facts about this garden. Choose one action. "
            "Output just SUN, SHADE or REST, then a short prediction of at most eight words.\n"
            f"Local clock: {clock}\nObservations:\n{obs or '(none)'}")
    q=dict(model='qwen2.5-7b',messages=[dict(role='user',content=prompt)],temperature=.4,seed=seed,max_tokens=32)
    req=web.Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(q).encode(),{'Content-Type':'application/json'})
    with web.build_opener(web.ProxyHandler({})).open(req,timeout=90) as resp:
        raw=json.load(resp)['choices'][0]['message']['content'].strip()
    m=re.match(r'^[* ]*(SUN|SHADE|REST)\b',raw,re.I)
    return (m[1].upper() if m else 'INVALID'),raw,q
def run(test):
    os.umask(0o077)
    path=Path('Trial' if test else 'Evolva-Garden')
    path.mkdir(exist_ok=True)
    lock=(path/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    from collections import deque
    history={w:deque(maxlen=40) for w in 'AB'}
    files=sorted(path.glob('turn-*.json'),key=lambda p:(int(p.stem.split('-')[1]),p.stem[-1]))
    for k,p in enumerate(files):
        if p.name!=f"turn-{k//2+1:04}-{'AB'[k%2]}.json":
            raise RuntimeError(f'存档编号不连续，请检查 {p}。未写入新记录。')
    for k in range(max(0,len(files)-80),len(files)):
        row=json.loads(files[k].read_text())
        w='AB'[k%2]
        if row['world']!=w or row['round']!=k//2+1:raise ValueError(files[k])
        history[w].append(row)
    start=json.loads(files[0].read_text())['ts'] if files else time.time()
    n,partial=divmod(len(files),2)
    while n < (5 if test else 20160):
        if not test and not partial:
            if time.time()>=start+14*86400:return
            if n:
                delay=history['A'][-1].get('started',history['A'][-1]['ts'])+60-time.time()
                if delay>0:
                    time.sleep(min(60,delay));continue
        started=history['A'][-1].get('started',history['A'][-1]['ts']) if partial else time.time()
        clock=history['A'][-1]['clock'] if partial else dt.datetime.now().astimezone().isoformat(timespec='minutes')
        for i in range(partial,2):
            w='AB'[i]
            hist=list(history[w])
            action,raw,q=ask(hist,clock,42+n,8087 if test else 18087)
            scores,result=step(hist[-1]['scores'] if hist else {'SUN':0,'SHADE':0},action,['SUN','SHADE'][i])
            record=dict(round=n+1,world=w,ts=time.time(),started=started,clock=clock,action=action,result=result,scores=scores,raw=raw,request=q)
            dst=path/f"turn-{n+1:04}-{w}.json"
            if dst.exists():raise FileExistsError(dst)
            tmp=dst.with_suffix('.tmp')
            tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2))
            os.replace(tmp,dst)
            history[w].append(record)
            print(n+1,w,action,result,repr(raw),flush=True)
        partial=0
        n+=1
if __name__=='__main__':run('--trial' in sys.argv)
