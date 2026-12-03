import subprocess
import time
import json
import urllib.request
import websocket
import base64
import os

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9235

proc = subprocess.Popen([
    chrome_path, '--headless=new', f'--remote-debugging-port={port}',
    '--remote-allow-origins=*', '--disable-gpu', '--window-size=1366,768',
    'http://localhost:8501'
])

try:
    time.sleep(2.0)
    with urllib.request.urlopen(f'http://localhost:{port}/json') as r:
        tabs = json.loads(r.read())
        target = [t for t in tabs if t.get('type') == 'page' and '8501' in t.get('url', '')][0]
    ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=15)
    
    # Helper to capture
    def take_screenshot(filename):
        ws.send(json.dumps({'id': 1, 'method': 'Page.captureScreenshot', 'params': {'format': 'png'}}))
        while True:
            resp = json.loads(ws.recv())
            if resp.get('id') == 1:
                with open(os.path.join(r'd:\Projects\ScholarMitra_AI\scratch', filename), 'wb') as f:
                    f.write(base64.b64decode(resp['result']['data']))
                print(f'Saved {filename}')
                break

    # 1. Landing screenshot
    time.sleep(2.0)
    take_screenshot('landing_view.png')

    # 2. Click Login button
    click_login = """
    (() => {
        const btn = document.querySelector('.st-key-landing_login button');
        if (btn) btn.click();
    })()
    """
    ws.send(json.dumps({'id': 2, 'method': 'Runtime.evaluate', 'params': {'expression': click_login}}))
    while True:
        resp = json.loads(ws.recv())
        if resp.get('id') == 2:
            break
            
    time.sleep(2.0)
    take_screenshot('login_view.png')

    # 3. Click Create Account on login page
    click_create = """
    (() => {
        const btn = document.querySelector('.st-key-login_to_reg button');
        if (btn) btn.click();
    })()
    """
    ws.send(json.dumps({'id': 3, 'method': 'Runtime.evaluate', 'params': {'expression': click_create}}))
    while True:
        resp = json.loads(ws.recv())
        if resp.get('id') == 3:
            break
            
    time.sleep(2.0)
    take_screenshot('register_view.png')

    ws.close()
finally:
    proc.terminate()
