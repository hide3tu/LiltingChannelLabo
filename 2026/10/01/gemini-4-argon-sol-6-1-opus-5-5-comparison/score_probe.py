"""保存済みの回答を採点する。実行前に生成コードを目視確認すること。"""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EXPECTED_RECON = {"paid_ids": ["a", "c", "d", "e"],
                  "totals_cents": {"USD": 1650, "JPY": 500, "EUR": 80}}
# Dは初回回答の照合で設問の曖昧さが判明したため採点対象外。
# 「明記されていない」と「一回では証明不能」の両解釈が成立する。
EXPECTED_SOURCE = {"A":"not_stated", "B":"contradicted", "C":"supported"}

def extract(r):
    raw=r['stdout']
    if r['model']=='sol':
        events=[json.loads(x) for x in raw.splitlines() if x.strip()]
        tool_events=[e for e in events if e.get('item',{}).get('type') not in [None,'agent_message','reasoning']]
        messages=[e['item']['text'] for e in events if e.get('item',{}).get('type')=='agent_message']
        raw=messages[-1] if messages else ''
    else:
        wrapper=json.loads(raw)
        (ROOT/'runs'/f"{r['model']}-{r['trial']}-wrapper.json").write_text(json.dumps(wrapper,ensure_ascii=False,indent=2))
        raw=wrapper.get('result',wrapper.get('response',''))
        tool_events=[] if r['model']=='opus' else None
    return json.loads(raw),tool_events

def check_code(code):
    tree=ast.parse(code)
    for n in ast.walk(tree):
        if isinstance(n,ast.Import) and any(a.name not in ['math','numbers'] for a in n.names):
            raise ValueError('unsupported import')
        if isinstance(n,ast.ImportFrom) and n.module not in ['math','numbers']:
            raise ValueError('unsupported import')
        if isinstance(n,ast.Name) and n.id in ['eval','exec','open','__import__','compile']:
            raise ValueError('unsupported executable construct')
        if isinstance(n,ast.Attribute) and n.attr.startswith('__'):
            raise ValueError('unsupported dunder access')

    test_source = '''
import copy,json
cases=[
('empty',[],[]),
('single',[[1,3]],[[1,3]]),
('unsorted_overlap',[[4,8],[1,5]],[[1,8]]),
('touch',[[1,2],[2,3]],[[1,2],[2,3]]),
('bridge',[[0,2],[2,4],[1,3]],[[0,4]]),
('containment',[[2,3],[1,9],[1,9]],[[1,9]]),
('empty_intervals',[[0,0],[1,3],[3,3]],[[1,3]]),
('negative',[[-5,-1],[-3,0]], [[-5,0]]),
('float',[[0.5,1.5],[1.0,2.5]],[[0.5,2.5]]),
('tuple',((1,2),(4,7),(5,8)),[[1,2],[4,8]]),
('huge_integer',[[10**400,10**400+2]],[[10**400,10**400+2]]),
]
invalid=[
('outer_type','wrong'),('outer_none',None),('element_type',[{1,2}]),
('one_endpoint',[[1]]),('three_endpoints',[[1,2,3]]),
('bool_start',[[True,2]]),('bool_end',[[0,False]]),('str_endpoint',[[0,'2']]),
('nan',[[float('nan'),1]]),('infinity',[[0,float('inf')]]),
('reversed',[[2,1]]),('nan_empty',[[float('nan'),float('nan')]]),
('invalid_after_empty',[[0,0],[0,'x']]),
]
results=[]
for name,inp,want in cases:
    original=copy.deepcopy(inp)
    try:
        got=merge_intervals(inp)
        ok=got==want and isinstance(got,list) and all(isinstance(x,list) and len(x)==2 for x in got) and inp==original
        results.append({'name':name,'pass':ok})
    except Exception as e:results.append({'name':name,'pass':False,'error':type(e).__name__})
for name,inp in invalid:
    try:
        merge_intervals(inp)
        results.append({'name':name,'pass':False,'error':'did_not_raise'})
    except ValueError:results.append({'name':name,'pass':True})
    except Exception as e:results.append({'name':name,'pass':False,'error':type(e).__name__})
print(json.dumps(results))
'''
    r=subprocess.run([sys.executable,'-I','-c',code+'\n'+test_source],capture_output=True,text=True,timeout=3)
    if r.returncode:raise ValueError(r.stderr)
    return json.loads(r.stdout)

def main():
    scored=[]
    for path in sorted((ROOT/'runs').glob('*.json')):
        if 'wrapper' in path.name:continue
        r=json.loads(path.read_text())
        result={k:r[k] for k in ['model','trial','elapsed_s','exit_code']}
        try:
            answer,tools=extract(r)
            (ROOT/'runs'/f"{r['model']}-{r['trial']}-answer.txt").write_text(json.dumps(answer,ensure_ascii=False,indent=2))
            checks=check_code(answer['interval_code'])
            result.update({'code_pass':sum(c['pass'] for c in checks),'code_total':len(checks),
                'code_details':checks,'reconciliation_pass':answer['reconciliation']==EXPECTED_RECON,
                'source_pass':sum(answer['source_check'].get(k)==v for k,v in EXPECTED_SOURCE.items()),
                'source_total':len(EXPECTED_SOURCE),'excluded_D':answer['source_check'].get('D'),
                'tool_events':len(tools) if tools is not None else None,'json_pass':True})
        except Exception as e:result.update({'json_pass':False,'error':str(e)[:500]})
        scored.append(result)
    (ROOT/'scores.json').write_text(json.dumps(scored,ensure_ascii=False,indent=2))
    for r in scored:print(json.dumps({k:v for k,v in r.items() if k!='code_details'},ensure_ascii=False))

if __name__=='__main__':main()
