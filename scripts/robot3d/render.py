import base64, json, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
here = Path(__file__).parent
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8777', '--bind', '127.0.0.1'], cwd=here, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    with sync_playwright() as s:
        b = s.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        g = b.new_page(viewport={'width': 840, 'height': 1308})
        g.on('console', lambda m: print('console', m.text)); g.on('pageerror', lambda e: print('ERR', e))
        g.goto('http://127.0.0.1:8777/scene.html'); g.wait_for_function('window.ready', timeout=120000)
        for part in ('head', 'body', 'arm', 'all'):
            (here / f'robot_{part}.webp').write_bytes(base64.b64decode(g.evaluate('p=>shot(p)', part).split(',')[1]))
        print(json.dumps(g.evaluate('anchors')))
        b.close()
finally:
    srv.terminate()
