# add verified marker to the 4 batch-04 manifest entries written before the contract note
import sys, os, json
sys.path.insert(0, '/root/user-files/projects/digital-nouveau/_librarian/librarian-work')
from b04_lib import MAN, TODAY, _lock, _unlock

KEYS = ['pale-blue-dot-a-vision-of-the-human-future-in-space',
        'perceptrons-an-introduction-to-computational-geometry',
        'performative-architecture-beyond-instrumentality',
        'rainbows-end']
fh = _lock()
try:
    m = json.load(open(MAN))
    for k in KEYS:
        for c in m.get(k, []):
            if c.get('prov') == 'harvest' and 'verified' not in c:
                c['verified'] = f'{TODAY} via openlibrary'
                print('marked', k)
    tmp = MAN + '.tmp'
    json.dump(m, open(tmp, 'w'), indent=2, ensure_ascii=False)
    os.replace(tmp, MAN)
finally:
    _unlock(fh)
