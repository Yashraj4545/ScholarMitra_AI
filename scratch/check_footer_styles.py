import subprocess
import time
import urllib.request
import json
import websocket

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9247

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
        const p = ft.parentElement;
        const md = p.parentElement;
        const stMd = md.parentElement;
        const el = stMd.parentElement;
        const fc = el.parentElement;

        const getStyles = node => {
            const cs = window.getComputedStyle(node);
            return {
                boxSizing: cs.boxSizing,
                display: cs.display,
                height: cs.height,
                minHeight: cs.minHeight,
                maxHeight: cs.maxHeight,
                padding: cs.padding,
                margin: cs.margin,
                lineHeight: cs.lineHeight,
                fontSize: cs.fontSize,
                overflow: cs.overflow,
                overflowY: cs.overflowY,
                position: cs.position
            };
        };

        return {
            ft: getStyles(ft),
            p: getStyles(p),
            md: getStyles(md),
            stMd: getStyles(stMd),
            el: getStyles(el),
            fc: getStyles(fc)
        };
    })()
    """
    print(json.dumps(eval_js(js_code), indent=2))
    ws.close()
finally:
    proc.terminate()
