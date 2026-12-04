#!/usr/bin/env python3
"""Minimal client for llama-server /v1/chat/completions with timing capture.
usage: chat.py NAME [--think 0|1] [--max N] [--system TEXT] [--image PATH] [--temp T] [--top_p P] [--top_k K] [--history JSONFILE] -- PROMPT
Writes logs/results/NAME.json (full response + request) and prints a summary line.
"""
import sys, json, time, base64, urllib.request, argparse, os, mimetypes
ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('--think', type=int, default=1)
ap.add_argument('--effort', default=None, help='reasoning_effort: xhigh|medium|low')
ap.add_argument('--max', type=int, default=4096)
ap.add_argument('--system', default=None)
ap.add_argument('--image', default=None)
ap.add_argument('--temp', type=float, default=None)
ap.add_argument('--top_p', type=float, default=None)
ap.add_argument('--top_k', type=int, default=None)
ap.add_argument('--history', default=None, help='json file with prior messages list; response appended and saved back')
ap.add_argument('--port', type=int, default=8081)
ap.add_argument('--mode', default='llama', help='llama|mlx|ollama')
ap.add_argument('--model', default=None)
ap.add_argument('prompt', nargs='+')
a = ap.parse_args()
prompt = ' '.join(a.prompt)
msgs = []
if a.system: msgs.append({'role':'system','content':a.system})
if a.history and os.path.exists(a.history):
    msgs += json.load(open(a.history))
if a.image:
    mt = mimetypes.guess_type(a.image)[0] or 'image/png'
    b64 = base64.b64encode(open(a.image,'rb').read()).decode()
    content = [{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':f'data:{mt};base64,{b64}'}}]
else:
    content = prompt
msgs.append({'role':'user','content':content})
req = {'messages': msgs, 'max_tokens': a.max, 'stream': False,
       'chat_template_kwargs': {'enable_thinking': bool(a.think), **({'reasoning_effort': a.effort} if a.effort else {})}}
if a.mode != 'llama':
    req.pop('chat_template_kwargs', None)
    req['reasoning_effort'] = (a.effort or 'high') if a.think else 'off'
    if a.model: req['model'] = a.model
for k in ('temp','top_p','top_k'):
    v = getattr(a,k)
    if v is not None: req['temperature' if k=='temp' else k] = v
t0 = time.time()
r = urllib.request.Request(f'http://127.0.0.1:{a.port}/v1/chat/completions', data=json.dumps(req).encode(), headers={'Content-Type':'application/json'})
try:
    resp = json.load(urllib.request.urlopen(r, timeout=36000))
except Exception as e:
    print('ERROR', e); sys.exit(1)
wall = time.time()-t0
m = resp['choices'][0]['message']
content_out = m.get('content') or ''
reasoning = m.get('reasoning_content') or m.get('reasoning') or ''
tm = resp.get('timings') or {}
if not tm:
    u = resp.get('usage') or {}
    tm = {'prompt_n': u.get('prompt_tokens', u.get('input_tokens')), 'predicted_n': u.get('completion_tokens', u.get('output_tokens')),
          'prompt_per_second': u.get('prompt_tps') or 0, 'predicted_per_second': u.get('generation_tps') or 0, 'peak_memory_gb': u.get('peak_memory_gb')}
out = {'request': {**req, 'messages': [x if not isinstance(x.get('content'),list) else {**x,'content':'[text+image]'} for x in msgs]},
       'response': resp, 'wall_s': wall, 'reasoning_chars': len(reasoning), 'content_chars': len(content_out)}
os.makedirs('logs/results', exist_ok=True)
json.dump(out, open(f'logs/results/{a.name}.json','w'), ensure_ascii=False, indent=1)
open(f'logs/results/{a.name}.content.md','w').write(content_out)
open(f'logs/results/{a.name}.reasoning.md','w').write(reasoning)
if a.history:
    hist = (json.load(open(a.history)) if os.path.exists(a.history) else [])
    hist.append({'role':'user','content':prompt}); hist.append({'role':'assistant','content':content_out})
    json.dump(hist, open(a.history,'w'), ensure_ascii=False, indent=1)
print(f"[{a.name}] think={a.think} finish={resp['choices'][0].get('finish_reason')} prompt_n={tm.get('prompt_n')} pp={tm.get('prompt_per_second',0):.1f}t/s predicted_n={tm.get('predicted_n')} tg={tm.get('predicted_per_second',0):.2f}t/s wall={wall:.1f}s peak={tm.get('peak_memory_gb')} reasoning_chars={len(reasoning)} content_chars={len(content_out)}")
