import json,sys
import palate,world,island
from pathlib import Path
from copy import deepcopy
w=world.new()
if len(sys.argv)>1:
    w=world.upgrade(json.loads(Path(sys.argv[1]).read_text()))
n='Mira'
p=w['people'][n]
p.update(nut=1,fruit=1,hunger=60,thirst=72,fatigue=44)
assert p['palate']['nut']==3 and p['palate']['fruit']==9
def act(x,a):
    return world.apply(x,n,dict(action=a,seen=world.sense(x,n),note='test'))
z=deepcopy(w)
good=act(z,'eat_fruit')
assert good['taste']['comfort_impulse']==16
other=deepcopy(w['people']['Evolva'].get('sensory'))
bad=act(w,'eat_nut')
assert bad['taste']['comfort_impulse']==-18
assert bad['after']['hunger']==24 and bad['after']['comfort']<bad['before']['comfort']
assert w['people']['Evolva'].get('sensory')==other
p['nut']=1
assert 'eat_nut' in world.menu(w,n)
assert world.sense(w,n)['sensory']['food_cues']['nut']['association']=='aversion'
assert 'sensory' not in world.sense(w,'Evolva') or 'association' not in str(world.sense(w,'Evolva')['sensory'])
print(bad['result'],good['result'])
if len(sys.argv)>1:Path('/tmp/isle7.json').write_bytes(island.public(w,'V7'))
old=deepcopy(p['sensory'])
act(w,'observe')
assert p['sensory']==old
assert json.loads(json.dumps(w))['people'][n]['sensory']==old
t=w['t']
assert palate.lingering(p,t+3)==-9 and palate.lingering(p,t+6)==0
assert palate.view(p,t+72,['nut'])['food_cues']['nut']['strength']==9
assert 'strength' not in palate.view(p,t+600,['nut'])['food_cues']['nut']
for i in range(100):palate.meal(p,'nut',t)
assert palate.rating(p,'nut')==3.04
for i in range(100):palate.meal(p,'nut',t+24*i)
assert palate.rating(p,'nut')==4.2 and p['palate']['nut']==3
print('Taste OK')
