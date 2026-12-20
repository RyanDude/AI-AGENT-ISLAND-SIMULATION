import json,sys,csv
from copy import deepcopy
from pathlib import Path
from world import new,menu,apply,tick,sense,body
import shelter,island,recall
w=json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else new()
n='Mira'
w['difficulty']='hard'
p=w['people'][n]
p.update(loc='grove',wood=116,hunger=66,thirst=20,fatigue=80,sleep_until=0)
s=w['sites']['grove']
def act(w,a):
    assert a in menu(w,n)
    return apply(w,n,dict(action=a,note='',seen=sense(w,n)))
assert 'build_hut' in menu(w,n)
roof=deepcopy(w)
act(roof,'build_hut')
assert roof['people'][n]['wood']==112
house=roof['sites']['grove']
roof["people"][n]["fatigue"]=30
for i in range(24*50):
    shelter.age(roof)
    if i==239:assert house['integrity']==80 and 'repair_hut' in menu(roof,n)
    if i==647:assert shelter.level(roof,roof['people'][n])=='drafty'
assert house['integrity']==0
act(roof,'repair_hut')
assert house['integrity']==50 and roof['people'][n]['wood']==110
for temp,rain,expected in [(7,0,'chill'),(19,1,'wet'),(31,0,'overheated')]:
    a=deepcopy(w)
    a.update(temp=temp,rain=rain)
    q=a['people'][n]
    for _ in range(4):shelter.hour(a,q,False)
    assert q['exposure'][expected]==12
    a['sites']['grove'].update(hut=True,integrity=100)
    for _ in range(3):shelter.hour(a,q,False)
    assert not any(q['exposure'].values())
def sleep(x):
    act(x,'rest_6h')
    for i in range(6):
        tick(x)
        if i==2:x=json.loads(json.dumps(x))
    return x
def study(start):
    for hp in (0,40,100):
        a=deepcopy(w)
        a['sites']['grove'].update(hut=bool(hp),integrity=hp)
        while a['t']<start:tick(a)
        q=a['people'][n]
        q.update(hunger=66,thirst=20,fatigue=80,exposure={})
        a['sites']['grove'].update(hut=bool(hp),integrity=hp,wear_hours=0)
        a=sleep(a)
        m=a['events'][-1]['sleep_report']
        b=body(a,a['people'][n])
        assert m['fatigue_after']==max(0,80-m['recovery_capacity'])
        print(start,hp,m['harsh_hours'],b['fatigue'],b['comfort'])
        yield a
out,mid,inside=study(w['t'])
assert not sense(out,'Evolva')['residence']['recent_sleep']
assert inside['events'][-1]['wake_fatigue']==0
if len(sys.argv)>1:
    list(study(w['t']+6))
    list(study(w['t']+24))
out['sites']['grove'].update(hut=True,integrity=100)
p=out['people'][n]
p.update(hunger=30,thirst=30,fatigue=80)
out=sleep(out)
assert len(sense(out,n)['residence']['recent_sleep'])==2
print('Roof tests passed')
