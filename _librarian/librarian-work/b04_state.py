import json, itertools, os
os.chdir('/root/user-files/projects/digital-nouveau')
e = json.load(open('public/assets/data/books-enrichments.json'))
print('enrichments:', len(e))
for k, v in list(e.items())[:3]:
    print(k, '->', json.dumps(v)[:200])
m = json.load(open('public/assets/covers-books/manifest.json'))
print('manifest keys:', len(m))
for k, v in itertools.islice(m.items(), 2):
    print(k, v)
