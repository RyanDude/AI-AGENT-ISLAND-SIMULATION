import json,collections,csv
from pathlib import Path
rows=[json.loads(x) for x in Path('results.jsonl').read_text().splitlines()]
base=rows[0]
def prompt(r):return r['request']['messages'][0]['content']
def fields(r):
    lines=prompt(r).splitlines()
    return lines[1],lines[2],lines[3],r['seen']['tasted'],r['feeling']
groups='ABCDEF'
def inputcheck():
    for r in rows:
        req=r['request']
        assert req['seed']==r['seed'] and req['temperature']==.7
        assert {k:v for k,v in req.items() if k not in ('messages','seed')}=={k:v for k,v in base['request'].items() if k not in ('messages','seed')}
        assert r['action'] in base['seen']['actions'] and r['action']==json.loads(r['raw'])['action']
        assert r['t']==base['t'] and r['source_sha256']==base['source_sha256']
        assert {k:v for k,v in r['seen'].items() if k!='tasted'}=={k:v for k,v in base['seen'].items() if k!='tasted'}
        g=r['group']
        values=fields(r)
        for i,(allowed,blank) in enumerate([('AB','Last actions counted: {}'),('AB','Latest experiences: []'),('AC','Your notes: []'),('ABCEF',{})]):
            assert values[i]==(fields(base)[i] if g in allowed else blank)
        assert values[-1]==(fields(base)[-1] if g in 'ABE' else fields(next(y for y in rows if y['group']=='D'))[-1])
inputcheck()
seeds=sorted({r['seed'] for r in rows})
table={(r['seed'],r['group']):r['action'] for r in rows}
assert len(table)==len(rows)==6*len(seeds)
with open('choices.csv','w',newline='',encoding='utf-8-sig') as f:
    writer=csv.writer(f)
    writer.writerow(['seed',*groups])
    for s in seeds:writer.writerow([s]+[table[s,g] for g in groups])
for g in groups:
    print(g,dict(collections.Counter(table[s,g] for s in seeds)))
