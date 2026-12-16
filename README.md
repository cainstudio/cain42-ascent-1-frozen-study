# CAIN-42 ASCENT-1: does discovery compound at fixed compute?

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · External verification of this repository: open

**Answer: no. More rounds of learning from its own discoveries did not help.** Going from one feedback step to three lost a little at both compute sizes. Invented inverse operators and the learned guide did help, compared with plain search. Both runs passed their preregistered validity checks.

## Results
Change in the share of 150 tasks solved, 30 seeds, with the 95% interval:

| Test | 16M operations | 4M operations |
|---|---|---|
| P1: one feedback step helps | +1.7 points (-0.3 to 3.9): **inconclusive** | +2.1 points (0.2 to 4.2): **real, but below the bar** |
| P2: two further rounds help again (compounding) | -0.7 points (-2.2 to 0.9): **no meaningful gain** | -1.1 points (-2.7 to 0.7): **no meaningful gain** |
| P3: beats handwritten operators | -0.4 points (-2.6 to 1.9): **no meaningful gain** | +1.4 points (-1.2 to 4.0): **inconclusive** |
| P4: what the guide learned matters | +3.8 points (2.1 to 5.8): **supported** | +3.0 points (1.4 to 4.8): **real, but below the bar** |

Average tasks solved out of 150:

| Version | 16M | 4M |
|---|---|---|
| Plain search | 58.5 | 43.4 |
| Learning from no earlier round (D1) | 70.3 | 56.0 |
| One feedback step (D2) | 72.9 | 59.2 |
| Three feedback steps (D4) | 71.9 | 57.6 |
| Seven feedback steps (D8) | 69.1 | 55.5 |
| Handwritten operators, one feedback step | 74.8 | 57.8 |
| D1 with four times the compute | 79.9 | 70.6 |

Extra compute helped more than extra feedback. The first feedback step showed a small gain, which did not reach the preregistered bar at either size. Further steps showed no gain, so this is not evidence of recursive self-improvement.

## Deviation from the plan
The 16M run stopped at 20:33 UTC with 352 of 420 rows written, for an unconfirmed reason (probably the controlling session closing). It was resumed at 22:01 UTC with the unchanged frozen launcher, which fills in missing rows only. No scores had been computed. The ledger therefore has two freeze entries. This repository published the plan while the run was in progress, not before it started; the outside timestamp predates the start.

## Question
When total compute is fixed, does a discovery process do better by learning from its own earlier discoveries than by simply searching deeper?

## What we predicted before the run
| Test | Prediction |
|---|---|
| P1: one feedback step helps | Yes |
| P2: two further rounds help again (compounding) | **No** |
| P3: beats handwritten operators at equal compute | Yes at 16M operations, unsure at 4M |
| P4: what the guide learned matters, not just having one | Yes |

The [preregistration](freeze/ASCENT1_PREREGISTRATION.md) gives the bars, statistics and conditions that would make the run invalid.

## What is here
- `freeze/`: the plan, hashes of every frozen file, and an outside timestamp (Sectigo, 17:48:53 UTC, before the run started at 17:49:01)
- `ascent/`: search engine, scorer, analysis and tasks
- `organism/`: the governed runner that started the run, and 56 attack tests
- `pilots/`: development runs from before the freeze
- `results/`: every raw row, score and analysis for both runs (`main` is 16M, `small` is 4M)
- `freeze/launch.log` and `freeze/EVIDENCE_LEDGER.jsonl`: the run record, including the interruption

Check the frozen files and the timestamp:
```
cd ascent && sha256sum -c ../freeze/FROZEN.sha256
openssl ts -reply -in ../freeze/FROZEN.sha256.tsr -text
```

## Limits
- It uses the same 250 tasks as the pilots, with new seeds. It tests whether the effect repeats, not whether it generalises.
- It is internal, with no outside review, and is not confirmatory.
- An AI agent (Claude), working for the project owner, wrote the method. The process tunes its own search inputs, not its own code.
- Some scripts contain private folder paths, kept because they are part of the frozen record. `launch.py` and `test_parity.py` need editing to run elsewhere.

Tasks come from BIG-bench and 1D-ARC: see [NOTICE](NOTICE). Later work: [Superorganism V8](https://github.com/cainstudio/cain42-superorganism-v8-autonomous-scientific-evolution).

## External verification of CAIN-42
[Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) signed a paid offline review of 100 public repositories (165 checks, 8 December 2026). [Darla Brown](https://zenodo.org/records/25246277) signed a reproduction of the frozen KSR-81R engine (15 December 2026; raw output not public yet). Neither covered this repository.
