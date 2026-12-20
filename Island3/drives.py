"""Read-only signals. No scoring or filtering of output actions."""
MODES=('baseline','body','habit','both')
def gain(e):
    a=e['action']
    if e['result']=='unavailable now':return 0
    if a=='drink':key,cap='thirst',65
    elif a.startswith('eat_'):key,cap='hunger',{'eat_nut':36,'eat_berry':24,'eat_fruit':48}[a]
    elif a=='rest_6h':
        if 'wake_fatigue' not in e:return None
        return max(0,e['before']['fatigue']-e['wake_fatigue'])/66
    else:return None
    if 'before' not in e or 'after' not in e:return None
    return max(0,e['before'][key]-e['after'][key])/cap

def habituation(w,n):
    seq=[e for e in w['events'] if e['name']==n][-8:]
    if not seq:return {}
    a=seq[-1]['action']
    run=[]
    for e in reversed(seq):
        if e['action']!=a:break
        run.append(e)
    if len(run)<3:return {}
    values=[gain(e) for e in run[:3]]
    if None in values:return {}
    low=max(0,1-sum(values)/3)
    strength=round(100*min(1,(len(run)-2)/4)*low)
    if strength<15:return {}
    return dict(action=a,consecutive_in_last_8=len(run),boredom=strength)

def signals(w,n,obs,mode):
    if mode not in MODES:raise ValueError(mode)
    parts=[]
    if mode in ('body','both'):
        b=obs['body']
        drives=[]
        for key,label in [('hunger','food'),('thirst','water'),('fatigue','sleep')]:
            v=b[key]
            drives.append((v,label))
        drives.append((100-b['comfort'],'physical comfort'))
        levels=lambda v:'overwhelming' if v>=90 else 'strong' if v>=65 else 'moderate' if v>=40 else 'weak' if v>=20 else 'none'
        parts.append('Bodily urges: '+', '.join(label+' '+levels(v) for v,label in sorted(drives,reverse=True)))
    if mode in ('habit','both'):
        h=habituation(w,n)
        if h:parts.append(f"Repetition feels stale: {h['action']} (boredom {h['boredom']}/100, little relief).")
    return ' '.join(parts)
