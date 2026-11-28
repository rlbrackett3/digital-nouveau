#!/usr/bin/env python3
"""Build public/assets/data/philosophy-vN.json from vault knowledge/dra-lab/arch-philosophy-kb."""
import os, re, json, glob, yaml

SRC = "/root/obsidian-vault/knowledge/dra-lab/arch-philosophy-kb"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "public", "assets", "data")

def parse(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    fm = yaml.safe_load(m.group(1)) if m else {}
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S).strip()
    return fm or {}, body

def slug(s):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))

def key_of(path):
    return slug(re.sub(r"^\d+[-\s]*", "", os.path.basename(path)[:-3]))

def md_html(body):
    # wikilinks -> text (keep label), headings, blockquote, bold, lists
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", body)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    out, in_ul = [], False
    for line in s.split("\n"):
        l = line.rstrip()
        h = re.match(r"^(#{1,4})\s+(.*)", l)
        if h:
            if in_ul: out.append("</ul>"); in_ul = False
            lvl = min(len(h.group(1)) + 1, 5)
            out.append(f"<h{lvl} class='ph'>{esc(h.group(2))}</h{lvl}>")
            continue
        li = re.match(r"^\s*[-*]\s+(.*)", l)
        if li:
            if not in_ul: out.append("<ul class='ph'>"); in_ul = True
            out.append(f"<li>{inline(li.group(1))}</li>")
            continue
        if in_ul and not l.strip(): continue
        if in_ul: out.append("</ul>"); in_ul = False
        if l.startswith(">"):
            out.append(f"<blockquote class='ph'>{inline(l.lstrip('> '))}</blockquote>")
        elif l.strip():
            out.append(f"<p>{inline(l)}</p>")
    if in_ul: out.append("</ul>")
    return "\n".join(out)

def esc(s): return (s or "").replace("&", "&amp;").replace("<", "&lt;")
def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", s)
    return s

def lines_of(items):
    out = []
    for it in items or []:
        if isinstance(it, dict):
            stmt = it.get("statement") or it.get("text") or ""
            ev = it.get("evidence") or ""
            typ = it.get("type") or ""
            ack = " (acknowledged by author)" if it.get("acknowledged_by_author") else ""
            out.append({"text": str(stmt) + ack, "evidence": str(ev), "type": str(typ)})
        elif it:
            out.append({"text": str(it), "evidence": "", "type": ""})
    return out

def person(path, group):
    fm, body = parse(path)
    im = fm.get("implicit") or {}
    rels = []
    for r in (fm.get("relationships") or []):
        if not isinstance(r, dict) or r.get("direction") != "outgoing": continue
        tgt = key_of(r.get("target", ""))
        if tgt:
            rels.append({"to": tgt, "type": r.get("type", ""), "strength": float(r.get("strength") or 0),
                         "evidence": re.sub(r"\s+", " ", str(r.get("evidence", "")))[:300]})
    title = fm.get("title") or re.sub(r"^\d+[-\s]*", "", os.path.basename(path)[:-3]).replace("-", " ")
    return {"key": key_of(path), "name": title, "group": group,
            "thesis": str(im.get("core_thesis") or "").strip(),
            "problem": str(im.get("problem_definition") or "").strip(),
            "motivation": str(im.get("motivation") or "").strip(),
            "contributions": lines_of(im.get("contributions")),
            "limitations": lines_of(im.get("limitations")),
            "futures": lines_of(im.get("future_directions")),
            "rels": rels}

def doc(path, section):
    fm, body = parse(path)
    return {"key": key_of(path), "title": re.sub(r"^\d+[-\s]*", "", os.path.basename(path)[:-3]).replace("-", " "),
            "section": section, "html": md_html(body)}

def build():
    data = {"PEOPLE": [], "DOCS": []}
    for sub, grp in (("01-Seed-Thinkers", "seed"), ("02-Outsiders", "outsider")):
        for f in sorted(glob.glob(os.path.join(SRC, sub, "*.md"))):
            data["PEOPLE"].append(person(f, grp))
    for sub, sec in (("03-Themes", "themes"), ("04-Connections", "connections"), ("05-Synthesis", "synthesis")):
        for f in sorted(glob.glob(os.path.join(SRC, sub, "*.md"))):
            data["DOCS"].append(doc(f, sec))
    keys = {p["key"] for p in data["PEOPLE"]}
    dangling = [(p["key"], r["to"]) for p in data["PEOPLE"] for r in p["rels"] if r["to"] not in keys]
    n = 1
    while os.path.exists(os.path.join(OUT_DIR, f"philosophy-v{n}.json")):
        p = os.path.join(OUT_DIR, f"philosophy-v{n}.json")
        if json.load(open(p)) == data:
            print(f"unchanged: {p}"); return
        n += 1
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, f"philosophy-v{n}.json")
    json.dump(data, open(out, "w"), ensure_ascii=False)
    print(f"wrote: {out} | people={len(data['PEOPLE'])} docs={len(data['DOCS'])} rels={sum(len(p['rels']) for p in data['PEOPLE'])}")
    if dangling: print("dangling rels (kept):", dangling)

if __name__ == "__main__":
    build()
