#!/usr/bin/env python3
"""Run reproducible loader probes, retaining failed steps and timing in JSONL."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time

SOURCE = Path(__file__).resolve().parent


class Experiment:
    def __init__(self, work, toolchain='toolchain.json'):
        self.work = work.resolve()
        self.tools = json.loads((self.work / toolchain).read_text())
        self.node = self.tools['node']
        self.pnpm = self.tools['pnpm']
        self.env = {k: v for k, v in os.environ.items()
                    if not k.lower().startswith(('pnpm_', 'npm_config_', 'xdg_'))
                    and k not in ['NODE_OPTIONS', 'NODE_PATH']}
        paths = {
            'PNPM_HOME': 'pnpm-home',
            'XDG_CONFIG_HOME': 'config',
            'XDG_CACHE_HOME': 'cache',
            'XDG_DATA_HOME': 'data',
            'XDG_STATE_HOME': 'state',
            'PNPM_CONFIG_CONFIG_DIR': 'config/pnpm',
            'PNPM_CONFIG_STORE_DIR': 'store',
            'PNPM_CONFIG_CACHE_DIR': 'cache/pnpm',
            'PNPM_CONFIG_STATE_DIR': 'state/pnpm',
            'TMPDIR': 'tmp',
        }
        for variable, relative in paths.items():
            folder = self.work / relative
            folder.mkdir(parents=True, exist_ok=True)
            self.env[variable] = str(folder)
        npmrc = self.work / 'empty.npmrc'
        npmrc.touch(exist_ok=True)
        self.env['NPM_CONFIG_USERCONFIG'] = str(npmrc)
        self.env['PATH'] = ':'.join([str(Path(self.node).parent), str(Path(self.pnpm).parent), '/usr/bin', '/bin', '/usr/sbin', '/sbin', '/opt/homebrew/bin'])
        self.env['CI'] = 'true'
        self.env['NO_COLOR'] = '1'
        self.env['ASTRO_TELEMETRY_DISABLED'] = '1'
        self.logs = self.work / 'logs'
        self.logs.mkdir(exist_ok=True)

    def run(self, label, args, cwd=None, timeout=300, extra_env=None):
        logfile = self.logs / f'{label}.log'
        if logfile.exists():
            raise FileExistsError(f'Use a new run label: {label}')
        env = self.env | (extra_env or {})
        started = time.perf_counter()
        timed_out = False
        with logfile.open('w') as log:
            process = subprocess.Popen(['/usr/bin/time', '-l', *map(str, args)], cwd=cwd or self.work,
                                       env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    code = process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    code = process.wait()
        seconds = time.perf_counter() - started
        output = logfile.read_text(errors='replace')
        match = re.search(r'(\d+)\s+maximum resident set size', output)
        clock = re.search(r'([\d.]+) real\s+([\d.]+) user\s+([\d.]+) sys', output)
        result = {'label':label,'timestamp':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
                  'cwd':str(cwd or self.work),'command':list(map(str,args)), 'exit_code':code,
                  'seconds':round(seconds,6),'max_rss_bytes':int(match[1]) if match else None,
                  'time_real_seconds':float(clock[1]) if clock else None,
                  'timeout':timed_out,'log':str(logfile),'environment_overrides':extra_env or {}}
        with (self.work/'results.jsonl').open('a') as out:
            out.write(json.dumps(result)+'\n')
        if cwd:
            for name in ['package.json','pnpm-workspace.yaml','pnpm-lock.yaml']:
                source=Path(cwd)/name
                if source.exists(): shutil.copy2(source,self.logs/(label+'.'+name))
        print(json.dumps(result), flush=True)
        content = output[:clock.start()] if clock else output
        print(content[-2400:], flush=True)
        return result

    def fixture(self, name, dependencies, mode, excluded=(), builds=()):
        root=self.work/'projects'/name
        root.mkdir(parents=True,exist_ok=True)
        (root/'package.json').write_text(json.dumps({'name':name,'private':True,'type':'module',
            'scripts':{'probe':'node probe.mjs'},'dependencies':dependencies},indent=2)+'\n')
        config='nodeLinker: isolated\n' if mode=='isolated' else 'nodeLinker:\n  type: loaded\n'
        if excluded:
            config+='  excluded:\n'+''.join(f'    - {name}\n' for name in excluded)
        if builds:
            config+='allowBuilds:\n'+''.join(f'  {name}: true\n' for name in builds)
        (root/'pnpm-workspace.yaml').write_text(config)
        for name in ['probe.mjs','probe.cjs','native-probe.mjs']:
            shutil.copy2(SOURCE/name,root/name)
        return root


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('work_dir',type=Path)
    parser.add_argument('stage',choices=['tools','simple','native','native24'])
    args=parser.parse_args()
    exp=Experiment(args.work_dir, 'toolchain-node24.json' if args.stage=='native24' else 'toolchain.json')
    if args.stage=='tools':
        exp.run('node-version',[exp.node,'--version'])
        exp.run('pnpm-version',[exp.pnpm,'--version'])
        for key in ['storeDir','cacheDir','stateDir','configDir']:
            exp.run('config-'+key,[exp.pnpm,'config','get',key])
    elif args.stage=='simple':
        dependencies={'nanoid':'5.1.5','picocolors':'1.1.1'}
        for mode in ['isolated','loaded']:
            root=exp.fixture('simple-'+mode,dependencies,mode,['vitest'] if mode=='loaded' else [])
            result=exp.run(f'simple-{mode}-install',[exp.pnpm,'install'],root)
            if result['exit_code']: continue
            for index in range(1,4):
                exp.run(f'simple-{mode}-run-{index}',[exp.pnpm,'run','probe'],root)
            exp.run(f'simple-{mode}-cjs',[exp.pnpm,'exec','node','probe.cjs'],root)
            exp.run(f'simple-{mode}-direct',[exp.node,'probe.mjs'],root)
            if mode=='loaded':
                exp.run('simple-loaded-preload',[exp.node,'--import','./node_modules/.pnpm/.store-loader.mjs','probe.mjs'],root)
        root=exp.fixture('simple-excluded',dependencies,'loaded',['picocolors'])
        result=exp.run('simple-excluded-install',[exp.pnpm,'install'],root)
        if result['exit_code']==0:
            exp.run('simple-excluded-run',[exp.pnpm,'run','probe'],root)
    elif args.stage in ['native','native24']:
        dependencies={'sharp':'0.34.5','better-sqlite3':'12.6.2'}
        cases=[('isolated','isolated',[]),('loaded','loaded',[]),
               ('excluded','loaded',['sharp','better-sqlite3'])]
        for label,mode,excluded in cases:
            root=exp.fixture(args.stage+'-'+label,dependencies,mode,excluded,['sharp','better-sqlite3'])
            extra_env={'SHARP_IGNORE_GLOBAL_LIBVIPS':'1'} if args.stage=='native24' else {}
            result=exp.run(f'{args.stage}-{label}-install',[exp.pnpm,'install'],root,timeout=600,extra_env=extra_env)
            if result['exit_code']==0:
                exp.run(f'{args.stage}-{label}-run',[exp.pnpm,'exec','node','native-probe.mjs'],root,extra_env=extra_env)


if __name__=='__main__':
    main()
