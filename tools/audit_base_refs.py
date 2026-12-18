#!/usr/bin/env python3
"""Audit a base-prefixed build for references the prefixer missed.

Run after tools/postbuild-base.cjs. Anything reported here would 404 on a Pages subpath: the
browser resolves a root-absolute reference against the domain root, not /<repo>/.

    python3 tools/audit_base_refs.py [/digital-nouveau] [dist]

Values are tested in code rather than with regex lookaheads, because a lookahead has to know
whether the leading slash was already consumed, and getting that wrong silently reports the
prefixed values as leftovers. Exits 1 on any genuine leftover.
"""
import os
import re
import sys
import collections

base = (sys.argv[1] if len(sys.argv) > 1 else '/digital-nouveau').rstrip('/')
root = sys.argv[2] if len(sys.argv) > 2 else 'dist'
if not os.path.isdir(root):
    print(f'audit_base_refs: no such directory: {root}')
    sys.exit(2)


def prefixed(v):
    return v == base or v.startswith(base + '/')


def bad(v):
    """a root-absolute reference that does not carry the base"""
    if not v or not v.startswith('/'):
        return False
    if v.startswith('//'):            # protocol-relative, external
        return False
    if any(c.isspace() for c in v):   # prose in an attribute, e.g. placeholder="/ filter ..."
        return False
    return not prefixed(v)


QUOTED = re.compile(r'''["'](/[^\s"'<>\\]*)''')
ATTR = re.compile(r'''(?:href|src|poster|data-src|data-href)="([^"]*)"''')
SRCSET = re.compile(r'''srcset="([^"]*)"''')
URLFN = re.compile(r'''url\((['"]?)([^\s)'"]*)\1\)''')

by_context = collections.Counter()
by_file = collections.Counter()
samples = {}
total = 0

for dirpath, _, files in os.walk(root):
    for fn in files:
        if not fn.endswith(('.html', '.js', '.css', '.svg')):
            continue
        if fn.startswith(('sitemap', 'robots')):
            continue
        p = os.path.join(dirpath, fn)
        rel = os.path.relpath(p, root)
        text = open(p, encoding='utf8', errors='ignore').read()

        found = []
        for rx in (QUOTED, ATTR, URLFN):
            for m in rx.finditer(text):
                v = m.group(m.lastindex or 0)
                if bad(v):
                    found.append((m.start(), v))
        for m in SRCSET.finditer(text):
            for entry in m.group(1).split(','):
                v = entry.strip().split()[0] if entry.strip() else ''
                if bad(v):
                    found.append((m.start(), v))

        for pos, v in found:
            # XML self-closing `"/>` is not a path
            if v == '/' and text[pos + 2:pos + 3] == '>':
                continue
            # `/` followed by a space is prose in an attribute, not a path
            if v == '/' and text[pos + 2:pos + 3].isspace():
                continue
            # `/` right after another `/` means the quote sits inside a regex literal,
            # e.g. .replace(/"/g, ...) -> the " is pattern text, not an HTML string
            if pos > 0 and text[pos - 1] == '/':
                continue
            total += 1
            ctx = text[max(0, pos - 26):pos + 1].replace('\n', ' ')[-28:]
            by_context[ctx] += 1
            by_file[rel] += 1
            samples.setdefault(ctx, (rel, text[pos:pos + 80].replace('\n', ' ')))

print(f'audit_base_refs: base={base} root={root}')
print(f'  unprefixed root-absolute references: {total}')
if total:
    print('  by context:')
    for ctx, n in by_context.most_common(10):
        f, s = samples[ctx]
        print(f'    {n:5d}  ...{ctx}')
        print(f'           e.g. {f}: {s[:86]}')
    print('  by file (top):')
    for f, n in by_file.most_common(6):
        print(f'    {n:5d}  {f}')
    sys.exit(1)
print('  clean: every root-absolute reference carries the base')
