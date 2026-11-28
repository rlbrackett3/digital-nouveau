# audit accepted batch-04 rows against batch lines
import sys, os, json
sys.path.insert(0, '/root/user-files/projects/digital-nouveau/_librarian/librarian-work')
from b04_lib import ENR, BATCH

rows = {}
for ln in open(BATCH):
    k = ln.lstrip('#').split('\t')[0]
    parts = ln.lstrip('#').rstrip('\n').split('\t')
    if len(parts) >= 3:
        rows[k] = (parts[1], parts[2])
e = json.load(open(ENR))
for ln in open(BATCH):
    if not ln.startswith('#'):
        continue
    k = ln.split('\t')[0][1:]
    if k in e:
        t, a = rows[k]
        print(f"{k}\n  batch: {t} | {a}\n  api:   {json.dumps(e[k], ensure_ascii=False)[:180]}")
