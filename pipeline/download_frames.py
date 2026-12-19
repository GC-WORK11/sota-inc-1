"""Download frames for a frozen target manifest. Usage: python pipeline/download_frames.py targets/<file>.json outdir"""
import json, subprocess, os, sys
from concurrent.futures import ThreadPoolExecutor

rows = json.load(open(sys.argv[1]))
outdir = sys.argv[2] if len(sys.argv) > 2 else 'frames'
os.makedirs(outdir, exist_ok=True)

def one(r):
    out = os.path.join(outdir, r['fn'])
    if os.path.exists(out) and os.path.getsize(out) > 100000:
        return 'cached'
    for a in range(4):
        subprocess.run(['curl','-s','--max-time','120','-o',out+'.tmp',r['url']], capture_output=True)
        if os.path.exists(out+'.tmp') and os.path.getsize(out+'.tmp') > 100000:
            os.rename(out+'.tmp', out)
            return 'ok'
    return 'fail'

with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(one, rows))
from collections import Counter
print(Counter(res))
