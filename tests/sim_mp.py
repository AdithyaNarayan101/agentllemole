"""Two simulated humans play Double Agent (two-player) against each other.
usage: python3 sim_mp.py OUTDIR local|peer [--phone-guest] [--pause] [--drop]
  local : same-browser link (?transport=local), both pages in one browser context
  peer  : real WebRTC via a local PeerJS server (start it first: npx peerjs --port 9000 --path /myapp),
          host and guest in separate browser contexts
Serves the repo at http://localhost:8765 (start: python3 -m http.server 8765 in the repo root).
Checks: both reach the summary, both downloads, data consistency, pause/restart, disconnect + rejoin, layout overflow."""
import sys, os, json, random, time, csv, io
from playwright.sync_api import sync_playwright

OUT, MODE = sys.argv[1], sys.argv[2]
PHONE = '--phone-guest' in sys.argv; DO_PAUSE = '--pause' in sys.argv; DO_DROP = '--drop' in sys.argv; DO_END = '--end-guest' in sys.argv
os.makedirs(OUT, exist_ok=True)
BASE = 'http://localhost:8765/tasks/double-agent-mp.html'
Q = '?fast=1' + ('&transport=local' if MODE == 'local' else '&peerhost=127.0.0.1&peerport=9000&peerpath=/myapp&peersecure=0')
PEERJS = '/home/claude/mp/node_modules/peerjs/dist/peerjs.min.js'
random.seed(7)
errors, shots, downloads = [], set(), {'host': [], 'guest': []}

def attach(page, who):
    page.on('pageerror', lambda e: errors.append(f'{who} pageerror: {e}'))
    page.on('console', lambda m: m.type == 'error' and errors.append(f'{who} console: {m.text}'))
    page.on('download', lambda d: (downloads[who].append(d.suggested_filename), d.save_as(os.path.join(OUT, who + '_' + d.suggested_filename))))

def shot(page, who, tag):
    key = who + tag
    if key in shots: return
    shots.add(key); page.screenshot(path=os.path.join(OUT, f'{who}_{tag}.png'), full_page=True)

def visible(page, sel):
    try: return page.locator(sel).first.is_visible()
    except Exception: return False

def act(page, who, touch):
    """take one action if the page is waiting for input; returns True if something was done"""
    if visible(page, '#overlay') and page.locator('#overlay').evaluate('e => getComputedStyle(e).display') != 'none': return False
    p = page.locator('#panel')
    if not p.count(): return False
    txt = p.inner_text()
    title = (page.locator('#panel h2').first.inner_text() if page.locator('#panel h2').count() else 'x')[:24].replace(' ', '_').replace('/', '_').replace('?', '').replace('…', '')
    tap = (lambda loc: loc.tap()) if touch else (lambda loc: loc.click())
    if p.locator('.dot').count():
        shot(page, who, 'q_' + title)
        n = random.randint(1, 10)
        if not touch and random.random() < .4: page.keyboard.press(str(n % 10)); page.keyboard.press('Enter')
        else: tap(p.locator(f'.dot[data-n="{n}"]')); tap(p.locator('button.primary'))
        return True
    btns = p.locator('.btnrow button')
    if not btns.count(): return False
    if not any(b.is_enabled() for b in btns.all()):
        shot(page, who, 'DISABLED_' + title); return False
    labels = [b.inner_text() for b in btns.all()]
    shot(page, who, title)
    pick = 0
    if any('Sabotage' in l for l in labels): want = 'Sabotage' if random.random() < .55 else 'Support'; pick = next(i for i, l in enumerate(labels) if want in l)
    elif any('Audit partner' in l for l in labels): want = 'Audit partner' if random.random() < .5 else 'No audit'; pick = next(i for i, l in enumerate(labels) if want in l)
    if not touch and random.random() < .3 and len(labels) == 1: page.keyboard.press(' ')
    else: tap(btns.nth(pick))
    return True

def state(page):
    try: return page.evaluate('DA.state()')
    except Exception: return {}

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctxH = br.new_context(viewport={'width': 1280, 'height': 860}, accept_downloads=True)
    phone = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, accept_downloads=True)
    ctxG = ctxH if MODE == 'local' else br.new_context(**(phone if PHONE else {'viewport': {'width': 1100, 'height': 800}, 'accept_downloads': True}))
    for c in {id(ctxH): ctxH, id(ctxG): ctxG}.values(): c.route('https://cdn.jsdelivr.net/npm/peerjs@1.5.4/dist/peerjs.min.js', lambda r: r.fulfill(path=PEERJS, content_type='application/javascript'))
    H = ctxH.new_page(); attach(H, 'host')
    H.goto(BASE + Q); shot(H, 'host', 'landing')
    H.fill('#l_pid', 'H01'); H.click('#hostStd')
    H.wait_for_selector('#roomCode', timeout=20000); code = H.inner_text('#roomCode'); shot(H, 'host', 'room')
    def open_guest():
        g = ctxG.new_page(); attach(g, 'guest'); g.goto(BASE + Q + '&join=' + code)
        g.fill('#l_pid', 'G01'); (g.locator('#joinBtn').tap() if PHONE else g.click('#joinBtn')); return g
    Gp = open_guest(); shot(Gp, 'guest', 'landing_join')
    H.wait_for_selector('#beginBtn', timeout=30000); shot(H, 'host', 'partner_joined'); shot(Gp, 'guest', 'waiting')
    H.click('#beginBtn')
    t0 = time.time(); paused_done = dropped_done = False; idle = 0; checks = {}
    while time.time() - t0 < 900:
        if visible(H, '#dlAll') and visible(Gp, '#dlAll'): break
        sh, sg = state(H), state(Gp)
        g = (sh or {}).get('G') or {}
        # pause test: guest presses P (or taps Pause) in round 2 of game 2
        if DO_PAUSE and not paused_done and g.get('idx') == 2 and g.get('t') == 2 and sh.get('inRound') and sh.get('phase') == 'round':
            time.sleep(.2)
            (Gp.locator('#pauseBtn').tap() if PHONE else Gp.keyboard.press('p'))
            H.wait_for_function('DA.state().paused', timeout=10000); time.sleep(.3)
            shot(H, 'host', 'paused_by_partner'); shot(Gp, 'guest', 'paused_by_me')
            checks['pause_overlay_host'] = H.inner_text('#overlayCard'); checks['pause_overlay_guest'] = Gp.inner_text('#overlayCard')
            H.click('#resumeBtn'); time.sleep(.5); paused_done = True; continue
        # drop test: close the guest page in round 2 of game 3, then rejoin
        if DO_DROP and not dropped_done and g.get('idx') == 3 and g.get('t') == 2 and sh.get('phase') == 'round':
            Gp.close(); t1 = time.time()
            H.wait_for_function("document.querySelector('#overlayCard') && document.querySelector('#overlayCard').innerText.includes('connection dropped')", timeout=30000)
            checks['drop_detect_s'] = round(time.time() - t1, 1); shot(H, 'host', 'partner_dropped')
            Gp = open_guest(); H.wait_for_selector('#resumeBtn', timeout=30000); time.sleep(.5)
            shot(H, 'host', 'partner_back'); shot(Gp, 'guest', 'rejoined'); checks['rejoin_overlay_host'] = H.inner_text('#overlayCard')
            H.click('#resumeBtn'); time.sleep(.5); dropped_done = True; continue
        if DO_END and g.get('idx') == 2 and g.get('t') == 2 and sh.get('phase') == 'round':
            Gp.click('#endBtn'); time.sleep(.6); checks['end_confirm_guest'] = Gp.inner_text('#overlayCard'); shot(Gp, 'guest', 'end_confirm')
            Gp.click('#yesEnd'); H.wait_for_selector('#dlAll', timeout=15000); Gp.wait_for_selector('#dlAll', timeout=15000); break
        did = act(H, 'host', False) | act(Gp, 'guest', PHONE)
        if not did:
            idle += 1; time.sleep(.05)
            if idle > 400: shot(H, 'host', 'STUCK'); shot(Gp, 'guest', 'STUCK'); errors.append('stuck: no actionable screen for 20s ' + json.dumps([sh.get('phase'), sg.get('phase')])); break
        else: idle = 0
    time.sleep(1.5)
    shot(H, 'host', 'summary'); shot(Gp, 'guest', 'summary')
    over = {who: pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1') for who, pg in [('host', H), ('guest', Gp)]}
    rows = H.evaluate('DA.rows()')
    br.close()

# data checks
ev = lambda e: [r for r in rows if r['event'] == e and not r['aborted']]
games = {}
for r in ev('game_end'): games.setdefault(r['game'], {})[r['player']] = (r['role'], r['response'], r['truth'])
consistent = all(len(v) == 2 and (v['host'][2] == v['guest'][2]) and (v['host'][0] != 'mole' or v['guest'][0] != 'mole') for v in games.values())
outc = [r for r in ev('outcome')]
chip_match = all(any(o2['player'] != o['player'] and o2['game'] == o['game'] and o2['round'] == o['round'] and o2['your_chip'] == o['partner_chip'] for o2 in outc) for o in outc)
ps = [r for r in ev('partner_susp') if r['truth'] != '']
res = {
    'errors': errors[:20], 'overflow': over, 'checks': checks,
    'downloads': {k: sorted(v) for k, v in downloads.items()},
    'n_rows': len(rows), 'games': len(games), 'game_types': sorted({r['game_type'] for r in rows if r['game_type']}),
    'results_consistent': consistent, 'chips_mirror': chip_match,
    'restarts': len([r for r in rows if r['event'] == 'round_restart']), 'aborted_rows': len([r for r in rows if r['aborted']]),
    'disconnects': [r['event'] for r in rows if r['event'] in ('disconnect', 'reconnect')],
    'partner_susp_with_truth': len(ps), 'questions_per_round_per_player': {pl: round(len([r for r in rows if r['player'] == pl and not r['aborted'] and r['event'] in ('sab_pred', 'blame_pred', 'susp_partner', 'audit_now', 'partner_susp', 'partner_heat', 'mole_heat')]) / max(1, len([r for r in rows if r['player'] == pl and r['event'] == 'outcome' and not r['aborted']])), 2) for pl in ('host', 'guest')},
    'events': sorted({r['event'] for r in rows}),
}
json.dump(rows, open(os.path.join(OUT, 'rows.json'), 'w'))
print(json.dumps(res, indent=1))
