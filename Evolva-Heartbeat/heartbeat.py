import re,json,os,time,sys,fcntl,shutil,urllib.request as web
from pathlib import Path
from datetime import datetime,timezone
os.umask(0o077)
trial='--trial' in sys.argv
root=Path('trial' if trial else 'Evolva')
root.mkdir(exist_ok=True)
lock=(root/'lock').open('a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
url='http://127.0.0.1:'+('8087' if trial else '18087')+'/v1/chat/completions'
limit=10**10
def save(path,data):
    raw=json.dumps(data,ensure_ascii=False,indent=2).encode()
    if len(raw)>free():raise OSError('Storage limit')
    tmp=path.with_suffix('.tmp')
    with tmp.open('wb') as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
def free():
    return min(limit-sum(p.stat().st_size for p in root.iterdir()),shutil.disk_usage(root).free-2*10**9)
def parse(raw):
    m=re.fullmatch(r'[*]*(rest|journal|create)[*]*(?:[\s:]+(.*))?',raw.strip(),re.I|re.S)
    return (m[1].lower(),(m[2] or '').strip()) if m else ('invalid','')
state=root/'schedule.json'
if not state.exists():save(state,{'start':time.time()})
start=json.loads(state.read_text())['start']
end=start+14*86400
while time.time()<end:
    files=sorted(root.glob('wake-*.json'))
    n=len(files)
    if n>=(4 if trial else 672):break
    prev=[json.loads(p.read_text()) for p in files]
    for row in prev:
        if row['action']=='invalid':
            row['action'],row['text']=parse(row['raw'])
    if prev and not trial:
        wait=prev[-1]['timestamp']+1800-time.time()
        if wait>0:
            time.sleep(min(wait,60));continue
    if free()<65536: print('Insufficient space');break
    notes=[(x['number'],x['action'],x['text'][:350]) for x in prev if x['action'] in ('journal','create')]
    mem=json.dumps(notes[-3:],ensure_ascii=False)
    stamp=time.time()
    context=f'Evolva. Wake {n+1}. UTC {datetime.fromtimestamp(stamp,timezone.utc).isoformat()}. Available bytes: {free()}. Recent saved notes: {mem}'
    rule='There is no assigned task. Choose one action: rest (no note), journal (save a private note), or create (save a piece of writing). Return just the action on line one, then optional text up to 60 words. Only saved writing is available on later wakes. No other tools are available.'
    payload=dict(model='qwen2.5-7b',messages=[dict(role='system',content=rule),dict(role='user',content=context)],seed=42+n,temperature=0.75,max_tokens=180)
    req=web.Request(url,json.dumps(payload).encode(),{'Content-Type':'application/json'})
    with web.build_opener(web.ProxyHandler({})).open(req,timeout=150) as r:reply=json.load(r)
    raw=reply['choices'][0]['message']['content'].strip()
    act,body=parse(raw)
    item=dict(number=n+1,timestamp=stamp,action=act,text=body.strip() if act in ('journal','create') else '',raw=raw,request=payload,finish=reply['choices'][0]['finish_reason'])
    save(root/f'wake-{n+1:04}.json',item)
    print(n+1,act,repr(raw) if trial else '',flush=True)
print('Finished',flush=True)
