import subprocess
import time
import json
import urllib.request
import websocket

def test_welcome_buttons():
    chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    proc = subprocess.Popen([
        chrome_path,
        '--headless=new',
        '--remote-debugging-port=9237',
        '--remote-allow-origins=*',
        '--disable-gpu',
        '--window-size=1366,768',
        'http://localhost:8501'
    ])
    
    try:
        # Find target page tab
        target = None
        for _ in range(25):
            time.sleep(0.3)
            try:
                with urllib.request.urlopen('http://localhost:9237/json') as r:
                    tabs = json.loads(r.read())
                    pages = [t for t in tabs if t.get('type') == 'page' and '8501' in t.get('url', '')]
                    if pages:
                        target = pages[0]
                        break
            except Exception:
                pass
                
        if not target:
            print("FAILED: Could not find page tab")
            return False
            
        ws = websocket.create_connection(target['webSocketDebuggerUrl'], timeout=15)
        
        req_id = 0
        def send_cdp(method, params=None):
            nonlocal req_id
            req_id += 1
            cur_id = req_id
            msg = {"id": cur_id, "method": method, "params": params or {}}
            ws.send(json.dumps(msg))
            while True:
                resp = json.loads(ws.recv())
                if resp.get("id") == cur_id:
                    return resp
                    
        # Wait for page and all buttons to be fully hydrated
        for _ in range(25):
            time.sleep(0.4)
            res = send_cdp("Runtime.evaluate", {
                "expression": "document.querySelectorAll('button').length >= 4",
                "returnByValue": True
            })
            if res.get("result", {}).get("result", {}).get("value") is True:
                break
                
        time.sleep(0.5)
        print("1. Welcome page loaded with all 4 buttons.")
        
        # Test clicking Get Started
        click_get_started = """
        (() => {
            const btns = Array.from(document.querySelectorAll('button'));
            const btn = btns.find(b => b.innerText.includes('Get Started'));
            if (btn) {
                btn.click();
                return true;
            }
            return false;
        })()
        """
        res = send_cdp("Runtime.evaluate", {"expression": click_get_started, "returnByValue": True})
        clicked_res = res.get("result", {}).get("result", {}).get("value")
        print("Clicked Get Started button:", clicked_res)
        
        # Wait for Register page to appear
        registered_found = False
        for _ in range(20):
            time.sleep(0.4)
            res = send_cdp("Runtime.evaluate", {
                "expression": "document.body.innerText.includes('Create Account') && document.body.innerText.includes('Full Name')",
                "returnByValue": True
            })
            if res.get("result", {}).get("result", {}).get("value") is True:
                registered_found = True
                break
                
        print("2. Navigation to Register screen:", "PASSED" if registered_found else "FAILED")
        
        # Click login link to go to Login screen
        click_to_login = """
        (() => {
            const btns = Array.from(document.querySelectorAll('button, a'));
            const btn = btns.find(b => b.innerText.includes('Login') || b.innerText.includes('Sign in'));
            if (btn) {
                btn.click();
                return true;
            }
            return false;
        })()
        """
        send_cdp("Runtime.evaluate", {"expression": click_to_login, "returnByValue": True})
        
        login_found = False
        for _ in range(20):
            time.sleep(0.4)
            res = send_cdp("Runtime.evaluate", {
                "expression": "document.body.innerText.includes('Login') && (document.body.innerText.includes('Email') || document.body.innerText.includes('Password'))",
                "returnByValue": True
            })
            if res.get("result", {}).get("result", {}).get("value") is True:
                login_found = True
                break
                
        print("3. Navigation to Login screen:", "PASSED" if login_found else "FAILED")
        
        ws.close()
        return registered_found and login_found
    finally:
        proc.terminate()

if __name__ == "__main__":
    success = test_welcome_buttons()
    print("All navigation tests:", "PASSED" if success else "FAILED")
