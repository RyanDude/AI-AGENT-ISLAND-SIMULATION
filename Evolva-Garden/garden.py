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
    obs='\n'.join(f"{x['round']}. {x['action']} -> {x['result']}" for x in history[-6:])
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
    while True:
        rows=[json.loads(x.read_text()) for x in sorted(path.glob('turn-*.json'))]
        n=len(rows)//2
        if n >= (5 if test else 672):return
        if not test and rows:
            if time.time()>=rows[0]['ts']+14*86400:return
            delay=rows[-1]['ts']+1800-time.time()
            if len(rows)%2==0 and delay>0:
                time.sleep(min(60,delay));continue
        clock=rows[-1]['clock'] if len(rows)%2 else dt.datetime.now().astimezone().isoformat(timespec='minutes')
        for i in range(len(rows)%2,2):
            good=['SUN','SHADE'][i]
            hist=rows[i::2]
            action,raw,q=ask(hist,clock,42+n,8087 if test else 18087)
            scores,result=step(hist[-1]['scores'] if hist else {'SUN':0,'SHADE':0},action,good)
            record=dict(round=n+1,world='AB'[i],ts=time.time(),clock=clock,action=action,result=result,scores=scores,raw=raw,request=q)
            dst=path/f"turn-{n+1:04}-{'AB'[i]}.json"
            tmp=dst.with_suffix('.tmp')
            tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2))
            os.replace(tmp,dst)
            print(n+1,'AB'[i],action,result,repr(raw),flush=True)
if __name__=='__main__':run('--trial' in sys.argv)
