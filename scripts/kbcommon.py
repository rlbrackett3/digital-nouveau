"""Shared helpers for vault->site KB generators."""
import re

def esc(s): return (s or "").replace("&", "&amp;").replace("<", "&lt;")

def inline(s):
    s = esc(s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", s)
    return s

def md_html(body):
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

def slug(s):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))

def key_of(s):
    return slug(re.sub(r"^\d+[-\s]*", "", s))
