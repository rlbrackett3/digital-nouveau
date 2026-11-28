# process next N unprocessed batch-04 books via OpenLibrary/CrossRef
import sys, os, json, time, re
sys.path.insert(0, '/root/user-files/projects/digital-nouveau/_librarian/librarian-work')
from b04_lib import *

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
rows = read_batch()
done = 0
for row in rows:
    if done >= N:
        break
    key, title, authors = row['key'], row['title'], row['authors']
    nt = norm_title(title)
    result = None
    # 1) OpenLibrary
    for doc in ol_search(title, authors):
        if tmatch(nt, norm_title(doc.get('title', '')), strict=not authors.strip()) and amatch(authors, doc.get('author_name', [])):
            rec = {'verified': f'{TODAY} via openlibrary'}
            if doc.get('first_publish_year'):
                rec['year'] = str(doc['first_publish_year'])
            if doc.get('author_name'):
                rec['authors'] = ' & '.join(doc['author_name'][:4])
            isbns = doc.get('isbn') or []
            isbn13 = next((i for i in isbns if len(re.sub(r'\D', '', i)) == 13), None)
            isbn10 = next((i for i in isbns if len(re.sub(r'\D', '', i)) == 10), None)
            pick = isbn13 or isbn10
            if pick:
                rec['isbn'] = re.sub(r'\D', '', pick)
            pub = ol_publisher(doc['key']) if doc.get('key') else None
            if pub:
                rec['publisher'] = pub
            result = ('ol', rec, doc)
            break
    # 2) CrossRef fallback
    if result is None:
        for it in cr_search(title, authors):
            ctitle = (it.get('title') or [''])[0]
            cauth = [a.get('family', '') for a in it.get('author', [])] or \
                    [c for c in it.get('container-title', []) if isinstance(c, str)]
            if tmatch(nt, norm_title(ctitle), strict=not authors.strip()) and amatch(authors, cauth):
                rec = {'verified': f'{TODAY} via crossref'}
                dp = (it.get('published-print') or it.get('published') or {}).get('date-parts')
                if dp and dp[0] and dp[0][0]:
                    rec['year'] = str(dp[0][0])
                fams = [a.get('family') for a in it.get('author', []) if a.get('family')]
                if fams:
                    rec['authors'] = ' & '.join(fams[:4])
                if it.get('doi'):
                    rec['doi'] = it['doi']
                if it.get('publisher'):
                    rec['publisher'] = it['publisher']
                ia = it.get('isbn') or []
                if ia:
                    rec['isbn'] = re.sub(r'\D', '', ia[0])
                result = ('cr', rec, it)
                break
    if result is None:
        log_notfound(key, 'no confident OpenLibrary/CrossRef match for title+authors')
        mark_done(key)
        done += 1
        print(f'NF   {key}')
        continue
    src, rec, doc = result
    merge_enrichment(key, rec)
    cover = None
    if src == 'ol':
        cover = harvest_cover(key, isbn=rec.get('isbn'), cover_i=doc.get('cover_i'))
    elif rec.get('isbn'):
        cover = harvest_cover(key, isbn=rec['isbn'])
    if cover:
        merge_manifest(key, cover)
    mark_done(key)
    done += 1
    print(f'OK   {key} [{src}] year={rec.get("year","-")} isbn={rec.get("isbn","-")} cover={cover or "-"}')
print(f'--- processed {done}')
