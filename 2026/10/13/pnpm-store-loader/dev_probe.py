#!/usr/bin/env python3
"""Start and stop only the experiment's own DEV server, and capture its response."""
import argparse
import datetime
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import urllib.error
import urllib.request
from runner import Experiment, SOURCE


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('work_dir',type=Path)
    parser.add_argument('case')
    parser.add_argument('--port',type=int,required=True)
    parser.add_argument('--playwright-path')
    args=parser.parse_args()
    exp=Experiment(args.work_dir,'toolchain-node24.json')
    root=exp.work/'projects'/('blog-'+args.case)
    label='blog-'+args.case+'-dev'
    url=f'http://127.0.0.1:{args.port}/articles/pnpm-store-loader'
    logfile=exp.logs/(label+'.log')
    if logfile.exists(): raise FileExistsError(logfile)
    started=time.perf_counter()
    result={'label':label,'timestamp':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
            'url':url,'cwd':str(root),'status':None,'exit_code':None}
    with logfile.open('w') as out:
        process=subprocess.Popen([exp.pnpm,'dev','--host','127.0.0.1','--port',str(args.port)],
                cwd=root,env=exp.env|{'SHARP_IGNORE_GLOBAL_LIBVIPS':'1'},stdout=out,stderr=subprocess.STDOUT,
                start_new_session=True)
        try:
            while time.perf_counter()-started<120:
                if process.poll() is not None and process.returncode != 0:
                    result['exit_code']=process.returncode
                    break
                try:
                    with urllib.request.urlopen(url,timeout=10) as response:
                        result['status']=response.status
                        (exp.logs/(label+'.html')).write_bytes(response.read())
                    break
                except urllib.error.HTTPError as error:
                    result['status']=error.code
                    (exp.logs/(label+'.html')).write_bytes(error.read())
                    break
                except (urllib.error.URLError,TimeoutError):
                    time.sleep(0.3)
            result['seconds_to_response_or_exit']=round(time.perf_counter()-started,3)
            if result['status']==200 and args.playwright_path:
                browser=exp.run(label+'-browser',[exp.node,SOURCE/'browser.cjs'],root,timeout=90,extra_env={
                    'PLAYWRIGHT_PATH':args.playwright_path,'PROBE_URL':url,
                    'PROBE_OUTPUT':str(exp.work/'screenshots'/label)})
                result['browser_exit_code']=browser['exit_code']
        finally:
            if process.poll() is None:
                os.killpg(process.pid,signal.SIGTERM)
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid,signal.SIGKILL)
                    process.wait()
            elif process.returncode == 0:
                # Astro 7 can detach a daemon in an agent environment. A successful
                # launcher exit is not a stopped server; use its project-scoped API.
                stopped=subprocess.run([exp.pnpm,'exec','astro','dev','stop'],cwd=root,env=exp.env,
                                       capture_output=True,text=True,timeout=30)
                (exp.logs/(label+'-stop.log')).write_text(stopped.stdout+stopped.stderr)
                result['cleanup_exit_code']=stopped.returncode
    (exp.logs/(label+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)
    print(logfile.read_text(errors='replace')[-2600:],flush=True)


if __name__=='__main__':
    main()
