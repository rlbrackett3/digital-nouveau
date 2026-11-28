#!/usr/bin/env python3
"""Build books-v1.json — the site-wide books registry.

Union of:
  * refs/ Zotero exports (structured frontmatter, type==Book)
  * every `## Bibliography` canonical entry (`> ...` blockquote with *Title*)
    across arch-rep-kb, arch-philosophy-kb, refs vault pages.

Each book record: key,title,authors_raw,year,isbn,cite,with_cover,
covers:[{f,prov}],cited_by:[{sec,key,title}],verified.
Covers copied into public/assets/covers-books/ as <key>-<n>.jpg; manifest
written alongside. Uncataloged (no cover) list emitted for the librarian lane.
"""
import json, os, re, sys, shutil, difflib
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kbcommon import lines_of, key_of  # noqa: E402

VAULT = "/root/obsidian-vault/knowledge"
PROJ = os.path.dirname(HERE)
OUT_DIR = os.path.join(PROJ, "public", "assets", "data")
COVERS_DIR = os.path.join(PROJ, "public", "assets", "covers-books")

SOURCES = [  # (section, root dir)
    ("research", os.path.join(VAULT, "dra-lab/arch-rep-kb")),
    ("philosophy", os.path.join(VAULT, "dra-lab/arch-philosophy-kb")),
    ("refs", os.path.join(VAULT, "refs")),
]

TITLE_RE = re.compile(r"\*([^*]{4,})\*")
YEAR_RE = re.compile(r"\b(1[5-9]\d{3}|20\d{2})\b")
ISBN_RE = re.compile(r"\b(97[89]\d{10}|\d{9}[\dX])\b")
VER_RE = re.compile(r"\*\*Verified:\*\*\s*(\d{4}-\d{2}-\d{2})")
COVER_REF_RE = re.compile(r"\*\*Cover:\*\*\s*(\S+)")
PAPER_RE = re.compile(r"journal|proceedings|conference|transactions|magazine|\beds?\.?\b", re.I)


def norm_title(t):
    t = re.sub(r"\((1[5-9]\d{3}|20\d{2})\)", "", t)
    t = re.sub(r"[^\w\s]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def slugify(t):
    return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9]+", "-", t.lower())).strip("-")


def parse_fm_head(path):
    """Frontmatter dict for refs pages only (light parser, mirrors build-refs-data)."""
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    fm = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm


def bib_block(text):
    """Return lines of the `## Bibliography` section."""
    ls = text.splitlines()
    out, inb = [], False
    for ln in ls:
        if ln.strip() == "## Bibliography":
            inb = True
            continue
        if inb:
            if re.match(r"^##\s", ln):
                break
            out.append(ln)
    return out


def cite_entries(bib_lines):
    """Group consecutive `> ` blockquote lines into canonical entry strings."""
    entries, cur = [], []
    for ln in bib_lines:
        s = ln.strip()
        if s.startswith(">"):
            cur.append(s.lstrip("> ").strip())
        elif cur and not s:
            entries.append(" ".join(cur))
            cur = []
    if cur:
        entries.append(" ".join(cur))
    return entries


def extract_from_entry(e):
    m = TITLE_RE.search(e)
    if not m:
        return None
    title = m.group(1).strip()
    before, after = e[:m.start()], e[m.end():]
    authors_raw = re.sub(r"[.\u00b7;\-]+$", "", before).strip()
    yrs = YEAR_RE.findall(after)
    year = yrs[-1] if yrs else ""
    isbn = ""
    im = ISBN_RE.search(e)
    if im:
        isbn = im.group(1)
    return {"title": title, "authors_raw": authors_raw, "year": year,
            "isbn": isbn, "cite": e, "is_paper": bool(PAPER_RE.search(after))}


def merge_lookup(reg, nt):
    if nt in reg:
        return nt
    best, best_r = None, 0.0
    for cand in reg:
        r = difflib.SequenceMatcher(None, nt, cand).ratio()
        if r > best_r:
            best, best_r = cand, r
        if best_r >= 0.95:
            break
    return best if best_r >= 0.86 else None


def main():
    reg = OrderedDict()  # norm_title -> record

    def ensure(rec_seed, cite=None):
        nt = norm_title(rec_seed["title"])
        hit = merge_lookup(reg, nt)
        if hit:
            rec = reg[hit]
            if not rec.get("year") and rec_seed.get("year"):
                rec["year"] = rec_seed["year"]
            if not rec.get("isbn") and rec_seed.get("isbn"):
                rec["isbn"] = rec_seed["isbn"]
            if rec_seed.get("authors_raw") and not rec.get("authors"):
                rec["authors"] = rec_seed["authors_raw"]
            return rec, False
        key = slugify(rec_seed["title"])[:60]
        rec = {"key": key, "title": rec_seed["title"], "authors": rec_seed.get("authors_raw", ""),
               "year": rec_seed.get("year", ""), "isbn": rec_seed.get("isbn", ""),
               "cite": cite or "", "type": "paper" if rec_seed.get("is_paper") else "book",
               "source": rec_seed.get("source", "bib"), "covers": [], "cited_by": [],
               "verified": ""}
        if key in {r["key"] for r in reg.values()}:
            rec["key"] = key + "-" + (rec.get("year") or "x")
        reg[nt] = rec
        return rec, True

    def add_cite(rec, sec, ekey, etitle):
        for c in rec["cited_by"]:
            if c["sec"] == sec and c["key"] == ekey:
                return
        rec["cited_by"].append({"sec": sec, "key": ekey, "title": etitle})

    pages = 0
    # --- refs structured books first (authoritative) ---
    refs_v1_path = os.path.join(OUT_DIR, "refs-v1.json")
    if os.path.exists(refs_v1_path):
        data = json.load(open(refs_v1_path))
        for r in data.get("REFS", []):
            rec, _ = ensure({"title": r["title"], "authors_raw": "; ".join(r.get("authors") or []),
                             "year": str(r.get("year", "")), "isbn": r.get("isbn", ""),
                             "is_paper": False, "source": "zotero"})
            rec["verified"] = rec.get("verified") or ""
            add_cite(rec, "refs", r["key"], r["title"])

    # --- vault bib blocks ---
    for sec, root in SOURCES:
        for dirpath, _dirs, files in os.walk(root):
            if "_tracking" in dirpath or "assets" in dirpath:
                continue
            for fn in sorted(files):
                if not fn.endswith(".md"):
                    continue
                path = os.path.join(dirpath, fn)
                text = open(path, encoding="utf-8").read()
                pages += 1
                stem = fn[:-3]
                ekey = key_of(stem)
                fm_title = ""
                m = re.search(r"^title:\s*\"?(.+?)\"?\s*$", text[:2000], re.M)
                if m:
                    fm_title = m.group(1)
                etitle = fm_title or stem.replace("-", " ")
                # vault cover for the page itself (frontmatter or **Cover:** backticked path)
                vcov = None
                cm = re.search(r"assets/covers/[^\s`\"')]+\.jpe?g", text)
                if cm:
                    rel = cm.group(0)
                    d = dirpath
                    while True:
                        cand = os.path.normpath(os.path.join(d, rel))
                        if os.path.exists(cand):
                            vcov = cand
                            break
                        parent = os.path.dirname(d)
                        if parent == d or not d.startswith(root):
                            break
                        d = parent
                else:
                    cand = os.path.join(root, "assets/covers", stem + ".jpg")
                    if os.path.exists(cand):
                        vcov = cand
                vdate = ""
                vm = VER_RE.search(text)
                if vm:
                    vdate = vm.group(1)
                for i, e in enumerate(cite_entries(bib_block(text))):
                    parsed = extract_from_entry(e)
                    if not parsed:
                        continue
                    rec, _ = ensure(parsed, cite=e)
                    add_cite(rec, sec, ekey, etitle)
                    # canonical entry convention: first blockquote is the page's own source
                    if i == 0:
                        if vdate and not rec["verified"]:
                            rec["verified"] = vdate
                        if vcov and not any(c["prov"] == "vault" for c in rec["covers"]):
                            rec["covers"].append({"f": vcov, "prov": "vault"})

    # --- harvest manifest from earlier site-side runs ---
    man_path = os.path.join(COVERS_DIR, "manifest.json")
    if os.path.exists(man_path):
        man = json.load(open(man_path))
        by_key = {r["key"]: r for r in reg.values()}
        for bkey, files in man.items():
            rec = by_key.get(bkey)
            if not rec:
                continue
            for f in (files if isinstance(files, list) else []):
                fn = f["f"] if isinstance(f, dict) else f
                prov = f.get("prov", "harvest") if isinstance(f, dict) else "harvest"
                p = os.path.join(COVERS_DIR, fn)
                if os.path.exists(p) and not any(c["f"] == p for c in rec["covers"]):
                    rec["covers"].append({"f": p, "prov": prov})

    # --- disk deposits: any <key>-*.jpg the librarian dropped without manifest bookkeeping ---
    by_key = {r["key"]: r for r in reg.values()}
    referenced = {os.path.basename(c["f"]) for r in reg.values() for c in r["covers"]}
    for fn in sorted(os.listdir(COVERS_DIR)):
        if not fn.endswith((".jpg", ".jpeg", ".png")) or fn in referenced:
            continue
        stem = fn.rsplit(".", 1)[0]
        for bkey in sorted(by_key, key=len, reverse=True):  # longest key first
            if stem == bkey or stem.startswith(bkey + "-"):
                by_key[bkey]["covers"].append(
                    {"f": os.path.join(COVERS_DIR, fn), "prov": "deposit"})
                break

    # --- librarian enrichments (API-verified metadata deposits) ---
    enr_path = os.path.join(OUT_DIR, "books-enrichments.json")
    if os.path.exists(enr_path):
        enr = json.load(open(enr_path))
        by_key = {r["key"]: r for r in reg.values()}
        filled = 0
        for bkey, e in enr.items():
            rec = by_key.get(bkey)
            if not rec:
                continue
            for field in ("year", "authors", "isbn", "doi", "publisher", "type"):
                if not rec.get(field) and e.get(field):
                    rec[field] = e[field]
                    filled += 1
            if e.get("verified") and not rec["verified"]:
                rec["verified"] = e["verified"]

    # --- materialize covers + manifest ---
    out_manifest = {}
    books = []
    for rec in reg.values():
        dests, seen = [], set()
        n = 0
        for c in rec["covers"]:
            src = c["f"]
            if not os.path.exists(src) or src.startswith(COVERS_DIR):
                # already in place (harvest entries stored absolute under covers dir)
                base = os.path.basename(src)
                if base not in seen:
                    dests.append({"f": base, "prov": c["prov"]})
                    seen.add(base)
                continue
            n += 1
            dest_name = f"{rec['key']}-v{n}.jpg"
            shutil.copyfile(src, os.path.join(COVERS_DIR, dest_name))
            if dest_name not in seen:
                dests.append({"f": dest_name, "prov": c["prov"]})
                seen.add(dest_name)
        rec["covers"] = dests
        rec["with_cover"] = bool(dests)
        out_manifest[rec["key"]] = dests
        rec2 = dict(rec)
        books.append(rec2)

    books.sort(key=lambda b: (not b["with_cover"], -len(b["cited_by"]), b["title"].lower()))
    uncataloged = [b["key"] for b in books if not b["with_cover"]]
    payload = {"BOOKS": books, "generated": __import__("datetime").date.today().isoformat(),
               "uncataloged": uncataloged}
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "books-v1.json"), "w") as f:
        json.dump(payload, f, indent=1)
    with open(os.path.join(COVERS_DIR, "manifest.json"), "w") as f:
        json.dump(out_manifest, f, indent=1)
    print(f"pages scanned {pages}")
    print(f"books {len(books)}  with_cover {sum(b['with_cover'] for b in books)}  uncataloged {len(uncataloged)}")
    print(f"cited multi: {sum(1 for b in books if len(b['cited_by'])>1)}")


if __name__ == "__main__":
    main()
