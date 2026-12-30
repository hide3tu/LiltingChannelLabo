"""同じ入力でCLI/APIを比較し、生応答と経過時間を追記保存する。"""
import argparse
import base64
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parent
MODELS = {'sol':'gpt-6.1-sol','opus':'claude-opus-5-5',
          'qwen':'Qwen-Ambassador/Qwen3.8-Max',
          'deepseek':'deepseek-ai/DeepSeek-V4.1-Flash',
          'qwen-vl':'Qwen/Qwen3.5-35B-A3B',
          'minicpm':'MiniCPM-V-4.7-35B-A3B-mix_q3gud_im-les'}

def save(record, stem):
    (ROOT/'runs'/f'{stem}.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
    with (ROOT/'results.jsonl').open('a') as f:
        f.write(json.dumps(record,ensure_ascii=False)+'\n')
    print(json.dumps({k:record.get(k) for k in ['model','task','trial','elapsed_s','exit_code','error','peak_rss_sampled_bytes']},ensure_ascii=False),flush=True)

def run_process(cmd,prompt,record,stem,env,timeout):
    import psutil
    out_path=ROOT/'runs'/f'{stem}.stdout.txt'
    err_path=ROOT/'runs'/f'{stem}.stderr.txt'
    with tempfile.TemporaryDirectory(prefix='minicpm-comparison-') as cwd, out_path.open('w') as out, err_path.open('w') as err:
        start=time.perf_counter()
        proc=subprocess.Popen(['/usr/bin/time','-l']+cmd,stdin=subprocess.PIPE,stdout=out,stderr=err,text=True,cwd=cwd,env=env,start_new_session=True)
        proc.stdin.write(prompt)
        proc.stdin.close()
        peak=0
        stop_reason=None
        while proc.poll() is None:
            try:
                members=psutil.Process(proc.pid).children(recursive=True)
                peak=max(peak,max((p.memory_info().rss for p in members),default=0))
            except psutil.Error:pass
            if time.perf_counter()-start>timeout:stop_reason='timeout'
            if record['backend']=='minicpm' and peak>10*1024**3:stop_reason='RSS exceeded 10 GiB guard'
            if stop_reason:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL)
                break
            time.sleep(0.25)
        proc.wait()
        record.update(elapsed_s=round(time.perf_counter()-start,3),exit_code=proc.returncode,
                      peak_rss_sampled_bytes=peak,command=cmd,stdout_file=out_path.name,stderr_file=err_path.name)
        if stop_reason:record['error']=stop_reason
    stdout=out_path.read_text(errors="replace")
    if record['backend']=='sol':
        events=[]
        for line in stdout.splitlines():
            try:events.append(json.loads(line))
            except json.JSONDecodeError:continue
        messages=[e['item']['text'] for e in events if e.get('item',{}).get('type')=='agent_message']
        record['answer']=messages[-1] if messages else ''
        record['tool_events']=[e for e in events if e.get('item',{}).get('type') not in [None,'agent_message','reasoning']]
        record['usage_events']=[e for e in events if e.get('type')=='turn.completed']
    elif record['backend']=='opus':
        try:
            wrapper=json.loads(stdout)
            record['answer']=wrapper.get('result','')
            record['usage']=wrapper.get('usage')
            record['model_usage']=wrapper.get('modelUsage')
        except json.JSONDecodeError:record['answer']=''
    else:
        record['answer']=re.sub(r'\x1b\[[0-9;?]*[A-Za-z]','',stdout)
    err=err_path.read_text(errors="replace")
    for name,pattern in [('maximum_rss_bytes',r'(\d+)\s+maximum resident set size'),('peak_footprint_bytes',r'(\d+)\s+peak memory footprint')]:
        m=re.search(pattern,err)
        if m:record[name]=int(m.group(1))
    record['timing_lines']=[l for l in (stdout+'\n'+err).splitlines() if any(x in l for x in ['tokens per second','tokens/s','t/s','eval time','prompt eval'])][-20:]

def main():
    p=argparse.ArgumentParser()
    p.add_argument('backend',choices=MODELS)
    p.add_argument('--trial',type=int,default=1)
    p.add_argument('--task',choices=['text','vision','smoke'],default='text')
    p.add_argument('--binary',type=Path)
    p.add_argument('--model-dir',type=Path,default=Path.home()/'.cache/lilting-experiments/minicpm-v47/MiniCPM-V-4.7-35B-A3B')
    p.add_argument('--timeout',type=int,default=900)
    p.add_argument('--slots',type=int,default=640)
    p.add_argument('--prefetch',type=int,default=8)
    p.add_argument('--window',type=int,default=16)
    p.add_argument('--context',type=int,default=8192)
    p.add_argument('--max-tokens',type=int,default=4096)
    args=p.parse_args()
    stem=f'{args.backend}-{args.task}-{args.trial}'
    if (ROOT/'runs'/f'{stem}.json').exists():raise SystemExit('Result already exists; choose a fresh trial number.')
    prompt='日本の首都はどこですか。都市名だけを日本語で答えてください。' if args.task=='smoke' else (ROOT/f'prompt-{args.task}.txt').read_text()
    image=ROOT/'vision-table.png'
    record={'backend':args.backend,'model':MODELS[args.backend],'task':args.task,'trial':args.trial,
            'started_at_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),
            'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'prompt':prompt}
    if args.task=='vision':record['image_sha256']=hashlib.sha256(image.read_bytes()).hexdigest()
    env=dict(os.environ)
    env.pop('CLAUDECODE',None)
    try:
        if args.backend=='minicpm':
            if not args.binary:raise ValueError('--binary is required for minicpm')
            env.update(LLAMA_MOE_DECODE_WINDOW=str(args.window),LLAMA_MOE_LOOKAHEAD_PREFETCH='1' if args.prefetch else '0',LLAMA_MOE_LOOKAHEAD_PREFETCH_DEPTH=str(args.prefetch))
            cmd=[str(args.binary.resolve()),'-m',str(args.model_dir/'MiniCPM-V-4_7-35B-A3B-mix_q3gud_im-les.gguf'),'--moe-experts',str(args.model_dir/'experts'),'--moe-slot-bank',str(args.slots),'-ngl','99','-c',str(args.context),'-n',str(args.max_tokens),'-b','128','-ub','128','--temp','0.2','--seed',str(41+args.trial),'--no-warmup','--single-turn','--simple-io','--no-display-prompt','--color','off','--reasoning','off','--cache-ram','0','--ctx-checkpoints','0','-p',prompt]
            if args.task=='vision':cmd.extend(['--mmproj',str(args.model_dir/'mmproj-model-f16.gguf'),'--image',str(image)])
            record['runtime']={'context':args.context,'max_tokens':args.max_tokens,'temperature':0.2,'seed':41+args.trial,'slots':args.slots,'window':args.window,'prefetch_depth':args.prefetch,'dspark':False,'storage':'internal SSD','env':{k:v for k,v in env.items() if k.startswith('LLAMA_MOE_')}}
            run_process(cmd,'',record,stem,env,args.timeout)
        elif args.backend in ['sol','opus']:
            if args.backend=='sol':
                cmd=['codex','exec','--ignore-user-config','--skip-git-repo-check','--ephemeral','--sandbox','read-only','--model',MODELS[args.backend],'-c','model_reasoning_effort="medium"','--json']
                if args.task=='vision':cmd.extend(['--image',str(image)])
                cmd.append('-')
            else:
                if args.task=='vision':raise ValueError('Claude CLI vision input not configured; use text only.')
                cmd=['claude','-p','--model',MODELS[args.backend],'--effort','medium','--tools','','--strict-mcp-config','--disable-slash-commands','--no-session-persistence','--output-format','json']
            record['runtime']={'reasoning_effort':'medium','tools':'disabled by Claude flags; forbidden in prompt and checked in Codex events'}
            run_process(cmd,prompt,record,stem,env,args.timeout)
        else:
            key=os.environ.get('MODELSCOPE_API_KEY')
            if not key:
                auth=Path.home()/'.qwen/auth.json'
                if auth.exists():key=json.loads(auth.read_text()).get('qwen-ambassador',{}).get('key')
            if not key:raise ValueError('MODELSCOPE_API_KEY or .qwen/auth.json is required')
            content=prompt
            if args.task=='vision':
                content=[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(image.read_bytes()).decode()}}]
            body={'model':MODELS[args.backend],'messages':[{'role':'user','content':content}],'max_tokens':args.max_tokens,'temperature':0.2,'stream':False}
            if args.backend.startswith('qwen'):body['enable_thinking']=False
            else:body['thinking']={'type':'disabled'}
            record['request_parameters']={k:v for k,v in body.items() if k!='messages'}
            req=urllib.request.Request('https://api-inference.modelscope.ai/v1/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
            start=time.perf_counter()
            try:
                with urllib.request.urlopen(req,timeout=args.timeout) as r:
                    raw=r.read().decode(); record['http_status']=r.status
                result=json.loads(raw)
                (ROOT/'runs'/f'{stem}.response.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
                record.update(answer=result.get('choices',[{}])[0].get('message',{}).get('content',''),usage=result.get('usage'),response_model=result.get('model'),finish_reason=result.get('choices',[{}])[0].get('finish_reason'),exit_code=0)
            except urllib.error.HTTPError as e:
                record.update(http_status=e.code,error=e.read().decode()[:2000],exit_code=1)
            finally:record['elapsed_s']=round(time.perf_counter()-start,3)
    except Exception as e:record.update(error=type(e).__name__+': '+str(e),exit_code=1)
    save(record,stem)

if __name__=='__main__':main()
