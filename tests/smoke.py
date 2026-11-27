"""Smoke test: python3 tests/smoke.py  (serves the folder, plays a trip, screenshots to tests/shots/)"""
import http.server, threading, functools, os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'tests', 'shots'); os.makedirs(SHOTS, exist_ok=True)
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
H.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chromium')
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{port}/'); pg.wait_for_selector('.stripe')
    st = lambda: pg.evaluate('window.__RRT.state')
    check(pg.locator('.stripe').count() == 7, '7 color stripes')
    pg.screenshot(path=f'{SHOTS}/1-start.png', full_page=True)
    # settings: players + destination
    pg.click('#settingsBtn'); pg.fill('#stDest', "Grandma's House"); pg.fill('#stPlayers', 'Mat, Emily'); pg.wait_for_timeout(400)
    pg.screenshot(path=f'{SHOTS}/2-settings.png')
    pg.click('[data-act=done]')
    check(st()['players'] == ['Mat', 'Emily'], 'players saved')
    # find red/orange/yellow with spotter
    for c, who in [('red', 'Mat'), ('orange', 'Emily'), ('yellow', 'Mat')]:
        pg.click(f'.stripe[data-id={c}]'); pg.click(f'.chip[data-p="{who}"]')
    check(len(st()['trip']['found']) == 3, '3 colors found')
    check(st()['trip']['found']['orange']['by'] == 'Emily', 'spotter recorded')
    pg.wait_for_timeout(500); pg.screenshot(path=f'{SHOTS}/3-progress.png', full_page=True)
    # cybertruck
    pg.click('#cyberBtn'); pg.wait_for_timeout(400); pg.screenshot(path=f'{SHOTS}/4-cyber-confirm.png')
    pg.click('.chip[data-p="Emily"]'); pg.click('[data-act=ok]')
    pg.wait_for_timeout(400); pg.screenshot(path=f'{SHOTS}/5-cyber-flash.png')
    check(len(st()['trip']['found']) == 0 and st()['trip']['cybertrucks'] == 1, 'cybertruck resets all colors')
    pg.click('#undoBtn'); check(len(st()['trip']['found']) == 3, 'undo restores colors')
    pg.click('#cyberBtn'); pg.click('[data-act=ok]')
    # persistence
    pg.reload(); pg.wait_for_selector('.stripe')
    check(st()['trip']['cybertrucks'] == 1, 'state persists across reload')
    # win
    pg.wait_for_timeout(1800)
    for c in ['red','orange','yellow','green','blue','indigo','violet']:
        pg.click(f'.stripe[data-id={c}]'); pg.click('[data-act=ok]')
    check(st()['trip']['status'] == 'won', 'all 7 = win')
    check(st()['history'][0]['result'] == 'won', 'win saved to history')
    pg.wait_for_timeout(700); pg.screenshot(path=f'{SHOTS}/6-win.png')
    # new trip then arrive (loss)
    pg.click('[data-act=new]'); pg.click('[data-act=ok]')
    check(st()['trip']['status'] == 'playing' and not st()['trip']['found'], 'new trip clears board')
    pg.click('.stripe[data-id=green]'); pg.click('[data-act=ok]')
    pg.click('#arriveBtn'); pg.click('[data-act=ok]')
    check(st()['trip']['status'] == 'arrived', 'arrived ends trip')
    pg.screenshot(path=f'{SHOTS}/7-arrived.png')
    # light mode
    pg.click('[data-act=view]'); pg.click('#settingsBtn'); pg.click('.switch[data-k=theme]'); pg.click('[data-act=done]')
    check(pg.locator('#endOverlay.open').count() == 0, 'end screen stays dismissed after settings')
    pg.screenshot(path=f'{SHOTS}/8-light.png', full_page=True)
    check(not errs, 'no JS errors ' + ' | '.join(errs))
    b.close()
srv.shutdown()
print(f'\n{len(fails)} failure(s)'); sys.exit(1 if fails else 0)
