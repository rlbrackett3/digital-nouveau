#!/usr/bin/env python3
"""Browser verification for a base-prefixed build: console errors and failed loads.

Static URL checking cannot see URLs that JavaScript builds at runtime, so this drives a real
headless Chromium over CDP, visits each path, and reports anything the browser itself
complains about: non-200 responses, aborted requests, uncaught exceptions, console errors.

    python3 tools/cdp_subpath_probe.py http://127.0.0.1:4198/digital-nouveau / /scifi/ ...

Needs a python with `websockets` and a chromium binary (CHROME_BIN overrides).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from urllib.parse import urljoin

import websockets

PORT = int(os.environ.get('CDP_PORT', '9333'))
CHROME = os.environ.get('CHROME_BIN', 'chromium')


def cdp_ws_url():
    for _ in range(60):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/list', timeout=2) as r:
                for t in json.load(r):
                    if t.get('type') == 'page':
                        return t['webSocketDebuggerUrl']
        except Exception:
            time.sleep(0.3)
    raise SystemExit('chromium devtools never came up')


async def visit(ws, url, settle=6.0):
    from urllib.parse import quote
    mid = 0

    async def send(method, **params):
        nonlocal mid
        mid += 1
        await ws.send(json.dumps({'id': mid, 'method': method, 'params': params}))
        return mid

    ids = {}

    async def call(method, **params):
        i = await send(method, **params)
        ids[i] = method
        while True:
            msg = json.loads(await ws.recv())
            if msg.get('id') == i:
                return msg.get('result', {})
            await handle(msg)

    bad_status, failed, exceptions, console = [], [], [], []

    async def handle(msg):
        m = msg.get('method')
        p = msg.get('params', {})
        if m == 'Network.responseReceived':
            r = p['response']
            if r['status'] >= 400:
                bad_status.append((r['status'], r['url']))
        elif m == 'Network.loadingFailed':
            failed.append((p.get('errorText'), p.get('requestURL') or ''))
        elif m == 'Runtime.exceptionThrown':
            d = p['exceptionDetails']
            loc = d.get('location') or {}
            exceptions.append((d.get('text', '')[:60],
                               '%s:%s:%s | %s' % (
                                   (d.get('url') or loc.get('url') or '?')[-70:],
                                   loc.get('lineNumber', '?'), loc.get('columnNumber', '?'),
                                   ((d.get('exception') or {}).get('description') or '')[:200])))
        elif m == 'Log.entryAdded':
            e = p['entry']
            if e.get('level') == 'error':
                console.append((e.get('text', '')[:120], e.get('url', '')[:100]))

    await call('Network.enable')
    await call('Runtime.enable')
    await call('Log.enable')
    await call('Page.enable')
    await send('Page.navigate', url=url)

    deadline = time.time() + settle
    while time.time() < deadline:
        try:
            msg = json.loads(await asyncio_wait(ws, deadline))
        except TimeoutError:
            break
        await handle(msg)

    return bad_status, failed, exceptions, console


async def asyncio_wait(ws, deadline):
    return await asyncio.wait_for(ws.recv(), timeout=max(0.05, deadline - time.time()))


async def main(base, paths):
    proc = subprocess.Popen(
        [CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
         f'--remote-debugging-port={PORT}', 'about:blank'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ws_url = cdp_ws_url()
        async with websockets.connect(ws_url, max_size=40_000_000) as ws:
            for p in paths:
                url = urljoin(base.rstrip('/') + '/', p.lstrip('/'))
                bs, fl, ex, co = await visit(ws, url)
                print(f'\n{url}')
                print(f'  non-200 responses : {len(bs)}')
                for s, u in sorted(set(bs))[:6]:
                    print(f'     {s}  {u[:110]}')
                print(f'  failed requests   : {len(fl)}')
                for e, u in sorted(set(fl))[:6]:
                    print(f'     {e}  {u[:100]}')
                print(f'  js exceptions     : {len(ex)}')
                for a, b in sorted(set(ex))[:4]:
                    print(f'     {a} {b[:100]}')
                print(f'  console errors    : {len(co)}')
                for t, u in sorted(set(co))[:4]:
                    print(f'     {t[:110]}  @{u[-60:]}')
    finally:
        proc.terminate()


if __name__ == '__main__':
    import asyncio
    import asyncio  # noqa: E401  (used by asyncio_wait)
    base = sys.argv[1]
    paths = sys.argv[2:] or ['/']
    asyncio.run(main(base, paths))
