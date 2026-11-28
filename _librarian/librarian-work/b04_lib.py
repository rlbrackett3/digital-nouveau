"""Batch-04 enrichment helpers: API-only lookups, locked shared-file writes."""
import json, os, re, time, urllib.request, urllib.parse, fcntl, difflib

ROOT = '/root/user-files/projects/digital-nouveau'
ENR = os.path.join(ROOT, 'public/assets/data/books-enrichments.json')
MAN = os.path.join(ROOT, 'public/assets/covers-books/manifest.json')
COVERS = os.path.join(ROOT, 'public/assets/covers-books')
NOTFOUND = os.path.join(ROOT, '_librarian/not-found.tsv')
BATCH = os.path.join(ROOT, '_librarian/batch-04.txt')
TODAY = '2026-11-28'
UA = {'User-Agent': 'librarian-books-harvest/1.0 (library catalog enrichment; contact: rooks)'}

STOP = {'the','a','an','and','or','of','in','on','to','for','with','from','beyond',
        'toward','towards','an','as','at','by','is','its'}

def fetch(url, binary=False, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            return data if binary else json.loads(data.decode('utf-8', 'replace'))
        except Exception as e:
            if i == retries - 1:
                return None
            time.sleep(2 + 2 * i)

def norm_title(t):
    t = t.lower().replace('\u2019', "'").replace('\u2018', "'")
    t = re.sub(r"\u2019s\b|'s\b", ' ', t)
    t = re.sub(r'[^a-z0-9 ]', ' ', t)
    toks = [w for w in t.split() if w not in STOP]
    return ' '.join(toks) if toks else t.strip()

def tmatch(a, b, strict=False):
    if not a or not b:
        return False
    if a == b:
        return True
    if strict:
        return False  # no author info to corroborate: require exact normalized equality
    if a in b or b in a:
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.85

def surnames(s):
    s = re.sub(r'\b(?:ed|eds|editor|trans|with)\b', ' ', s.lower())
    parts = re.split(r'[,&;/.]| and ', s)
    out = set()
    for p in parts:
        toks = [w for w in re.findall(r'[a-z]+', p) if len(w) > 2 and w not in STOP]
        if toks:
            out.add(toks[-1])
    return out

def amatch(batch_authors, api_authors):
    if not batch_authors.strip():
        return True  # no author info in batch; title confidence carries it
    bs = surnames(batch_authors)
    if not bs:
        return True
    joined = ' '.join(' '.join(a) if isinstance(a, list) else str(a) for a in api_authors).lower()
    atoks = set(re.findall(r'[a-z]{2,}', joined))
    return bool(bs & atoks)

# ---- locked shared-file transactions ----
def _lock():
    fh = open(os.path.join(ROOT, '_librarian/.b04.lock'), 'w')
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh

def _unlock(fh):
    fcntl.flock(fh, fcntl.LOCK_UN); fh.close()

def merge_enrichment(key, record):
    fh = _lock()
    try:
        e = json.load(open(ENR))
        e[key] = record
        tmp = ENR + '.tmp'
        json.dump(e, open(tmp, 'w'), indent=2, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, ENR)
    finally:
        _unlock(fh)

def merge_manifest(key, fname, source='openlibrary'):
    fh = _lock()
    try:
        m = json.load(open(MAN))
        m[key] = [{"f": fname, "prov": "harvest", "verified": f"{TODAY} via {source}"}]
        tmp = MAN + '.tmp'
        json.dump(m, open(tmp, 'w'), indent=2, ensure_ascii=False)
        os.replace(tmp, MAN)
    finally:
        _unlock(fh)

def log_notfound(key, reason):
    fh = _lock()
    try:
        with open(NOTFOUND, 'a') as f:
            f.write(f"{key}\t{reason} ({TODAY})\n")
    finally:
        _unlock(fh)

def mark_done(key):
    fh = _lock()
    try:
        lines = open(BATCH).read().splitlines()
        for i, ln in enumerate(lines):
            if ln.split('\t')[0] == key and not ln.startswith('#'):
                lines[i] = '#' + ln
                break
        tmp = BATCH + '.tmp'
        open(tmp, 'w').write('\n'.join(lines) + '\n')
        os.replace(tmp, BATCH)
    finally:
        _unlock(fh)

def read_batch():
    rows = []
    for ln in open(BATCH):
        if ln.startswith('#') or not ln.strip():
            continue
        p = ln.rstrip('\n').split('\t')
        rows.append({'key': p[0], 'title': p[1], 'authors': p[2] if len(p) > 2 else ''})
    return rows

def ol_search(title, author):
    q = (title.split(':')[0] + ' ' + author.split('&')[0].split('.')[0].strip()).strip()
    url = ('https://openlibrary.org/search.json?q=' + urllib.parse.quote(q) +
           '&fields=title,year_first_publish,first_publish_year,author_name,isbn,key,cover_i,publisher&limit=5')
    d = fetch(url)
    time.sleep(1.5)
    return (d or {}).get('docs', [])

def cr_search(title, author):
    q = (title + ' ' + author).strip()
    url = ('https://api.crossref.org/works?query.bibliographic=' + urllib.parse.quote(q) +
           '&rows=3&mailto=librarian@behemoth.local')
    d = fetch(url)
    time.sleep(1.5)
    return (d or {}).get('message', {}).get('items', [])

def ol_publisher(work_key):
    d = fetch('https://openlibrary.org' + work_key + '.json')
    time.sleep(1.5)
    if d and d.get('publishers'):
        return d['publishers'][0]
    return None

def harvest_cover(key, isbn=None, cover_i=None):
    """Return filename on success, else None."""
    urls = []
    if isbn:
        urls.append(f'https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg')
    if cover_i:
        urls.append(f'https://covers.openlibrary.org/b/id/{cover_i}-M.jpg')
    for u in urls:
        data = fetch(u, binary=True)
        time.sleep(1.5)
        if data and len(data) > 5120 and data[:3] == b'\xff\xd8\xff':
            fname = f'{key}-v1.jpg'
            with open(os.path.join(COVERS, fname), 'wb') as f:
                f.write(data)
            return fname
    return None
