"""生応答からJSONを抽出し、前回と同じ24コードケースと固定正解を採点する。
生成コードを目視確認した後で --run-code-reviewed を指定する。
"""
import argparse
import hashlib
import json
from pathlib import Path
from score_code_legacy import check_code, EXPECTED_RECON, EXPECTED_SOURCE
ROOT=Path(__file__).resolve().parent

def extract(raw,task):
    keys={'interval_code','reconciliation','source_check'} if task=='text' else {'rows','paid_total','largest_paid_id','unknown_invoice_date'}
    decoder=json.JSONDecoder()
    for i,c in enumerate(raw):
        if c!='{':continue
        try:value,_=decoder.raw_decode(raw[i:])
        except json.JSONDecodeError:continue
        if isinstance(value,dict) and keys<=set(value):return value
    raise ValueError('No complete answer object')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run-code-reviewed',action='store_true')
    args=p.parse_args()
    scored=[]
    expected=json.loads((ROOT/'expected-vision.json').read_text())
    for path in sorted((ROOT/'runs').glob('*.json')):
        r=json.loads(path.read_text())
        if 'backend' not in r or r.get('task')=='smoke':continue
        row={k:r.get(k) for k in ['backend','model','task','trial','elapsed_s','exit_code','maximum_rss_bytes','peak_footprint_bytes','response_model','finish_reason']}
        try:
            answer=extract(r.get('answer',''),r['task'])
            row['answer_json_complete']=True
            (ROOT/'runs'/f'{path.stem}.answer.json').write_text(json.dumps(answer,ensure_ascii=False,indent=2))
            if r['task']=='text':
                code=answer['interval_code']
                (ROOT/'runs'/f'{path.stem}.generated.py').write_text(code)
                row['reconciliation_pass']=answer['reconciliation']==EXPECTED_RECON
                row['source_details']={k:answer['source_check'].get(k)==v for k,v in EXPECTED_SOURCE.items()}
                row['source_pass']=sum(row['source_details'].values())
                row['source_total']=len(EXPECTED_SOURCE)
                if args.run_code_reviewed:
                    try:
                        reviewed=json.loads((ROOT/"code-review.json").read_text())
                        digest=hashlib.sha256(code.encode()).hexdigest()
                        if reviewed.get(f"{path.stem}.generated.py")!=digest:
                            raise ValueError("generated code has not been reviewed")
                        checks=check_code(code)
                        row.update(code_pass=sum(c['pass'] for c in checks),code_total=len(checks),code_details=checks)
                    except Exception as e:row.update(code_pass=0,code_total=24,code_error=type(e).__name__+': '+str(e))
                else:row['code_status']='pending manual review'
            else:
                rows=answer.get('rows',[])
                details={}
                for i,want in enumerate(expected['rows']):
                    for k,v in want.items():details[f'row_{i}_{k}']=i<len(rows) and rows[i].get(k)==v
                for k in ['paid_total','largest_paid_id','unknown_invoice_date']:details[k]=answer.get(k)==expected[k]
                details['row_count']=len(rows)==len(expected['rows'])
                row.update(vision_pass=sum(details.values()),vision_total=len(details),vision_details=details)
        except Exception as e:row.update(answer_json_complete=False,error=type(e).__name__+': '+str(e))
        if r.get('error'):row['execution_error']=r['error']
        if r.get('backend')=='sol':row['tool_event_count']=len(r.get('tool_events',[]))
        scored.append(row)
    (ROOT/'scores.json').write_text(json.dumps(scored,ensure_ascii=False,indent=2))
    for row in scored:print(json.dumps({k:v for k,v in row.items() if not k.endswith('_details')},ensure_ascii=False))

if __name__=='__main__':main()
