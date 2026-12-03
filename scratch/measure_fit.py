import subprocess
import time
import json
import urllib.request
import websocket
import base64
import os

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9223
out_path = r'd:\Projects\ScholarMitra_AI\scratch\current_live_fit.png'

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
        ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=15)
        
        # Wait for page to render
        for _ in range(30):
            time.sleep(0.4)
            ws.send(json.dumps({
                'id': 99,
                'method': 'Runtime.evaluate',
                'params': {'expression': '!!document.querySelector(".sm-hero-heading")', 'returnByValue': True}
            }))
            while True:
                r = json.loads(ws.recv())
                if r.get('id') == 99:
                    break
            if r.get('result', {}).get('result', {}).get('value') is True:
                break
        time.sleep(0.5)
        
        # Measure dimensions
        expr = """
        (() => {
            const doc = document.documentElement;
            const h = doc.scrollHeight;
            const vh = window.innerHeight;
            const header = document.querySelector('.st-key-sm_header_outer');
            const hero = document.querySelector('.st-key-sm_hero_container');
            const footer = document.querySelector('.st-key-sm_footer_container');
            const heading = document.querySelector('.sm-hero-heading');
            const desc = document.querySelector('.sm-hero-desc');
            const svg = document.querySelector('.sm-hero-svg');
            
            const getBox = el => el ? {
                top: Math.round(el.getBoundingClientRect().top),
                bottom: Math.round(el.getBoundingClientRect().bottom),
                height: Math.round(el.getBoundingClientRect().height)
            } : null;

            return {
                scrollHeight: h,
                innerHeight: vh,
                overflow: h - vh,
                header: getBox(header),
                hero: getBox(hero),
                footer: getBox(footer),
                heading: getBox(heading),
                desc: getBox(desc),
                svg: getBox(svg)
            };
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
                print('DOM metrics:', json.dumps(resp['result']['result']['value'], indent=2))
                break
                
        ws.send(json.dumps({'id': 2, 'method': 'Page.captureScreenshot', 'params': {'format': 'png'}}))
        while True:
            resp2 = json.loads(ws.recv())
            if resp2.get('id') == 2:
                with open(out_path, 'wb') as f:
                    f.write(base64.b64decode(resp2['result']['data']))
                print('Screenshot saved to:', out_path)
                break
        ws.close()
finally:
    proc.terminate()
