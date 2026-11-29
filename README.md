# Task games

Small browser experiments for cognitive science, hosted on GitHub Pages. Each task is one self-contained HTML file. There's no build step and nothing is uploaded: data is saved as CSV downloads plus a localStorage backup.

```
index.html            landing page (one card per task)
tasks/inside-job.html Inside Job — Agents & the Mole (theory of mind in social deduction)
tests/sim.py          headless simulated participant (Playwright)
NOTES.md              hypotheses, predictions, analysis plan
```

To run a task, open `index.html` or the task file in a browser. Locally, `python3 -m http.server` works too.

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

**Win conditions:** the Mole wins at *F* failed missions. The Agents win by ejecting the Mole, or by surviving *R* rounds.

### Bot model
- **Honest bots are exact Bayesian observers.** Each one knows it isn't the Mole, knows its own chips and its own peeks, and assumes the stated Mole fail rate and accident rate. A human Mole is also judged under that assumption.
- **Bot actions:** leaders pick team-mates with probability ∝ exp(−β·suspicion), and voters vote with probability ∝ exp(+β·suspicion).
- **A bot Mole** acts on the *public* belief (the view of someone with no private information) to blend in.

### What you're asked

| Event | Question | Scored against |
|---|---|---|
| `rating` (Agent) | How likely is each player to be the Mole? | `ideal_full` (perfect reasoner using your info + bots' actions); also `ideal_public` |
| `belief_probe` (Agent) | "If X is an agent, how likely does X think Y is the Mole?" (Y can be you) | `bot_belief` = X's actual belief. `own_belief` = your own ideal belief about Y (egocentric lure). Pairs where these differ are sampled more often |
| `peek_probe` (Agent) | After a hidden peek on a failed mission: "how likely is it X saw a FAIL?" Asked once X has picked a team or voted, or after 2 rounds | `truth` (actual chip); `ideal_full` |
| `vote_pred` | "Who will X vote to eject?" | `truth` = X's actual vote; `bot_belief` = model probability of your answer |
| `susp_probe` (Mole) | "How suspicious is X of you?" | `bot_belief` = X's actual belief that you're the Mole |
| `chip` (Mole) | Pass or fail | `cf_pass` / `cf_fail`: each bot's suspicion of you after a pass or a fail, given the other chips |

`ideal_full` comes from a sequential Monte Carlo observer (3000 particles). The hidden state is the Mole plus every chip you didn't see, and each particle carries every bot's belief. This lets it read the bots' team picks and votes as evidence about what they privately know.

### Setup options
Participant ID, seed (same seed gives the same games), players (4–8), team size, Mole fail rate, accident rate, your role (agent / mole / alternate / random), games (blocks), maximum rounds, fails for the Mole to win, eject-vote interval, peek chance, peek results visible, suspicion-rating frequency, probes per round (0–2), bot β, practice on/off (a short Agent game, plus a Mole game if any test game is Mole), and feedback during test games.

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
`python3 tests/sim.py <outdir> desktop|phone|landscape '{"nGames":4}'` runs a simulated participant through the whole task in headless Chrome. It saves screenshots, the CSVs and a JSON summary. The simulated participant answers belief probes as 0.6·bot belief + 0.4·own belief, and the summary's regression recovers these weights (about 0.63 / 0.35 over 98 probes).
