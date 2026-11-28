# revert false-positive references-zotero-bibliography + audit empty-author accepts
import sys, os, json, re
sys.path.insert(0, '/root/user-files/projects/digital-nouveau/_librarian/librarian-work')
from b04_lib import *
from b04_lib import _lock, _unlock

KEY = 'references-zotero-bibliography'
fh = _lock()
try:
    e = json.load(open(ENR))
    removed = e.pop(KEY, None)
    tmp = ENR + '.tmp'; json.dump(e, open(tmp, 'w'), indent=2, ensure_ascii=False, sort_keys=True); os.replace(tmp, ENR)
    m = json.load(open(MAN))
    if KEY in m:
        m[KEY] = []
        tmp = MAN + '.tmp'; json.dump(m, open(tmp, 'w'), indent=2, ensure_ascii=False); os.replace(tmp, MAN)
    with open(NOTFOUND, 'a') as f:
        f.write(f"{KEY}\ttitle is a page-header artifact (References - Zotero Bibliography), not a work; OL hit was a different book ({TODAY})\n")
finally:
    _unlock(fh)
p = os.path.join(COVERS, KEY + '-v1.jpg')
if os.path.exists(p):
    os.remove(p)
# un-mark the batch line so it stays visible as NF (already marked done; leave marked, NF logged)
print('removed enrichment:', removed)

# audit: show all batch-04 enrichments accepted so far
rows = {r['key']: r for r in read_batch()}
marked = [ln.split('\t')[0][1:] for ln in open(BATCH) if ln.startswith('#')]
e = json.load(open(ENR))
print('\nAUDIT accepted so far (batch-04):')
for k in marked:
    if k in e:
        r = rows[k]
        print(f"  {k}\n    batch: {r['title']} | {r['authors']}\n    api:   {json.dumps(e[k], ensure_ascii=False)[:160]}")
