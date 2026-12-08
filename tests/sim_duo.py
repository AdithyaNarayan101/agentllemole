"""Two simulated people share one device and play Double Agent (pass and play).
usage: python3 sim_duo.py OUTDIR desktop|phone [--pause] [--both-moles] [--loyal-choose] [--no-accidents]
Checks: the session completes; every private screen follows a handover to that player; shared screens never show
roles (before the game ends) or chips; both roles get the same number of private screens per round; data consistency;
pause/restart; layout overflow."""
import sys, os, json, random, time, collections
from playwright.sync_api import sync_playwright
OUT, DEV = sys.argv[1], sys.argv[2]; DO_PAUSE = '--pause' in sys.argv; BOTH = '--both-moles' in sys.argv; CHOOSE = '--loyal-choose' in sys.argv; NOACC = '--no-accidents' in sys.argv
os.makedirs(OUT, exist_ok=True); random.seed(11)
URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '../tasks/double-agent-duo.html')) + '?fast=1'
errors, shots, downloads, leaks = [], set(), [], []
def shot(pg, tag):
    if tag in shots: return
    shots.add(tag); pg.screenshot(path=os.path.join(OUT, tag + '.png'), full_page=True)
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(**(dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True) if DEV == 'phone' else dict(viewport={'width': 1280, 'height': 860})), accept_downloads=True)
    pg = ctx.new_page(); touch = DEV == 'phone'
    pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errors.append(m.text))
    pg.on('download', lambda d: (downloads.append(d.suggested_filename), d.save_as(os.path.join(OUT, d.suggested_filename))))
    tap = (lambda l: l.tap()) if touch else (lambda l: l.click())
    pg.goto(URL); shot(pg, 'landing')
    pg.fill('#l_pidA', 'P01'); pg.fill('#l_pidB', 'P02')
    if BOTH or CHOOSE or NOACC:
        tap(pg.locator('#customBtn'))
        if BOTH: pg.locator('#s_bothMoles').set_checked(True); pg.fill('#s_nGames', '8')
        if CHOOSE: pg.locator('#s_loyalChoose').set_checked(True)
        if NOACC: pg.locator('#s_accidentsOn').set_checked(False)
        shot(pg, 'setup'); tap(pg.locator('#startBtn'))
    else: tap(pg.locator('#quickBtn'))
    t0 = time.time(); idle = 0; paused_done = False; checks = {}
    while time.time() - t0 < 900:
        if pg.locator('#dlAll').count(): break
        st = pg.evaluate('DA.state()'); g = st.get('G') or {}
        if DO_PAUSE and not paused_done and g.get('idx') == 2 and g.get('t') == 2 and st['inRound'] and st['holder'] in (0, 1):
            (pg.locator('#pauseBtn').tap() if touch and pg.locator('#pauseBtn').is_visible() else pg.keyboard.press('p'))
            pg.wait_for_function('DA.state().paused'); shot(pg, 'paused'); checks['pause_text'] = pg.inner_text('#overlayCard')
            tap(pg.locator('#resumeBtn')); time.sleep(.2); paused_done = True
            checks['after_resume_holder'] = pg.evaluate('DA.state().holder'); shot(pg, 'after_resume'); continue
        if pg.locator('#overlay').evaluate('e => getComputedStyle(e).display') != 'none': time.sleep(.05); continue
        p = pg.locator('#panel')
        if not p.count(): time.sleep(.05); idle += 1; continue
        title = (pg.locator('#panel h2').first.inner_text() if pg.locator('#panel h2').count() else 'x')[:26].replace(' ', '_').replace('/', '_').replace('?', '').replace('…', '').replace(':', '')
        # privacy checks on shared screens (before the game is over)
        if pg.locator('#board').count() and 'Shared screen' in pg.inner_text('#boardCard'):
            if not (g.get('over')) and pg.locator('#board .rolecard').count(): leaks.append(('role badge on shared screen', g))
            if 'Your chip' in pg.inner_text('#histCard'): leaks.append(('chip column on shared screen', g))
            shot(pg, 'shared_' + title)
        if 'by accident 0%' in pg.inner_text('#panel') or 'misfires 0%' in pg.inner_text('#panel'): leaks.append(('says 0% misfire', title))
        if pg.locator('.handover').count():
            if pg.locator('#board').count(): leaks.append(('board visible on handover', g))
            shot(pg, 'handover_' + ('both' if 'Both' in pg.inner_text('#panel') else 'player'))
            tap(pg.locator('#panel .btnrow button').first); idle = 0; continue
        if p.locator('.dot').count():
            shot(pg, 'q_' + title); n = random.randint(1, 10)
            if not touch and random.random() < .4: pg.keyboard.press(str(n % 10)); pg.keyboard.press('Enter')
            else: tap(p.locator(f'.dot[data-n="{n}"]')); tap(p.locator('button.primary'))
            idle = 0; continue
        btns = p.locator('.btnrow button')
        if btns.count() and any(b.is_enabled() for b in btns.all()):
            labels = [b.inner_text() for b in btns.all()]; shot(pg, title); pick = 0
            if any('Sabotage' in l for l in labels): want = 'Sabotage' if random.random() < .55 else 'Support'; pick = next(i for i, l in enumerate(labels) if want in l)
            elif any('Audit partner' in l for l in labels): want = 'Audit partner' if random.random() < .5 else 'No audit'; pick = next(i for i, l in enumerate(labels) if want in l)
            elif any('Fail on purpose' in l for l in labels): want = 'Fail on purpose' if random.random() < .2 else 'Support'; pick = next(i for i, l in enumerate(labels) if want in l)
            elif any('Reveal' in l for l in labels): want = 'Reveal' if random.random() < .5 else 'Hide'; pick = next(i for i, l in enumerate(labels) if want in l)
            if not touch and len(labels) == 1 and random.random() < .3: pg.keyboard.press(' ')
            else: tap(btns.nth(pick))
            idle = 0; continue
        idle += 1; time.sleep(.03)
        if idle > 600: shot(pg, 'STUCK'); errors.append('stuck'); break
    time.sleep(1); shot(pg, 'summary')
    pg.locator('details.deb').first.evaluate('e => e.open = true'); shot(pg, 'summary_open')
    overflow = pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
    rows = pg.evaluate('DA.rows()'); asks = pg.evaluate('DA.debug.asks')
    br.close()
# same number of private screens per round for both players (each attempt counted together)
per = collections.Counter((a['g'], a['t'], a['p']) for a in asks if a['t'])
unequal = [(k[0], k[1], per[(k[0], k[1], 0)], per[(k[0], k[1], 1)]) for k in per if k[2] == 0 and per[(k[0], k[1], 0)] != per[(k[0], k[1], 1)]]
ev = lambda e: [r for r in rows if r['event'] == e and not r['aborted']]
games = {}
for r in ev('game_end'): games.setdefault(r['game'], {})[r['player']] = (r['role'], r['response'], r['truth'])
res = dict(errors=errors[:10], overflow=overflow, leaks=leaks[:10], checks=checks, downloads=sorted(downloads), n_rows=len(rows), games=len(games),
           game_types=sorted({r['game_type'] for r in rows if r['game_type']}),
           results_consistent=all(len(v) == 2 and v['A'][2] == v['B'][2] and (BOTH or any(r.get('both_moles') in (1, '1') for r in rows) or not (v['A'][0] == 'mole' and v['B'][0] == 'mole')) for v in games.values()),
           unequal_private_turns=unequal[:10], handovers=len([r for r in rows if r['event'] == 'handover']),
           handovers_per_round=round(len([r for r in rows if r['event'] == 'handover' and r['round'] != '']) / max(1, len(ev('round_start'))), 2),
           restarts=len([r for r in rows if r['event'] == 'round_restart']), aborted=len([r for r in rows if r['aborted']]),
           partner_susp_with_truth=len([r for r in ev('partner_susp') if r['truth'] != '']))
json.dump(rows, open(os.path.join(OUT, 'rows.json'), 'w')); print(json.dumps(res, indent=1))
