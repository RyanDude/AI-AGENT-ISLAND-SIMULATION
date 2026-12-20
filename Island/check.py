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
