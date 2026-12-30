"""追加検証。元の結果を変更せず、入力・設定・生ログ・採点を1試行ごとに保存。"""
import argparse,base64,hashlib,json,os,re,sys,time,urllib.request,urllib.error
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
import run_probe as legacy
legacy.ROOT=ROOT
KEYS={'rows','paid_total','largest_paid_id','unknown_invoice_date'}

def extract(raw):
 decoder=json.JSONDecoder();found=[]
 for i,c in enumerate(raw):
  if c!='{':continue
  try:value,end=decoder.raw_decode(raw[i:])
  except json.JSONDecodeError:continue
  if isinstance(value,dict) and KEYS<=value.keys():found.append(value)
 if not found:raise ValueError('No complete answer JSON')
 return found[-1]

def main():
 p=argparse.ArgumentParser()
 p.add_argument('backend',choices=['minicpm','qwen-vl','sol'])
 p.add_argument('--case',default='base')
 p.add_argument('--format',choices=['image','text','json'],default='image')
 p.add_argument('--thinking',choices=['on','off'],default='off')
 p.add_argument('--trial',type=int,default=1)
 p.add_argument('--binary',type=Path)
 p.add_argument('--draft',type=Path)
 p.add_argument('--draft-max',type=int,default=3)
 p.add_argument('--temperature',type=float,default=0.2)
 p.add_argument('--max-tokens',type=int,default=3072)
 p.add_argument('--timeout',type=int,default=600)
 p.add_argument('--label',default='')
 a=p.parse_args();stem=f'{a.backend}-{a.case}-{a.format}-{a.thinking}-{a.trial}'+('-'+a.label if a.label else '')
 if (ROOT/'runs'/f'{stem}.json').exists():raise SystemExit('Result exists: '+stem)
 inp=ROOT/'inputs'/a.case;prompt=(inp/f'{a.format}.txt').read_text();img=inp/'table.png'
 r={'backend':a.backend,'model':legacy.MODELS[a.backend],'task':'additional','case':a.case,'format':a.format,'thinking':a.thinking,'trial':a.trial,'label':a.label,'started_at_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest()}
 if a.format=='image':r['image_sha256']=hashlib.sha256(img.read_bytes()).hexdigest()
 env=dict(os.environ);env.pop('CLAUDECODE',None)
 try:
  if a.backend=='minicpm':
   if not a.binary:raise ValueError('binary required')
   model=Path.home()/'.cache/lilting-experiments/minicpm-v47/MiniCPM-V-4.7-35B-A3B'
   env.update(LLAMA_MOE_DECODE_WINDOW='16',LLAMA_MOE_LOOKAHEAD_PREFETCH='1',LLAMA_MOE_LOOKAHEAD_PREFETCH_DEPTH='8')
   cmd=[str(a.binary.resolve()),'-m',str(model/'MiniCPM-V-4_7-35B-A3B-mix_q3gud_im-les.gguf'),'--moe-experts',str(model/'experts'),'--moe-slot-bank','640','-ngl','99','-c','8192','-n',str(a.max_tokens),'-b','128','-ub','128','--temp',str(a.temperature),'--seed',str(41+a.trial),'--no-warmup','--single-turn','--simple-io','--no-display-prompt','--color','off','--reasoning',a.thinking,'--cache-ram','0','--ctx-checkpoints','0','-p',prompt]
   if a.format=='image':cmd+=['--mmproj',str(model/'mmproj-model-f16.gguf'),'--image',str(img)]
   if a.draft:cmd+=['--spec-type','draft-dspark','--spec-draft-model',str(a.draft.resolve()),'--spec-draft-n-max',str(a.draft_max),'--spec-draft-ngl','99','--no-spec-draft-backend-sampling']
   r['runtime']={'context':8192,'max_tokens':a.max_tokens,'temperature':a.temperature,'seed':41+a.trial,'slots':640,'window':16,'prefetch_depth':8,'dspark_requested':bool(a.draft),'draft_max':a.draft_max if a.draft else None,'env':{k:v for k,v in env.items() if k.startswith('LLAMA_MOE_')}}
   legacy.run_process(cmd,'',r,stem,env,a.timeout)
  elif a.backend=='sol':
   cmd=['codex','exec','--ignore-user-config','--skip-git-repo-check','--ephemeral','--sandbox','read-only','--model',legacy.MODELS['sol'],'-c','model_reasoning_effort="medium"','--json']
   if a.format=='image':cmd+=['--image',str(img)]
   cmd+=['-'];r['runtime']={'reasoning_effort':'medium'}
   legacy.run_process(cmd,prompt,r,stem,env,a.timeout)
  else:
   key=os.environ.get('MODELSCOPE_API_KEY') or json.loads((Path.home()/'.qwen/auth.json').read_text())['qwen-ambassador']['key']
   content=prompt
   if a.format=='image':content=[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(img.read_bytes()).decode()}}]
   body={'model':legacy.MODELS[a.backend],'messages':[{'role':'user','content':content}],'temperature':a.temperature,'max_tokens':a.max_tokens,'stream':False,'enable_thinking':a.thinking=='on'}
   r['request_parameters']={k:v for k,v in body.items() if k!='messages'}
   req=urllib.request.Request('https://api-inference.modelscope.ai/v1/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
   t=time.perf_counter()
   try:
    with urllib.request.urlopen(req,timeout=a.timeout) as response:result=json.load(response);r['http_status']=response.status
    (ROOT/'runs'/f'{stem}.response.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    choice=result['choices'][0];message=choice['message']
    r.update(answer=message.get('content') or '',reasoning_content=message.get('reasoning_content'),usage=result.get('usage'),finish_reason=choice.get('finish_reason'),response_model=result.get('model'),exit_code=0)
   finally:r['elapsed_s']=round(time.perf_counter()-t,3)
  answer=extract(r.get('answer',''));expected=json.loads((inp/'expected.json').read_text())
  r['answer_json']=answer
  r['checks']={'transcription':answer['rows']==expected['rows'],'paid_total':answer['paid_total']==expected['paid_total'],'largest_paid_id':answer['largest_paid_id']==expected['largest_paid_id'],'unknown_invoice_date':answer['unknown_invoice_date'] is None}
  r['all_correct']=all(r['checks'].values())
  if a.backend=='sol' and r.get('tool_events'):r['error']='Tool use detected; exclude from unaided accuracy'
 except Exception as e:r.update(error=type(e).__name__+': '+str(e))
 legacy.save(r,stem)
 print(json.dumps({'stem':stem,'checks':r.get('checks'),'total':r.get('answer_json',{}).get('paid_total'),'error':r.get('error')},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
