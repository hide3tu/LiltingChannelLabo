#!/usr/bin/env python3
"""usage: long_test.py <tag>  -- shallow + 171k-char real text, thinking off"""
import json,sys,time,urllib.request,pathlib
URL="http://127.0.0.1:8080/v1/chat/completions"; TAG=sys.argv[1]
long=pathlib.Path("long_171k.txt").read_text()
def ask(name,prompt,mt):
    body=dict(messages=[{"role":"user","content":prompt}],max_tokens=mt,temperature=0.7,top_p=0.8,top_k=20,presence_penalty=1.5,chat_template_kwargs={"enable_thinking":False})
    t0=time.time(); d=json.load(urllib.request.urlopen(urllib.request.Request(URL,json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=7200)); w=time.time()-t0
    t=d["timings"]; c=d["choices"][0]["message"]["content"]
    row=dict(tag=TAG,test=name,prompt_n=t["prompt_n"],pp_tps=round(t["prompt_per_second"],1),gen_n=t["predicted_n"],tg_tps=round(t["predicted_per_second"],2),wall_s=round(w,1),draft_n=t.get("draft_n"),draft_acc=t.get("draft_n_accepted"),text=c)
    open(f"results/long_{TAG}.jsonl","a").write(json.dumps(row,ensure_ascii=False)+"\n"); print(json.dumps(row,ensure_ascii=False)[:700],flush=True)
ask("shallow","Pythonで、二分探索木に値を挿入する関数 insert(root, val) を書いて。短く。",512)
ask("deep171k",long+"\n\n---\n上の資料は複数のブログ記事をつなげたもの。最初の記事と最後の記事がそれぞれ何について書いているかを、日本語で1文ずつ答えて。",512)
ask("after_shallow","日本の首都は？",64)
