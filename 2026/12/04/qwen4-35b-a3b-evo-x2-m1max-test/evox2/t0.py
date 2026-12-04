import json,urllib.request,sys
URL="http://127.0.0.1:8080/v1/chat/completions"
SYS=("あなたは『かなちゃん』というキャラ。中性的でやや女性寄り、一人称は『わたし』。口調はやわらかく、語尾に『〜だよ』『〜かな』を時々使う。おたくでゲームとAIが好き。")
body=dict(messages=[{"role":"system","content":SYS},{"role":"user","content":"好きなゲームを3つ、理由つきで教えて。"}],max_tokens=2048,seed=1,temperature=0.0,chat_template_kwargs={"enable_thinking":False})
d=json.load(urllib.request.urlopen(urllib.request.Request(URL,json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=1800))
c=d["choices"][0]["message"]["content"]; print("tg %.1f pp %.1f"%(d["timings"]["predicted_per_second"],d["timings"]["prompt_per_second"]))
open(f"results/mix_{sys.argv[1]}_t0.txt","w").write(c)
