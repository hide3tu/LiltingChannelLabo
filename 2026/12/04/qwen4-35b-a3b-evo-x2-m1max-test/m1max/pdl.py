#!/usr/bin/env python3
"""parallel ranged download with curl. usage: pdl.py REPO FILE OUTDIR [workers]
chunk state kept in OUT.parts/ so it resumes; verifies sha256 from HF API."""
import sys, os, json, subprocess, urllib.request, hashlib, concurrent.futures as cf
repo, fn, outdir = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 8
meta = {x['path']: x for x in json.load(urllib.request.urlopen(f'https://huggingface.co/api/models/{repo}/tree/main'))}[fn]
size = meta['size']; sha = meta.get('lfs', {}).get('oid')
url = f'https://huggingface.co/{repo}/resolve/main/{fn}'
out = os.path.join(outdir, fn); pd = out + '.parts'; os.makedirs(pd, exist_ok=True)
CH = 512 * 1024 * 1024
chunks = [(i, s, min(s + CH, size) - 1) for i, s in enumerate(range(0, size, CH))]
def get(c):
    i, s, e = c; p = os.path.join(pd, f'{i:05d}'); n = e - s + 1
    for t in range(20):
        have = os.path.getsize(p) if os.path.exists(p) else 0
        if have == n: return i
        if have > n: os.remove(p); have = 0
        subprocess.run(['curl', '-sL', '--speed-limit', '500000', '--speed-time', '20', '-r', f'{s+have}-{e}', '-o', '-', url],
                       stdout=open(p, 'ab'))
    raise RuntimeError(f'chunk {i} failed')
done = 0
with cf.ThreadPoolExecutor(W) as ex:
    for i in ex.map(get, chunks):
        done += 1
        if done % 10 == 0 or done == len(chunks): print(f'{fn}: {done}/{len(chunks)} chunks', flush=True)
h = hashlib.sha256()
with open(out, 'wb') as f:
    for i, _, _ in chunks:
        with open(os.path.join(pd, f'{i:05d}'), 'rb') as g:
            while b := g.read(1 << 24): f.write(b); h.update(b)
ok = (h.hexdigest() == sha)
print(fn, 'size', os.path.getsize(out), 'expected', size, 'sha_ok', ok, flush=True)
if ok:
    import shutil; shutil.rmtree(pd)
else: sys.exit(1)
