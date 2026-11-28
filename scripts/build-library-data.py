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
    books.append({
        "num":num,"key":key,"title":str(fm.get("title","")).strip(),
        "author":str(fm.get("author","")).split(' #')[0].strip(),"year":str(fm.get("year","")).strip(),
        "series":str(fm.get("series","") or "").split(' #')[0].strip(),
        "genre":str(fm.get("genre","") or "").strip(),"rating":rt,
        "status":str(fm.get("status","") or "").split(' #')[0].strip(),
        "tags":fm.get("tags") or [],"cover":cover,"file":fn,
        "words":len(re.sub(r'\[!?\[[^\]]*\]\]|[#*|>`\-]',' ',body).split()),
        "comps":len(comp_list),"comp_list":comp_list,"bar":bar(rt),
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
