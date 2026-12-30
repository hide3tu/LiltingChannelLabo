"""固定seedで表を作成。正解はモデル呼び出し前に通常の整数演算で確定する。"""
from pathlib import Path
import random,json,hashlib,shutil
ROOT=Path(__file__).resolve().parent
rng=random.Random(20261013)
base=json.loads((ROOT.parent/'expected-vision.json').read_text())
prompt=(ROOT.parent/'prompt-vision.txt').read_text()
cases={'base':base}
for n in range(1,11):
 rows=[{'id':f'{chr(65+i)}-{n:02d}','status':s,'count':rng.randint(1,9),'unit_price':rng.randrange(125,1976,25)} for i,s in enumerate(['支払済']*(1+(n%4))+(['取消','未払い']*3)[:5-(1+n%4)])]
 rng.shuffle(rows)
 paid=[r for r in rows if r['status']=='支払済']
 products=[r['count']*r['unit_price'] for r in paid]
 assert products.count(max(products))==1
 cases[f'v{n:02d}']={'rows':rows,'paid_total':sum(products),'largest_paid_id':max(paid,key=lambda r:r['count']*r['unit_price'])['id'],'unknown_invoice_date':None}
for case,want in cases.items():
 folder=ROOT/'inputs'/case;folder.mkdir(exist_ok=True)
 (folder/'expected.json').write_text(json.dumps(want,ensure_ascii=False,indent=2))
 (folder/'image.txt').write_text(prompt)
 shared=prompt.replace('画像の表','以下のデータ').replace('画像に日付','入力に日付')
 data='ID | 状態 | 個数 | 単価（円）\n'+'\n'.join(f"{r['id']} | {r['status']} | {r['count']} | {r['unit_price']}" for r in want['rows'])
 (folder/'text.txt').write_text(shared+'\n'+data+'\n')
 (folder/'json.txt').write_text(shared+'\n'+json.dumps({'rows':want['rows']},ensure_ascii=False,indent=2)+'\n')
 if case=='base':
  shutil.copyfile(ROOT.parent/'vision-table.png',folder/'table.png')
  shutil.copyfile(ROOT.parent/'vision-table.svg',folder/'table.svg')
  continue
 source=(ROOT.parent/'vision-table.svg').read_text()
 start=source.index('<g font-size="28">');end=source.index('</g>',start)
 block='<g font-size="28">\n'
 for i,r in enumerate(want['rows']):
  y=251+68*i
  for x,value in [(75,r['id']),(305,r['status']),(585,r['count']),(745,f"{r['unit_price']:,}")]:
   block+=f'<text x="{x}" y="{y}">{value}</text>'
  block+='\n'
 (folder/'table.svg').write_text(source[:start]+block+source[end:])
(ROOT/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2))
print('Saved 11 cases, 10 new tables; exact totals:',[x['paid_total'] for x in cases.values()])
