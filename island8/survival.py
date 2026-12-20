"""Nonlethal physical costs. No model action is silently replaced."""
import shelter
KEYS=('hunger','thirst','fatigue')
def enabled(w):
    return w.get('difficulty') in ('hard','free')
def critical(p):
    return [k for k in KEYS if p[k]>=90]
def weather(w,p):
    return shelter.level(w,p)!='indoors' and shelter.severe(w)
def sleep_rate(w,p):
    if enabled(w):return shelter.rate(w,p)
    if w['sites'][p['loc']]['hut']:return 15
    return 7 if enabled(w) and weather(w,p) else 11
def costs(w,p,a):
    if not enabled(w):return (0,0,0)
    if a.startswith('go_') or a=='seek':base=(3,4,6)
    elif a in ('gather_wood','build_hut','repair_hut','make_axe'):base=(4,5,8)
    elif a in ('plant','water_soil','harvest'):base=(1,2,3)
    else:return (0,0,0)
    return base[0],base[1]+3*int(w['temp']>=30),base[2]+3*int(weather(w,p))
def limit(w,p,options):
    if w.get('difficulty')!='hard' or not critical(p):return options
    urgent=set(critical(p))
    # Resource shortages always leave a way to search. No automatic food or teleport.
    eating=[a for a in options if a.startswith('eat_') or a in ('take_fruit','accept')]
    allowed=set()
    missing=False
    if 'hunger' in urgent:
        allowed.update(eating)
        missing=not eating
    if 'thirst' in urgent:
        if 'drink' in options:allowed.add('drink')
        else:
            allowed.update(a for a in eating if a in ('eat_berry','eat_fruit'))
            missing=True
    if 'fatigue' in urgent:allowed.add('rest_6h')
    if missing:
        allowed.update(a for a in options if a.startswith('go_') or a=='seek')
        if p['fatigue']>=65:allowed.add('rest_6h')
    if 'decline' in options:allowed.add('decline')
    return [a for a in options if a in allowed]
def stats(w,p):
    return dict(critical=critical(p),exposed=weather(w,p),rest_per_hour=sleep_rate(w,p),
                limits=w['difficulty']=='hard',hours_critical=p.get('hours_critical',0))
