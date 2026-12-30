"""DSpark比較。両条件でcache32・温度0・同じseedと入力を使う。"""
from pathlib import Path
import argparse,json,os,sys,hashlib
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
import run_probe as legacy
legacy.ROOT=ROOT
p=argparse.ArgumentParser();p.add_argument('mode',choices=['off','on']);p.add_argument('--binary',type=Path,required=True);p.add_argument('--trial',type=int,default=1);p.add_argument('--max-tokens',type=int,default=1024);p.add_argument('--format',choices=['image','text','json'],default='image');p.add_argument('--window',type=int,default=32);p.add_argument('--slots',type=int,default=640);p.add_argument('--draft-max',type=int,default=3);p.add_argument('--label',default='');a=p.parse_args()
stem=f'dspark-{a.mode}-{a.format}-w{a.window}-n{a.draft_max}-{a.trial}'+('-'+a.label if a.label else '')
if (ROOT/'runs'/f'{stem}.json').exists():raise SystemExit('Result exists')
model=Path.home()/'.cache/lilting-experiments/minicpm-v47/MiniCPM-V-4.7-35B-A3B';draft=Path.home()/'.cache/lilting-experiments/minicpm-v47-dspark/dspark-local-f16.gguf'
prompt=(ROOT/'inputs/base'/f'{a.format}.txt').read_text();img=ROOT/'inputs/base/table.png'
env=dict(os.environ);env.update(LLAMA_MOE_DECODE_WINDOW=str(a.window),LLAMA_MOE_LOOKAHEAD_PREFETCH='1',LLAMA_MOE_LOOKAHEAD_PREFETCH_DEPTH='8',LLAMA_MOE_WINDOW_MAX_ROWS=str(a.draft_max+1),LLAMA_SPEC_PROBE='1')
cmd=[str(a.binary.resolve()),'-m',str(model/'MiniCPM-V-4_7-35B-A3B-mix_q3gud_im-les.gguf'),'--moe-experts',str(model/'experts'),'--moe-slot-bank',str(a.slots),'-ngl','99','-c','8192','-n',str(a.max_tokens),'-b','128','-ub','128','--temp','0','--seed',str(41+a.trial),'--no-warmup','--single-turn','--simple-io','--no-display-prompt','--color','off','--reasoning','off','--cache-ram','0','--ctx-checkpoints','0','--log-verbosity','3','-p',prompt]
if a.format=='image':cmd+=['--mmproj',str(model/'mmproj-model-f16.gguf'),'--image',str(img)]
if a.mode=='on':cmd+=['--spec-type','draft-dspark','--spec-draft-model',str(draft),'--spec-draft-n-max',str(a.draft_max),'--spec-draft-ngl','99','--no-spec-draft-backend-sampling']
else:cmd+=['--spec-type','none']
r={'backend':'minicpm','model':legacy.MODELS['minicpm'],'task':'dspark','mode':a.mode,'format':a.format,'trial':a.trial,'label':a.label,'started_at_jst':datetime.now(timezone(timedelta(hours=9))).isoformat(),'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'image_sha256':hashlib.sha256(img.read_bytes()).hexdigest() if a.format=='image' else None,'runtime':{'context':8192,'max_tokens':a.max_tokens,'temperature':0,'seed':41+a.trial,'window':a.window,'slots':a.slots,'prefetch_depth':8,'draft_max':a.draft_max,'dspark_requested':a.mode=='on','env':{k:v for k,v in env.items() if k.startswith('LLAMA_MOE_')},'draft_conversion':'experimental local F16; conversion manifest retained'}}
try:legacy.run_process(cmd,'',r,stem,env,600)
except Exception as e:r.update(error=repr(e))
legacy.save(r,stem)
