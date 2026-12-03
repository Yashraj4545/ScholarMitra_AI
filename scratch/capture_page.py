import subprocess
import time
import json
import urllib.request
import base64
import os
import websocket

def capture_and_measure(viewport_w=1366, viewport_h=768, filename="welcome_1366x768.png", port=9229):
    chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    out_dir = r'C:\Users\DELL\.gemini\antigravity-ide\brain\3f2d599a-de10-4650-951f-f00f61256f3e\scratch'
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, filename)
    
    proc = subprocess.Popen([
        chrome_path,
        '--headless=new',
        f'--remote-debugging-port={port}',
        '--remote-allow-origins=*',
        '--disable-gpu',
        f'--window-size={viewport_w},{viewport_h}',
        '--hide-scrollbars',
        'http://localhost:8501'
    ])
    
    try:
        # Give chrome time to start
        target = None
        for _ in range(20):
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
                
        if not target:
            print("Failed to find localhost:8501 page tab")
            return None
            
        print("Connected to target tab:", target.get('url'), target.get('title'))
        ws_url = target.get('webSocketDebuggerUrl')
        ws = websocket.create_connection(ws_url, timeout=15)
        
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
        
        # Override device metrics to requested viewport
        send_cdp("Emulation.setDeviceMetricsOverride", {
            "width": viewport_w,
            "height": viewport_h,
            "deviceScaleFactor": 1,
            "mobile": False
        })
        
        # Poll until Streamlit has rendered the welcome page
        print(f"Waiting for Streamlit render ({viewport_w}x{viewport_h})...")
        rendered = False
        for i in range(25):
            time.sleep(0.4)
            res = send_cdp("Runtime.evaluate", {
                "expression": "document.querySelector('.sm-hero-heading') ? document.querySelector('.sm-hero-heading').innerText : ''",
                "returnByValue": True
            })
            val = res.get("result", {}).get("result", {}).get("value", "")
            if "Discover Scholarships" in val:
                print(f"Rendered in {(i+1)*0.4:.1f}s!")
                rendered = True
                break
                
        if not rendered:
            print("Warning: Page did not render in time!")
            
        # Give 0.5s for fonts & styles
        time.sleep(0.5)
        
        # Measure DOM
        measure_expr = """
        (() => {
            const doc = document.documentElement;
            const winH = window.innerHeight;
            const winW = window.innerWidth;
            const scrollH = doc.scrollHeight;
            const container = document.querySelector('.main .block-container');
            const heroHeading = document.querySelector('.sm-hero-heading');
            const workflowCard = document.querySelector('.sm-workflow-card');
            const featureCards = Array.from(document.querySelectorAll('.sm-feature-card')).map(c => {
                const r = c.getBoundingClientRect();
                return {
                    title: c.querySelector('.sm-feature-title')?.innerText,
                    h: Math.round(r.height),
                    w: Math.round(r.width),
                    top: Math.round(r.top),
                    bottom: Math.round(r.bottom)
                };
            });
            const footer = document.querySelector('.main .block-container > div:last-child');
            const cr = container ? container.getBoundingClientRect() : null;
            const wr = workflowCard ? workflowCard.getBoundingClientRect() : null;
            const hr = heroHeading ? heroHeading.getBoundingClientRect() : null;
            const ftr = footer ? footer.getBoundingClientRect() : null;
            
            return {
                viewport: { w: winW, h: winH },
                scrollHeight: scrollH,
                hasVerticalScroll: scrollH > winH,
                overflowPx: Math.max(0, scrollH - winH),
                container: cr ? {
                    width: Math.round(cr.width),
                    height: Math.round(cr.height),
                    top: Math.round(cr.top),
                    bottom: Math.round(cr.bottom)
                } : null,
                workflowCard: wr ? {
                    width: Math.round(wr.width),
                    height: Math.round(wr.height),
                    top: Math.round(wr.top),
                    bottom: Math.round(wr.bottom)
                } : null,
                heroTop: hr ? Math.round(hr.top) : null,
                featureCards: featureCards,
                footerBottom: ftr ? Math.round(ftr.bottom) : null
            };
        })()
        """
        measures = send_cdp("Runtime.evaluate", {"expression": measure_expr, "returnByValue": True})
        result_data = measures.get("result", {}).get("result", {}).get("value", {})
        print("Measurements:\n", json.dumps(result_data, indent=2))
        
        # Capture screenshot
        shot_res = send_cdp("Page.captureScreenshot", {"format": "png"})
        shot_b64 = shot_res.get("result", {}).get("data", "")
        if shot_b64:
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(shot_b64))
            print("Saved screenshot to:", out_path)
            
        ws.close()
        return result_data
    finally:
        proc.terminate()

if __name__ == "__main__":
    capture_and_measure(1366, 768, "welcome_1366x768.png", 9229)
