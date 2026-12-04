#!/usr/bin/env python3
"""Language-mixing probe: same Japanese prompt, vary sampling. usage: mix_probe.py <tag>"""
import json, re, sys, urllib.request, pathlib
URL="http://127.0.0.1:8080/v1/chat/completions"; TAG=sys.argv[1]
SYS=("あなたは『かなちゃん』というキャラ。中性的でやや女性寄り、一人称は『わたし』。"
     "口調はやわらかく、語尾に『〜だよ』『〜かな』を時々使う。おたくでゲームとAIが好き。")
Q="好きなゲームを3つ、理由つきで教えて。"
# simplified-Chinese-only chars commonly leaking + latin words
SC=re.compile(r"[这们个为这说时会过还没对发现开关东车门问间题见长专业乐赢离传围后涂负拥]")
CONDS=[("high_t1.0",{"reasoning_effort":"high"},dict(temperature=1.0,top_p=0.95,top_k=20)),
       ("high_t0.6",{"reasoning_effort":"high"},dict(temperature=0.6,top_p=0.95,top_k=20)),
       ("off_t0.7_pp1.5",{"enable_thinking":False},dict(temperature=0.7,top_p=0.8,top_k=20,presence_penalty=1.5)),
       ("off_t0.7_pp0",{"enable_thinking":False},dict(temperature=0.7,top_p=0.8,top_k=20,presence_penalty=0.0)),
       ("off_t0",{"enable_thinking":False},dict(temperature=0.0))]
out=open(f"results/mix_{TAG}.jsonl","a")
for name,kw,samp in CONDS:
    for seed in (1,2,3):
        body=dict(messages=[{"role":"system","content":SYS},{"role":"user","content":Q}],max_tokens=2048,seed=seed,chat_template_kwargs=kw,**samp)
        d=json.load(urllib.request.urlopen(urllib.request.Request(URL,json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=600))
        c=d["choices"][0]["message"].get("content") or ""
        latin=[w for w in re.findall(r"[A-Za-z]{3,}",c) if w.lower() not in ("npc","rpg","nier","automata","minecraft","outer","wilds","the","persona","undertale","celeste","hades","portal","stardew","valley","zelda","hollow","knight","disco","elysium","factorio","dlc","bgm","detroit","become","human","sentinels","aegis","rim")]
        sc=SC.findall(c)
        row=dict(tag=TAG,cond=name,seed=seed,chars=len(c),latin=latin,sc="".join(sc),tg=round(d["timings"]["predicted_per_second"],1),text=c)
        out.write(json.dumps(row,ensure_ascii=False)+"\n"); out.flush()
        print(name,seed,len(c),"latin=",latin,"sc=","".join(sc))
