# Task games

Small browser experiments for cognitive science, hosted on GitHub Pages. Each task is one self-contained HTML file. There's no build step and nothing is uploaded: data is saved as CSV downloads plus a localStorage backup.

```
index.html            landing page (one card per task)
tasks/inside-job.html Inside Job — Agents & the Mole (theory of mind in social deduction)
tasks/double-agent.html Double Agent — two-agent trust/suspicion game (1st–3rd order ToM)
tasks/double-agent-duo.html Double Agent for two people on one device (pass and play)
tests/sim.py          headless simulated participant for Inside Job (Playwright)
tests/sim_da.py       headless simulated participant for Double Agent
tests/sim_duo.py      two simulated people share one device (privacy checks, equal turns, pause)
analysis/             Jupyter notebooks: inside_job_analysis.ipynb, double_agent_analysis.ipynb
data/                 put participants' *_ALL.csv files in data/inside_job/ and data/double_agent/; data/example/ has simulated sessions
NOTES.md              hypotheses, predictions, analysis plan
```

To run a task, open `index.html` or the task file in a browser.

**Default: no questions.** In every game the Standard version, and the Custom form's starting values, ask **no** belief or prediction questions. Play is measured from choices alone, and the end-of-session analysis shows decision quality. Every question type can be switched on in Custom:
- **Inside Job:** suspicion ratings, belief probes per round, prediction questions.
- **Double Agent (bot):** the four question checkboxes.
- **Pass and play:** "Ask the belief questions each round".

**Inside Job start options.** The task opens on an agency-style landing page with two choices, also available from the cards on `index.html`:
- **Standard mission:** the default settings: 6 players, 4 games, 10 rounds, Mole wins at 3 failed missions, 20% accidents, Mole bot fails 75%, eject vote every round, no peeks, full mission log, no withholding. Chosen by simulation to make choices informative about skill (see NOTES). Enter an Agent ID and go.
- **Custom mission:** opens the full settings form.

To link straight to one of them, use `tasks/inside-job.html?mode=standard` or `?mode=custom`. Every data row records which was used in the `preset` column (`standard` / `custom`). Locally, `python3 -m http.server` works too.

---

## Inside Job — Agents & the Mole

A talk-free hidden-role game based on The Resistance. You play with 3–7 bots, and one player is secretly the **Mole**.

### Each round
1. **Team.** A rotating leader 👑 picks a team (or teams are random if leader picks are off). Bot leaders pick players they trust.
2. **Chips.** Each team member plays a chip face-down.
   - Agents pass, but fail by accident at the *accident rate*.
   - A bot Mole fails at the *Mole fail rate*.
   - A human Mole chooses pass or fail.
3. **Reveal.** The chips are shuffled and flipped, so only the number of fails is public.
4. **Peek** (with probability *peek chance*). A random player privately sees one team member's chip. Everyone sees who peeked at whom. Whether you see the result depends on the settings.
5. **Questions.** See the table below.
6. **Eject vote** every *K* rounds. Bots vote for the player they suspect. You predict one bot's vote, then cast your own. A tie ejects nobody.
   - **Withholding (optional, Custom):** with "Players may withhold their eject vote" on, you get a *Withhold vote* button (key W). Bots withhold too: withholding is weighted as if it were a player whose suspicion equals the bar you set (default 0.4). So a bot usually withholds when nobody clearly stands out, and rarely once someone is well above the bar. Withheld votes don't count. If nobody votes, nobody is ejected. Logged as `withheld`; settings columns `abstain_allowed`, `abstain_bar`.
   - **Mission log (optional, Custom, memory load):** *Full log* (default), *Last few missions only* (you set how many, default 2), or *Hidden*. The fail counter and the "out" badges on ejected players stay visible either way. Participants are told in the instructions when the log is limited or hidden. The perfect-reasoner benchmarks and decision grades still assume full memory, so a player's shortfall against them in limited-log games measures what memory costs. Settings columns `log_mode`, `log_last`.

**Win conditions:** the Mole wins at *F* failed missions, or when ejections leave only the Mole and one agent (`agents_outnumbered`). The Agents win by ejecting the Mole, or by surviving *R* rounds.

### Bot model
- **Honest bots are exact Bayesian observers.** Each one knows it isn't the Mole, knows its own chips and its own peeks, and assumes the stated Mole fail rate and accident rate. A human Mole is also judged under that assumption.
- **Bot actions:** leaders pick team-mates with probability ∝ exp(−β·suspicion), and voters vote with probability ∝ exp(+β·suspicion).
- **A bot Mole** acts on the *public* belief (the view of someone with no private information) to blend in.

### What you're asked (only if switched on in Custom; all off by default)

With the default **ranking** format, suspicion questions are rankings, and ties are allowed. You tap a rank (1 = most suspicious) for every player, and equal numbers share a place, as in 1: A, 2: B and C, 4: D. Submitted ranks are stored as competition ranks. The setup option *Answer format → percent sliders* switches back to the earlier probability sliders.

| Event | Question | Scored against |
|---|---|---|
| `rank` / `rank_summary` (Agent) | Your own ranking of who's the Mole | `ideal_rank`, the ranking of `ideal_full` (a perfect reasoner using your info + bots' actions). `tau_ideal` = Kendall τ-b |
| `belief_rank` / `belief_rank_summary` (Agent) | "If X is an agent, how would X rank these players?" (includes you) | **`fair_rank`** (primary, see below) vs. `own_rank` (your own view, the egocentric lure): `tau_fair`, `tau_own`, `tau_fair_own`. X's actual ranking is kept as `bot_rank`/`tau_bot`. The question asks about the bot whose fair ranking differs most from yours more often |
| `susp_rank` / `susp_rank_summary` (Mole) | "How does X rank everyone, including you?" | `fair_rank` (primary), `bot_rank` (actual); the summary row's `response`/`truth` are the rank given to you |
| `peek_probe` (Agent) | After a hidden peek on a failed mission: "how likely is it X saw a FAIL?" (slider) | `truth` (actual chip); `ideal_full` |
| `vote_pred` | "Who will X vote to eject?" | `truth` = X's actual vote |
| `rating`, `belief_probe`, `susp_probe` | Percent-slider versions of the above (percent format only) | as above |

### Fair scoring of "what does X believe?"
A bot's actual belief depends on things the participant can't see: its own chips (an accident, or a Mole's deliberate fail) and the results of its peeks. So belief questions are scored against the **fair answer** (`fair_belief`, `fair_rank`, `tau_fair`): X's belief *as an agent*, averaged over every hidden history consistent with the participant's information.
- **Agent games:** the average of X's belief over the particles of the ideal observer in which X is not the Mole. Each particle carries every bot's belief computed from its own sampled chips and peeks, and the bots' actions are used as evidence.
- **Mole games:** exact enumeration of X's unseen chips (all other players are agents, so other fails are accidents, given the fail counts). Bot actions are not used as evidence here.

X's actual belief stays in `bot_belief`/`bot_rank`. In testing, fair and actual differ by more than 5 points on about 15% of items, mostly when X is the Mole.

### Game-play analysis
Every decision you make is scored against the best choice **given what you knew at the time**, not with hindsight. The scores are stored in `opt_value`, `opt_best` and `opt_grade` (best / ok / poor), with an explanation in `detail`:
- **Team pick:**
  - As an Agent: the chance the Mole is on your team (from `ideal_full`) vs. the lowest achievable.
  - As the Mole: public suspicion of you if the mission fails, vs. the best team that includes you. Leaving yourself off counts as poor.
- **Chip (Mole):** fail is best if it wins the game, or if after a fail a majority of honest bots would *not* rank you as their top suspect. Otherwise pass is best (a hide). The other chips are assumed to pass, because you can't see them.
- **Vote:**
  - As an Agent: your target's `ideal_full` vs. the top suspect's.
  - As the Mole: your target's expected bot votes vs. the agent most likely to be ejected.
- **Each round** a `round_state` row stores the ideal belief of every player (`ideal_all`), the public belief (`pub_all`), and (Mole games) each bot's suspicion of you (`susp_of_you`).

The **game-over screen** shows a "How you played" debrief. It covers whether the right player was voted out, a table of your decisions with verdicts, and suspicion over turns. As an Agent, that's the perfect reasoner's ranking vs. yours each round, plus a plot of where the true Mole was ranked. As the Mole, it's each bot's rank and probability for you each round. The **final summary** adds a "Your play" table (% best / % suboptimal per decision type, Mole caught, Mole wins) and the debrief for every game.

`ideal_full` comes from a sequential Monte Carlo observer (3000 particles). The hidden state is the Mole plus every chip you didn't see, and each particle carries every bot's belief. This lets it read the bots' team picks and votes as evidence about what they privately know.

### Setup options
Participant ID, seed (same seed gives the same games), players (4–8), team size, Mole fail rate, accident rate, your role (agent / mole / alternate / random), games (blocks), maximum rounds, fails for the Mole to win, eject-vote interval, peek chance, peek results visible, suspicion-rating frequency, answer format (ranking / percent), probes per round (0–2), bot β, practice on/off (a short Agent game, plus a Mole game if any test game is Mole), and feedback during test games.

### Data
- **Files:** a CSV downloads after every game (`…_game3.csv`, `…_practice-agent.csv`). A combined `…_ALL.csv` downloads at the end or on *End session*, and a localStorage backup is kept (downloadable from the setup screen).
- **Format:** long format, with one row per response or event. Every row repeats all session settings, so files can be stacked.
- **Timing:** all times use `performance.now()`. RT = `event.timeStamp − onset_actual`, where `onset_actual` is the timestamp of the first animation frame after the screen changed. For `reveal`, `onset_intended`/`onset_actual` list each chip flip (rAF-locked, about 450 ms apart).
- **Input:** `input` is `keyboard`, `mouse`, `touch` or `pen` for every response. For sliders it's the input used to move that slider.
- **Pause:** P key, the button, or automatic when the tab is hidden. The current round restarts from its beginning with the same random draws. Rows from the interrupted attempt keep `aborted=1`, and `attempt`/`round_restarts` count the restarts.

Main columns: `event, actor, target, about, response, truth, correct, bot_belief, own_belief, pub_belief, ideal_public, ideal_full, gap_bot_own, x_is_mole, rt_ms, input, onset_intended, onset_actual, leader, team, chips, n_fail, fails_total, alive, peek_*, cf_pass, cf_fail, detail`, plus the settings columns. `chips` on `reveal` rows records who actually played what.

### URL flags
`?fast=1` shortens all animations (for testing). `?debug=1` exposes the current answer key on `window.IJ.debug`.

### Testing
`python3 tests/sim.py <outdir> desktop|phone|landscape '{"nGames":4}'` runs a simulated participant through the whole task in headless Chrome. It saves screenshots, the CSVs and a JSON summary. The simulated participant answers belief questions from 0.6·bot belief + 0.4·own belief. In ranking format, a 12-game run gives a regression weight of 0.66 on the bot's ranking vs. 0.26 on its own (430 ranked items), and τ 0.83 with the bot vs. 0.43 with its own view.

---

## Double Agent

A two-player social-deduction game: you and a bot partner (Agent R). It opens on the same agency-style landing page, with a Standard and a Custom operation; `?mode=standard|custom` links straight to either.

### Rules
- **Each round:** the operation has a stake of 1–3 ★, and each agent secretly plays a chip. If either chip fails, the operation fails, and only success or failure is shown. You see your own chip.
- **Loyal agents** always support, but a chip misfires at the *accident rate*. **A Mole** chooses.
- **Roles:**
  - When you're loyal, R is the Mole with probability *prior* (default 0.5), so about half of loyal games have **no Mole**.
  - When you're the Mole, R is loyal.
- **The showdown:** the moment failed operations reach the Mole's **target** (default **5★**), the game stops for a single showdown. A loyal player decides whether to audit R. A loyal R audits you if its suspicion of you is above the **showdown line** (default 50%, the win-maximising rule). As the Mole you don't audit, because your partner is always loyal.
- **Winning:** exactly one side wins whenever there's a Mole.
  - **R is the Mole:** you win if you audit it at the showdown, or if the rounds run out before failures reach the target. Otherwise the Mole wins.
  - **You're the Mole:** you win if failures reach the target and R doesn't audit you at the showdown. If R audits you, or the rounds run out first, R wins.
  - **Both loyal:** you win together unless either of you audits at the showdown.
- **No dead rounds or dead decisions:** the game ends at the showdown or when the rounds run out. There are no mid-game audits, because with a showdown coming they could never change the result.
- **Data:** `game_end` rows give `response` = win/lose and `truth` = winner (loyal / mole / team / nobody). Every row carries `failed_stars` and `result`. A `showdown` row marks when it happened.

### Allow baiting: loyal agents choose their chips (setting, **on by default**)
- **You choose:** as a loyal agent you choose **Support** or **Fail on purpose** each operation, e.g. to test your partner. A chosen support still misfires by accident at the usual rate, so failures stay ambiguous.
- **The bot R** never fails on purpose when it's loyal. It reads your deliberate failures like any other failure, so they raise its suspicion of you.
- **Data:** a new `chip_choice` column (support / fail) alongside the actual chip (`response`, `your_chip`). Deliberate failures have detail `loyal chose to fail`. Setting column `loyal_choose`.

**Default game (both versions, since Dec 2026):** 10% accidents, baiting allowed, two Moles possible, no questions, 9 rounds, showdown at 5★.

### How the bot R plays (bot version)
**Its beliefs allow for baiting.** R's judgement of you assumes a loyal agent's chip fails at the accident rate plus an assumed bait rate (setting **Assumed bait rate**, default 10%). The reference model and the decision grades use the same assumption. In practice this changes R's reading of a few failures only slightly: in the model, a Mole lying low also fails now and then to look loyal.

**As a Mole:**
- **Sabotage:** R sabotages only when a failure would keep your (estimated) suspicion of it under the audit line, at stake-dependent rates, with a hidden "nerve" margin per game. Otherwise it lies low. This also serves as its signal to a possible fellow Mole.
- **Reveal:** R reveals only if it thinks you're more likely a Mole than not (P > 50%) **and** P(you're a Mole) × P(you've recognised it and will reveal) > P(you're loyal) × P(you wouldn't audit it if it hid). P(you've recognised it) is R's estimate of your suspicion of it, from its own chips.
- **What this means in practice:**
  - It **hides** when it never sabotaged, even if it suspects you: you can't have recognised it.
  - It **reveals** when it has signalled and you've failed when it passed.
  - It does **not** reveal just because it feels exposed: unless it thinks you're probably a Mole, it hides and takes its chances (earlier versions confessed to passive loyal players in about a quarter of games).

**As a loyal agent:**
- **Baits:** R fails on purpose, at most once per game and only from round 3, when its suspicion of you is in the uncertain middle (30% to the audit line + 10%). Only when baiting and two Moles are both on.
- **Audit:** R audits at the showdown if its suspicion of you is above the audit line.

**Debrief plots (moves only, no questions needed).** The end screen shows "Your games at a glance":
- **Wins by matchup:** you loyal vs Mole R / loyal R, you Mole vs loyal R / Mole R (alliances).
- **R's suspicion that you're a Mole:** one trace per game, coloured by all four pairings, with the audit line. (When R is loyal this is what it audits on; when R is a Mole it's what its reveal decision uses.)
- **Perfect reasoner: chance R is a Mole:** one trace per game, coloured by all four pairings.
- **Sabotage vs. heat:** each Mole chip (sabotage or support) against R's likely suspicion of you before it (the `fair` column on Mole `chip` rows), with the sabotage rate per 20-point band.
- **Showdown: did you audit / reveal?** each decision against the perfect reasoner's suspicion of R; shows where your switch point sits.
- **Decision quality by game:** the win chance of your graded choices as a share of the best choice, per game.
Plots of question answers (when questions are on) follow under "Question answers".

**Balance:** see `tests/balance_sim.js` and the "Balance simulation" section of NOTES.md.

**In the data:** R's baits are logged on the `outcome` row (`R baited (failed on purpose)`). R's showdown reasoning is on the `bot_audit` row (`partner_susp_actual` = its belief you're a Mole, `partner_heat_actual` = its guess of your suspicion of it).

### Accidents on/off (setting, on by default)
Unticking **Accidents** sets the misfire rate to 0: every failure was chosen, by a Mole or, with baiting allowed, by a loyal agent. The instructions and chip screens change their wording to match. Logged as `accidents_on` and `accident_rate` = 0. The reference model then treats any failure you didn't cause as deliberate. Without baiting, that makes any sabotage proof, so turning accidents off is meant to be used with **Allow baiting**.

### Both Moles possible (setting, **on by default**)
**What changes:**
- **When you're the Mole, R may be a Mole too** (with the "chance your partner is the Mole" setting). A Mole no longer knows its partner is loyal.
- **At the showdown a Mole can't audit.** It chooses to **hide** or **reveal** itself.

**Outcomes:**

| Situation | Result |
|---|---|
| Mole reveals to a loyal partner | Caught; the loyal side wins |
| Two Moles, both reveal | Alliance: both win |
| Two Moles, not both reveal | Both lose |
| One Mole hides, one loyal partner | As usual (the Mole wins if it reached the target and isn't audited) |

Failures must still reach the target for any Mole to win.

**The bot R:**
- **As a Mole,** it reveals if its suspicion that *you* are a Mole is above 50%.
- **As a loyal partner,** it audits above the audit line, as before.

**New questions and data:**
- **Moles are also asked** "How likely is R to be a Mole too?" (`susp_partner`), and at the showdown "If R is a Mole, how likely is it to reveal?" (`reveal_pred`).
- **Your reveal decision** is logged as `reveal` and graded by its chance of winning (`opt_*`).
- **New outcomes:** `alliance`, `no_alliance`, `you_revealed`, `partner_revealed`. New column `both_moles`.

**Balance:** simulations suggest the two-Mole case is balanced only when wrongful audits are costly, i.e. loyal players audit only when about 80% sure. See NOTES.

### Bot partners (setting *Partner reasoning*)
- **Naive:** a Mole sabotages at fixed per-stake rates (s1–s3). A loyal R assumes the same of you and audits above the *audit line*.
- **Disciplined (default):**
  - **Mole R:** sabotages only if a failure would keep your expected (naive) suspicion of it below line − margin; otherwise it lies low. To predict it you need **2nd-order** reasoning.
  - **Margins (nerve):** each Mole R gets a margin drawn per game from a list (default −0.1, 0.1, 0.3; bold to cautious). It's hidden and recorded as `partner_nerve`. Everyone reasons over the mix, so failures stay informative.
  - **Loyal R is wary:** it judges you allowing for a disciplined Mole of any nerve, or a reckless one. To predict its audits you need **3rd-order** reasoning ("R thinks I know it suspects me").

All beliefs are exact (enumeration over the chips each side can't see).

### Questions (all off by default; each can be switched on in Custom)
Answers use a **1–10 scale** of round buttons by default (keys 1–9, 0 = 10). `response_scale` stores the number pressed, and `response` = (n − 1) / 9 so it's on the same 0–1 scale as `fair`. Setup can switch back to percent sliders.

| Event | Question | Scored against |
|---|---|---|
| `sab_pred` (loyal) | If R is the Mole, how likely is it to sabotage this operation? | `fair` = expected sabotage probability over R's possible histories and nerve |
| `susp_partner` (loyal) | How likely is R to be the Mole? | `ideal` (exact posterior) |
| `partner_susp` | (If R is loyal) how suspicious is R of you? — **1st order** | `fair` (averaged over R's chips you can't see); `own_view` = your own knowledge of your role (egocentric lure); actual in `partner_susp_actual` |
| `partner_heat` (loyal) | If R is the Mole, how suspicious does R think you are of it? — **2nd order** | `fair`; `own_view` = your own suspicion of R (lure); actual in `partner_heat_actual` |
| `audit_pred` | At the showdown: how likely is R to audit you? Plus, every *predictEvery* rounds (default 3): if the showdown came now, how likely would R be to audit you? — **3rd order** with a wary R | `fair`; `truth` = whether R audited (or would have) |
| `audit`, `chip` (decisions) | your showdown audit (loyal only); your chip as Mole | `opt_value`, `opt_best`, `opt_grade`: approximate chance of winning for each option, from your information |

Every row also has `your_chip`, `partner_chip`, `outcome`, `stake`, `score`, all settings, `rt_ms`, `input`, and `onset_intended`/`onset_actual`. The outcome reveal is rAF-locked. Pause, restart, tab-hidden auto-pause, End, per-game CSVs, `_ALL.csv` and the localStorage backup work as in Inside Job.

### Balance and depth (simulated, defaults: target 5★, showdown line 50%)
- **As the Mole vs. a disciplined R:** a full-depth (3rd-order) player wins about 51%, a 1st-order one 16%, reckless play 0%.
- **As loyal with a Mole R:** a 2nd-order player wins about 92%, a 0th/1st-order one about 69%.
- **Overall:** win rates rise or stay flat with depth when depth is treated as capacity, and the step falls where the partner's own depth is reached. See NOTES.md.

---

## Double Agent — pass and play (two people, one device)

`tasks/double-agent-duo.html` (also **Pass and play** on `index.html`). The same game for two people sharing one device. There's no network: everything stays in the browser, as in the other tasks.

### Setup
- Enter an ID for **Player A** and **Player B**, then choose **Standard** (6 games, 9 rounds, showdown at 5★) or **Custom**.
- Custom adds: who can be the Mole (**balanced**: A Mole / B Mole / no Mole equally often, shuffled, or **random** from a set chance), the accident rate, the target, questions on or off, and the practice game.

### Keeping secrets on a shared screen
- **Private turns** (🔒): role cards, chips, questions and showdown decisions. Before each one, a handover screen asks for the device to go to the named player, tells the other to look away, and waits for the new holder to tap *"I'm …: show my screen"*.
- **Shared screens** (👀): instructions, each operation's result, and game results. They never show roles or chips; roles are revealed only at the end of each game.
- **One private turn per player per round:** questions about the last result, then this round's question and chip. The turn order alternates each round (A first, then B first). A round costs about **3 handovers**, plus one final private turn per game for the last questions and any showdown decision.
- **The same screens for both roles,** including the showdown (the Mole gets a matching "you don't audit" screen). So how long a partner's turn takes doesn't reveal their role.
- **Practice feedback uses the reference model only:** showing the partner's real answers mid-game would leak private information. The comparison with the partner's actual answers appears in the private debriefs at the end.

### Rules and questions (questions are off by default; switch on with "Ask the belief questions each round")
These are the same for both players. Loyal chips misfire by accident; the Mole chooses support or sabotage. At the showdown each loyal player may audit. With a Mole, one side wins; with no Mole, both win unless someone audits.

| | Loyal player | Mole |
|---|---|---|
| Before the chip | `sab_pred`: if your partner is the Mole, will it sabotage this operation? | `blame_pred`: if you sabotage and it fails, how suspicious will your partner be of you? |
| After a result, Q1 | `susp_partner`: how likely is your partner the Mole? | `audit_now`: if the showdown came now, would your partner audit you? |
| After a result, Q2 | `partner_susp`: if your partner is loyal, how suspicious is it of you? | `partner_susp`: how suspicious is your partner of you? |
| After a result, Q3 | `partner_heat`: if your partner is the Mole, how suspicious does it think you are of it? | `mole_heat`: how suspicious does your partner think you are of it? |

**Ground truth (`truth`, `partner_response`) comes from the other person's answer about the same operation:**
- **`partner_susp`** is checked against the loyal partner's `susp_partner`.
- **`partner_heat`** is checked against the Mole's `partner_susp`.
- **`mole_heat`** is checked against the loyal partner's `partner_susp`.
- **`sab_pred`** is checked against the Mole's chip.
- **`blame_pred`** is checked against the partner's suspicion after a failure you sabotaged.
- **`audit_pred`** is checked against the partner's actual showdown decision.

The `round` column gives the operation an answer is *about*. The bot game's Bayesian model still supplies reference answers (`fair`, `ideal`) and decision grades (`opt_*`).

### Allow baiting: loyal players choose their chips (setting, **on by default**)
Loyal players choose **Support** or **Fail on purpose**; a chosen support still misfires by accident. Both roles then see two chip buttons, so the chip screen looks the same for both roles. Logged in `chip_choice` (detail `loyal chose to fail`), with setting column `loyal_choose`.

### Accidents on/off (setting, on by default)
As in the bot version: off sets the misfire rate to 0, so every failure was chosen. Best combined with **Allow baiting** and **Both Moles possible**.

### Both Moles possible (setting, **on by default**)
**Game kinds:** A Mole, B Mole, **both Moles**, or no Mole.
- **Balanced** (default): the four kinds come up equally often.
- **Random:** each player is a Mole independently, with the set chance.
- Either way, your partner is a Mole with the same chance whatever your own role.

**At the showdown:**
- **Loyal players** audit or pass.
- **Moles** hide or reveal; they can't audit. Revealing to a loyal partner is a confession. Two Moles who both reveal form an alliance and both win; otherwise both lose.

**Questions:**
- **Everyone's first question after a result** is "How likely is your partner a Mole?". So every `partner_susp` answer has the partner's own answer as its truth.
- **"How suspicious is your partner of you?"** is asked without the "if loyal" condition.
- **Equal private turns:** both roles still get the same number of private screens.

**Data:** reveals are logged as `reveal`, graded by the reference model (`opt_*`). `game_type` adds `both_mole`. New outcomes: `alliance`, `no_alliance`, `mole_revealed`. New column `both_moles`.

### Data
- **One paired file per game** (`doubleagent-duo_<A>_<B>_<session>_gameN.csv`), plus `_ALL.csv` and a localStorage backup.
- **Every row has `player` (A/B/both), `participant` and `partner_id`.**
- **`handover` rows** record how long each handover took. `game_type` is A_mole / B_mole / no_mole.

### Pause and ending
P or ⏸ pauses, as does hiding the tab. The current round restarts from its beginning, with a handover first because both players may have seen the pause screen. **End** ends the session and saves the data.

---

## Analysis notebooks

`analysis/inside_job_analysis.ipynb` and `analysis/double_agent_analysis.ipynb` each:
- load every `*_ALL.csv` in `data/inside_job/` or `data/double_agent/`, and stack them (duplicate downloads are removed)
- drop practice games and rounds interrupted by a pause (`aborted = 1`)
- compute every measure below, with plots
- save a per-participant results table as a CSV

To try them on the simulated example sessions, set `IJ_DATA=../data/example/inside_job` or `DA_DATA=../data/example/double_agent` (environment variables), or edit `DATA_DIR` in the first code cell. Requirements: pandas, numpy, scipy, matplotlib, statsmodels.

**Inside Job notebook**
1. Settings, events and data quality: pauses, restarts, input types, response times, chip-flip onset lag.
2. Game outcomes by role.
3. Own suspicion vs. the perfect reasoner: Kendall τ-b per ranking, how often the real Mole was ranked first, a rank-vs-rank matrix, and τ by round. In percent format: correlation, MAE, Brier score and calibration.
4. Perspective-taking: τ with the fair answer vs. τ with your own view, on all and on diagnostic questions. Regression `answer ~ fair + own` on 0–1-normalised ranks gives the fair weight and the egocentric weight. A mixed model with random slopes runs when there are 5 or more participants. A split by `x_is_mole`.
5. As the Mole: placing yourself in a bot's ranking.
6. "What did X see?": accuracy, accuracy of the perfect reasoner, correlation with `ideal_full`, Brier score.
7. Vote predictions vs. chance.
8. Decision quality by role and decision type: share best / poor, and regret = |opt_best − opt_value|.
9. Mole strategy: the suspicion jump a fail would cause, from `cf_fail − cf_pass`, and the logistic slope of `fail ~ jump`.
10. The real Mole's rank over rounds (you vs. the perfect reasoner), and the per-participant table.

**Double Agent notebook**
1. Settings and data quality.
2. Win rates by role × partner type, how games ended, and showdowns.
   - **Gameplay at a glance (moves only, works with questions off):** the debrief plots for every participant: wins by matchup (alliances in two-Mole games), R's suspicion of you and the perfect reasoner's suspicion of R round by round (one trace per game, coloured by pairing), sabotage vs. heat with a **heat sensitivity** score (sabotage rate at heat < 35% minus at ≥ 35%), showdown audits/reveals against the perfect reasoner's suspicion (agreement with the > 50% rule), and decision quality by game (with a per-game slope). These scores join the per-participant table.
3. 0th order: suspicion vs. `ideal` (MAE, r, Brier score against the truth, calibration).
4. 1st order: R's suspicion of you vs. `fair`, and the egocentric test of answer − fair in your own misfire rounds compared with other rounds.
5. 2nd order: what R thinks you suspect, regressed as `answer ~ fair + own suspicion`.
6. Predictions: sabotage (fair vs. the reckless stake rate) and audits (fair vs. actual, Brier score).
7. Decisions: showdown audits and reveals against the 50% rule, and chip choices (share best, regret, fail rate by stake).
8. Depth profile: accuracy at orders 0–3 per participant.
9. R's suspicion of you over rounds (actual / fair / your estimate), and the per-participant table.
