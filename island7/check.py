from island import *
import random
def act(n,a,note='test'):
    assert a in w['people'][n] or a in __import__('world').menu(w,n)
    return apply(w,n,dict(action=a,seen={'hour':w['t']},note=note))
w=new()
act('Evolva','go_grove')
act('Mira','go_grove')
act('Evolva','speak','hello')
assert 'hello' in w['people']['Mira']['history'][-1]
act('Evolva','gather_wood','hidden')
assert b'hidden' not in public(w,'')
act('Evolva','gather_wood')
act('Evolva','make_axe')
act('Evolva','gather_wood')
act('Evolva','gather_wood')
act('Evolva','build_hut')
act('Mira','plant')
for _ in range(120):
    tick(w)
    if w['sites']['grove']['fruit']:break
act('Mira','harvest')
act('Mira','store_fruit')
act('Evolva','take_fruit')
import world
random.seed(42)
for i in range(5000):
    tick(w)
    for n,p in w['people'].items():
        if p['due']<=w['t']:act(n,random.choice(world.menu(w,n)))
    assert all(0<=s['soil']<=10 and min(s['food'],s['store'],s['wood'])>=0 for s in w['sites'].values())
    if i%50==0:w=json.loads(json.dumps(w))
print('5000 ticks OK')
w=new()
p=w['people']['Evolva']
assert not p['tastes'] and 'palate' not in json.dumps(world.sense(w,'Evolva'))
act('Evolva','pick_berry')
act('Evolva','eat_berry')
assert p['berry']==0 and p['hunger']==15 and p['thirst']==23
act('Evolva','go_grove')
act('Evolva','drink')
assert not p['thirst']
act('Evolva','eat_nut')
assert p['hunger']==0 and 'nut' in p['tastes']
p['fatigue']=90
act('Evolva','rest_6h')
for _ in range(6):tick(w)
assert p['fatigue']==24
p['fruit']=1
act('Evolva','eat_fruit')
assert not p['fruit'] and len(p['tastes'])==3
assert not w['people']['Mira']['tastes']
assert 'palate' not in public(w,'').decode()
assert upgrade(json.loads(json.dumps(w)))==w
print('Body and taste OK')
from drives import habituation,signals,MODES
w=new()
p=w['people']['Evolva']
p['loc']='grove'
for i in range(8):
    p['thirst']=10
    act('Evolva','drink')
    tick(w);tick(w)
h=habituation(w,'Evolva')
assert h['boredom']==85 and not habituation(w,'Mira')
obs=world.sense(w,'Evolva')
assert 'drink' in obs['actions']
for mode in MODES:
    feeling=signals(w,'Evolva',obs,mode)
    assert ('Bodily' in feeling)==(mode in ('body','both'))
    assert ('stale' in feeling)==(mode in ('habit','both'))
    assert world.sense(w,'Evolva')==obs
act('Evolva','observe')
assert not habituation(w,'Evolva')
for i in range(5):
    p['thirst']=90
    act('Evolva','drink')
assert not habituation(w,'Evolva')
for i in range(5):
    p['fatigue']=0
    act('Evolva','rest_6h')
    for j in range(6):tick(w)
assert habituation(w,'Evolva')['boredom']==75
print('Four conditions OK')
from recall import retrieve
from tempfile import TemporaryDirectory
with TemporaryDirectory() as tmp:
    path=Path(tmp)/'db'
    db=connect(path)
    w=new()
    p=w['people']['Evolva'];p['loc']='grove'
    w['people']['Mira']['loc']='grove'
    def step(n,a,note):
        e=act(n,a,note)
        with db:record(db,dict(event=e,note=note,listeners=['Evolva'] if a=='speak' else []))
        tick(w);tick(w)
    p['thirst']=95
    step('Evolva','drink','spring')
    step('Mira','gather_wood','private')
    p['hunger']=100
    step('Evolva','eat_nut','good meal')
    for i in range(90):step('Evolva','observe','looking')
    step('Mira','speak','hello')
    db.close()
    db=connect(path)
    p.update(hunger=100,thirst=10)
    cold=retrieve(db,w,'Evolva')
    assert 'good meal' in str(cold) and 'spring' not in str(cold) and 'private' not in str(cold)
    assert cold['hearsay'][0]['words']=='hello'
    assert len(cold['experiences'])==2 and len(w['events'])==80
    p.update(hunger=10,thirst=100)
    hot=retrieve(db,w,'Evolva')
    assert 'spring' in str(hot) and 'good meal' not in str(hot)
    assert len(hot['past_guess'])==1 and summary(db,'Evolva',hot)['archived']==92
    assert 'spring' not in str(retrieve(db,w,'Mira'))
    assert not any(x in public(w,'') for x in (b'private',b'good meal',b'spring'))
    db.close()
print('Recall / isolation / restart OK')
from community import initialize,update,view
w=new()
a,b='Evolva','Mira'
p,q=w['people'][a],w['people'][b]
q['loc']='meadow';q['nut']=1;p['berry']=1
update(w)
assert 'speak' in world.menu(w,a)
act(a,'speak','Try the grove.')
assert 'Try the grove.' in str(view(w,b))
assert 'Try the grove.' in q['history'][-1]
act(a,'offer_berry','private motive')
assert p['berry']==1 and 'accept' in world.menu(w,b)
assert 'private motive' not in str(world.sense(w,b)) and b'private motive' not in public(w,'')
act(b,'decline')
assert p['berry']==1 and not q['berry']
act(b,'offer_nut')
act(a,'accept')
assert not q['nut'] and p['nut']==1 and 'accept' not in world.menu(w,a)
act(a,'offer_nut')
for _ in range(8):tick(w)
assert not w['social']['offer'] and p['nut']==1
act(a,'offer_nut')
act(b,'go_grove')
assert not w['social']['offer'] and 'speak' not in world.menu(w,a)
act(a,'go_beach')
assert 'grove' not in str(view(w,a)['last_seen'])
act(a,'seek')
assert p['loc']=='meadow' and p['loc']!=q['loc']
act(a,'go_grove')
act(b,'rest_6h')
assert 'speak' not in world.menu(w,a)
for _ in range(6):tick(w)
assert 'speak' in world.menu(w,a)
assert initialize(json.loads(json.dumps(w)))==w
assert w['social']['people'][a]['received']==1
print('Search, conversations, privacy, sleep, gifts and expiry OK')
db=connect(':memory:')
def aside(text):
    return apply(w,a,dict(action='observe',note='unshared',say=text,seen={'hour':w['t']}))
e=aside('Is the river high?')
record(db,dict(event=e,listeners=[b],note='unshared'))
assert retrieve(db,w,b)['hearsay'][0]['words']=='Is the river high?'
assert 'unshared' not in str(view(w,b))
assert 'unshared' not in public(w,'').decode()
tick(w)
act(b,'go_meadow')
assert 'say' not in aside('Do not transmit')
assert 'Do not transmit' not in str(view(w,b))
db.close()
print('Parallel speech and distance check OK')
import survival
from copy import deepcopy
w=new()
w['difficulty']='hard'
p=w['people'][a];q=w['people'][b]
q['loc']=p['loc']
w['rain']=True
p.update(hunger=100,thirst=100,fatigue=100)
assert set(world.menu(w,a))=={'rest_6h','drink','eat_berry'}
ev=apply(w,a,dict(action='drink',note='private',say='Rain!',seen=world.sense(w,a)))
assert ev['say']=='Rain!' and ev['choices']==3 and p['thirst']==35
assert 'speak' not in world.menu(w,a)
w['difficulty']='free'
assert 'speak' in world.menu(w,a)
w['difficulty']='hard'
assert survival.sleep_rate(w,p)==7
w['sites'][p['loc']]['hut']=True
assert survival.sleep_rate(w,p)==15
p.update(hunger=20,thirst=20,fatigue=20)
w['temp']=32
ev=act(a,'gather_wood')
assert ev['effort']==[4,8,8] and p['fatigue']==28
for k,s in w['sites'].items():
    for f in ('berry','nut','fruit','store'):s[f]=0
    p.update(loc=k,hunger=100,thirst=100,fatigue=100)
    w.update(rain=False,river=9)
    assert any(x.startswith('go_') for x in world.menu(w,a))
for difficulty in ('hard','free'):
    w=new()
    w['difficulty']=difficulty
    for i in range(5000):
        tick(w)
        for n,p in w['people'].items():
            if p['due']>w['t']:continue
            opts=world.menu(w,n)
            assert opts and len(set(opts))==len(opts)
            if difficulty=='hard' and survival.critical(p):assert 'speak' not in opts
            act(n,random.choice(opts))
            assert all(0<=p[k]<=100 for k in survival.KEYS)
print('Survival, costs and 10000 mode ticks OK')
