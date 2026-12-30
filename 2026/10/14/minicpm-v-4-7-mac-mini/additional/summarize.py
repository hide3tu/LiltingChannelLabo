"""追加試験の最終回答を採点。生成コードの実行はしない。欠測も明示する。"""
from pathlib import Path
import json,re,statistics,hashlib
from run import extract
ROOT=Path(__file__).resolve().parent
cases=json.loads((ROOT/'cases.json').read_text())
manifest=json.loads((ROOT/'input-manifest.json').read_text())
assert all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v['sha256'] for k,v in manifest.items())
rows=[]
paths=list((ROOT/'runs').glob('*.json'))
# Original image/off trials are complete and are reused explicitly.
paths += [ROOT.parent/'runs'/f'{backend}-vision-{trial}.json' for backend in ['minicpm','qwen-vl'] for trial in [1,2,3]]
for p in sorted(paths):
 r=json.loads(p.read_text())
 if 'backend' not in r or r.get('task') not in ['additional','vision']:continue
 old=r['task']=='vision'
 if not old:
  if r.get('label') or r.get('runtime',{}).get('dspark_requested'):continue
  if r['case']=='base' and r['trial'] not in [1,2,3]:continue
  if r['case']!='base' and (r['trial']!=1 or r['case'] not in cases):continue
 row={k:r.get(k) for k in ['backend','model','trial','elapsed_s','maximum_rss_bytes','exit_code','finish_reason']}
 row.update(case='base' if old else r['case'],format='image' if old else r['format'],thinking='off' if old else r['thinking'],source=str(p.relative_to(ROOT.parent)),original=old)
 want=cases[row['case']]
 row.update(transcription=False,paid_total=False,largest_paid_id=False,unknown_invoice_date=False,all_correct=False)
 try:
  raw=r.get('answer','')
  if row['backend']=='minicpm' and row['thinking']=='on':
   row['thinking_boundary_present']='[End thinking]' in raw
   if row['thinking_boundary_present']:raw=raw.rsplit('[End thinking]',1)[-1]
   else:row['format_note']='JSON appeared within thinking; model ended without an End thinking marker'
  answer=extract(raw)
  assert r.get('exit_code')==0,r.get('error','execution did not complete')
  assert not r.get('error'),r['error']
  assert not r.get('tool_events'),'tool use'
  assert r.get('finish_reason') not in ['length','max_tokens'],'truncated API response'
  row['answer_json']=answer
  row['transcription']=answer['rows']==want['rows']
  for k in ['paid_total','largest_paid_id','unknown_invoice_date']:row[k]=answer[k]==want[k]
  row['all_correct']=all(row[k] for k in ['transcription','paid_total','largest_paid_id','unknown_invoice_date'])
  row['final_channel_complete']=row.get('thinking_boundary_present',True)
  # Distinguish arithmetic in the answer from arithmetic by a regular program on transcribed rows.
  trans=answer['rows'];paid=[x for x in trans if x['status']=='支払済']
  row['program_total']=sum(x['count']*x['unit_price'] for x in paid)
  row['program_total_correct']=row['program_total']==want['paid_total']
  row['answer_total_consistent_with_rows']=answer['paid_total']==row['program_total']
 except Exception as e:row['error']=str(e)
 row['expected_total']=want['paid_total']
 if row['backend']=='minicpm':
  m=re.search(r'Generation:\s*([\d.]+) t/s',r.get('answer',''))
  if m:row['generation_tps']=float(m.group(1))
 rows.append(row)
groups=[]
for base in [True,False]:
 keys=sorted(set((r['backend'],r['format'],r['thinking']) for r in rows if (r['case']=='base')==base))
 for key in keys:
  xs=[r for r in rows if (r['case']=='base')==base and (r['backend'],r['format'],r['thinking'])==key]
  times=[r['elapsed_s'] for r in xs if r.get('elapsed_s') is not None]
  g={'set':'base' if base else 'variants','backend':key[0],'format':key[1],'thinking':key[2],'n':len(xs),'planned_n':3 if base else 10}
  for k in ['transcription','paid_total','largest_paid_id','unknown_invoice_date','all_correct','program_total_correct','final_channel_complete']:g[k]=sum(r.get(k,False) for r in xs)
  g['format_notes']=[{'source':r['source'],'note':r['format_note']} for r in xs if r.get('format_note')]
  g.update(elapsed_mean_s=statistics.mean(times),elapsed_sample_sd_s=statistics.stdev(times) if len(times)>1 else None,errors=[r['source']+': '+r['error'] for r in xs if r.get('error')],returned_totals=[r.get('answer_json',{}).get('paid_total') for r in xs])
  rss=[r['maximum_rss_bytes'] for r in xs if r.get('maximum_rss_bytes')]
  if rss:g.update(rss_min_bytes=min(rss),rss_max_bytes=max(rss))
  groups.append(g)
result={'groups':groups,'individual':rows,'complete':len(rows)==74 and all(g['n']==g['planned_n'] for g in groups)}
(ROOT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
for g in groups:print(g['set'],g['backend'],g['format'],g['thinking'],f"{g['n']}/{g['planned_n']}",f"rows={g['transcription']} total={g['paid_total']} max={g['largest_paid_id']} all={g['all_correct']}",f"{g['elapsed_mean_s']:.2f}s",g['errors'])
print('Complete:',result['complete'])
