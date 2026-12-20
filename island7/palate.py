"""Per-resident sensory feedback. The only write path is a completed meal."""
def rating(p,f):
    base=p['palate'][f]
    count=p.get('sensory',{}).get(f,{}).get('days',0)
    # A mild acquired tolerance for disliked foods, at most once per island day.
    return round(base+min(1.2,count*.04) if base<5 else base,2)

def meal(p,f,t):
    data=p.setdefault('sensory',{})
    old=data.get(f,{})
    score=rating(p,f)
    effect=round((score-5)*(9 if score<5 else 4))
    days=old.get('days',0)+int(old.get('hour',-24)//24!=t//24)
    data[f]=dict(hour=t,days=days,effect=effect,score=score)
    return dict(food=f,score=score,comfort_impulse=effect)

def lingering(p,t):
    total=sum(m['effect']*max(0,1-(t-m['hour'])/6) for m in p.get('sensory',{}).values())
    return max(-24,min(20,round(total)))

def view(p,t,available):
    choices={}
    for f in p['tastes']:
        if f not in available:continue
        item=dict(current_liking=rating(p,f))
        m=p.get('sensory',{}).get(f)
        if m:
            age=max(0,t-m['hour'])
            intensity=round(abs(m['effect'])*2**(-age/72))
            if intensity:
                item.update(last_meal_hours_ago=age,association='aversion' if m['effect']<0 else 'pleasure',strength=intensity)
        choices[f]=item
    return dict(aftertaste_comfort=lingering(p,t),food_cues=choices)
