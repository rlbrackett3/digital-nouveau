#!/usr/bin/env python3
"""Preview-build cachebust: append ?v=<stamp> to local /images/ and inline asset refs
in dist/**/*.html so staging review never serves a browser-cached image or CSS after
an editor round-trip. Preview builds ONLY — clean deploy builds stay byte-pure."""
import os, sys, time, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
STAMP = str(int(time.time()))
pat = re.compile(r'((?:src|href)=")(/images/[^"?#]+)((?:"|\?))')

n_files = n_refs = 0
for dirpath, _, files in os.walk(ROOT):
    for fn in files:
        if not fn.endswith('.html'):
            continue
        p = os.path.join(dirpath, fn)
        with open(p, encoding='utf-8') as f:
            html = f.read()
        new, n = pat.subn(lambda m: f'{m.group(1)}{m.group(2)}?v={STAMP}{m.group(3)}', html)
        if n:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(new)
            n_files += 1
            n_refs += n
print(f'cachebust v={STAMP}: {n_refs} refs across {n_files} html files')
