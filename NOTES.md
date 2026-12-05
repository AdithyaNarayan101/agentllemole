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
