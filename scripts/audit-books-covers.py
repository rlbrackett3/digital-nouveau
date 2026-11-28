#!/usr/bin/env python3
"""Audit saved book covers: re-verify each file's embedded source id against its record."""
import json, os, re, time, difflib, urllib.request

CD="/root/user-files/projects/digital-nouveau"
UA={"User-Agent":"Mozilla/5.0 (DRA archive audit)"}
refs={r["key"]:r for r in json.load(open(f"{CD}/public/assets/data/refs-v1.json"))["REFS"] if r["type"]=="book"}
man=json.load(open(f"{CD}/public/assets/covers-books/manifest.json"))

def get(u):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20))
    except Exception as e: return {"__err":str(e)}

bad=[]
for key,files in sorted(man.items()):
    for f in files:
        m=re.match(rf"^{re.escape(key)}-([a-z])(.+)\.jpg$",f)
        if not m: bad.append((key,f,"NAME")); continue
        tag,sid=m.group(1),m.group(2)
        sid2=sid[1:] if (sid and sid[0]==tag) else sid  # tolerate double-prefix from v1 run
        if tag=="o":
            d=get(f"https://openlibrary.org/search.json?isbn={sid2}&fields=title,author_name")
            time.sleep(1.0)
        elif tag=="c":
            d=get(f"https://openlibrary.org/search.json?cover_i={sid2}&fields=title,author_name")
            time.sleep(1.0)
        else:  # g = google volume id
            d=get(f"https://www.googleapis.com/books/v1/volumes/{sid2}")
            time.sleep(1.5)
            vi=d.get("volumeInfo") or {}
            d={"docs":[vi]} if vi else d
        docs=d.get("docs") if isinstance(d,dict) else None
        if not docs: bad.append((key,f,"NORECORD "+str(d.get("__err",""))[:40])); continue
        t=difflib.SequenceMatcher(None,docs[0].get("title","").lower(),refs[key]["title"].lower()).ratio()
        ok=t>=0.6
        print(f"{'OK ' if ok else 'BAD'} {key[:42]:42s} '{docs[0].get('title','')[:50]}' r={t:.2f}")
        if not ok: bad.append((key,f,"LOWRATIO"))
print("\nQUARANTINE needed:" if bad else "\nALL covers verified against records")
for b in bad: print(" ",b)
