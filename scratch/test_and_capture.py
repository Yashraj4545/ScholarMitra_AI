import subprocess
import time
import json
import urllib.request
import websocket
import base64
import os

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9238
artifact_dir = r'C:\Users\DELL\.gemini\antigravity-ide\brain\6323f17d-a049-4470-a108-60b9f1f7b1e1'

proc = subprocess.Popen([
    chrome_path, '--headless=new', f'--remote-debugging-port={port}',
    '--remote-allow-origins=*', '--disable-gpu', '--window-size=1366,768',
    'http://localhost:8501'
])

try:
    time.sleep(2.5)
    with urllib.request.urlopen(f'http://localhost:{port}/json') as r:
        tabs = json.loads(r.read())
        target = [t for t in tabs if t.get('type') == 'page' and '8501' in t.get('url', '')][0]
    ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=15)
    
    msg_id = 100
    def send_cmd(method, params=None):
        global msg_id
        msg_id += 1
        payload = {'id': msg_id, 'method': method}
        if params:
            payload['params'] = params
        ws.send(json.dumps(payload))
        while True:
            resp = json.loads(ws.recv())
            if resp.get('id') == msg_id:
                return resp.get('result')

    def eval_js(js_code):
        return send_cmd('Runtime.evaluate', {'expression': js_code, 'returnByValue': True})

    def capture(name):
        res = send_cmd('Page.captureScreenshot', {'format': 'png'})
        if res and 'data' in res:
            out_path = os.path.join(artifact_dir, name)
            with open(out_path, 'wb') as f:
                f.write(base64.b64decode(res['data']))
            print(f'Captured: {out_path}')
            return out_path
        return None

    # Step 1: Capture Landing Page
    time.sleep(2.0)
    capture('landing_view.png')

    # Step 2: Click Navbar Login Button
    eval_js("document.querySelector('.st-key-landing_login button')?.click()")
    time.sleep(2.0)
    capture('login_view.png')

    # Step 3: Trigger login validation with empty inputs
    eval_js("document.querySelector('.st-key-login_submit button')?.click()")
    time.sleep(1.5)
    capture('login_validation_empty.png')

    # Step 4: Click Register from the bottom of Login card
    eval_js("document.querySelector('.st-key-login_switch_to_reg button')?.click()")
    time.sleep(2.0)
    capture('register_view.png')

    # Step 5: Trigger register validation with empty inputs
    eval_js("document.querySelector('.st-key-reg_submit button')?.click()")
    time.sleep(1.5)
    capture('register_validation_empty.png')

    # Step 6: Click Login from bottom of Register card
    eval_js("document.querySelector('.st-key-reg_switch_to_login button')?.click()")
    time.sleep(2.0)
    capture('login_view_returned.png')

    # Step 7: Click Logo from top navbar to return to Welcome page
    eval_js("document.querySelector('.sm-header-logo-link')?.click() || (window.location.href = '/?nav=welcome')")
    time.sleep(2.5)
    capture('landing_view_returned.png')

    ws.close()
finally:
    proc.terminate()
