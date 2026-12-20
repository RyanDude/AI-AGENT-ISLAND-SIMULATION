from pathlib import Path
import json,collections,html
rows=[json.loads(line) for line in Path('results.jsonl').read_text().splitlines()]
base=rows[0]
by={(r['group'],r['seed']):r for r in rows}
seeds=sorted(set(r['seed'] for r in rows))
labels={'A':'全部保留','B':'移除自述','C':'仅留自述和味觉','D':'只看当前状态','E':'仅留厌倦和味觉','F':'仅留味觉'}
actions={'drink':'喝水','eat_nut':'吃坚果','pick_nut':'捡坚果','rest_6h':'睡觉','build_hut':'建屋','gather_wood':'拾木','plant':'播种','water_soil':'浇水','speak':'说话','observe':'观察','go_hill':'去北岭','go_meadow':'去草甸'}
doc="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Evolva · 记忆对照</title>
<style>
body{background:#f6f4eb;color:#193d39;font:16px/1.6 system-ui;margin:4% auto;max-width:1050px;padding:0 16px}h1{font-size:clamp(26px,4vw,40px);margin:6px 0}small{letter-spacing:2px;color:#56746d}
section{background:#fffdf7;border:1px solid #d5dfd8;padding:18px;border-radius:16px;margin:16px 0;overflow:auto}
table{width:100%;text-align:center;white-space:nowrap;font:14px system-ui;border-spacing:4px}th{padding:6px}th:first-child{text-align:left}button{width:100%;background:#dbebde;color:#225443;border:0;border-radius:7px;cursor:pointer;padding:10px 6px;white-space:nowrap}button.drink{background:#d8e8f0;color:#235470}button[aria-pressed=true]{outline:2px solid #96532b}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.65 monospace}p{margin:8px 0}summary{cursor:pointer}h3{margin:2px 0}
</style><small>TABULA RASA　 /　 EVOLVA</small><h1>记忆如何影响下一步选择？</h1>"""
b=base['seen']['body'];t=base['t']
doc+=f"""<p>第 {t//24+1} 天 {t%24:02d}:00　·　饥饿 {b['hunger']}　口渴 {b['thirst']}　疲劳 {b['fatigue']}　舒适 {b['comfort']}</p>
<section><h3>同一存档，{len(rows)} 次独立选择</h3><p>每列使用相同的随机种子。蓝色代表喝水，绿色代表其他行动。点选表格查看模型原话和实际输入。</p><table><tr><th>记忆条件</th>"""+''.join(f'<th>{s}</th>' for s in seeds)+'<th>喝水次数</th></tr>'
for g,label in labels.items():
    doc+=f'<tr><th>{g}　{label}</th>'
    for seed in seeds:
        a=by[g,seed]['action']
        doc+=f'<td><button class="{html.escape(a)}" data-key="{g}{seed}">{html.escape(actions.get(a,a))}</button></td>'
    doc+='<th>'+str(sum(by[g,s]['action']=='drink' for s in seeds))+'/'+str(len(seeds))+'</th></tr>'
doc+='''</table></section><section><h3 id="choice"></h3><pre id="note"></pre><details><summary>查看送入 7B 的完整提示</summary><pre id="prompt"></pre></details></section>
<p>各组都保留当前身体、地点、物品、附近居民、可用动作和生理需求提示。A、B、E 还保留由过去行动生成的厌倦提示。A、B 有近期行动计数和结果。A、C 有自述。只有 D 隐去味觉记忆。</p>
<p>单个时刻的重复采样只能检验这份输入下的行为变化。模型生成的简短自述无法证明真实动机。</p><script>const data='''+json.dumps({g+str(s):[g+' · '+str(s)+' · '+r['action'],r['raw'],r['request']['messages'][0]['content']] for (g,s),r in by.items()},ensure_ascii=False).replace('<','\\u003c')+''';
let btns=document.querySelectorAll('button');for(let b of btns)b.onclick=()=>{for(let el of btns)el.setAttribute('aria-pressed',el===b);let d=data[b.dataset.key];['choice','note','prompt'].forEach((k,i)=>document.getElementById(k).textContent=d[i])};btns[0].click()</script></html>'''
Path('Evolva-Memory-Test.html').write_text(doc,encoding='utf8')
