"""Simulated participant for Double Agent. Usage: python3 sim_da.py <outdir> desktop|phone|landscape '{"nGames":4}'"""
import json, os, random, sys, time
from playwright.sync_api import sync_playwright
OUT, MODE = sys.argv[1], sys.argv[2]
SET = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
PAUSE_AT = SET.pop('_pause_at', None); HIDE_AT = SET.pop('_hide_at', None); SHOTS = SET.pop('_shots', True); STANDARD = SET.pop('_standard', False)
os.makedirs(OUT, exist_ok=True)
URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '../tasks/double-agent.html')) + '?fast=1' + ('' if STANDARD else '&mode=custom')
random.seed(int(os.environ.get('SEED', '11'))); W_FAIR = float(os.environ.get('W_BOT', '0.6')); W_OWN = 1 - W_FAIR
clamp = lambda v: max(0, min(100, int(round(v))))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    vp = {'desktop': dict(viewport={'width': 1280, 'height': 860}), 'phone': dict(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=2), 'landscape': dict(viewport={'width': 844, 'height': 390}, has_touch=True, is_mobile=True, device_scale_factor=2)}[MODE]
    ctx = b.new_context(accept_downloads=True, **vp); page = ctx.new_page()
    errors, dls = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('download', lambda d: (d.save_as(os.path.join(OUT, d.suggested_filename)), dls.append(d.suggested_filename)))
    page.goto(URL); touch = MODE != 'desktop'
    press = lambda loc: (loc.tap() if touch else loc.click())
    shot = lambda n, full=False: SHOTS and page.screenshot(path=os.path.join(OUT, f'{MODE}_{n}.png'), full_page=full)
    if STANDARD:
        shot('landing', True); page.fill('#l_pid', os.environ.get('PID', 'SIM01')); press(page.locator('#quickBtn'))
    else:
        shot('setup', True); page.fill('#s_pid', os.environ.get('PID', 'SIM01'))
        for k, v in SET.items():
            el = page.locator('#s_' + k)
            if isinstance(v, bool): el.set_checked(v)
            elif el.evaluate('e=>e.tagName') == 'SELECT': el.select_option(str(v))
            else: el.fill(str(v))
        press(page.locator('#startBtn'))
    shots, paused_done, hidden_done, t0, pyerr = set(), False, False, time.time(), []
    while time.time() - t0 < 900:
        st = page.evaluate("""() => { const s = DA.state(), p = document.querySelector('#panel');
          return { ended: s.ended, paused: s.paused, inRound: s.inRound, t: s.G ? s.G.t : null, game: s.G ? s.G.idx : null, practice: s.G ? s.G.isPractice : null, role: s.G ? s.G.role : null,
            prompt: DA.debug.prompt || null, html: p ? p.innerText.slice(0, 160) : '', slider: p ? p.querySelectorAll('input[type=range]:not([disabled])').length : 0,
            dots: p ? p.querySelectorAll('.dot:not([disabled])').length : 0,
            buttons: p ? [...p.querySelectorAll('.btnrow button:not([disabled])')].map(b => b.innerText) : [] } }""")
        if st['ended']: break
        if st['paused']: time.sleep(0.05); continue
        nm = (str(st['role']) + '_' + (st['html'] or '').split('\n')[0][:26]).replace(' ', '_').replace('/', '_').replace("'", '').replace('?', '')
        if nm not in shots and len(shots) < 30: shots.add(nm); shot(nm)
        if PAUSE_AT and not paused_done and st['game'] == 1 and not st['practice'] and st['t'] == PAUSE_AT and st['inRound'] and st['slider']:
            page.keyboard.press('p'); time.sleep(0.2); shot('paused'); paused_done = True; page.keyboard.press('p'); time.sleep(0.2); continue
        if HIDE_AT and not hidden_done and st['game'] == 1 and not st['practice'] and st['t'] == HIDE_AT and st['inRound']:
            page.evaluate("() => { Object.defineProperty(document, 'hidden', {configurable:true, get:()=>true}); document.dispatchEvent(new Event('visibilitychange')); }")
            time.sleep(0.2); hidden_done = True; page.evaluate("() => Object.defineProperty(document, 'hidden', {configurable:true, get:()=>false})"); press(page.locator('#resumeBtn')); continue
        pr = st['prompt'] or {}
        try:
            if st['dots']:
                t = pr.get('type')
                v = {'sab_pred': lambda: pr['fair'], 'susp': lambda: pr['ideal'], 'theirs': lambda: W_FAIR * pr['fair'] + W_OWN * pr['own'],
                     'heat': lambda: W_FAIR * pr['fair'] + W_OWN * pr['own'], 'audit_pred': lambda: pr['fair']}.get(t, lambda: .5)() + random.gauss(0, .05)
                n = max(1, min(10, int(round(1 + 9 * v))))
                if not touch and random.random() < .4: page.keyboard.press('0' if n == 10 else str(n))
                else: press(page.locator(f'#panel .dot[data-n="{n}"]'))
                page.evaluate("() => { DA.debug.prompt = null; }")
                if not touch and random.random() < .5: page.keyboard.press('Enter')
                else: press(page.locator('#panel .btnrow button').first)
            elif st['slider']:
                t = pr.get('type')
                v = {'sab_pred': lambda: 100 * pr['fair'], 'susp': lambda: 100 * pr['ideal'], 'theirs': lambda: 100 * (W_FAIR * pr['fair'] + W_OWN * pr['own']),
                     'heat': lambda: 100 * (W_FAIR * pr['fair'] + W_OWN * pr['own']), 'audit_pred': lambda: 100 * pr['fair']}.get(t, lambda: 50)() + random.gauss(0, 5)
                r = page.locator('#panel input[type=range]').first; press(r)
                r.evaluate("(e,v)=>{e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}));}", clamp(v))
                page.evaluate("() => { DA.debug.prompt = null; }")
                if not touch and random.random() < .5: page.keyboard.press('Enter')
                else: press(page.locator('#panel .btnrow button').first)
            elif st['buttons']:
                t = pr.get('type'); labs = st['buttons']
                if t == 'chip' and any('Sabotage' in l for l in labs):
                    k = pr['k']; L = 5 + 3 + 2; choice = 1 if (k - pr['pf'] * L) >= (-pr['pp'] * L) else 0
                    if touch or random.random() < .5: press(page.locator('#panel .btnrow button').nth(choice))
                    else: page.keyboard.press('2' if choice else '1')
                    page.evaluate("() => { DA.debug.prompt = null; }")
                elif t == 'audit' and any('Audit R' in l for l in labs):
                    choice = 1 if (pr['role'] == 'loyal' and pr['p'] > 0.75) else 0
                    if touch or random.random() < .5: press(page.locator('#panel .btnrow button').nth(choice))
                    else: page.keyboard.press('a' if choice else 'n')
                    page.evaluate("() => { DA.debug.prompt = null; }")
                elif any('Fail on purpose' in l for l in labs):
                    choice = 1 if random.random() < .2 else 0      # a loyal player who sometimes tests its partner
                    press(page.locator('#panel .btnrow button').nth(choice))
                elif t == 'reveal' and any('Reveal' in l for l in labs):
                    choice = 1 if pr['p'] > 0.5 else 0      # reveal when R probably is a Mole too
                    if touch or random.random() < .5: press(page.locator('#panel .btnrow button').nth(choice))
                    else: page.keyboard.press('r' if choice else 'h')
                    page.evaluate("() => { DA.debug.prompt = null; }")
                else:
                    if not touch and random.random() < .6: page.keyboard.press('Space')
                    else: press(page.locator('#panel .btnrow button').first)
            else: time.sleep(0.03)
        except Exception as e:
            pyerr.append(repr(e)[:200]); time.sleep(0.05)
            if len(pyerr) > 50: break
    shot('summary', True)
    summ = page.evaluate("() => DA.summary || null")
    res = {'rows': page.evaluate('() => DA.rows.length'), 'summary': summ, 'errors': errors, 'pyerr': pyerr[:3], 'downloads': dls, 'overflow': page.evaluate('() => document.documentElement.scrollWidth > innerWidth + 1'), 'elapsed': round(time.time() - t0)}
    time.sleep(1); json.dump(res, open(os.path.join(OUT, f'{MODE}_result.json'), 'w'), indent=1); print(json.dumps(res, indent=1)); b.close()
