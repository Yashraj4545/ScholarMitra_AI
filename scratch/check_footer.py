import subprocess
import time
import urllib.request
import json
import websocket

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9241

proc = subprocess.Popen([
    chrome_path, '--headless=new', f'--remote-debugging-port={port}',
    '--remote-allow-origins=*', '--disable-gpu', '--window-size=1366,768',
    'http://localhost:8501'
])

try:
    time.sleep(3.0)
    with urllib.request.urlopen(f'http://localhost:{port}/json') as r:
        tabs = json.loads(r.read())
        target = [t for t in tabs if t.get('type') == 'page' and '8501' in t.get('url', '')][0]
    ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=10)

    msg_id = 0
    def eval_js(js):
        global msg_id
        msg_id += 1
        ws.send(json.dumps({'id': msg_id, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True}}))
        while True:
            resp = json.loads(ws.recv())
            if resp.get('id') == msg_id:
                return resp.get('result', {}).get('value')

    for _ in range(10):
        found = eval_js('Boolean(document.querySelector(".sm-landing-footer-text"))')
        if found:
            break
        time.sleep(0.5)

    res = eval_js('''
    (() => {
        const ft = document.querySelector('.sm-landing-footer-text');
        const fc = document.querySelector('.st-key-sm_footer_container');
        if (!ft) return 'ft not found';
        const ftRect = ft.getBoundingClientRect();
        const fcRect = fc ? fc.getBoundingClientRect() : null;
        let parentInfo = [];
        let p = ft;
        for (let i = 0; i < 7 && p; i++) {
            const cs = window.getComputedStyle(p);
            parentInfo.push({
                tag: p.tagName,
                className: p.className,
                rect: { top: p.getBoundingClientRect().top, bottom: p.getBoundingClientRect().bottom, height: p.getBoundingClientRect().height },
                overflow: cs.overflow,
                overflowY: cs.overflowY,
                height: cs.height,
                maxHeight: cs.maxHeight,
                padding: cs.padding,
                margin: cs.margin,
                lineHeight: cs.lineHeight
            });
            p = p.parentElement;
        }
        return { ftRect, fcRect, parentInfo };
    })()
    ''')
    print(json.dumps(res, indent=2))
    ws.close()
finally:
    proc.terminate()
