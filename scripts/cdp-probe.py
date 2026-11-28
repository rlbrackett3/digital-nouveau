#!/usr/bin/env python3
"""Run a JS expression in real headless Chrome via CDP, print JSON result.
Usage: cdp-probe.py URL 'JS_EXPR' [--wait MS]   (JS must return a string)
Launches scratch-profile Chrome, kills by saved PID. Never pkill by pattern."""
import sys, json, subprocess, tempfile, time, os, signal
import requests, websockets.asyncio.client, asyncio

port = 9345
url = sys.argv[1]; expr = sys.argv[2]
wait_ms = int(sys.argv[sys.argv.index('--wait')+1]) if '--wait' in sys.argv else 4000

tmp = tempfile.mkdtemp(prefix='cdpprobe-')
proc = subprocess.Popen([
    'google-chrome', '--headless=new', f'--remote-debugging-port={port}',
    f'--user-data-dir={tmp}',    '--no-first-run', '--no-default-browser-check',
    '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
async def run():
    for _ in range(40):
        try:
            tabs = requests.get(f'http://127.0.0.1:{port}/json/list', timeout=1).json()
            if tabs: break
        except Exception: pass
        time.sleep(0.5)
    else:
        raise SystemExit('chrome debug port never came up')
    ws_url = tabs[0]['webSocketDebuggerUrl']
    async with websockets.asyncio.client.connect(ws_url, max_size=None) as ws:
        mid = 0
        async def cmd(method, **params):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({'id': mid, 'method': method, 'params': params}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get('id') == mid:
                    if 'error' in msg: raise SystemExit(json.dumps(msg['error']))
                    return msg.get('result', {})
        await cmd('Page.enable')
        await cmd('Runtime.enable')
        await cmd('Page.navigate', url=url)
        await asyncio.sleep(wait_ms/1000)
        r = await cmd('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=True)
        print(json.dumps(r.get('result', {}).get('value', r), ensure_ascii=False))
asyncio.run(run())
os.kill(proc.pid, signal.SIGTERM)
