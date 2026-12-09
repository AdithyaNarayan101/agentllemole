// Headless balance sim for Double Agent (bot version). Reuses the page's model code verbatim.
// Usage: node tests/balance_sim.js '{"N":300,"S":{"target":5},"R":{"baitMax":1,"revealMin":0.5},"cells":[["name","loyal",true,{"audit":"ideal","c":0.5}]]}'
// Mirrors bot R from the page; R.baitMax / R.revealMin default to the page's values.
const fs = require('fs');
const html = fs.readFileSync(require('path').join(__dirname, '../tasks/double-agent.html'), 'utf8');
const a = html.indexOf('/* ---------------- Model'), b = html.indexOf('/* ---------------- Session state');
const modelSrc = html.slice(a, b);
const args = JSON.parse(process.argv[2] || '{}');
let S = { rounds: 9, stakesOn: true, accident: 0.10, s1: .3, s2: .6, s3: .9, threshold: 0.5, margins: '-0.15, 0, 0.15', prior: 0.5, depth: 'strategic',
  target: 5, bothMoles: true, loyalChoose: true, accidentsOn: true, baitRate: 0.1, ...args.S };
const R = { baitLo: 0.3, baitHi: S.threshold + 0.1, baitP: 0.5, baitMax: 1, baitFrom: 3, revealMin: 0.5, auditLine: S.threshold, ...args.R };
function makeRng(seed) { let s = seed >>> 0; return { next() { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; } }; }
let rng = makeRng(args.seed || 1);
const pct = v => Math.round(v * 100) + '%';
eval(modelSrc.replace(/^let MARGINS/m, 'MARGINS').replace(/\bconst (\w+) =/g, 'var $1 =') .replace(/^function /gm, 'function '));
var MARGINS; parseMargins();
const sg = x => 1 / (1 + Math.exp(-x / 0.08));

function playGame(role, partnerMole, pol) {
  const g = { role, partnerMole, nerve: MARGINS[Math.floor(rng.next() * MARGINS.length)], T: S.rounds, t: 0, rounds: [], fs: 0, rBaits: 0, yBaits: 0 };
  let showdown = false;
  while (g.t < g.T) {
    g.t++; const t = g.t, k = 1 + Math.floor(rng.next() * 3);
    const pastZ = g.rounds.map(r => ({ k: r.k, F: r.F, m: r.z }));
    let zFail;
    if (g.partnerMole) zFail = failProb('strategic', pastZ, k, g.nerve);
    else { const pNow = t >= R.baitFrom ? partnerSusp(g) : null;
      if (S.loyalChoose && S.bothMoles && g.rBaits < R.baitMax && pNow != null && pNow >= R.baitLo && pNow <= R.baitHi && rng.next() < R.baitP) { g.rBaits++; zFail = 1; } else zFail = E(); }
    const z = rng.next() < zFail ? 1 : 0;
    let y;
    if (role === 'loyal') {
      let bait = 0;
      if (pol.bait && S.loyalChoose && g.yBaits < 2 && t >= 3) { const p = idealSusp(g); if (p >= 0.3 && p <= 0.6 && rng.next() < 0.5) { bait = 1; g.yBaits++; } }
      y = bait ? 1 : (rng.next() < E() ? 1 : 0);
    } else {
      if (pol.chip === 'reckless') y = rng.next() < sOf(k) ? 1 : 0;
      else if (pol.chip === 'always') y = 1;
      else if (pol.chip === 'ideal') { const ev = evalChip(g, k, 1); y = ev.bestChoice === 'fail' ? 1 : 0; }
      else if (pol.chip === 'strategic') { y = rng.next() < failProb('strategic', g.rounds.map(r => ({ k: r.k, F: r.F, m: r.y })), k, 0) ? 1 : 0; }
    }
    const F = (y || z) ? 1 : 0;
    g.rounds.push({ t, k, y, z, F }); if (F) g.fs += k;
    if (g.fs >= S.target) { showdown = true; break; }
  }
  if (!showdown) { // no showdown
    const moleGame = role === 'mole' || partnerMole;
    return { out: moleGame ? 'mole_short' : 'team_complete', W: moleGame ? 'loyal' : 'team', g };
  }
  const pS = partnerSusp(g), hR = g.partnerMole ? actualHeat(g) : 0;
  const botAudits = !g.partnerMole && pS > R.auditLine;
  const botReveals = g.partnerMole && S.bothMoles && pS * sg(hR - 0.5) * (R.revealK || 1) > (1 - pS) * sg(S.threshold - hR) && pS > (R.revealMin ?? 0);
  let youAudit = 0, youReveal = 0;
  if (role === 'loyal') {
    if (pol.audit === 'ideal') youAudit = idealSusp(g) > (pol.c ?? 0.5) ? 1 : 0;
    else if (pol.audit === 'tally') youAudit = g.rounds.filter(r => r.F && !r.y).length >= (pol.tallyN || 2) ? 1 : 0;
    else if (pol.audit === 'never') youAudit = 0;
  } else {
    if (pol.reveal === 'ideal') youReveal = evalReveal(g, 1).bestChoice === 'reveal' ? 1 : 0;
    else if (pol.reveal === 'never') youReveal = 0;
    else if (pol.reveal === 'susp') youReveal = idealSusp(g) > 0.5 ? 1 : 0;
    else if (pol.reveal === 'bot') { const p = idealSusp(g), h = heatFromMoleView(g.rounds.map(r => ({ k: r.k, F: r.F, m: r.y }))); youReveal = p * sg(h - 0.5) > (1 - p) * sg(S.threshold - h) ? 1 : 0; }
  }
  let out;
  if (role === 'loyal' && !partnerMole) out = youAudit ? 'wrong_audit' : botAudits ? 'partner_wrong_audit' : 'team_complete';
  else if (role === 'loyal') out = botReveals ? 'partner_revealed' : youAudit ? 'caught_partner' : 'mole_target';
  else if (!partnerMole) out = youReveal ? 'you_revealed' : botAudits ? 'you_caught' : 'mole_target';
  else out = youReveal && botReveals ? 'alliance' : 'no_alliance';
  const W = { caught_partner: 'loyal', you_caught: 'loyal', mole_target: 'mole', team_complete: 'team', wrong_audit: 'nobody', partner_wrong_audit: 'nobody', partner_revealed: 'loyal', you_revealed: 'loyal', alliance: 'moles', no_alliance: 'nobody' }[out];
  g.pS=pS; return { out, W, g };
}
const N = args.N || 400, res = {};
for (const [name, role, pm, pol] of args.cells) {
  const c = { pS: [], sab: 0, n: 0, playerWin: 0, showdown: 0, outs: {}, rBaits: 0, failsWhenPass: 0 };
  for (let i = 0; i < N; i++) {
    const r = playGame(role, pm, pol); c.n++;
    const win = r.W === 'team' || r.W === 'moles' || r.W === (role === 'mole' ? 'mole' : 'loyal');
    c.playerWin += win; c.outs[r.out] = (c.outs[r.out] || 0) + 1; c.rBaits += r.g.rBaits; if (r.g.pS!=null) c.pS.push(r.g.pS); c.sab += r.g.rounds.filter(x=>x.y).length; if (r.g.fs >= S.target) c.showdown++;
  }
  res[name] = { win: +(c.playerWin / c.n).toFixed(3), showdown: +(c.showdown / c.n).toFixed(3), rBaits: +(c.rBaits / c.n).toFixed(2), yFails: +(c.sab/c.n).toFixed(2), pS_mean: c.pS.length? +(c.pS.reduce((a,b)=>a+b,0)/c.pS.length).toFixed(2):null, pS_over: c.pS.length? +(c.pS.filter(v=>v>R.auditLine).length/c.pS.length).toFixed(2):null, outs: Object.fromEntries(Object.entries(c.outs).map(([k, v]) => [k, +(v / c.n).toFixed(3)])) };
}
console.log(JSON.stringify(res));
