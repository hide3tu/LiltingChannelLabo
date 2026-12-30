#!/usr/bin/env python3
"""Exercise a disposable copy of the blog, with the original lockfile preserved."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from runner import Experiment, SOURCE

CASES = {
    'isolated': None,
    'loaded': [],
    'native-excluded': ['sharp', 'better-sqlite3', 'esbuild', 'vitest', 'tesseract.js'],
    'astro-excluded': ['sharp', 'better-sqlite3', 'esbuild', 'vitest', 'tesseract.js', 'astro'],
}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('work_dir',type=Path)
    parser.add_argument('blog_source',type=Path)
    parser.add_argument('case',choices=CASES)
    parser.add_argument('stage',choices=['prepare','install','test','build','resolver'])
    parser.add_argument('--run-label')
    args=parser.parse_args()
    source=args.blog_source.resolve()
    exp=Experiment(args.work_dir,'toolchain-node24.json')
    root=exp.work/'projects'/('blog-'+args.case)
    if args.stage=='prepare':
        root.mkdir(parents=True,exist_ok=False)
        for name in ['src','public','scripts','tests']:
            # APFS copy-on-write clones remain independent when either copy changes.
            subprocess.run(['/bin/cp','-cR',str(source/name),str(root/name)],check=True)
        for name in ['package.json','pnpm-lock.yaml','astro.config.mjs','tsconfig.json','vitest.config.ts',
                     'middleware.ts','tag-map.json','vercel.json']:
            if (source/name).exists(): shutil.copy2(source/name,root/name)
        # pnpm 12 moved dependency build approvals out of package.json.
        package=json.loads((root/'package.json').read_text())
        builds=package.pop('pnpm',{}).get('onlyBuiltDependencies',[])
        (root/'package.json').write_text(json.dumps(package,ensure_ascii=False,indent=2)+'\n')
        excluded=CASES[args.case]
        config='nodeLinker: isolated\n' if excluded is None else 'nodeLinker:\n  type: loaded\n'
        if excluded: config+='  excluded:\n'+''.join(f'    - {x}\n' for x in excluded)
        config+='allowBuilds:\n'+''.join(f'  {x}: true\n' for x in builds)
        config+='  tesseract.js: false\n'
        (root/'pnpm-workspace.yaml').write_text(config)
        snapshot={name:hashlib.sha256((source/name).read_bytes()).hexdigest()
                  for name in ['package.json','pnpm-lock.yaml','astro.config.mjs']}
        (root/'source-checksums.json').write_text(json.dumps(snapshot,indent=2)+'\n')
        print(root)
    elif args.stage=='install':
        exp.run(args.run_label or 'blog-'+args.case+'-install',[exp.pnpm,'install','--frozen-lockfile'],root,
                timeout=600,extra_env={'SHARP_IGNORE_GLOBAL_LIBVIPS':'1'})
    elif args.stage=='test':
        exp.run('blog-'+args.case+'-test',[exp.pnpm,'test'],root,timeout=180,
                extra_env={'SHARP_IGNORE_GLOBAL_LIBVIPS':'1'})
    elif args.stage=='build':
        exp.run('blog-'+args.case+'-build',[exp.pnpm,'build'],root,timeout=600,
                extra_env={'SHARP_IGNORE_GLOBAL_LIBVIPS':'1'})
    elif args.stage=='resolver':
        shutil.copy2(SOURCE/'resolver-probe.mjs',root/'resolver-probe.mjs')
        exp.run('blog-'+args.case+'-resolver',[exp.pnpm,'exec','node','resolver-probe.mjs'],root)


if __name__=='__main__':
    main()
