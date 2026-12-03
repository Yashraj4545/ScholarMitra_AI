import subprocess
import time
import urllib.request
import json
import websocket

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9246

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
                return resp.get('result', {}).get('result', {}).get('value')

    js_code = """
    (() => {
        const ft = document.querySelector('.sm-landing-footer-text');
        if (!ft) return 'not found';
        let p = ft;
        let res = [];
        while (p) {
            const cs = window.getComputedStyle(p);
            const rect = p.getBoundingClientRect();
            res.push({
                tag: p.tagName,
                cls: p.className,
                bottom: rect.bottom,
                top: rect.top,
                height: rect.height,
                overflow: cs.overflow,
                overflowX: cs.overflowX,
                overflowY: cs.overflowY
            });
            p = p.parentElement;
        }
        return res;
    })()
    """
    print(json.dumps(eval_js(js_code), indent=2))
    ws.close()
finally:
    proc.terminate()
