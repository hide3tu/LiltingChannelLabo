"""scores.jsonから記事の集計を再計算する。パイロットの保存失敗も別枠で残す。"""
from pathlib import Path
import csv,json,statistics
ROOT=Path(__file__).resolve().parent
rows=json.loads((ROOT/'scores.json').read_text())
summary=[]
for task in ['text','vision']:
    for backend in ['minicpm','qwen','sol','opus','deepseek','qwen-vl']:
        group=[r for r in rows if r['task']==task and r['backend']==backend and not (backend=='minicpm' and task=='text' and r['trial']==1)]
        if not group:continue
        times=[r['elapsed_s'] for r in group]
        entry={'task':task,'backend':backend,'model':group[0]['model'],'n':len(group),'trials':[r['trial'] for r in group],
               'elapsed_mean_s':statistics.mean(times),'elapsed_sample_sd_s':statistics.stdev(times) if len(times)>1 else None,
               'elapsed_all_s':times,'execution_errors':[r.get('execution_error') for r in group if r.get('execution_error')]}
        if task=='text':
            entry.update(code_passes=[r.get('code_pass') for r in group],code_total_per_trial=24,
                reconciliation_correct=sum(r.get('reconciliation_pass',False) for r in group),
                source_correct=sum(r.get('source_pass',0) for r in group),source_total=len(group)*3)
        else:
            details=[r.get('vision_details',{}) for r in group]
            entry.update(transcription_correct=sum(all(d.get(f'row_{i}_{k}',False) for i in range(5) for k in ['id','status','count','unit_price']) and d.get('row_count',False) for d in details),
                paid_total_correct=sum(d.get('paid_total',False) for d in details),
                largest_paid_id_correct=sum(d.get('largest_paid_id',False) for d in details),
                unknown_date_correct=sum(d.get('unknown_invoice_date',False) for d in details))
        if backend=='minicpm':
            rss=[r['maximum_rss_bytes'] for r in group]
            entry.update(maximum_rss_min_bytes=min(rss),maximum_rss_max_bytes=max(rss))
            entry['timing_lines']=[json.loads((ROOT/'runs'/f'{backend}-{task}-{r["trial"]}.json').read_text()).get('timing_lines') for r in group]
        summary.append(entry)
result={'excluded_pilot':{'file':'runs/minicpm-text-1.json','reason':'CLI prompt truncation produced invalid UTF-8; capture failed after model completion. Raw logs preserved, three new trials taken without changing the model/task.'},'groups':summary}
(ROOT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
with (ROOT/'summary.csv').open('w') as f:
    fields=['task','backend','n','elapsed_mean_s','elapsed_sample_sd_s','code_passes','reconciliation_correct','source_correct','transcription_correct','paid_total_correct','largest_paid_id_correct','unknown_date_correct','maximum_rss_min_bytes','maximum_rss_max_bytes']
    writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader();writer.writerows(summary)
for e in summary:print(e['task'],e['backend'],f"{e['elapsed_mean_s']:.2f} ± {e['elapsed_sample_sd_s']:.2f}s",e.get('code_passes',e.get('paid_total_correct')))
