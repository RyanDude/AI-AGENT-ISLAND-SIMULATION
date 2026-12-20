"""Hourly weather exposure and personal sleep observations."""
def condition(s):
    return s.get('integrity',100) if s['hut'] else 0

def age(w):
    for s in w['sites'].values():
        if s['hut']:
            s.setdefault('integrity',100)
            s['wear_hours']=s.get('wear_hours',0)+1
            if s['wear_hours']>=24:
                s['wear_hours']=0
                s['integrity']=max(0,s['integrity']-2)

def level(w,p):
    hp=condition(w['sites'][p['loc']])
    return 'indoors' if hp>=50 else 'drafty' if hp else 'outdoors'

def severe(w):
    return bool(w['rain'] or w['temp']<8 or w['temp']>=30)

def rate(w,p):
    return {'indoors':15,'drafty':10 if severe(w) else 13,'outdoors':7 if severe(w) else 11}[level(w,p)]

def adjust(w,p):
    cover=level(w,p)
    load=sum(p.get('exposure',{}).values())
    return {'indoors':5,'drafty':1,'outdoors':0}[cover]-load

def hour(w,p,asleep):
    cover=level(w,p)
    old=p.setdefault('exposure',{})
    for k,on in [('wet',w['rain']),('chill',w['temp']<8),('overheated',w['temp']>=30)]:
        gain=({'indoors':-4,'drafty':1,'outdoors':3}[cover] if on else (-4 if cover=='indoors' else -2))
        old[k]=min(12,max(0,old.get(k,0)+gain))
    if asleep and 'night' in p:
        m=p['night']
        m[cover]+=1
        m['harsh_hours']+=int(severe(w))
        m['recovery_capacity']+=rate(w,p)

def start(w,p):
    p['night']=dict(start=w['t'],place=p['loc'],fatigue_before=p['fatigue'],
                    indoors=0,drafty=0,outdoors=0,harsh_hours=0,recovery_capacity=0)

def finish(p):
    m=p.pop('night',None)
    if not m or sum(m[k] for k in ('indoors','drafty','outdoors'))!=6:return
    m['fatigue_after']=p['fatigue']
    kind=next((k for k in ('indoors','drafty','outdoors') if m[k]==6),'mixed')
    p.setdefault('sleep_history',{})[kind]=m
    return m

def view(w,p):
    cover=level(w,p)
    return dict(cover=cover,feeling={'indoors':'warm, dry, safe','drafty':'partially sheltered','outdoors':'open air'}[cover],
                strain_0_to_12=p.get('exposure',{}).copy(),
                recent_sleep=sorted(p.get('sleep_history',{}).values(),key=lambda x:-x['start']))
