# ASCENT-1: does a discovery process gain from its own discoveries when total compute is fixed?

**Frozen internal validation. Not confirmatory, not externally reviewed, not a replication.**
AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

## Question
Earlier CAIN studies left one point open. DISCOP-2 saw one recursive round find more inverse operators with no gain on tasks (+0.005). IGNITION-1 v2 saw no compounding, but had almost no room to improve. KSR-143R found +0.043 at equal compute, under its 0.05 bar. None compared recursion with the strongest rival, which is spending the same compute on deeper search, in a setting where room to improve was shown first.

## Design
One discovery process gets a fixed budget C of primitive operations and a pool of 150 tasks. It invents exact inverse operators, searches for programs, and learns a search guide from the programs it found. **Depth j** splits the same C into j rounds (each round twice the one before). After each round the new operators and guide drive the next round. Depth 1 spends all of C in one round: it invents operators once, then searches as deep as C allows.

- **Tasks:** 250 BIG-bench list-function tasks (third-party), 150 drawn per run. 1D-ARC (901 loaded, 18 families) is used only as a secondary unfamiliar family.
- **Success:** the returned program is correct on every training and every hidden example. The search process never receives hidden examples; a separate scorer with its own interpreter does the scoring.
- **Compute:** every primitive application is counted, including operator invention, validation and rejected candidates. Learning the guide uses no primitive operations; its processor time is inside the reported `cpu_s`.
- **Main run:** C = 16,000,000, seeds 1001-1030, 14 arms (`config_main.json`). **Second run:** C = 4,000,000, seeds 2001-2030 (`config_small.json`), reported beside it, with its own Holm family.

## Primary questions (Holm-corrected, family of four)
| | Contrast | Falsified if |
|---|---|---|
| P1 one feedback step | D2 - D1 | corrected p > 0.05 or interval includes zero |
| P2 compounding | D4 - D2 | same |
| P3 beats human operators | D2 - HAND1 (same compute, 8 hand-written inverses plus its own) | same |
| P4 the learned content matters | D2 - D2 with the guide's costs shuffled | same |

**Bar:** 0.03 absolute (4.5 of 150 tasks), the value used by IGNITION-1 and LINEAGE-2, not changed here.
**Verdicts:** SUPPORTED: corrected p at most 0.05, 95% interval above zero, difference at least 0.03. REAL_BUT_BELOW_BAR: same but smaller. NO_MEANINGFUL_GAIN: interval entirely below 0.03. Otherwise INCONCLUSIVE.
**Statistics:** 95% intervals from a two-way bootstrap over tasks and runs; one-sided sign-flip permutation over runs. Secondary contrasts are descriptive and uncorrected.

## Conditions for a valid run (any failure makes the run INVALID)
1. All arms at C spend within 2% of each other, and none exceeds its budget.
2. Room to improve exists: depth 1 with 4C beats depth 1 with C by at least 0.03, interval above zero.
3. The same process run twice with different randomness differs by less than 0.03.
4. Every registered (seed, arm) row is present once. No exclusions. An interrupted run resumes at the missing rows.

## Seen before the freeze
Development seeds 1-12, never reused. The guide strength (0.25 / 1.0) was chosen from six settings, as the setting with the best held-out score for depth 1 and for depth 8 alike. Pilot at 16M, 3 seeds: D1 68.3, D2 77.3, D4 71.7 tasks of 150. Pilot at 4M, 6 seeds: D1 54.2, D2 58.3, D4 57.0, HAND1 55.0, shuffled D4 51.2, no-inheritance D4 37.5. The first endpoint tried (held-out score at a small budget) was dropped because 16 times more compute did not improve it, so it had no room to show a gain. **The frozen run uses the same 250 tasks as the pilots with new seeds, so it tests repeatability on this task set and not generalisation to new tasks.** Power was not simulated formally; pilot seed-level differences for P1 were positive in 9 of 9 runs.

## Predictions, written before the run
P1 supported. P2 not supported. P3 supported at 16M, uncertain at 4M. P4 supported.

## What no outcome can show
General or open-ended recursive self-improvement, AGI or Level E. The guide's learning rule, the 16 task features, the inverse specification and the round schedule were written by the author (an AI agent working for the project). The process improves its own search inputs, not its own code.
