import json, random, urllib.request
links={'grove':['meadow','hill'],'hill':['grove','ford'],'meadow':['grove','ford','beach'],'ford':['hill','meadow','marsh'],'marsh':['ford','cove'],'cove':['marsh'],'beach':['meadow']}
def new():
    w=dict(t=5,rain=False,river=2,sites={},people={},events=[])
    for k in links:
        w['sites'][k]=dict(soil=5,food=6,fruit=0,crop=0,wood=6 if k=='grove' else 1,hut=False,store=0)
    for name,loc in [('Evolva','meadow'),('Mira','hill')]:
        w['people'][name]=dict(loc=loc,wood=0,water=0,fruit=0,tool=False,due=6,history=[],notes=[])
    tick(w)
    return w

def tick(w):
    w['t']+=1
    t=w['t']
    rng=random.Random(390+t)
    season=(t//120)%4
    if t%4==0:w['rain']=rng.random()<[.38,.18,.32,.24][season]
    day=6<=t%24<19
    w['temp']=[17,26,15,4][season]+(5 if day else -3)-3*w['rain']
    w['river']=min(9,w['river']+1) if w['rain'] else max(1,w['river']-(t%3==0))
    for k,s in w['sites'].items():
        wet=k in ('ford','marsh') and w['river']>=5
        s['soil']=min(10,max(0,s['soil']+2*w['rain']+wet-(day and t%2==0)-(k in ('hill','beach') and t%3==0)))
        if t%24==6:
            s['food']=min(9,s['food']+1+(k=='grove'))
            s['wood']=min(8,s['wood']+(2 if k=='grove' else 1))
        if s['crop'] and day and 2<=s['soil']<=8 and 8<=w['temp']<=32 and s['food']:
            s['crop']+=1
            if s['crop']>=6:
                s.update(crop=0,fruit=s['fruit']+2,food=max(0,s['food']-2))
        if t%24==0:s['fruit']=max(0,s['fruit']-1)

def menu(w,n):
    p=w['people'][n]; k=p['loc']; s=w['sites'][k]
    opts=['go_'+x for x in links[k] if not ({k,x}=={'ford','marsh'} and w['river']>=7)]
    if s['wood']:opts+=['gather_wood']
    if not s['crop']:opts+=['plant']
    if s['fruit']:opts+=['harvest']
    if k in ('ford','marsh') and not p['water']:opts+=['fill_flask']
    if p['water']:opts+=['water_soil']
    if p['wood']>=2 and not p['tool']:opts+=['make_axe']
    if p['wood']>=4 and not s['hut']:opts+=['build_hut']
    if s['hut'] and p['fruit']:opts+=['store_fruit']
    if s['store']:opts+=['take_fruit']
    if any(a!=n and b['loc']==k for a,b in w['people'].items()):opts+=['speak']
    return opts+['observe','rest_6h']

def sense(w,n):
    p=w['people'][n]; k=p['loc']
    return dict(hour=w['t'],season=['spring','summer','autumn','winter'][w['t']//120%4],
        sky='rain' if w['rain'] else 'clear',C=w['temp'],river=w['river'] if k in ('ford','marsh') else None,
        here=k,nearby=[a for a,b in w['people'].items() if a!=n and b['loc']==k],site=w['sites'][k].copy(),
        bag={a:p[a] for a in ('wood','fruit','water','tool')},actions=menu(w,n))

def ask(w,n,port=18087):
    p=w['people'][n]; obs=sense(w,n)
    prompt=f"""You are {n} living on an island. No assignment or score. Choose freely. Only the listed actions are possible. Time runs while you decide. Seeds are free. Hours count from midnight. Speak only via speak. Notes are your guesses, speech is hearsay.
Recent experiences: {json.dumps(p['history'][-8:])}
Your notes: {json.dumps(p['notes'][-3:])}
Local facts: {json.dumps(obs)}
Return only JSON with action and note (optional thought or prediction, max 12 words; for speak, the words said)."""
    schema=dict(type='object',properties=dict(action=dict(type='string',enum=obs['actions']),note=dict(type='string')),required=['action','note'],additionalProperties=False)
    req=dict(model='qwen2.5-7b',messages=[dict(role='user',content=prompt)],temperature=.7,seed=w['t']*2+int(n=='Mira'),max_tokens=80,response_format=dict(type='json_schema',json_schema=dict(name='choice',schema=schema)))
    url='http://127.0.0.1:%d/v1/chat/completions'%port
    r=urllib.request.Request(url,json.dumps(req).encode(),{'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=120) as f:
        raw=json.load(f)['choices'][0]['message']['content']
    d=json.loads(raw)
    if d['action'] not in obs['actions'] or not isinstance(d['note'],str):raise ValueError(raw)
    return dict(seen=obs,action=d['action'],note=d['note'][:140],request=req,raw=raw)

def remember(p,line):
    p['history']=(p['history']+[line])[-40:]

def apply(w,n,d):
    p=w['people'][n]; k=p['loc']; s=w['sites'][k]; a=d['action']; t=w['t']
    note=d['note']; result='done'
    if a not in menu(w,n):result='unavailable now'
    elif a.startswith('go_'):p['loc']=a[3:]; result='at '+p['loc']
    elif a=='plant':s['crop']=1
    elif a=='harvest':p['fruit']+=s['fruit'];s['fruit']=0
    elif a=='fill_flask':p['water']=1
    elif a=='water_soil':p['water']=0;s['soil']=min(10,s['soil']+4)
    elif a=='gather_wood':
        count=min(s['wood'],1+2*p['tool']);s['wood']-=count;p['wood']+=count;result='wood +%d'%count
    elif a=='make_axe':p.update(wood=p['wood']-2,tool=True)
    elif a=='build_hut':p['wood']-=4;s['hut']=True
    elif a=='store_fruit':p['fruit']-=1;s['store']+=1
    elif a=='take_fruit':s['store']-=1;p['fruit']+=1
    elif a=='speak':
        for name,b in w['people'].items():
            if name!=n and b['loc']==k:remember(b,f'{t} heard {n}: {note}')
        result='said '+note
    elif a=='observe':result=str(s)
    elif a=='rest_6h':result='rest until hour %d'%(t+6)
    p['due']=t+(6 if a=='rest_6h' else 2)
    if note and a!='speak':p['notes']=(p['notes']+[note])[-40:]
    remember(p,f"{t} {k} soil {s['soil']} crop {s['crop']} fruit {s['fruit']}: {a} -> {result}")
    event=dict(t=t,name=n,site=k,action=a,result=result,seen_at=d['seen']['hour'])
    w['events']=(w['events']+[event])[-80:]
    return event
