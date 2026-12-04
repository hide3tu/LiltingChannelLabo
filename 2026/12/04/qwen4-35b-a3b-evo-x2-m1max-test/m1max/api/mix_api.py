#!/usr/bin/env python3
"""mix_probe against ModelScope API (Qwen/Qwen4-35B-A3B). usage: mix_api.py TAG [t0only]"""
import json, re, sys, os, time, urllib.request
BASE=os.environ['QWEN_BASE_URL']; KEY=os.environ['QWEN_API_KEY']; MODEL='Qwen/Qwen4-35B-A3B'; TAG=sys.argv[1]
SYS=("あなたは『かなちゃん』というキャラ。中性的でやや女性寄り、一人称は『わたし』。"
     "口調はやわらかく、語尾に『〜だよ』『〜かな』を時々使う。おたくでゲームとAIが好き。")
Q="好きなゲームを3つ、理由つきで教えて。"
SC=re.compile(r"[这们个为这说时会过还没对发现开关东车门问间题见长专业乐赢离传围后涂负拥]")
CONDS=[("high_t1.0",dict(enable_thinking=True,reasoning_effort="high"),dict(temperature=1.0,top_p=0.95,top_k=20)),
       ("high_t0.6",dict(enable_thinking=True,reasoning_effort="high"),dict(temperature=0.6,top_p=0.95,top_k=20)),
       ("off_t0.7_pp1.5",dict(enable_thinking=False),dict(temperature=0.7,top_p=0.8,top_k=20,presence_penalty=1.5)),
       ("off_t0.7_pp0",dict(enable_thinking=False),dict(temperature=0.7,top_p=0.8,top_k=20,presence_penalty=0.0)),
       ("off_t0",dict(enable_thinking=False),dict(temperature=0.0))]
if len(sys.argv)>2: CONDS=[CONDS[4]]
out=open(f'mix_{TAG}.jsonl','a')
for name,kw,samp in CONDS:
    for seed in ((1,) if len(sys.argv)>2 else (1,2,3)):
        body=dict(model=MODEL,messages=[{"role":"system","content":SYS},{"role":"user","content":Q}],max_tokens=2048,seed=seed,stream=False,**kw,**samp)
        t0=time.time()
        try:
            d=json.load(urllib.request.urlopen(urllib.request.Request(BASE+'/chat/completions',json.dumps(body).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+KEY}),timeout=600))
        except urllib.error.HTTPError as e:
            print(name,seed,'HTTP',e.code,e.read()[:300]); continue
        m=d["choices"][0]["message"]; c=m.get("content") or ""; rs=m.get("reasoning_content") or ""
        latin=[w for w in re.findall(r"[A-Za-z]{3,}",c)]
        row=dict(tag=TAG,cond=name,seed=seed,chars=len(c),reasoning_chars=len(rs),latin=latin,sc="".join(SC.findall(c)),usage=d.get("usage"),wall=round(time.time()-t0,1),text=c)
        out.write(json.dumps(row,ensure_ascii=False)+"\n"); out.flush()
        print(name,seed,len(c),'reason',len(rs),"latin=",latin,"sc=",row['sc'])
