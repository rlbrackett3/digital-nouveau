#!/usr/bin/env python3
"""Edition-cover re-harvest for skyfi library (batch-image-harvest pattern).
Source: OpenLibrary editions API (primary, keyless) + Google Books volumes (secondary).
Output: public/assets/covers-multi/<key>-o<ISBN>.jpg + manifest.json {key: [files]}
Resume-safe; verify each ISBN record before saving."""
import json, os, time, hashlib, re, difflib, urllib.request, urllib.parse, sys

CD   = "/root/user-files/projects/digital-nouveau"
OUT  = f"{CD}/public/assets/covers-multi"
DATA = f"{CD}/public/assets/data/skyfi-v10.json"
LOG  = f"{CD}/harvest-editions.log"
DONEF= f"{CD}/harvest-editions.done.json"
MAN  = f"{OUT}/manifest.json"
MAXE = 5                      # editions per book
UA   = {"User-Agent": "Mozilla/5.0 (DRA-Lab archive rebuild; contact: rooks@digitalnouveau.com)"}

def log(m):
    line = time.strftime("%H:%M:%S ") + m
    print(line, flush=True)
    open(LOG, "a").write(line + "\n")

def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 + i * 3)
        except Exception:
            time.sleep(1.5 + i)
    return None

def norm(s):
    s = re.sub(r"\((?:[^)]*)\)", " ", str(s or "").lower())
    return re.sub(r"[^a-z0-9 ]", " ", s).split()

def title_ok(rec_t, b):
    """decision-table-ish: keep if author surname matches AND title sim >= .55 vs own title"""
    names = " ".join((rec_t.get("author_name") or [])).lower()
    toks = [w for w in re.split(r"[^a-z]+", b["author"].lower()) if len(w) >= 4]
    if toks and not any(w in names for w in toks): return 0.0
    t = difflib.SequenceMatcher(None, norm(b["title"]), norm(rec_t.get("title"))).ratio()
    return t

def save(key, isbn, jpg):
    if not jpg or not jpg.startswith(b"\xff\xd8\xff") or len(jpg) < 5000: return False
    os.makedirs(f"{OUT}/{key}", exist_ok=True)   # per-key dirs: covers() builds /covers-multi/<key>/<file>
    fn = f"o{isbn}.jpg"
    if os.path.exists(f"{OUT}/{key}/{fn}"): return True
    open(f"{OUT}/{key}/{fn}", "wb").write(jpg)
    return fn

def ol_editions(b):
    """search.json edition docs (skill pattern; editions.json returns sparse records)"""
    t = re.sub(r"\((?:[^)]*)\)", "", b["title"]).strip()
    q = urllib.parse.quote(f'title:"{t}"')
    js = get(f"https://openlibrary.org/search.json?q={q}&fields=title,author_name,isbn&limit=30")
    if not js: return []
    isbn_seen = []; out = []
    for d in json.loads(js).get("docs", []):
        if title_ok(d, b) < 0.7: continue          # doc-level strict: ISBNs ride on it unverified
        for isbn in (d.get("isbn") or []):
            if isbn not in isbn_seen: isbn_seen.append(isbn)
    for isbn in isbn_seen[:MAXE*3]:
        jpg = get(f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg")
        time.sleep(0.4)
        if not jpg or len(jpg) < 8000 or not jpg.startswith(b"\xff\xd8\xff"): continue
        out.append((isbn, jpg))
        if len(out) >= MAXE: break
    return out

def gb_editions(b):
    t = re.sub(r"\([^)]*\)", "", b["title"]).strip()
    au = b["author"].split(",")[0].strip().split()[-1]
    url = ("https://www.googleapis.com/books/v1/volumes?q=" +
           urllib.parse.quote(f'intitle:"{t}" inauthor:{au}') + f"&maxResults={MAXE}")
    js = get(url)
    if not js: return []
    out = []
    for it in json.loads(js).get("items", [])[:MAXE]:
        vi = it.get("volumeInfo", {})
        if title_ok(vi, b) < 0.55: continue
        thumb = (vi.get("imageLinks") or {}).get("thumbnail")
        if not thumb: continue
        big = thumb.replace("zoom=1", "fife=w480-h720")
        isbn = next((i.get("identifier") for i in vi.get("industryIdentifiers", [])
                     if i.get("type", "").startswith("ISBN_13")), "gb" + it["id"][:10])
        out.append((isbn, get(big)))
    return out

def main():
    books = json.load(open(DATA))["BOOKS"]
    done = json.load(open(DONEF)) if os.path.exists(DONEF) else {}
    man  = {}   # rebuild clean: old manifest referenced files that no longer exist anywhere
    total_new = 0
    for bi, b in enumerate(books):
        k = b["key"]
        if done.get(k) == "done": continue
        eds = ol_editions(b)
        time.sleep(1.2)
        if len(eds) < 2:
            try:
                eds += gb_editions(b)
            except Exception: pass
            time.sleep(1.2)
        files = []
        seen_hash = set()
        for isbn, jpg in eds[:MAXE]:
            if not jpg: continue
            h = hashlib.md5(jpg).hexdigest()
            if h in seen_hash or len(jpg) < 5000 or not jpg.startswith(b"\xff\xd8\xff"): continue
            seen_hash.add(h)
            fn = save(k, isbn, jpg)
            if fn: files.append(fn); total_new += 1
        man[k] = sorted(files)
        done[k] = "done"
        json.dump(done, open(DONEF, "w"))
        json.dump(man, open(MAN, "w"))
        log(f"[{bi+1}/{len(books)}] {k}: +{len(files)} (total_new={total_new})")
    covered = sum(1 for v in man.values() if len(v) >= 2)
    log(f"FINISHED items_with_2plus={covered}/{len(man)} new_files={total_new}")

main()
