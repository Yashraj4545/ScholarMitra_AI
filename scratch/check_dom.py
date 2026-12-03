import subprocess
import time
import urllib.request
import json
import websocket

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9243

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

    def eval_js(js):
        ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True}}))
        while True:
            resp = json.loads(ws.recv())
            if resp.get('id') == 1:
                res_obj = resp.get('result', {})
                return res_obj.get('result', {}).get('value')

    print("Title:", eval_js("document.title"))
    js_inspect = """
    (() => {
        const ft = document.querySelector('.sm-landing-footer-text');
        const fc = document.querySelector('.st-key-sm_footer_container');
        const docH = document.documentElement.clientHeight;
        const scrollH = document.documentElement.scrollHeight;
        const toObj = r => r ? { top: r.top, bottom: r.bottom, height: r.height, left: r.left, width: r.width } : null;
        return {
            docH, scrollH,
            ftRect: toObj(ft.getBoundingClientRect()),
            fcRect: toObj(fc.getBoundingClientRect()),
            ftParentRect: toObj(ft.parentElement.getBoundingClientRect()),
            stElementRect: toObj(ft.closest('.stElementContainer')?.getBoundingClientRect()),
            computed: {
                ftLineHeight: window.getComputedStyle(ft).lineHeight,
                ftFontSize: window.getComputedStyle(ft).fontSize,
                ftMargin: window.getComputedStyle(ft).margin,
                ftPadding: window.getComputedStyle(ft).padding,
                fcMargin: window.getComputedStyle(fc).margin,
                fcPadding: window.getComputedStyle(fc).padding,
                fcBorderTop: window.getComputedStyle(fc).borderTop,
                stElementOverflow: window.getComputedStyle(ft.closest('.stElementContainer')).overflow
            }
        };
    })()
    """
    print("Inspection details:")
    print(json.dumps(eval_js(js_inspect), indent=2))
    ws.close()
finally:
    proc.terminate()
