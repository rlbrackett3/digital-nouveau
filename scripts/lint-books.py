#!/usr/bin/env python3
"""Cross-library hygiene lint for the books surfaces. Run after build-books-data.py.
Exit 1 on any bleed; prints PASS/WARN lines otherwise.

Libraries (do not mix):
  /books/ SPA registry .... public/assets/data/books-v1.json + public/assets/covers-books/
  series pages ............ src/content/books/<NN-slug>/ (collection; owns /books/NN-*/ routes)
  skyfi library ........... own pages + own cover dir (outside this repo's covers-books)
  refs vault bibliographies knowledge/refs/assets/covers/ (vault git, never here)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "public/assets/data/books-v1.json")
COVERS = os.path.join(ROOT, "public/assets/covers-books")
CONTENT_BOOKS = os.path.join(ROOT, "src/content/books")

fails, warns = [], []

reg = json.load(open(DATA))["BOOKS"]
keys = [b["key"] for b in reg]

# 1) unique keys
if len(keys) != len(set(keys)):
    fails.append("duplicate registry keys")

# 2) no registry key may occupy a collection route slug
slugs = set()
if os.path.isdir(CONTENT_BOOKS):
    for name in os.listdir(CONTENT_BOOKS):
        if os.path.isdir(os.path.join(CONTENT_BOOKS, name)):
            slugs.add(name)
        elif name.endswith((".md", ".mdx")):
            slugs.add(name.rsplit(".", 1)[0])
hit = [k for k in keys if k in slugs]
if hit:
    fails.append(f"registry keys shadow collection routes: {hit}")

# 3) manifest discipline: files exist, live only in covers-books, key exists
man_path = os.path.join(COVERS, "manifest.json")
man = json.load(open(man_path)) if os.path.exists(man_path) else {}
keyset = set(keys)
for bkey, covers in man.items():
    if bkey not in keyset:
        fails.append(f"manifest key not in registry: {bkey}")
    for c in covers:
        f = c.get("f", "")
        if "/" in f or ".." in f:
            fails.append(f"cover path escapes covers dir: {bkey}/{f}")
        elif not os.path.exists(os.path.join(COVERS, f)):
            fails.append(f"manifest cover missing on disk: {f}")
        if c.get("prov") not in ("vault", "harvest", "scan", None):
            warns.append(f"unknown prov {c.get('prov')} on {bkey}")

# 4) orphan jpgs: files in covers-books not referenced by manifest
referenced = {c["f"] for cs in man.values() for c in cs}
orphans = [f for f in os.listdir(COVERS)
           if f.endswith((".jpg", ".jpeg", ".png")) and f not in referenced]
if orphans:
    warns.append(f"orphan cover files (not in manifest): {orphans}")

# 5) every registry cover reference resolves (bare filename in covers dir)
deposits = 0
for b in reg:
    for c in b.get("covers", []):
        if c.get("prov") == "deposit":
            deposits += 1
        f = os.path.basename(c["f"])
        if not (os.path.isabs(c["f"]) or c["f"].startswith(COVERS)):
            if not os.path.exists(os.path.join(COVERS, f)):
                fails.append(f"book cover ref unresolvable: {b['key']}/{f}")
if deposits:
    warns.append(f"{deposits} cover(s) prov=deposit awaiting source_url provenance "
                 f"in librarian card comments")

for w in warns:
    print("WARN:", w)
for f_ in fails:
    print("FAIL:", f_)
if not fails:
    print(f"PASS: {len(keys)} books, {len(man)} manifest entries, "
          f"{len(slugs)} collection slugs, namespaces clean")
sys.exit(1 if fails else 0)
