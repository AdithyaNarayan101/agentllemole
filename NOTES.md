# Notes

## Inside Job — Agents & the Mole

### Question
What makes someone an expert at social deduction? Specifically, how well do they model the **beliefs of others** (theory of mind), as opposed to just reasoning well about the evidence themselves?

### Logic of the design
Every player sees the same public events (teams, fail counts, who peeked at whom, votes), but each player knows different private things: their own role, their own chips (including accidents), and their own peeks. The bots are exact Bayesian observers, so each bot's belief at every moment is known. That makes "what does X believe?" a question with a correct answer that can differ from the participant's own belief.

### Measures
1. **First-order inference:** suspicion ratings vs. `ideal_full`. Calibration, correlation, Brier score against the true Mole.
2. **Second-order belief attribution:** `belief_probe` answers vs. `bot_belief`.
   - **Egocentric bias:** regress the answer on `bot_belief` and `own_belief` together. A perspective-taker puts weight on `bot_belief`. An egocentric reasoner puts weight on `own_belief`.
   - The probes about **you** ("how likely does X think *you* are the Mole?") are a classic curse-of-knowledge item: you know you're innocent, X doesn't. This is strongest after your own accidental fail.
3. **Inferring knowledge from actions:** `peek_probe`. Did you work out what a bot privately saw from how it later picked or voted? Benchmarked against `ideal_full`, which reads actions as evidence. Peeks by the bot Mole are natural catch trials, because its actions don't depend on what it saw.
4. **Predicting actions:** `vote_pred` accuracy vs. chance and vs. the model's probability.
5. **Deception (Mole games):**
   - `susp_probe` error: reading how suspicious each bot is of you.
   - Strategic sabotage: is P(fail) higher when the counterfactual suspicion jump (`cf_fail − cf_pass`) is small, i.e. when the blame would spread?
   - Outcomes: fails achieved, survival.

### Hypotheses and predictions
- **H1 (separable components):** first-order accuracy and second-order accuracy are only moderately correlated. Some people reason well about the evidence but project it onto others.
- **H2 (egocentric bias):** on average, the weight on `own_belief` is greater than 0. It's largest for "about you" probes, and especially after the participant's own accidental fail.
- **H3 (expertise):** self-reported or recruited social-deduction experts (Avalon, Resistance, Werewolf, Secret Hitler players) show a higher `bot_belief` weight, a lower `own_belief` weight, and better peek inference. They don't necessarily show better first-order ratings.
- **H4 (deception transfer):** in Mole games, the people with lower egocentric bias in Agent games fail more selectively (a steeper drop in P(fail) as the suspicion jump grows) and survive longer.
- **H5 (difficulty):** a lower Mole fail rate and a higher accident rate increase disagreement between players. That makes probes more diagnostic, but lowers first-order accuracy.

### Ranking format (default)
Suspicion questions are rankings with ties allowed. Agreement is measured with Kendall τ-b against the **fair** ranking (`tau_fair`: the bot's belief given only what the participant could know, averaged over hidden chips and peeks) and against the participant's own ideal ranking (`tau_own`). The bot's actual ranking (`tau_bot`) is a secondary check. Egocentric bias is tested where the two differ (`tau_fair_own < 1`): perspective-takers show `tau_fair > tau_own`. For the regression version, normalise ranks to 0–1 within each question and fit `response ~ fair_rank + own_rank`.

### Game-play quality
Each team pick, Mole chip and vote is graded against the best choice given the participant's information (`opt_grade`). Predictions:
- Second-order skill (high `tau_bot`, low `tau_own`) predicts better Mole chip timing and more "best" Mole team picks.
- First-order skill (`tau_ideal`) predicts better Agent team picks and votes.

### Analysis plan
- **Exclusions:** drop rows with `aborted=1` and practice rows (`is_practice=1`). Flag participants with RT < 300 ms on more than 20% of probes.
- **Belief probes:** mixed model `response ~ bot_belief + own_belief + (1 + bot_belief + own_belief | participant)`. The per-participant random slopes are the individual ToM indices. Secondary analyses add `about_you` and `x_is_mole` interactions, and restrict to probes with |gap| > 0.2.
- **Ratings:** per-participant correlation and mean absolute error vs. `ideal_full`. Compare with `ideal_public` to see whether people use the information in bots' actions (H1 / measure 3).
- **Peek probes:** logistic regression of choosing FAIL (response > 0.5) on `ideal_full`, with peeker-is-Mole catch trials as a control.
- **Mole chips:** logistic regression of P(fail) on the mean suspicion jump (parsed from `cf_fail − cf_pass`), with random slopes by participant.
- **Reliability:** split-half (odd vs. even games) for the egocentric weight and the bot-belief weight.
- **Power:** pilot to estimate between-person SD of the slopes. The default session (4 games, 1 probe per round) gives roughly 15–30 belief probes, so for individual differences use 8 or more games or 2 probes per round.

### Pilot defaults and open choices
- 5 players, team of 2, Mole fail rate 0.75, accident rate 0.10, leader picks on, peek chance 0.5 with results hidden, eject vote every 3 rounds, 8 rounds, Mole wins at 3 fails.
- Still open:
  - number of Moles (currently 1)
  - mixed bot reasoning depths
  - a single-trial version (short histories with one question each)
  - the theme (Party Animals vs. Buzzkill; workplace Leaker)

### Known limitations
- Bots assume a fixed Mole fail rate. They don't learn a human Mole's style.
- `ideal_full` is a Monte Carlo approximation (3000 particles). The trial-level `ideal_full` and `ideal_public` are exact when no bot actions are informative.
- Belief questions are scored against the fair answer, so a Mole bot's deliberate fails and any bot's unseen accidents don't count against the participant. Questions about the Mole bot are still flagged with `x_is_mole`.
- In Mole games the fair answer ignores bot actions as evidence about bots' accidents (a small effect).

## Double Agent

### Question
Does social-deduction skill include *higher-order* belief tracking, and is there a depth limit? The design separates three orders with exact benchmarks:
- **1st order:** R's suspicion of you.
- **2nd order:** what R thinks your suspicion of R is.
- **3rd order:** predicting a wary R's audits, which depend on what R thinks you know about its suspicion.

### Key manipulation: your accidents
R can't see your misfires, so after one of them R's view of you, and (if R is a Mole) R's view of your view, come apart from what you know. The egocentric lure at each order is your own knowledge:
- **1st order:** your role.
- **2nd order:** your own suspicion of R.

### Predictions
- **Weights:** answers follow the fair answer (weight > 0) but also the lure (weight > 0). The egocentric weight grows with order, so it's larger for `partner_heat` than for `partner_susp`.
- **Sabotage predictions:** if people use 2nd-order reasoning, `sab_pred` answers against disciplined Moles drop after rounds where R would think you're suspicious, even if you aren't.
- **Audit predictions:** `audit_pred` accuracy against wary partners is the 3rd-order measure. Compare it with naive partners as the control condition, where 1st order is enough.
- **Experts vs. novices:** social-deduction experts differ more at 2nd and 3rd order than at 1st.
- **Decisions:** as the Mole, chip-choice quality (`opt_grade`) correlates with 2nd-order accuracy.

### Analysis plan
1. **Per-order regressions** of each answer on `fair` + `own_view`, with participant random slopes.
2. **Depth classification** from the pattern across orders: accurate at 1st, 1st+2nd, or all three.
3. **Decision quality:** compared between depth groups.
4. **Partner-reasoning condition:** naive vs. disciplined, as a within-person manipulation.

### Known limitations
- Win/lose rules: a single showdown when failures reach the target (default 5★). The Mole must reach the target and survive the showdown; a wrongful audit loses (for both agents in a no-Mole game). A full-depth Mole wins about half the time.
- Depth is treated as a capacity: a deeper player can also use any simpler model. When the partner is beyond a player's depth, the player falls back on the best simpler strategy, so win rates never decrease with depth. Simulated step pattern, disciplined partners: Mole 0% / 16% / 16% / 51% for depths 0–3; loyal 69% / 69% / 92% / 92%. Naive partners: Mole 0% / 65% / 67% / 67%; loyal about 99% throughout.
- The bot Mole is beatable by a near-optimal Agent (wins 90%+). Real participants will be well below that; if they still win too often, raise the bot Mole's nerve or lower the target.
- The strategic Mole's heat assumes a naive loyal partner (a level-k truncation).


## Inside Job: depth simulations and the withhold option (Dec 2026)
- **Method:** simulated players of known depth against the real bots, 300–500 games per cell (`depth/ij_depth_sim.js`, outside the repo).
  - Agent depths: 0 random; 1 mission evidence only; 2 also reads bots' picks and votes as honest; 3 also models the Mole bot blending in.
  - Mole depths: 0 always fails; 1 fails only when a fail wouldn't expose it.
- **Skill:**
  - Agent: depth beyond basic use of the evidence adds ≤3 points in any setting.
  - Mole: selective failing roughly doubles the win rate. The gap is largest when the player leads every other round (25→61%) or with 20% accidents (33→61%).
- **Recovering depth:** an Agent's depth is recovered mainly from the ranking questions.
  - The belief question ("what does X believe") separates depths 1 and 2.
  - Your own suspicion ranking separates depths 2 and 3, best with 6–7 players and peeks on.
  - Moves alone: 68% accuracy from 4 games at Standard, 92% from 8 games with 6 players + leading every other round.
- **No peeks, 20% accidents, vote every round:** Agent 57 / 65 / 63% (depth 0 / 1 / 3); Mole 16 / 41%.
  - Games average about 2.2 rounds: the first vote usually decides them.
  - A skilled Mole wins a quarter of games by getting agents voted out until it outnumbers them.
- **Same settings plus withholding (bar 0.4):** Agent 62 / 65 / 67%; Mole 20 / 50%.
  - With bar 0.5: Agent 60 / 64 / 64%; Mole 27 / 45%.
  - Withholding helps careless Agents slightly and skilled Moles more. It barely lengthens games.
- **Fix:** with frequent votes, ejections could leave only the Mole. The game froze because no team could be formed. New rule: the Mole wins when only it and one agent remain.

- **Mission log option** (Dec 2026): full / last *k* missions / hidden, to make memory part of the task. Benchmarks are unchanged and assume full memory. To estimate memory span, fit 'Bayesian using only the last *k* missions' models to the player's team picks and votes.

- **New defaults = Standard mission** (Dec 2026): 6 players, 10 rounds, 3 fails to win, 20% accidents, vote every round, no peeks. Custom starts from the same values.
  - Balance check, 300 games per cell, about ±5 points:

    | Rounds / fails / accidents | Agent wins, random → evidence | Mole wins, always fail → selective |
    |---|---|---|
    | **10 / 3 / 20%** | 46 → 52% | 36 → 57% |
    | 10 / 3 / 15% | 55 → 58% | 30 → 47% |
    | 8 / 2 / 15% | 38 → 45% | 55 → 67% |
    | 8 / 2 / 20% | 29 → 33% | 62 → 69% |
  - Games are short (about 2.4 rounds when the Agent uses the evidence), because of the vote every round.
  - The earlier "older Standard" numbers above used 5 players, no peeks, vote every 2 rounds, 10% accidents, 8 rounds.

## Double Agent, pass and play (Dec 2026)
- **Why two humans:** answers about "what your partner believes" can be scored against the partner's own answer about the same operation, a model-free test of 2nd- and 3rd-order perspective-taking. The model's `fair` answer is kept alongside, so you can ask whether people track the person or the normative answer.
- **Why one device:** no network, no third parties, nothing uploaded. Privacy rests on handover screens and players looking away. That suits lab sessions with an experimenter present.
- **Design choices:**
  - One private turn per player per round (last result's questions, then the next chip), alternating who goes first.
  - Identical screens for both roles.
  - Practice feedback from the model only.
  - Roles shown only at game end.
- **Tests:** `tests/sim_duo.py` played full sessions on desktop and on an emulated phone, with a pause. It found no role or chip shown on any shared screen, no board on handover screens, and equal numbers of private screens per round for both players (apart from the restarted round). The paired outcomes were consistent, there was no layout overflow, and there were about 3 handovers per round plus about 4 per game.
- **Analyses to run:**
  - Accuracy vs. the partner's real answers vs. the model.
  - Egocentric pull (`own_view`).
  - Dyad effects: mixed models with random effects for pair and player.
  - Whether `blame_pred` predicts the Mole's sabotage.
  - Handover times as a check on engagement.
- **Ideas on hold (from the simulations):**
  - A "both Moles" game kind (now implemented as a setting in both Double Agent versions, Dec 2026; balance not yet tuned), where Moles must convince a loyal partner they're clean but convince a Mole partner they're a Mole. Simulation: it works only if a wrongful audit is costly (loyal players audit at about 80% certainty, e.g. a wrongful audit costs about 6 times a missed Mole). Then Moles sabotage about half the time, hiding wins about 40%, and level-2 Moles find their ally 20–40 points more often than level-1 Moles.
  - Claims after failures.
  - Stings: loyal players choosing to fail.


## Both Moles setting (Dec 2026)
- **Status:** implemented in the bot version (`double-agent.html`) and in pass-and-play (`double-agent-duo.html`), off by default.
- **Rules:**
  - Moles can't audit; they hide or reveal.
  - Revealing to a loyal partner loses.
  - Two Moles win only if both reveal.
  - Every Mole win needs the failure target.
- **Bot R as a Mole:** reveals when its suspicion of you is above 50%. This is a level-1 rule. A level-2 bot would also ask whether you can have recognised it.
- **Balance not tuned yet.** The simulation (`depth/twomole.py`, outside the repo) found the two-Mole case needs costly wrongful audits (about an 80% audit bar). Win/lose outcomes can't express that, so a points option (e.g. a wrongful audit costs about 6 times a missed Mole) is the next step if pilots show Moles always signal and reveal.
- **Tests:**
  - `tests/sim_da.py` with `{"bothMoles": true}` (as the Mole, and alternating), on desktop and phone, and with the setting off.
  - `tests/sim_duo.py --both-moles` on desktop and phone.
  - Results: all four game kinds and every outcome occurred (alliance included), with no privacy leaks, equal private turns and no layout overflow.
- **Also fixed:** the Custom settings forms of all three games were wider than a phone screen; they now fit.

## Default = no questions (Dec 2026)
- **What changed:** all three games now ask no belief or prediction questions by default, in both the Standard and Custom starting values.
  - **Inside Job:** `ratingMode: off`, `probesPerRound: 0`, and a new `predictQs` setting (vote and peek predictions), off.
  - **Double Agent:** `probeSusp`, `probeTheirs`, `probeHeat` and `probePredict` all off.
  - **Pass and play:** `probes` off.
- **Why:** measure reasoning from choices alone, as in four-in-a-row studies, and keep questions as an optional validation layer.
- **Pass and play without questions:** private turns are just the chip (plus the showdown decision), so a round costs about 3 handovers and goes quickly.
- **Tests:** the Standard version of each game on desktop and phone logged no question rows, with no errors or layout overflow. Pass-and-play still had no privacy leaks and equal private turns. The end summaries show play analysis only.

## Loyal agents may fail on purpose (Dec 2026)
- **Setting:** `loyalChoose`, in both Double Agent versions, off by default. A chosen support still misfires at the accident rate, so accident cover stays.
- **Purpose:** gives the loyal role a deceptive move ("stings" or tests), especially with `bothMoles`, where a loyal player can fake a Mole signal to bait a reveal.
- **Cost of a deliberate failure:** it helps a real Mole toward its target and raises the partner's suspicion.
- **Reference model not updated:** the model still assumes loyal agents fail only by accident. With this setting, `fair`/`ideal` answers and grades ignore deliberate loyal failures. The bot R also never stings.
- **Tests:** both versions with the setting on (and combined with `bothMoles`), on desktop and phone. There were no errors or overflow, choices and accidents were logged distinctly, and pass-and-play kept no leaks and equal private turns.

## Allow baiting + Accidents switch (Dec 2026)
- **Rename:** the `loyalChoose` setting is now labelled **Allow baiting**.
- **New `accidentsOn` switch** (default on); off sets `accident` to 0. The rate field is kept and used only when the switch is on.
- **With accidents off,** failures are only ever deliberate: Mole sabotage or loyal baits. All ambiguity is then strategic ("signal or bait?"), not random. Without baiting, a Mole's sabotage becomes proof.
- **Tests:** both versions with accidents off (alone, and with baiting + both Moles), on desktop and phone. There were no errors or overflow, no chip was logged as an accident, and every outcome type occurred in pass-and-play. Instructions no longer mention a "0%" misfire rate.

## New default Double Agent + smarter bot (Dec 2026)
- **Defaults (bot and pass-and-play):** accidents 10%, Allow baiting on, Both Moles on, questions off, 9 rounds, target 5★.
- **Model:**
  - **Loyal-failure likelihood** is now `EL = accident + (1 − accident) × baitRate` whenever baiting is allowed. It's used in R's beliefs, the reference answers and the decision grades.
  - **A disciplined Mole lying low** fails at `EL`, i.e. it mimics a loyal agent including baits.
- **Bot R:**
  - **As a Mole, its reveal weighs** "you're a Mole who recognised me" against "you're loyal and wouldn't audit me if I hid". It uses smooth versions of 1[your suspicion of R > 0.5] and 1[your suspicion of R < audit line]. It's a level-2-style rule; it doesn't yet model *your* reveal threshold explicitly.
  - **As a loyal agent,** it baits at most twice a game, from round 3, when its suspicion is in [0.3, audit line + 0.1], with probability 0.5 per round. It never baits without both-Moles.
- **Checks:**
  - **Hand-made histories:**
    - R reveals after it has signalled and you've failed (P(you Mole) 0.76);
    - it hides when it never sabotaged (0.65, but you can't have recognised it);
    - it reveals when exposed (0.44, but its guess of your suspicion of it is 0.73).
  - **Simulated sessions:** R baited 1–2 times in each game where it was loyal and unsure. A simulated Mole player revealed to a baiting R in 2 of 5 such games.
  - **Both versions,** desktop and phone: no errors or overflow; pass-and-play had no leaks, equal turns and consistent results.
- **Not tuned yet:** see "Balance simulation" below (done; two bot changes).

## Balance simulation, Double Agent bot version (Dec 2026)
Script: `tests/balance_sim.js` (Node; loads the model code straight from tasks/double-agent.html and plays bot R against scripted players). 300 games per cell; win = the player's side wins.

**Scripted players.**
- Loyal: *ideal-c* (audits if the Bayesian suspicion of R > c, c = 0.3…0.8; best c reported), *tally-1* / *tally-2* (audits after ≥1 / ≥2 failures it didn't cause), *never* (never audits).
- Mole: *ideal* (each chip picked by the page's own decision grader; reveal by its grader), *strategic* (R's own rule, nerve 0), *reckless* (sabotages at the stake rate), *always*.

**Before the change (defaults, R baits ≤2, reveals when exposed):**

| Matchup | ideal | heuristic | naive |
|---|---|---|---|
| You loyal vs Mole R | 0.94 | tally-1 1.00, tally-2 0.84 | never 0.36 |
| You loyal vs loyal R | 0.54–0.66 | tally-1 0.43 | never 0.83 |
| You Mole vs loyal R | 0.91 | strategic 0.25 | reckless 0.05 |
| You Mole vs Mole R (alliance) | 0.00 | strategic 0.20 | reckless 0.20 |

**Findings.**
- **R is weak in both roles, in different ways.** As a Mole it's caught by any player who audits; as loyal it is exploited by a careful Mole.
- **A Mole R can't beat an auditing loyal player — structural, not a tuning issue.** To reach the target a Mole must cause failures its partner can see. Tally-1 catches 97–100% of Mole Rs under every setting tried (audit line 0.35–0.5, accidents 10–20%, target 5–6, more cautious nerve margins). The price of tally-1 is false alarms against a loyal R, which is where loyal skill shows.
- **The perfect Mole wins mainly on free stars.** It sabotages only ~1.6 times in 9 rounds; R's accidents and baits do the rest. Turning R's baiting off cuts its win rate from ~0.91 to ~0.73.
- **R confessed to passive loyal players.** Its "reveal when exposed" rule fired in ~25% of Mole-R games even against a player who never audits.
- **Lowering R's audit line is not the fix.** At 0.4 R wrongly audits loyal players 30–46% of the time and a perfect Mole drops to ~0.22.
- **A lower Mole prior (0.35)** makes wrong audits costlier but alliances nearly vanish (5–8%). Kept at 0.5.
- **Higher accident rates** only add loyal-vs-loyal false alarms.

**Changes made (bot R only; rules and model unchanged):**
1. R reveals only if its belief that you're a Mole is > 0.5 (plus the old weighing).
2. R baits at most once per game (was twice).

**After (same scripted players, 10% accidents, target 5):**

| Matchup | ideal / best | heuristic | naive |
|---|---|---|---|
| You loyal vs Mole R | 0.98 (c=0.4) | tally-1 0.98 | never 0.14–0.17 |
| You loyal vs loyal R | 0.59–0.64 | tally-1 0.56 | never ~0.83 |
| You loyal, both R types | 0.79–0.81 | tally-1 0.77 | never 0.48–0.50 |
| You Mole vs loyal R | 0.82–0.90 (seed noise) | strategic 0.15 | reckless 0.03 |
| You Mole vs Mole R (alliance) | — | strategic 0.11–0.18 | reckless 0.15–0.19 |

- Loyal skill gap (best vs never) grew from ~0.17 to ~0.30; Mole skill gap stays very large (0.84 vs 0.03).
- **Still loyal-favoured for typical play.** A mid-skill player wins ~0.8 as loyal but only ~0.15–0.3 as a Mole. If you want closer roles, the cleanest lever is **target 6★** (perfect Mole 0.84 → 0.69, loyal-vs-loyal false alarms down), but it also lowers strategic Moles to ~0.13. Not applied.

## Debrief plots from gameplay (Dec 2026, bot version)
Added `sessionPlotsHTML` to tasks/double-agent.html: wins by matchup, R's suspicion of you per game (all four pairings), perfect-reasoner suspicion of R per game (four pairings), sabotage vs heat, audit/reveal decisions vs suspicion, decision quality by game. The analysis records now also keep R's actual belief each round (`rSusp`), the heat before each Mole chip (`heat`, also logged as `fair` on Mole `chip` rows), and the perfect reasoner's suspicion at each showdown decision (`p`). Pass-and-play does not have these plots yet.
- Notebook: section 3b of analysis/double_agent_analysis.ipynb draws the same plots for every participant and adds heat sensitivity, agreement with the >50% rule at showdowns, and decision quality (mean and slope over games) to the participant table. `partner_susp_actual` on `outcome` rows is now logged in every game (it was blank when you were loyal and R a Mole). data/example/double_agent/ was regenerated from the current version (P01 Standard with questions off, P02–P03 eight games with all questions on).
