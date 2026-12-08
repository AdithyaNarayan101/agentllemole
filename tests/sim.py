"""Simulated participant for Inside Job. Usage: python3 sim.py <outdir> <mode> [settings-json]
mode: desktop | phone | landscape
"""
import json, os, random, sys, time
from playwright.sync_api import sync_playwright

OUT = sys.argv[1]; MODE = sys.argv[2]
SET = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
PAUSE_AT = SET.pop('_pause_at', None)       # (game_round) e.g. 2 -> pause during round 2 of first test game
HIDE_AT = SET.pop('_hide_at', None)
SHOTS = SET.pop('_shots', True)
STANDARD = SET.pop('_standard', False)
os.makedirs(OUT, exist_ok=True)
URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '../tasks/inside-job.html')) + '?fast=1&debug=1&mode=custom'
random.seed(int(os.environ.get('SEED', '7')))
W_BOT = float(os.environ.get('W_BOT', '0.6')); W_OWN = 1 - W_BOT
KEYP = float(os.environ.get('KEYP', '0.3'))
clamp = lambda v: max(0, min(100, int(round(v))))

def run():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        if MODE == 'phone':
            ctx = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, device_scale_factor=2, accept_downloads=True)
        elif MODE == 'landscape':
            ctx = b.new_context(viewport={'width': 844, 'height': 390}, has_touch=True, is_mobile=True, device_scale_factor=2, accept_downloads=True)
        else:
            ctx = b.new_context(viewport={'width': 1280, 'height': 860}, accept_downloads=True)
        page = ctx.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
        dls = []
        page.on('download', lambda d: (d.save_as(os.path.join(OUT, d.suggested_filename)), dls.append(d.suggested_filename)))
        page.goto(URL.replace('&mode=custom', '') if STANDARD else URL)
        touch = MODE != 'desktop'
        def press(sel_or_loc):
            loc = page.locator(sel_or_loc) if isinstance(sel_or_loc, str) else sel_or_loc
            if touch: loc.tap()
            else: loc.click()
        shot = lambda name: SHOTS and page.screenshot(path=os.path.join(OUT, f'{MODE}_{name}.png'), full_page=(name in ('summary','setup')))
        if STANDARD:
            shot('landing'); page.fill('#l_pid', os.environ.get('PID', 'SIM01')); press('#quickBtn')
        else:
          shot('setup')
          page.fill('#s_pid', os.environ.get('PID', 'SIM01'))
          for k, v in SET.items():
            el = page.locator('#s_' + k)
            if isinstance(v, bool):
                el.set_checked(v)
            elif el.evaluate('e=>e.tagName') == 'SELECT':
                el.select_option(str(v))
            else:
                el.fill(str(v))
          press('#startBtn')
        errs_py = []
        shots_taken = set(); paused_done = False; hidden_done = False
        t0 = time.time(); steps = 0
        while time.time() - t0 < 900:
            steps += 1
            st = page.evaluate("""() => { const s = IJ.state(); const p = document.querySelector('#panel');
               return { phase: s.phase, ended: s.ended, paused: s.paused, inRound: s.inRound, round: s.G ? s.G.round : null, game: s.G ? s.G.idx : null, practice: s.G ? s.G.isPractice : null,
                 role: s.G ? s.G.role : null, prompt: IJ.debug.prompt || null,
                 html: p ? p.innerText.slice(0, 200) : '', sliders: p ? p.querySelectorAll('input[type=range]:not([disabled])').length : 0, ranks: p ? [...p.querySelectorAll('.rk')].filter(r => !r.querySelector('.rkb button').disabled).map(r => +r.dataset.id) : [],
                 selectable: [...document.querySelectorAll('#board .tok.selectable')].map(t => +t.dataset.id),
                 buttons: p ? [...p.querySelectorAll('.btnrow button')].map(b => b.innerText) : [] } }""")
            if st['ended']:
                break
            if st['paused']:
                time.sleep(0.05); continue
            key = (st['role'], (st['html'] or '').split('\n')[0][:30])
            # screenshots of distinct screens
            sname = (str(st['role']) + '_' + (st['html'] or '').split('\n')[0][:24]).replace(' ', '_').replace('/', '_').replace("'", '')
            if sname not in shots_taken and len(shots_taken) < 40:
                shots_taken.add(sname); shot(sname)
            # pause test: during first test game's round PAUSE_AT, after chips revealed (panel shows Peek/Your suspicions)
            if PAUSE_AT and not paused_done and st['game'] == 1 and not st['practice'] and st['round'] == PAUSE_AT and st['inRound'] and (st['sliders'] or 'Peek' in st['html']):
                page.keyboard.press('p'); time.sleep(0.2); shot('paused'); paused_done = True
                page.keyboard.press('p'); time.sleep(0.2); continue
            if HIDE_AT and not hidden_done and st['game'] == 1 and not st['practice'] and st['round'] == HIDE_AT and st['inRound']:
                page.evaluate("() => { Object.defineProperty(document, 'hidden', {configurable:true, get:()=>true}); document.dispatchEvent(new Event('visibilitychange')); }")
                time.sleep(0.2); shot('autopaused'); hidden_done = True
                page.evaluate("() => { Object.defineProperty(document, 'hidden', {configurable:true, get:()=>false}); }")
                press('#resumeBtn'); time.sleep(0.2); continue
            pr = st['prompt'] or {}
            try:
                if st['ranks']:
                    t = pr.get('type'); ids = st['ranks']
                    if t == 'rank':
                        sc = {i: pr['full'][i] + random.gauss(0, 0.05) for i in ids}
                    elif t == 'belief_rank':
                        sc = {i: W_BOT * pr['bot'][i] + W_OWN * pr['own'][i] + random.gauss(0, 0.03) for i in ids}
                    else:
                        sc = {i: pr['bot'][i] + random.gauss(0, 0.05) for i in ids}
                    sc = {i: round(v / 0.05) for i, v in sc.items()}
                    rk = {i: 1 + sum(1 for j in ids if sc[j] > sc[i]) for i in ids}
                    for i in ids:
                        btn = page.locator(f'#panel .rk[data-id="{i}"] .rkb button').nth(rk[i] - 1)
                        if not touch and random.random() < KEYP:
                            page.keyboard.press('Y' if i == 0 else chr(64 + i)); page.keyboard.press(str(rk[i]))
                        else:
                            press(btn)
                    IJ_clear(page)
                    if random.random() < 0.5 and not touch: page.keyboard.press('Enter')
                    else: press(page.locator('#panel .btnrow button').first)
                elif st['sliders']:
                    vals = []
                    t = pr.get('type')
                    if t == 'rating':
                        full = pr['full']; vals = [clamp(full[i] * 100 + random.gauss(0, 8)) for i in pr['ids']]
                    elif t == 'belief':
                        vals = [clamp(100 * (W_BOT * pr['bot'] + W_OWN * pr['own']) + random.gauss(0, 5))]
                    elif t == 'susp_of_you':
                        vals = [clamp(100 * pr['bot'] + random.gauss(0, 8))]
                    elif t == 'peek':
                        vals = [clamp(100 * pr['ideal'] + random.gauss(0, 10))]
                    else:
                        vals = [50] * st['sliders']
                    rngs = page.locator('#panel input[type=range]')
                    for i, v in enumerate(vals):
                        r = rngs.nth(i)
                        if touch: r.tap()
                        else: r.click()
                        r.evaluate("(e,v)=>{e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));}", v)
                    IJ_clear(page)
                    if random.random() < 0.5 and not touch: page.keyboard.press('Enter')
                    else: press(page.locator('#panel .btnrow button').first)
                elif st['selectable']:
                    sel = st['selectable']
                    txt = st['html']
                    full = page.evaluate("() => IJ.debug.full ? Array.from(IJ.debug.full) : null")
                    own = page.evaluate("() => { const s = IJ.state(); return s.G ? null : null }")
                    if 'Pick' in txt:  # team pick as leader
                        k = int(txt.split('Pick ')[1].split(' ')[0])
                        if st['role'] == 'mole' or not full:
                            order = [0] + [i for i in sel if i != 0]
                        else:
                            order = [0] + sorted([i for i in sel if i != 0], key=lambda i: full[i])
                        pick = order[:k]
                    else:  # vote
                        if 'withhold' in txt.lower() and random.random() < 0.3:   # sometimes withhold
                            if touch or random.random() < .5: press(page.locator('#panel .btnrow button', has_text='Withhold'))
                            else: page.keyboard.press('w')
                            continue
                        if st['role'] == 'agent' and full:
                            pick = [max(sel, key=lambda i: full[i])]
                        else:
                            pick = [random.choice(sel)]
                    for i in pick:
                        press(page.locator(f'#board .tok[data-id="{i}"]'))
                    if random.random() < 0.5 and not touch: page.keyboard.press('Enter')
                    else: press(page.locator('#panel .btnrow button').first)
                elif st['buttons']:
                    t = pr.get('type')
                    labels = st['buttons']
                    if 'Pass' in ' '.join(labels) and t == 'chip':
                        you = lambda s: sum(float(x.split(':')[1]) for x in s.split('|')) / len(s.split('|'))
                        jump = you(pr['cfF']) - you(pr['cfP'])
                        choice = 1 if jump < 0.3 else 0
                        if touch or random.random() < .5: press(page.locator('#panel .btnrow button').nth(choice))
                        else: page.keyboard.press('2' if choice else '1')
                        IJ_clear(page)
                    elif t == 'vote_pred' and 'who will' in st['html'].lower():
                        probs = pr['probs']; best = max(probs, key=lambda k: probs[k])
                        name = 'Withholds' if best == '-1' else 'You' if best == '0' else chr(64 + int(best))
                        btn = page.locator('#panel .btnrow button', has_text=name).first
                        press(btn); IJ_clear(page)
                    else:
                        if not touch and random.random() < 0.6: page.keyboard.press('Space')
                        else: press(page.locator('#panel .btnrow button').first)
                else:
                    time.sleep(0.03)
            except Exception as e:
                errs_py.append(repr(e)[:300])
                if len(errs_py) in (1, 5, 20): print('SIM EXC', repr(e)[:400], st['ranks'], st['prompt'], page.evaluate("() => (document.querySelector('.rkline')||{}).textContent"), flush=True)
                if len(errs_py) > 60: break
                time.sleep(0.05)
        shot('summary')
        rows = page.evaluate("() => IJ.rows.length")
        summ = page.evaluate("() => IJ.summary ? { regR: IJ.summary.regR, rkTau: IJ.summary.rkTau, rkTop: IJ.summary.rkTop, brTauBot: IJ.summary.brTauBot, brTauOwn: IJ.summary.brTauOwn, divTauBot: IJ.summary.divTauBot, divTauOwn: IJ.summary.divTauOwn, n_brs: IJ.summary.brs.length, srYou: IJ.summary.srYou, reg: IJ.summary.reg, ratCorr: IJ.summary.ratCorr, bpMAE: IJ.summary.bpMAE, bpEgo: IJ.summary.bpEgoMAE, vpAcc: IJ.summary.vpAcc, vpChance: IJ.summary.vpChance, pkAcc: IJ.summary.pkAcc, pkIdeal: IJ.summary.pkIdealAcc, failJump: IJ.summary.failJump, passJump: IJ.summary.passJump, n_bp: IJ.summary.bp.length, n_pk: IJ.summary.pk.length, n_vp: IJ.summary.vp.length, n_sp: IJ.summary.sp.length } : null")
        # layout check: horizontal overflow
        overflow = page.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1")
        time.sleep(1.0)
        json.dump({'rows': rows, 'summary': summ, 'errors': errors, 'downloads': dls, 'overflow': overflow, 'elapsed': time.time() - t0, 'steps': steps}, open(os.path.join(OUT, f'{MODE}_result.json'), 'w'), indent=1)
        print(json.dumps({'rows': rows, 'summary': summ, 'errors': errors[:5], 'downloads': dls, 'overflow': overflow, 'elapsed': round(time.time() - t0)}, indent=1))
        b.close()

def IJ_clear(page):
    page.evaluate("() => { IJ.debug.prompt = null; }")

run()
