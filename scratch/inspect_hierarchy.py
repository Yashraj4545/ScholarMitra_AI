import subprocess
import time
import json
import urllib.request
import websocket
import base64

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9225

proc = subprocess.Popen([
    chrome_path, '--headless=new', f'--remote-debugging-port={port}',
    '--remote-allow-origins=*', '--disable-gpu', '--window-size=1366,768',
    'http://localhost:8501'
])

try:
    target = None
    for _ in range(25):
        time.sleep(0.3)
        try:
            with urllib.request.urlopen(f'http://localhost:{port}/json') as r:
                tabs = json.loads(r.read())
                pages = [t for t in tabs if t.get('type') == 'page' and '8501' in t.get('url', '')]
                if pages:
                    target = pages[0]
                    break
        except Exception:
            pass
    if target:
        ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=10)
        time.sleep(2.5)
        
        expr = """
        (() => {
            const el = document.querySelector('.st-key-sm_header_outer');
            const res = [];
            let curr = el;
            while (curr && curr !== document.body) {
                const s = window.getComputedStyle(curr);
                res.push({
                    tag: curr.tagName,
                    class: curr.className,
                    id: curr.id,
                    padding: s.padding,
                    margin: s.margin,
                    top: curr.getBoundingClientRect().top
                });
                curr = curr.parentElement;
            }
            // Also check all siblings before el
            const siblings = [];
            let sib = el ? el.previousElementSibling : null;
            while (sib) {
                siblings.push({
                    tag: sib.tagName,
                    class: sib.className,
                    height: sib.getBoundingClientRect().height,
                    text: sib.innerText.substring(0, 50)
                });
                sib = sib.previousElementSibling;
            }
            return { hierarchy: res, previousSiblings: siblings };
        })()
        """
        ws.send(json.dumps({
            'id': 1,
            'method': 'Runtime.evaluate',
            'params': {'expression': expr, 'returnByValue': True}
        }))
        while True:
            resp = json.loads(ws.recv())
            if resp.get('id') == 1:
                print('Inspection:', json.dumps(resp['result']['result']['value'], indent=2))
                break
        ws.close()
finally:
    proc.terminate()
