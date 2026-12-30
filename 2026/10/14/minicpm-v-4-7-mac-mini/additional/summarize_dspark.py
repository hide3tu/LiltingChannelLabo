from pathlib import Path
import json,re,statistics,hashlib
from run import extract
ROOT=Path(__file__).resolve().parent
rows=[];groups=[]
for mode in ['off','on']:
 group=[]
 for trial in [1,2,3]:
  stem=f'dspark-{mode}-text-w32-n3-{trial}'
  r=json.loads((ROOT/'runs'/f'{stem}.json').read_text())
  stderr=(ROOT/'runs'/f'{stem}.stderr.txt').read_text(errors='replace')
  assert r['exit_code']==0 and not r.get('error')
  assert 'failed to decode' not in stderr and 'GGML_ASSERT' not in stderr
  answer=extract(r['answer'])
  eval_line=next(l for l in stderr.splitlines() if 'eval time =' in l and 'prompt eval' not in l)
  m=re.search(r'eval time =\s*([\d.]+) ms /\s*(\d+) tokens',eval_line)
  row={'mode':mode,'trial':trial,'elapsed_s':r['elapsed_s'],'maximum_rss_bytes':r['maximum_rss_bytes'],'eval_ms':float(m[1]),'generated_tokens':int(m[2]),'answer_json':answer,'answer_sha256':hashlib.sha256(json.dumps(answer,sort_keys=True,ensure_ascii=False).encode()).hexdigest()}
  row['generation_tps']=row['generated_tokens']/(row['eval_ms']/1000)
  if mode=='on':
   assert "adding speculative implementation 'draft-dspark'" in stderr
   a=re.search(r'draft acceptance =\s*([\d.]+) \(\s*(\d+) accepted /\s*(\d+) generated\)',stderr)
   assert a and int(a[2])>0
   row.update(draft_accepted=int(a[2]),draft_generated=int(a[3]))
  rows.append(row);group.append(row)
 times=[x['elapsed_s'] for x in group];speeds=[x['generation_tps'] for x in group];rss=[x['maximum_rss_bytes'] for x in group]
 groups.append({'mode':mode,'n':3,'elapsed_mean_s':statistics.mean(times),'elapsed_sample_sd_s':statistics.stdev(times),'generation_tps_mean':statistics.mean(speeds),'generation_tps_sample_sd':statistics.stdev(speeds),'generation_tps_min':min(speeds),'generation_tps_max':max(speeds),'rss_min_bytes':min(rss),'rss_max_bytes':max(rss)})
result={'groups':groups,'individual':rows,'all_answers_identical':len(set(r['answer_sha256'] for r in rows))==1,'speed_ratio':groups[1]['generation_tps_mean']/groups[0]['generation_tps_mean'],'walltime_ratio':groups[1]['elapsed_mean_s']/groups[0]['elapsed_mean_s'],'excluded_pilots':['dspark-on-image-w32-n3-0-pilot','dspark-on-image-w32-n3-0-pilot2','dspark-on-text-w32-n3-0-text-pilot']}
(ROOT/'dspark-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='individual'},ensure_ascii=False,indent=2))
