import subprocess, time, json, urllib.request, websocket

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
port = 9250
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
    
    js = '''
    (() => {
        const header = document.querySelector('.st-key-sm_header_outer');
        const hero = document.querySelector('.st-key-sm_hero_container');
        const footer = document.querySelector('.st-key-sm_footer_container');
        const main = document.querySelector('.main .block-container');
        return {
            window_innerHeight: window.innerHeight,
            main_computed: main ? {
                paddingTop: window.getComputedStyle(main).paddingTop,
                paddingBottom: window.getComputedStyle(main).paddingBottom,
                marginTop: window.getComputedStyle(main).marginTop
            } : null,
            header: header ? { top: header.getBoundingClientRect().top, bottom: header.getBoundingClientRect().bottom, height: header.getBoundingClientRect().height } : null,
            hero: hero ? { top: hero.getBoundingClientRect().top, bottom: hero.getBoundingClientRect().bottom, height: hero.getBoundingClientRect().height } : null,
            footer: footer ? { top: footer.getBoundingClientRect().top, bottom: footer.getBoundingClientRect().bottom, height: footer.getBoundingClientRect().height } : null,
            footer_computed: footer ? {
                margin: window.getComputedStyle(footer).margin,
                padding: window.getComputedStyle(footer).padding
            } : null
        };
    })()
    '''
    ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': js, 'returnByValue': True}}))
    while True:
        resp = json.loads(ws.recv())
        if resp.get('id') == 1:
            print(json.dumps(resp['result'].get('result', {}).get('value', resp['result']), indent=2))
            break
finally:
    proc.terminate()
