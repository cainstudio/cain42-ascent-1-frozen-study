# CAIN-42 ASCENT-1: frozen plan, published before the results

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

**Status on 15 December 2026, 19:45 UTC: running, with 293 of 420 main rows written. No result has been computed, and none is reported here.** Results will be added when both runs finish, whichever way they go.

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
