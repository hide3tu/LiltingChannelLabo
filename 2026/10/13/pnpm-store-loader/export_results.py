#!/usr/bin/env python3
"""Export selected evidence with machine-local paths replaced by placeholders."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('work_dir',type=Path)
    args=parser.parse_args()
    work=args.work_dir.resolve()
    source=Path(__file__).resolve().parent
    output=source/'results'
    output.mkdir(exist_ok=True)

    def scrub(text):
        text=text.replace(str(work),'$WORK').replace(str(source),'$SOURCE')
        text=re.sub(r'/Users/[^/]+/\.volta/tools/image/node/22\.22\.0/bin/node','$NODE22',text)
        text=re.sub(r'/Users/[^/]+/\.npm/_npx/[^/]+/node_modules/playwright','$PLAYWRIGHT',text)
        return text

    records=[]
    for line in (work/'results.jsonl').read_text().splitlines():
        record=json.loads(line)
        log=Path(record['log']).read_text(errors='replace')
        match=re.search(r'([\d.]+) real\s+([\d.]+) user\s+([\d.]+) sys',log)
        if match: record['time_real_seconds']=float(match[1])
        records.append(record)
        lines=log.splitlines()
        # Full blog build logs list unrelated article slugs. Keep only its
        # completion summary, and omit minified loader source in Node errors.
        if record['label']=='blog-isolated-build':
            lines=[line for line in lines if 'page(s) built' in line or 'Complete!' in line or 'Pagefind indexed' in line]
        lines=[line for line in lines if len(line)<2000]
        (output/(record['label']+'.log')).write_text(scrub('\n'.join(lines))+'\n')
    (output/'commands.jsonl').write_text('\n'.join(scrub(json.dumps(record)) for record in records)+'\n')

    layouts={}
    for root in sorted((work/'projects').iterdir()):
        if not root.is_dir(): continue
        manifest=root/'node_modules/.pnpm/.store-manifest.json'
        item={}
        if manifest.exists():
            data=json.loads(manifest.read_text())
            item['manifest_entries']=dict(Counter('cas' if 'files' in v else v.get('resolution','workspace')
                                                  for v in data['packages'].values()))
        if root.name.startswith('simple-'):
            files=[p for p in (root/'node_modules').rglob('*') if p.is_file() and not p.is_symlink()]
            item['regular_files']=len(files)
            item['logical_bytes']=sum(p.stat().st_size for p in files)
        if item: layouts[root.name]=item
    (output/'layouts.json').write_text(json.dumps(layouts,indent=2)+'\n')
    for path in (work/'logs').glob('blog-*-dev.json'):
        (output/path.name).write_text(scrub(path.read_text()))
    daemon=work/'logs/blog-astro-excluded-dev-daemon.log'
    if daemon.exists(): (output/daemon.name).write_text(scrub(daemon.read_text()))
    print(f'Exported {len(records)} command records and {len(layouts)} layouts')


if __name__=='__main__':
    main()
