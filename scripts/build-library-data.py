#!/usr/bin/env python3
"""Build skyfi library snapshot JSON for blog.digitalnouveau.com from the vault KB.
Vault is truth (frontmatter + body). Historical zones (LEFT/FAVS/SPIN/RADAR*/RM/intro)
carry over verbatim from the previous snapshot — frozen record, do not regenerate.
Ratings: empty = unrated (Rooks-only convention, decision-log 2026-11-27); bar all-void.
Usage: python3 scripts/build-library-data.py [out.json]"""
import os,re,json,glob,sys,shutil

VAULT="/root/obsidian-vault/knowledge/digital-nouveau/skyfi"
PROJ=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA=f"{PROJ}/public/assets/data"
COVERS_DST=f"{PROJ}/public/assets/covers-multi"
COVERS_SRC=f"{VAULT}/assets/covers"
PREV=sorted(glob.glob(f"{DATA}/skyfi-v*.json"))[-1]

try:
    import yaml
except ImportError:
    yaml=None

def parse_fm(text):
    m=re.match(r'^---\s*\n(.*?)\n---\s*\n',text,re.S)
    if not m: return {},text
    body=text[m.end():]
    raw=m.group(1)
    if yaml:
        try: return yaml.safe_load(raw) or {},body
        except Exception: pass
    fm={}  # regex fallback: top-level key: value only
    for line in raw.split("\n"):
        mm=re.match(r'^([a-z_]+):\s*(.*)$',line)
        if mm:
            v=mm.group(2).split(' #')[0].strip().strip('"')
            if v.startswith('['):
                v=[x.strip().strip('"\'') for x in re.findall(r'"([^"]+)"',v)]
            fm[mm.group(1)]=v
    return fm,body


# --- deep-dive links: real blog review wins, else generated /books/<key>/ page for deep synopsis notes ---
POSTS=[]  # (normed_title, slug)
for f in glob.glob(f"{PROJ}/src/content/blog/*.md"):
    pf,_=parse_fm(open(f,encoding='utf-8').read())
    if pf.get("title"): POSTS.append((str(pf["title"]).lower(),os.path.basename(f)[:-3]))
DEEP_MIN=4000
def norm(t): return re.sub(r'[^a-z0-9 ]+',' ',str(t).lower()).strip()
def find_post(title,author):
    nt=norm(title)
    if len(nt)<5: return None
    hits=[(len(nt),slug) for pt,slug in POSTS if nt in pt]
    if hits: return sorted(hits,key=lambda h:-h[0])[0][1]
    na=norm(author).split()[-1] if author else ""
    hits=[(len(nt),slug) for pt,slug in POSTS if nt in slug or (na and na in slug and nt.split()[0] in slug)]
    return sorted(hits,key=lambda h:-h[0])[0][1] if hits else None
BOOKPAGES=f"{PROJ}/src/content/books"

def mdify(body,comp_titles):
    body=re.sub(r'^\s*\*\*Cover:\*\*([^\n]*?)\s*[—-]\s*see\s+`?assets/[^`\n]+`?\.?\s*$',lambda m:'**Cover:**'+m.group(1),body,flags=re.M)  # vault path tail is site-internal
    body=re.sub(r'!\[\[[^\]]*\]\]','',body)  # strip image embeds entirely: never leave !NNN junk
    body=re.sub(r'\[\[(comparison-[a-z0-9\-]+)\|([^\]]+)\]\]',r'\2',body)
    def comp(m):
        sl=m.group(1); t=comp_titles.get(sl,"")
        return t if t else m.group(0)
    body=re.sub(r'\[\[(comparison-[a-z0-9\-]+)\]\]',comp,body)
    body=re.sub(r'\[\[[^\]|]+\|([^\]]+)\]\]',r'\1',body)
    body=re.sub(r'\[\[([^\]]+)\]\]',r'\1',body)
    body=re.sub(r'^>\s*\[!\w+\][^\n]*$',">",body,flags=re.M)
    return body

def bar(rating):
    try: n=int(rating)
    except (TypeError,ValueError): n=0
    seg=n*8//5 if 1<=n<=5 else 0
    return "█"*seg+"░"*(8-seg)

data=json.load(open(PREV))
comps_dir=f"{VAULT}/Comparisons"
comp_titles={}
for f in glob.glob(f"{comps_dir}/*.md"):
    slug=os.path.basename(f)[:-3]
    h=re.search(r'^#\s+(.+)$',open(f).read(),re.M)
    comp_titles[slug]=h.group(1).strip() if h else slug

books=[];missing_covers=[]
for f in sorted(glob.glob(f"{VAULT}/Books/*.md")):
    fn=os.path.basename(f)
    key=fn[:-3]
    num=key.split("-",1)[0]
    fm,body=parse_fm(open(f,encoding='utf-8').read())
    if not fm.get("title"): continue
    rt=str(fm.get("rating","") or "").strip()
    if "★" in rt: rt=str(rt.count("★"))  # Wix-era Rooks stars -> integer contract
    links=re.findall(r'\[\[(comparison-[a-z0-9\-]+)',open(f,encoding='utf-8').read())
    seen=[];comp_list=[]
    for s in links:
        if s in seen or s not in comp_titles: continue
        seen.append(s);comp_list.append({"slug":s,"title":comp_titles[s]})
    comp_list.sort(key=lambda c:c["title"].lower())
    cover=key+".jpg"
    if not os.path.exists(f"{COVERS_DST}/{cover}"):
        src=f"{COVERS_SRC}/{cover}"
        if os.path.exists(src): shutil.copy(src,f"{COVERS_DST}/{cover}")
        else:
            alt=f"{COVERS_SRC}/{key}.png"
            if os.path.exists(alt): shutil.copy(alt,f"{COVERS_DST}/{key}.png"); cover=key+".png"
            else: missing_covers.append(key)
    fnote=open(f,encoding='utf-8').read()
    post=find_post(fm.get("title",""),fm.get("author",""))
    deep=bool(post) or len(body)>=DEEP_MIN or '## Bibliography' in body  # librarian-verified bib entries always get a page regardless of length
    href=f"/blog/{post}/" if post else (f"/books/{key}/" if deep else "")
    if deep and not post:
        os.makedirs(BOOKPAGES,exist_ok=True)
        upd=re.search(r"^updated:\s*['\"]?(\d{4}-\d{2}-\d{2})",fnote,re.M)
        d=upd.group(1) if upd else "2026-01-01"
        desc=re.sub(r'^(\s*[!\]]*)?(Synopsis|Summary|Review)\s+','',re.sub(r'\s+',' ',re.sub(r'\[!?\[[^\]]*\]\]|[#*>`|]','',body))).strip()[:150]
        t=norm(fm.get("title","")).replace(" ","-")
        fmout='---' + chr(10) + 'title: "' + str(fm.get("title")).strip() + ' :: ' + str(fm.get("author","")).split(" #")[0].strip() + '"' + chr(10) + 'description: "' + desc.replace(chr(34),"") + '"' + chr(10) + "pubDate: '" + d + "'" + chr(10) + 'categories: ["skyfi"]' + chr(10) + 'image: "/assets/covers-multi/{c}"'.format(c=cover) + chr(10) + '---' + chr(10)+chr(10) + mdify(body,comp_titles)
        open(f"{BOOKPAGES}/{key}.md","w",encoding='utf-8').write(fmout)
    books.append({
        "num":num,"key":key,"title":str(fm.get("title","")).strip(),
        "author":str(fm.get("author","")).split(' #')[0].strip(),"year":str(fm.get("year","")).strip(),
        "series":str(fm.get("series","") or "").split(' #')[0].strip(),
        "genre":str(fm.get("genre","") or "").strip(),"rating":rt,
        "status":str(fm.get("status","") or "").split(' #')[0].strip(),
        "tags":fm.get("tags") or [],"cover":cover,"file":fn,
        "credit":str(fm.get("cover_credit","") or "").strip(),
        "words":len(re.sub(r'\[!?\[[^\]]*\]\]|[#*|>`\-]',' ',body).split()),
        "comps":len(comp_list),"comp_list":comp_list,"bar":bar(rt),"deep":deep,"href":href,
    })

out=dict(data)  # historical zones verbatim
out["BOOKS"]=books
dst=sys.argv[1] if len(sys.argv)>1 else f"{DATA}/skyfi-v{int(re.search(r'v(\d+)',PREV).group(1))+1}.json"
json.dump(out,open(dst,"w"),ensure_ascii=False)
st={}
for b in books: st[b["status"]]=st.get(b["status"],0)+1
print("BOOKS:",len(books),"| statuses:",st)
print("missing covers:",len(missing_covers),missing_covers[:10])
rated=sum(1 for b in books if b["rating"])
print("rated (must be 0 unless Rooks assigned):",rated)
print("wrote:",dst)
