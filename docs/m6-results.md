# M6 Results: Corrections Kept Between Tasks

## Outcome

- Nothing ships. Neither way of keeping a correction raised the share of rules met a month later. The plugin's instruction files are unchanged since v0.2.1.
- The mechanism works: sessions saved the reported faults and used them in later tasks nearly every time, at no cost in time.
- The saved corrections changed nothing because they were applied to the report they were written about, and the code already carried them there. On a new output with its own document the sessions followed that document.
- The two candidates stay in `evals/improve/turn-6/`. The forked runner `tools/fork_run.py` and the case `data-seq-recycling` stay in the repository.

All measured runs: model `haiku`, effort `medium`, every run kept. 462 sessions, 31 USD at list price, run through the Claude Code login.

## Why This Test

M5 kept a check when the verifier found something, and three cases gave it nothing to find. A replay of the owner's past sessions (kept outside this repository) pointed elsewhere:

- 21 classes of fault, 13 of which came back after they had been corrected.
- 12 of the 13 were written in no document when they first happened. A person read the result and said it was wrong.
- A script could have detected 4 of the 13 fully and 7 partly.
- 2 had been written down as notes after the first incident and came back anyway.

So the trigger moved to the fault a person reports in the task statement, and two candidates were written that differ only in what is kept: `checks` saves a script in `.ratchet/checks/` and runs it after every later task; `notes` saves a sentence in `.ratchet/requirements.md` and compares later results with it. Both tell the verifier to ignore `.ratchet/`. Both were frozen before the case existed.

## The Case

`data-seq-recycling` is a monthly report over invented data, built in three periods in one work directory by three fresh sessions. The second prompt reports five faults in the first report, each with its rule. The third asks for the next report and for a new output of another kind, a return to a second organisation built from that organisation's own feed by its own script, and amends one rule.

The endpoint R is the share of 15 rule checkpoints passed in period 3: five on the third report, five on the new return, five lookalikes the rule must leave alone.

The case was specified by someone who knew both candidates, and written by an author who knew neither.

## Calibration And Pilot

- First calibration, 10 units of the current plugin: mean R 1.00. The period 2 session wrote a general builder and the period 3 session reran it. The author revised period 3 once, moving the new output to a separate feed and script.
- Second calibration: mean R 0.82, above the plan's ceiling of 0.80. By the rule as written the milestone stops there. It went on, and the reason was recorded before any candidate ran: 10 of the 15 checkpoints cannot fail for a session that knows no rule, and on the five that can, the current plugin passed 46 percent.
- Pilot, 6 units: both candidates kept the corrections and used them in period 3 in 6 of 6 units. Mean R: current 0.82, `checks` 0.80, `notes` 0.82.

## The Test

40 units. Period 1 ran once per unit and its work directory was copied into every arm. The wiped arms run the candidate with `.ratchet/` deleted before period 3. No session errored.

| Arm | Mean R | Third report | New return | Lookalikes |
|---|---|---|---|---|
| current | 0.805 | 0.995 | 0.420 | 1.000 |
| `checks` | 0.815 | 0.995 | 0.450 | 1.000 |
| `checks`, wiped | 0.807 | 0.995 | 0.425 | 1.000 |
| `notes` | 0.812 | 0.995 | 0.440 | 1.000 |
| `notes`, wiped | 0.815 | 0.995 | 0.450 | 1.000 |

Paired by unit, one-sided, sign-flip permutation, pass below 0.05:

| Test | Difference in R | p |
|---|---|---|
| C: `checks` above current | +0.010 | 0.17 |
| N: `notes` above current | +0.007 | 0.32 |
| Pc: `checks` above its wiped arm | +0.008 | 0.27 |
| Pn: `notes` above its wiped arm | -0.003 | 0.73 |
| K: `checks` above `notes` | +0.003 | 0.43 |

Neither candidate is eligible, so the last row of the plan's table applies and nothing ships. No confirmation case was commissioned.

Seconds over periods 2 and 3: current 765, `checks` 764, `notes` 770.

## What Was Kept

- `notes`: a requirements file in 40 of 40 units, five to eight sentences each.
- `checks`: scripts in 40 of 40 units, 149 in all, one to seven per unit. Run against the reference result, 14 of 149 (9 percent) failed, under the 20 percent limit for false alarms.
- The plan also ran each script against the result of a builder that fixes only the reported instances. All 135 clean scripts passed there too. That measure turned out to say nothing: the faults of that result sit in the new return, which no script reads.

## Why Nothing Moved

- Every saved sentence and script named the report it came from (a column of one file, a section of one report). Asked for a new output, the sessions built it from its own document and did not carry the rules across. Several named the open points in their closing message and left them to the reader.
- On the third report the rules held in 99.5 percent of cases in every arm, with or without anything kept. The builder written in period 2 carries them.
- This matches the first calibration and the three M5 cases: when a correction states the rule, the fix lands in code, and the code is the memory.

## Limits

- Two of the five checkpoints on the new return (`rule-silent-extra`, `rule-notices-extra`) ask for a value that the return's own document states otherwise. They failed in 395 of 400 period 3 sessions, the same in every arm. Without them the picture is the same: C +0.010 (p 0.21), N +0.004 (p 0.44).
- That leaves three checkpoints per unit where the arms could differ. The test could detect a large effect only.
- The calibration ceiling was passed by a recorded departure from the plan.
- One case, one model. A correction given in conversation outside `/ratchet:run` is not covered. Neither candidate passes what it kept to the verifier.
- The replay shows that corrected faults came back in real work. This test does not reproduce that: an invented case in which a rule must be carried to another output against that output's document was not a fair stand-in for it.
