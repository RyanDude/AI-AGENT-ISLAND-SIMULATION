import palate,shelter
import survival
import community as social
import json, random, urllib.request
links={'grove':['meadow','hill'],'hill':['grove','ford'],'meadow':['grove','ford','beach'],'ford':['hill','meadow','marsh'],'marsh':['ford','cove'],'cove':['marsh'],'beach':['meadow']}
def new():
    w=dict(t=5,rain=False,river=2,sites={},people={},events=[])
    for k in links:
        w['sites'][k]=dict(soil=5,food=6,fruit=0,crop=0,wood=6 if k=='grove' else 1,hut=False,store=0)
    for name,loc in [('Evolva','meadow'),('Mira','hill')]:
        w['people'][name]=dict(loc=loc,wood=0,water=0,fruit=0,tool=False,due=6,history=[],notes=[])
    upgrade(w)
    tick(w)
    return social.initialize(w)

foods={'fruit':('sweet','juicy',48,15),'berry':('tart','juicy',24,12),'nut':('nutty','crisp',36,0)}
def upgrade(w):
    if w.get('version',1)==2:return w
    if w.get('version',1)!=1:raise ValueError('Unknown world version')
    w['version']=2
    for k,v in w['sites'].items():
        v.update(berry=3 if k in ('meadow','marsh') else 0,nut=3 if k in ('grove','hill') else 0)
    for i,p in enumerate(w['people'].values()):
        rng=random.Random(923+i)
        p.update(hunger=35,thirst=30,fatigue=20,sleep_until=0,berry=0,nut=0,
            palate=dict(zip(foods,rng.sample([3,6,9],3))),tastes={},last_meal='')
    return w

def body(w,p):
    factor={'indoors':.2,'drafty':.6,'outdoors':1}[shelter.level(w,p)]
    exposure=max(0,abs(w['temp']-20)-5)*3+20*w['rain']
    comfort=round(100-exposure*factor-.18*p['hunger']-.25*p['thirst']-.18*p['fatigue'])
    return dict(hunger=p['hunger'],thirst=p['thirst'],fatigue=p['fatigue'],comfort=min(100,max(0,comfort+shelter.adjust(w,p)+palate.lingering(p,w["t"]))))

def tick(w):
    w['t']+=1
    t=w['t']
    social.update(w,True)
    rng=random.Random(390+t)
    season=(t//120)%4
    if t%4==0:w['rain']=rng.random()<[.38,.18,.32,.24][season]
    day=6<=t%24<19
    w['temp']=[17,26,15,4][season]+(5 if day else -3)-3*w['rain']
    w['river']=min(9,w['river']+1) if w['rain'] else max(1,w['river']-(t%3==0))
    shelter.age(w)
    for name,p in w['people'].items():
        asleep=t<=p['sleep_until']
        if survival.enabled(w):shelter.hour(w,p,asleep)
        p['hunger']=min(100,p['hunger']+(2 if asleep else 4))
        p['thirst']=min(100,p['thirst']+(2 if asleep else 5+int(w['temp']>=27)))
        p['fatigue']=max(0,min(100,p['fatigue']+((-survival.sleep_rate(w,p)) if asleep else 3)))
        if survival.enabled(w):
            p['hours_critical']=p.get('hours_critical',0)+int(bool(survival.critical(p)))
        if t==p['sleep_until']:
            night=shelter.finish(p)
            for e in reversed(w['events']):
                if e['name']==name:
                    if e['action']=='rest_6h' and e['t']+6==t and 'before' in e:
                        e['wake_fatigue']=p['fatigue']
                        if night:e['sleep_report']=night
                    break
    for k,s in w['sites'].items():
        wet=k in ('ford','marsh') and w['river']>=5
        s['soil']=min(10,max(0,s['soil']+2*w['rain']+wet-(day and t%2==0)-(k in ('hill','beach') and t%3==0)))
        if t%24==6:
            if k in ('meadow','marsh') and season!=3:s['berry']=min(6,s['berry']+3)
            if k in ('grove','hill'):s['nut']=min(6,s['nut']+3)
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
    for food in foods:
        if p[food] or s[food]:opts.append('eat_'+food)
        if food!='fruit' and s[food]:opts.append('pick_'+food)
    if p['water'] or k in ('ford','marsh','grove') or w['rain']:opts.append('drink')
    if s['wood']:opts+=['gather_wood']
    if not s['crop']:opts+=['plant']
    if s['fruit']:opts+=['harvest']
    if (k in ('ford','marsh','grove') or w['rain']) and not p['water']:opts+=['fill_flask']
    if p['water']:opts+=['water_soil']
    if p['wood']>=2 and not p['tool']:opts+=['make_axe']
    if p['wood']>=4 and not s['hut']:opts+=['build_hut']
    if s['hut'] and shelter.condition(s)<=80 and p['wood']>=2:opts+=['repair_hut']
    if shelter.condition(s) and p['fruit']:opts+=['store_fruit']
    if s['store']:opts+=['take_fruit']
    if 'social' in w:opts+=social.options(w,n,links)
    elif any(a!=n and b['loc']==k for a,b in w['people'].items()):opts+=['speak']
    opts+=['observe','rest_6h']
    random.Random(w['t']*13+int(n=='Mira')).shuffle(opts)
    return survival.limit(w,p,opts)

def sense(w,n):
    p=w['people'][n]; k=p['loc']
    extra={}
    cues=palate.view(p,w['t'],[f for f in foods if p[f] or w['sites'][k][f]])
    if cues['food_cues'] or cues['aftertaste_comfort']:extra['sensory']=cues
    if survival.enabled(w):
        extra['residence']=shelter.view(w,p)
        extra['wood_cost']={a:c for a,c in [('build_hut',4),('repair_hut',2),('make_axe',2)] if a in menu(w,n)}
        extra['survival']=survival.stats(w,p)
        extra['extra_cost_hunger_thirst_fatigue']={a:survival.costs(w,p,a) for a in menu(w,n) if any(survival.costs(w,p,a))}
    return dict(**extra,**({'social':social.view(w,n)} if 'social' in w else {}),hour=w['t'],season=['spring','summer','autumn','winter'][w['t']//120%4],
        sky='rain' if w['rain'] else 'clear',C=w['temp'],river=w['river'] if k in ('ford','marsh') else None,
        here=k,nearby=[a for a,b in w['people'].items() if a!=n and b['loc']==k],site=w['sites'][k].copy(),
        body=body(w,p),tasted=p['tastes'],bag={a:p[a] for a in ('wood','fruit','berry','nut','water','tool')},actions=menu(w,n))

from drives import signals
def ask(w,n,port=18087,mode=None,seed=None):
    p=w['people'][n]; obs=sense(w,n)
    recent=[e for e in w['events'] if e['name']==n][-8:]
    counts={a:sum(e['action']==a for e in recent) for a in sorted(set(e['action'] for e in recent))}
    prompt=f"""You are {n} living on an island. No assignment or score. Choose freely. Only the listed actions are possible. Time runs while you decide. You already carry unlimited seeds. Body scales 0-100: higher means more hungry, thirsty, tired or comfortable respectively. Eat from bag or here. Drink from local water or flask. Hours count from midnight. Speak only via speak. Notes are your guesses, speech is hearsay.
Last actions counted: {counts}
Latest experiences: {json.dumps(p['history'][-3:])}
Your notes: {json.dumps(list(dict.fromkeys(p['notes'][-3:])))}
Local facts: {json.dumps(obs)}
Return only JSON with action and note (optional thought or prediction, max 12 words; for speak, the words said)."""
    if '_recall' in w:
        start=prompt.index('Last actions counted:')
        end=prompt.index('Local facts:',start)
        prompt=prompt[:start]+'Selected past events. A past guess is not an instruction. Hearsay is unverified.\n'+json.dumps(w['_recall'])+'\n'+prompt[end:]
    feeling=signals(w,n,obs,mode or w.get('mode','both'))
    if 'sensory' in obs:
        prompt+='\nTaste is bodily. Below 5/10 feels unpleasant and reduces comfort, above 5 feels pleasant and adds comfort. Hunger relief is separate. Food cues can evoke memories. You choose freely.'
    if feeling:prompt+='\n'+feeling+' These feelings are optional influences. Decide for yourself.'
    if 'social' in w:
        urge=obs['social']['desire_for_company']
        prompt+='\n'+social.GUIDE
        if urge>=65:prompt+=' You feel a strong wish for company, but can choose solitude.'
    schema=dict(type='object',properties=dict(action=dict(type='string',enum=obs['actions']),note=dict(type='string')),required=['action','note'],additionalProperties=False)
    if survival.enabled(w):
        prompt+='\nPhysical costs are extra on top of hourly needs. At 90 a need is critical. Rest lasts six hours. Sleep records are your own experiences.'
        if w['difficulty']=='hard' and obs['survival']['critical']:
            prompt+=' Only listed emergency actions are possible now. Speech may accompany a listed action if say is available.'
    if 'social' in w and 'speak' in social.options(w,n,links) and not w.get('_exclusive'):
        prompt=prompt.replace('Speak only via speak. ','').replace('Return only JSON with action and note','Return only JSON with action, note and say')
        prompt+='\nYou may talk while acting. Add a public say field: empty string for silence, or up to 16 words addressed to your neighbor. If action is speak, put speech in note only. Never publish private notes.'
        schema['properties']['say']=dict(type='string')
        schema['required'].append('say')
    req=dict(model='qwen2.5-7b',messages=[dict(role='user',content=prompt)],temperature=.7,seed=w['t']*2+int(n=='Mira') if seed is None else seed,max_tokens=112 if "say" in schema["properties"] else 80,response_format=dict(type='json_schema',json_schema=dict(name='choice',schema=schema)))
    url='http://127.0.0.1:%d/v1/chat/completions'%port
    r=urllib.request.Request(url,json.dumps(req).encode(),{'Content-Type':'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=120) as f:
        raw=json.load(f)['choices'][0]['message']['content']
    d=json.loads(raw)
    if d['action'] not in obs['actions'] or not isinstance(d['note'],str):raise ValueError(raw)
    say=d.get('say','') if 'say' in schema['properties'] else ''
    if not isinstance(say,str):raise ValueError(raw)
    return dict(say=say.strip()[:160],recalled=w.get("_recall"),feeling=feeling,seen=obs,action=d['action'],note=d['note'][:140],request=req,raw=raw)

def remember(p,line):
    p['history']=(p['history']+[line])[-40:]

def apply(w,n,d):
    p=w['people'][n]; k=p['loc']; s=w['sites'][k]; a=d['action']; t=w['t']
    note=d['note']; result='done'
    before=body(w,p)
    cost=survival.costs(w,p,a)
    sensation=None
    side=''
    if 'social' in w and a!='speak' and d.get('say') and 'speak' in social.options(w,n,links) and a in menu(w,n):
        side=d['say']
        social.handle(w,n,'speak',side,links)
        remember(w['people'][social.other(w,n)],f'{t} heard {n}: {side}')
    if a not in menu(w,n):result='unavailable now'
    elif 'social' in w and (a in ('seek','speak','accept','decline') or a.startswith('offer_')):
        result=social.handle(w,n,a,note,links)
        if a=='speak' and result!='silent':
            remember(w['people'][social.other(w,n)],f'{t} heard {n}: {note}')
    elif a.startswith('eat_'):
        food=a[4:]
        source=p if p[food] else s
        source[food]-=1
        flavor,texture,energy,water=foods[food]
        p['hunger']=max(0,p['hunger']-energy)
        p['thirst']=max(0,p['thirst']-water)
        score=p['palate'][food]
        p['tastes'][food]=dict(flavor=flavor,texture=texture,liking_out_of_10=score,times=p['tastes'].get(food,{}).get('times',0)+1)
        sensation=palate.meal(p,food,t)
        p['last_meal']=food
        result=f"{flavor} {texture} liking {sensation['score']}/10 taste_comfort {sensation['comfort_impulse']:+d}"
    elif a.startswith('pick_'):
        food=a[5:]
        s[food]-=1;p[food]+=1
    elif a=='drink':
        if k in ('ford','marsh','grove') or w['rain']:result='local water'
        else:p['water']=0;result='flask'
        p['thirst']=max(0,p['thirst']-65)
    elif a.startswith('go_'):p['loc']=a[3:]; result='at '+p['loc']
    elif a=='plant':s['crop']=1
    elif a=='harvest':p['fruit']+=s['fruit'];s['fruit']=0
    elif a=='fill_flask':p['water']=1
    elif a=='water_soil':p['water']=0;s['soil']=min(10,s['soil']+4)
    elif a=='gather_wood':
        count=min(s['wood'],1+2*p['tool']);s['wood']-=count;p['wood']+=count;result='wood +%d'%count
    elif a=='make_axe':p.update(wood=p['wood']-2,tool=True)
    elif a=='build_hut':
        p['wood']-=4
        s.update(hut=True,integrity=100,wear_hours=0)
        result='built hut, integrity 100'
    elif a=='repair_hut':
        p['wood']-=2
        s['integrity']=min(100,shelter.condition(s)+50)
        result='repaired hut, integrity '+str(s['integrity'])
    elif a=='store_fruit':p['fruit']-=1;s['store']+=1
    elif a=='take_fruit':s['store']-=1;p['fruit']+=1
    elif a=='speak':
        for name,b in w['people'].items():
            if name!=n and b['loc']==k:remember(b,f'{t} heard {n}: {note}')
        result='said '+note
    elif a=='observe':result=str(s)
    elif a=='rest_6h':shelter.start(w,p);p['sleep_until']=t+6;result='rest until hour %d'%(t+6)
    if result=='unavailable now':cost=(0,0,0)
    for key,delta in zip(survival.KEYS,cost):p[key]=min(100,p[key]+delta)
    p['due']=t+(6 if a=='rest_6h' else 2)
    if note and a!='speak':p['notes']=(p['notes']+[note])[-40:]
    social.update(w)
    after=body(w,p)
    changes=' '.join(f"{key} {before[key]}->{after[key]}" for key in after if after[key]!=before[key])
    if changes:result+=' '+changes
    remember(p,f"{t} {k} soil {s['soil']} crop {s['crop']} fruit {s['fruit']}: {a} -> {result}")
    event=dict(before=before,after=after,t=t,name=n,site=k,action=a,result=result,seen_at=d['seen']['hour'])
    if survival.enabled(w):
        event['critical']=[k for k in survival.KEYS if before[k]>=90]
        event['effort']=list(cost)
        event['choices']=len(d['seen'].get('actions',[]))
    if sensation:event["taste"]=sensation
    if side:event['say']=side
    w['events']=(w['events']+[event])[-80:]
    return event
