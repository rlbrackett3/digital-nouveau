"""Shared helpers for vault->site KB generators: clean_md / split_bib / md_html / lines_of."""
import re

def esc(s): return (s or "").replace("&", "&amp;").replace("<", "&lt;")

ANGLE_URL = re.compile(r"<(https?://[^>\s]+)>")
BARE_URL = re.compile(r"\b(https?://" + "[^\\s<>\"'\\]\\)]+" + ")")

def inline(s):
    s = ANGLE_URL.sub(r"\1", s)            # unwrap BEFORE esc turns <> into entities
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*\*([^*]+)\*\*\*", r"<b><i>\1</i></b>", s)
    s = re.sub(r"\*\*([^*\n<]{1,80}):\*\*", r"<b>\1:</b>", s)      # **Label:** form first
    s = re.sub(r"\*\*([^*\n]+?)\*\*", r"<b>\1</b>", s)             # line-local pairing, no cross-line matching
    s = s.replace("**", "")                                         # orphan-marker scrub
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", s)
    s = BARE_URL.sub(r'<a href="\1" target="_blank" rel="noopener">\1</a>', s)
    return s

def clean_md(body):
    s = re.sub(r"!\[\[[^\]]*\]\]", "", body)                 # embeds BEFORE wikilink flattening
    s = re.sub(r"^\*\*Cover:\*\*[^\n]*$", "", s, flags=re.M)  # vault-internal cover path lines
    s = re.sub(r"^---\s*$", "\n<<<HR>>>\n", s, flags=re.M)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s

def md_html(body):
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", body)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    out, in_ul = [], False
    lines = s.split("\n")
    i = 0
    def close_ul():
        nonlocal in_ul
        if in_ul: out.append("</ul>"); in_ul = False
    while i < len(lines):
        l = lines[i].rstrip()
        if l.startswith("```"):
            close_ul()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            out.append(f"<pre class='phc'>{esc(chr(10).join(buf))}</pre>")
            continue
        if l.startswith("<<<HR>>>"):
            close_ul(); out.append("<hr class='phr'>"); i += 1; continue
        h = re.match(r"^(#{1,6})\s+(.*)", l)
        if h:
            close_ul()
            lvl = min(len(h.group(1)) + 1, 5)
            out.append(f"<h{lvl} class='ph'>{inline(h.group(2))}</h{lvl}>")
            i += 1; continue
        if re.match(r"^\s{0,3}\|.*\|\s*$", l):                # pipe-table run
            close_ul()
            rows = []
            while i < len(lines) and re.match(r"^\s{0,3}\|.*\|\s*$", lines[i]):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.match(r"^:?-{2,}:?$", c) or not c for c in cells):
                    rows.append(cells)
                i += 1
            tbl = "<table class='pht'>"
            for n, r in enumerate(rows[:40]):
                tag = "th" if n == 0 else "td"
                tbl += "<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in r) + "</tr>"
            out.append(tbl + "</table>")
            continue
        li = re.match(r"^\s*[-*]\s+(.*)", l)
        if li:
            if not in_ul: out.append("<ul class='ph'>"); in_ul = True
            txt = re.sub(r"^[-*]\s+", "", li.group(1))        # stray nested-bullet prefix
            out.append(f"<li>{inline(txt)}</li>")
            i += 1; continue
        if in_ul and not l.strip():
            j = i + 1
            while j < len(lines) and not lines[j].strip(): j += 1
            if j < len(lines) and re.match(r"^\s*[-*]\s+", lines[j]): i += 1; continue
        close_ul()
        if l.startswith(">"):
            out.append(f"<blockquote class='ph'>{inline(l.lstrip('> '))}</blockquote>")
        elif l.strip():
            out.append(f"<p>{inline(l)}</p>")
        i += 1
    close_ul()
    return "\n".join(out)

BIB_HEAD = re.compile(r"^## (?:Bibliography|Sources|References)\s*$", re.M | re.I)

def split_bib(body):
    """Pull the bibliography section out of body; return (rest, bib_html)."""
    m = BIB_HEAD.search(body)
    if not m: return body, ""
    end = re.search(r"^## ", body[m.end():], re.M)
    sec = body[m.end(): m.end() + end.start()] if end else body[m.end():]
    rest = (body[:m.start()] + (body[m.end() + end.start():] if end else "")).rstrip()
    rows = []
    for line in sec.split("\n"):
        l = line.strip()
        if not l or BIB_HEAD.match(l): continue
        if l == "<<<HR>>>" or re.match(r"^Related:", l, re.I): continue   # vault navigation cruft
        l = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", l)
        l = re.sub(r"\[\[([^\]]+)\]\]", r"\1", l)
        if re.match(r"^\*\*(Verified|A2|Status)", l, re.I):
            rows.append(f"<div class='bibv'>{inline(re.sub(r'^\*\*|\*\*$', '', l))}</div>")
        else:
            txt = re.sub(r"^>\s*", "", l)
            txt = re.sub(r"^[-*]\s+", "", txt)
            txt = re.sub(r"^\*\*Cover:\*\*[^\n]*$", "", txt)
            if txt: rows.append(f"<div class='bibl'>{inline(txt)}</div>")
    return rest, "\n".join(rows)

def plain(s):
    """Markdown markers out, text kept — for fields rendered via esc()."""
    s = str(s or "")
    s = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = ANGLE_URL.sub(r"\1", s)
    s = s.replace("***", "").replace("**", "").replace("`", "")
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", s)
    return s.strip()

def lines_of(items):
    out = []
    for it in items or []:
        if isinstance(it, dict):
            stmt = it.get("statement") or it.get("text") or ""
            ev = it.get("evidence") or ""
            typ = it.get("type") or ""
            ack = " (acknowledged by author)" if it.get("acknowledged_by_author") else ""
            out.append({"text": plain(stmt) + ack, "evidence": plain(ev), "type": str(typ)})
        elif it:
            out.append({"text": plain(it), "evidence": "", "type": ""})
    return out

def slug(s):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))

def key_of(s):
    return slug(re.sub(r"^\d+[-\s]*", "", s))
