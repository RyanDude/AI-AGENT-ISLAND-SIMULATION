"""Local episodic archive. The index contains no embeddings or model weights."""
import sqlite3,json,math
from pathlib import Path
from world import sense
def connect(path):
    db=sqlite3.connect(str(path))
    db.execute('CREATE TABLE IF NOT EXISTS log(person TEXT,h INTEGER,kind TEXT,record TEXT,PRIMARY KEY(person,h,kind))')
    db.execute('CREATE TABLE IF NOT EXISTS episodes(person TEXT,h INTEGER,event TEXT,PRIMARY KEY(person,h))')
    return db

def record(db,row):
    e=row['event']
    db.execute("INSERT OR IGNORE INTO log VALUES (?,?,?,?)",(e['name'],e['t'],'act',json.dumps(row,ensure_ascii=False)))
    db.execute("INSERT OR IGNORE INTO episodes VALUES (?,?,?)",(e['name'],e['t'],json.dumps(e)))
    if e.get('say') or (e['action']=='speak' and e['result'].startswith('said ')):
        for n in row.get('listeners',[]):
            heard=dict(t=e['t'],speaker=e['name'],site=e['site'],words=e.get('say',e['result'][5:])[:160])
            db.execute("INSERT OR IGNORE INTO log VALUES (?,?,?,?)",(n,e['t'],'heard',json.dumps(heard)))

def ingest(db,w,logs=()):
    # Do not infer links between two independently truncated history and note lists.
    skipped=0
    with db:
        for file in logs:
            if not file.is_file():continue
            with file.open(encoding='utf8') as f:
                for line in f:
                    try:
                        row=json.loads(line)
                        e=row['event']
                        if e['t']<=w['t'] and e['name'] in w['people']:record(db,row)
                    except (ValueError,KeyError,TypeError):skipped+=1
        for e in w['events']:record(db,dict(event=e))
        wakes(db,w,True)
        for n,p in w['people'].items():
            db.execute("INSERT OR IGNORE INTO log VALUES (?,?,?,?)",(n,w['t'],'legacy',json.dumps(dict(history=p['history'],notes=p['notes']))))
            for line in p['history']:
                if ' heard ' in line and line.split(' ',1)[0].isdigit() and line.split(' ',2)[1]=='heard':
                    h,_,words=line.split(' ',2)
                    speaker,_,words=words.partition(': ')
                    if speaker in w['people']:
                        db.execute("INSERT OR IGNORE INTO log VALUES (?,?,?,?)",(n,int(h),'heard',json.dumps(dict(t=int(h),speaker=speaker,words=words[:140]))))
    if skipped:print('跳过旧日志中无法解析的行数',skipped)

def need(a):
    if a.startswith(('eat_','pick_')) or a in ('harvest','take_fruit','plant','water_soil'):return 'hunger'
    if a in ('drink','fill_flask'):return 'thirst'
    if a=='rest_6h':return 'fatigue'
    if a in ('build_hut','repair_hut'):return 'comfort'
    return ''

def retrieve(db,w,n):
    obs=sense(w,n);b=obs['body'];now=w['t']
    pressure=dict(b,comfort=100-b['comfort'])
    ranked=[]
    # Scan only the owner's compact event projection, never another resident's notes.
    for h,payload in db.execute("SELECT h,event FROM episodes WHERE person=? AND h<=? ORDER BY h DESC",(n,now)):
        e=json.loads(payload);a=e['action'];key=need(a)
        if key and pressure[key]<30:continue
        before=e.get('before',{});after=e.get('after',{})
        relief=0
        if key in before and key in after:
            relief=(after[key]-before[key]) if key=='comfort' else before[key]-after[key]
            if key=='fatigue':relief=before[key]-e.get('wake_fatigue',before[key])
        score=(2 if e['site']==obs['here'] else 0)+(1 if a in obs['actions'] else 0)+1/(1+(now-h)/48)
        if key:score+=pressure[key]/25+max(0,min(2,relief/25))
        if score<2:continue
        ranked.append((score,h,e))
    items=[];used=set();thought=[]
    for score,h,e in sorted(ranked,key=lambda x:(x[0],x[1]),reverse=True):
        a=e['action']
        if a in used:continue
        used.add(a)
        result=e['result'][:165]
        if 'wake_fatigue' in e:result+='; fatigue at wake '+str(e['wake_fatigue'])
        items.append(dict(hour=h,place=e['site'],action=a,outcome=result))
        if not thought and a!='speak':
            note=json.loads(db.execute("SELECT record FROM log WHERE person=? AND kind='act' AND h=?",(n,h)).fetchone()[0]).get('note','')
            if note:thought.append(dict(hour=h,guess=note[:140]))
        if len(items)>=3:break
    heard=[]
    for h,payload in db.execute("SELECT h,record FROM log WHERE person=? AND kind='heard' AND h<=? ORDER BY h DESC",(n,now)):
        msg=json.loads(payload)
        if now-h<=12 or msg['speaker'] in obs['nearby']:
            heard=[msg];break
    return dict(experiences=items,past_guess=thought,hearsay=heard)

def prepare(db,w,n):
    w['_recall']=retrieve(db,w,n)
    return w

def wakes(db,w,all_wakes=False):
    for e in w['events']:
        if 'wake_fatigue' in e and (all_wakes or e['t']+6==w['t']):
            db.execute("UPDATE episodes SET event=? WHERE person=? AND h=?",(json.dumps(e),e['name'],e['t']))

def summary(db,n,rec):
    return dict(archived=db.execute('SELECT count(*) FROM episodes WHERE person=?',(n,)).fetchone()[0],
        recalled=[dict(hour=e['hour'],action=e['action']) for e in rec['experiences']],
        guesses=len(rec['past_guess']),heard=len(rec['hearsay']))
