import subprocess
import time
import json
import urllib.request
import websocket

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9245
proc = subprocess.Popen([
    chrome_path, '--headless=new', f'--remote-debugging-port={port}',
    '--remote-allow-origins=*', '--disable-gpu', '--window-size=1366,768',
    'http://localhost:8501'
])
time.sleep(2.0)
try:
    with urllib.request.urlopen(f'http://localhost:{port}/json') as r:
        tabs = json.loads(r.read())
        target = [t for t in tabs if t.get('type') == 'page' and '8501' in t.get('url', '')][0]
    ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=15)
    
    # Click register in navbar
    ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': 'document.querySelector(".st-key-landing_register button")?.click()'}}))
    time.sleep(2.0)
    
    # Measure elements
    js = '''
    (() => {
        const card = document.querySelector('.st-key-sm_reg_card_wrap');
        const header = document.querySelector('.st-key-sm_header_outer');
        return {
            window_innerHeight: window.innerHeight,
            header_rect: header ? header.getBoundingClientRect() : null,
            card_rect: card ? card.getBoundingClientRect() : null,
            card_computed: card ? {
                padding: window.getComputedStyle(card).padding,
                margin: window.getComputedStyle(card).margin,
                height: window.getComputedStyle(card).height
            } : null,
            children: card ? Array.from(card.querySelectorAll('[data-testid="stVerticalBlock"] > div')).map(el => ({
                tag: el.tagName,
                cls: el.className,
                height: el.getBoundingClientRect().height,
                text: el.innerText.slice(0, 30)
            })) : []
        };
    })()
    '''
    ws.send(json.dumps({'id': 2, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True}}))
    while True:
        resp = json.loads(ws.recv())
        if resp.get('id') == 2:
            res_val = resp.get('result', {}).get('result', {}).get('value')
            if res_val is None:
                res_val = resp.get('result')
            print(json.dumps(res_val, indent=2))
            break
finally:
    proc.terminate()
