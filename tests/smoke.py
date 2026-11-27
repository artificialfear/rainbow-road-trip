"""Smoke tests: python3 tests/smoke.py
Solo play, then two-phone sync through a local MQTT broker (tests/broker.js).
One-time setup for the sync tests: cd tests && npm install
Screenshots go to tests/shots/."""
import http.server, threading, functools, os, sys, subprocess, socket, time
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = os.path.join(ROOT, 'tests')
SHOTS = os.path.join(TESTS, 'shots'); os.makedirs(SHOTS, exist_ok=True)
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
H.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
s = socket.socket(); s.bind(('127.0.0.1', 0)); bport = s.getsockname()[1]; s.close()
broker = subprocess.Popen(['node', os.path.join(TESTS, 'broker.js'), str(bport)], cwd=TESTS,
                          env=dict(os.environ, NODE_PATH=os.environ.get('NODE_PATH', os.path.join(TESTS, 'node_modules'))),
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
time.sleep(1.5)
fails = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)
BASE = f'http://127.0.0.1:{port}/?broker=ws://127.0.0.1:{bport}'

def phone(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True)
    pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_selector('.stripe'); return pg
st = lambda pg: pg.evaluate('window.__RRT.state')
dv = lambda pg: pg.evaluate('window.__RRT.derive()')
def wait_for(fn, ms=6000):
    end = time.time() + ms / 1000
    while time.time() < end:
        if fn(): return True
        time.sleep(0.1)
    return False

with sync_playwright() as p:
    b = p.chromium.launch(channel='chromium')
    A = phone(b)
    check(A.locator('.stripe').count() == 7, '7 color stripes')
    A.screenshot(path=f'{SHOTS}/1-start.png', full_page=True)

    # Settings: names, destination, deadline +2h
    A.click('#settingsBtn'); A.fill('#stDest', "Grandma's House"); A.fill('#stPlayers', 'Mat, Emily, Kid')
    A.click('[data-h="2"]'); A.wait_for_timeout(300)
    A.screenshot(path=f'{SHOTS}/2-settings.png')
    A.click('[data-act=done]')
    check(st(A)['trip']['meta']['players'] == ['Mat', 'Emily', 'Kid'], 'players saved')
    check(st(A)['trip']['meta']['deadline'] is not None, 'deadline set')
    check(A.locator('#pace.show').count() == 1, 'pace bar shows with a deadline')

    for c, who in [('red', 'Mat'), ('orange', 'Emily'), ('yellow', 'Mat')]:
        A.click(f'.stripe[data-id={c}]'); A.click(f'.chip[data-p="{who}"]')
    check(dv(A)['foundN'] == 3, '3 colors found')
    check(dv(A)['spotters'] == {'Mat': 2, 'Emily': 1}, 'spotter counts')
    A.wait_for_timeout(400); A.screenshot(path=f'{SHOTS}/3-progress.png', full_page=True)

    A.click('#cyberBtn')
    check(dv(A)['foundN'] == 0 and dv(A)['cybertrucks'] == 1, 'cybertruck resets instantly')
    A.wait_for_timeout(300); A.screenshot(path=f'{SHOTS}/4-cyber-toast.png')
    A.click('#toast [data-chip="Kid"]')
    check(dv(A)['cyberBy'] == {'Kid': 1}, 'cybertruck curse credited from toast')
    A.click('#undoBtn')
    check(dv(A)['foundN'] == 3, 'undo cybertruck restores colors')
    A.click('#cyberBtn'); A.wait_for_timeout(200)

    # Persistence
    A.reload(); A.wait_for_selector('.stripe')
    check(dv(A)['cybertrucks'] == 1, 'state persists across reload')

    # Six-color mode
    A.click('#settingsBtn'); A.click('[data-mode=six]'); A.click('[data-act=done]')
    check(A.locator('.stripe').count() == 6 and dv(A)['total'] == 6, '6-color mode merges blue and indigo')
    A.screenshot(path=f'{SHOTS}/5-six-mode.png', full_page=True)
    A.click('#settingsBtn'); A.click('[data-mode=seven]'); A.click('[data-act=done]')

    # ---------- Sync ----------
    A.click('#settingsBtn'); A.click('[data-act=room]'); A.click('[data-act=host]')
    code = st(A)['room']['code']
    check(wait_for(lambda: A.evaluate("window.__RRT.sync.status()") == 'ok'), 'phone A connects to broker')
    A.wait_for_timeout(300); A.screenshot(path=f'{SHOTS}/6-room.png')
    A.click('[data-act=done]')

    B = phone(b)
    B.click('#settingsBtn'); B.click('[data-act=room]'); B.fill('#joinCode', code.lower()); B.click('[data-act=join]')
    check(wait_for(lambda: st(B)['trip']['id'] == st(A)['trip']['id']), 'phone B adopts the room trip')
    check(st(B)['trip']['meta']['destination'] == "Grandma's House", 'B gets destination and names')

    A.click('.stripe[data-id=green]'); A.click('.chip[data-p="Emily"]')
    check(wait_for(lambda: 'green' in dv(B)['found']), "A's color shows on B")
    B.click('.stripe[data-id=blue]'); B.click('.chip[data-p="Kid"]')
    check(wait_for(lambda: 'blue' in dv(A)['found']), "B's color shows on A")
    B.click('#cyberBtn')
    check(wait_for(lambda: dv(A)['foundN'] == 0 and dv(A)['cybertrucks'] == 2), "B's Cybertruck wipes A")
    B.click('#undoBtn')
    check(wait_for(lambda: dv(A)['foundN'] == 2), "B's undo restores A")
    B.wait_for_timeout(300); B.screenshot(path=f'{SHOTS}/7-phone-b.png', full_page=True)

    # Offline catch-up: B goes offline, both make changes, B comes back
    B.context.set_offline(True)
    A.click('.stripe[data-id=red]'); A.click('.chip[data-p="Mat"]')
    B.click('.stripe[data-id=violet]'); B.click('.chip[data-p="Kid"]')
    B.wait_for_timeout(500); B.context.set_offline(False)
    check(wait_for(lambda: set(dv(A)['found']) == set(dv(B)['found']) == {'green','blue','red','violet'}, 15000),
          'boards merge after a dead zone')

    # Win syncs
    for c in ['orange', 'yellow', 'indigo']:
        A.click(f'.stripe[data-id={c}]'); A.click('.chip[data-p="Mat"]')
    check(wait_for(lambda: st(B)['trip']['status']['value'] == 'won'), 'win shows on both phones')
    B.wait_for_timeout(800); B.screenshot(path=f'{SHOTS}/8-win.png')
    check(any(h['result'] == 'won' for h in st(B)['history']), 'win saved to B history')

    # Scoreboard
    B.click('[data-act=view]'); B.click('#scoreBtn'); B.wait_for_timeout(300)
    B.screenshot(path=f'{SHOTS}/9-scoreboard.png')
    check(B.locator('table.score').count() == 2, 'scoreboard tables render')
    B.click('[data-act=done]')

    # New trip from B propagates
    B.click('#settingsBtn'); B.click('[data-act=new]'); B.fill('#ntDest', 'Beach'); B.click('[data-act=ok]')
    check(wait_for(lambda: st(A)['trip']['meta']['destination'] == 'Beach' and dv(A)['foundN'] == 0), 'new trip propagates')

    # Arrived
    A.click('[data-act=view]') if A.locator('#endOverlay.open').count() else None
    A.click('#arriveBtn'); A.click('[data-act=ok]')
    check(wait_for(lambda: st(B)['trip']['status']['value'] == 'arrived'), 'arrival syncs')

    # Light mode
    A.click('[data-act=view]'); A.click('#settingsBtn'); A.click('.switch[data-k=theme]'); A.click('[data-act=done]')
    check(A.locator('#endOverlay.open').count() == 0, 'end screen stays dismissed after settings')
    A.screenshot(path=f'{SHOTS}/10-light.png', full_page=True)

    # Leave room
    A.click('#roomPill'); A.click('[data-act=leave]')
    check(st(A)['room'] is None, 'leave room')

    check(not A.errs and not B.errs, 'no JS errors ' + ' | '.join(A.errs + B.errs))
    b.close()
broker.terminate(); srv.shutdown()
print(f'\n{len(fails)} failure(s)'); sys.exit(1 if fails else 0)
