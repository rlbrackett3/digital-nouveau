#!/usr/bin/env python3
"""Book-cover harvest for /books KB area (batch-image-harvest pattern).
Input: public/assets/data/refs-v1.json entries type==book.
Output: public/assets/covers-books/<key>-o<ISBN>.jpg or <key>-g<VOLID>.jpg + manifest.json
Resume-safe via done file; verify every source id against its record before saving."""
import json, os, re, time, hashlib, difflib, urllib.request, urllib.parse

CD   = "/root/user-files/projects/digital-nouveau"
REFS = f"{CD}/public/assets/data/refs-v1.json"
OUT  = f"{CD}/public/assets/covers-books"
MAN  = f"{OUT}/manifest.json"
DONEF= f"{CD}/harvest-books-covers.done.json"
LOG  = f"{CD}/harvest-books-covers.log"
UA   = {"User-Agent": "Mozilla/5.0 (DRA-Lab archive rebuild; contact: rooks@digitalnouveau.com)"}

def log(m):
    line = time.strftime("%H:%M:%S ") + m
    print(line, flush=True); open(LOG, "a").write(line + "\n")

def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 + i * 3)
        except Exception:
            time.sleep(2 + i * 3)
    return None

def clean_title(t):
    return re.sub(r"\s*\((?:[^)]*)\)\s*", " ", t).strip()

def toks(s):
    return {w for w in re.sub(r"[^a-z ]", " ", s.lower()).split() if len(w) >= 4}

def title_ok(cand, ref):
    return difflib.SequenceMatcher(None, cand.lower(), ref.lower()).ratio() >= 0.6

def author_ok(names, cand_authors):
    joined = " ".join(a if isinstance(a, str) else str(a) for a in (cand_authors or [])).lower()
    ct = toks(joined)
    return any(toks(n) & ct for n in names)

def img_ok(b):
    if not b or len(b) < 4096: return False
    return b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n"

def ol_try(ref, isbns_seen):
    """OpenLibrary plain-phrase search -> verified candidate -> cover.
    Returns (id_tag, bytes) or None."""
    t = clean_title(ref["title"])
    queries=[f'"{t}"', " ".join(t.split()[:5]), re.split(r"[:,—-]", t)[0].strip()]
    docs=[]
    for q in dict.fromkeys(x for x in queries if len(x)>5):
        data = get("https://openlibrary.org/search.json?q=" + urllib.parse.quote(q)
                   + "&fields=title,author_name,isbn,cover_i,first_publish_year&limit=12")
        if data:
            try: docs = json.loads(data).get("docs", [])
            except Exception: docs = []
        if docs: break
    try: ry = int(ref["year"])
    except Exception: ry = None
    cands = []
    for d in docs:
        ct = d.get("title", "")
        r = difflib.SequenceMatcher(None, ct.lower(), t.lower()).ratio()
        if r < 0.65: continue
        py = d.get("first_publish_year")
        dy = None if (ry is None or not py) else py - ry
        if dy is not None and not (-20 <= dy <= 5): continue   # allow older first-editions
        if ref["authors"] and d.get("author_name"):
            if not author_ok(ref["authors"], d.get("author_name")): continue
        score = r - 0.01 * abs(dy or 0)
        cands.append((score, d))
    if not cands: return None
    cands.sort(key=lambda x: -x[0])
    for _, d in cands[:3]:
        isbn = next((i.split(":")[0] for i in (d.get("isbn") or []) if i), None)
        if isbn and isbn not in isbns_seen:
            isbns_seen.add(isbn)
            time.sleep(1.2)
            v = get(f"https://openlibrary.org/search.json?isbn={isbn}&fields=title,author_name")
            if v:
                try: vd = json.loads(v).get("docs", [])
                except Exception: vd = []
                if not vd or not title_ok(vd[0].get("title", ""), t): continue
            time.sleep(0.4)
            img = get(f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg")
            if img_ok(img): return ("o" + isbn, img)
        cid = d.get("cover_i")
        if cid:
            time.sleep(0.4)
            img = get(f"https://covers.openlibrary.org/b/id/{cid}-L.jpg")
            if img_ok(img): return ("c" + str(cid), img)
    return None

def gb_try(ref):
    """Google Books fallback (keyless; expect 429s, just skip)."""
    q = f'intitle:"{clean_title(ref["title"])}"'
    if ref["authors"]:
        q += f' inauthor:"{ref["authors"][0].split()[-1]}"'
    data = get("https://www.googleapis.com/books/v1/volumes?q=" + urllib.parse.quote(q) + "&maxResults=5")
    if not data: return None
    try: items = json.loads(data).get("items", [])
    except Exception: return None
    for it in items:
        vi = it.get("volumeInfo", {})
        if not title_ok(vi.get("title", ""), ref["title"]): continue
        if ref["authors"] and vi.get("authors") and not author_ok(ref["authors"], vi.get("authors")): continue
        thumb = (vi.get("imageLinks") or {}).get("thumbnail")
        if not thumb: continue
        url = thumb.replace("zoom=1", "fife=w480-h720").replace("http:", "https:")
        time.sleep(0.4)
        img = get(url)
        if img_ok(img): return it["id"], img
    return None

def main():
    os.makedirs(OUT, exist_ok=True)
    refs = [r for r in json.load(open(REFS))["REFS"] if r["type"] == "book"]
    done = json.load(open(DONEF)) if os.path.exists(DONEF) else {}
    man  = json.load(open(MAN)) if os.path.exists(MAN) else {}
    seen_hashes = set()
    for f in os.listdir(OUT):
        if f.endswith(".jpg"):
            seen_hashes.add(hashlib.md5(open(os.path.join(OUT, f), "rb").read()).hexdigest())
    log(f"start: {len(refs)} books, {len(done)} already done")
    for ref in refs:
        key = ref["key"]
        if man.get(key): continue  # backfill runs retry prior misses
        got = None
        isbns_seen = set()
        r1 = ol_try(ref, isbns_seen)
        if r1: got = r1  # ol_try returns (tag+id, bytes)
        if not got:
            time.sleep(1.2)
            r2 = gb_try(ref)
            if r2: got = ("g" + r2[0], r2[1])
        if got and img_ok(got[1]):
            h = hashlib.md5(got[1]).hexdigest()
            if h in seen_hashes:
                log(f"{key}: DUP-HASH (placeholder?) skip")
            else:
                path = os.path.join(OUT, f"{key}-{got[0]}.jpg")
                open(path, "wb").write(got[1])
                seen_hashes.add(h)
                man.setdefault(key, []).append(os.path.basename(path))
                log(f"{key}: saved {got[0]} ({len(got[1])} bytes)")
        else:
            log(f"{key}: NO COVER")
        done[key] = True
        json.dump(done, open(DONEF, "w"))
        json.dump(man, open(MAN, "w"), indent=1)
        time.sleep(1.2)
    have = sum(1 for r in refs if man.get(r["key"]))
    log(f"FINISH: {have}/{len(refs)} books with covers")

main()
