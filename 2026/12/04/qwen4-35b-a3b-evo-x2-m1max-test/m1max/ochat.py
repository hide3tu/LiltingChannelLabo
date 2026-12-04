#!/usr/bin/env python3
"""Ollama native /api/chat client, same CLI shape as chat.py. think: 0 -> think=false, 1 -> think=effort or 'high'"""
import sys, json, time, base64, urllib.request, argparse, os
ap = argparse.ArgumentParser()
ap.add_argument('name'); ap.add_argument('--think', type=int, default=1); ap.add_argument('--effort', default=None)
ap.add_argument('--max', type=int, default=4096); ap.add_argument('--system', default=None); ap.add_argument('--image', default=None)
ap.add_argument('--temp', type=float, default=None); ap.add_argument('--top_p', type=float, default=None); ap.add_argument('--top_k', type=int, default=None)
ap.add_argument('--history', default=None); ap.add_argument('--port', type=int, default=11434); ap.add_argument('--model', default='qwen4:35b-a3b')
ap.add_argument('--ctx', type=int, default=32768); ap.add_argument('prompt', nargs='+')
a = ap.parse_args(); prompt = ' '.join(a.prompt)
msgs = []
if a.system: msgs.append({'role':'system','content':a.system})
if a.history and os.path.exists(a.history): msgs += json.load(open(a.history))
um = {'role':'user','content':prompt}
if a.image: um['images'] = [base64.b64encode(open(a.image,'rb').read()).decode()]
msgs.append(um)
opts = {'num_predict': a.max, 'num_ctx': a.ctx}
for k,o in (('temp','temperature'),('top_p','top_p'),('top_k','top_k')):
    v = getattr(a,k)
    if v is not None: opts[o] = v
req = {'model': a.model, 'messages': msgs, 'stream': False, 'think': (a.effort or 'high') if a.think else False, 'options': opts}
t0 = time.time()
r = urllib.request.Request(f'http://127.0.0.1:{a.port}/api/chat', data=json.dumps(req).encode(), headers={'Content-Type':'application/json'})
try: resp = json.load(urllib.request.urlopen(r, timeout=36000))
except urllib.error.HTTPError as e: print('ERROR', e.code, e.read()[:300]); sys.exit(1)
wall = time.time()-t0
m = resp['message']; content_out = m.get('content') or ''; reasoning = m.get('thinking') or ''
pn, pd, en, ed = resp.get('prompt_eval_count'), resp.get('prompt_eval_duration') or 1, resp.get('eval_count'), resp.get('eval_duration') or 1
os.makedirs('logs/results', exist_ok=True)
json.dump({'request': {**req, 'messages': [{**x, 'images': '[img]'} if 'images' in x else x for x in msgs]}, 'response': resp, 'wall_s': wall}, open(f'logs/results/{a.name}.json','w'), ensure_ascii=False, indent=1)
open(f'logs/results/{a.name}.content.md','w').write(content_out); open(f'logs/results/{a.name}.reasoning.md','w').write(reasoning)
if a.history:
    hist = json.load(open(a.history)) if os.path.exists(a.history) else []
    hist += [{'role':'user','content':prompt},{'role':'assistant','content':content_out}]
    json.dump(hist, open(a.history,'w'), ensure_ascii=False, indent=1)
print(f"[{a.name}] think={req['think']} done={resp.get('done_reason')} prompt_n={pn} pp={pn/(pd/1e9) if pn else 0:.1f}t/s predicted_n={en} tg={en/(ed/1e9) if en else 0:.2f}t/s wall={wall:.1f}s load={resp.get('load_duration',0)/1e9:.1f}s reasoning_chars={len(reasoning)} content_chars={len(content_out)}")
