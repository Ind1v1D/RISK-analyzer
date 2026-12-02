# Evaluation history

All runs use `backend/scripts/recall_eval.py` against the answer key
`samples/reference/reference.json` (still a DRAFT owned by the team).

| Step | Date | Contracts | Where | Status |
|---|---|---|---|---|
| Baseline | 02.12 | c1-c5 (all) | `docs/eval/recall-*` | Reference point before any prompt change. |
| Calibration | 02.12 | c1-c3 | `docs/eval/tuning/` | Prompt tuned on these contracts. |
| Post-calibration | 02.12 | c4-c5 | `docs/eval/post-calibration-c4-c5/` | NOT held-out, see below. |
| True held-out | to be run 03.12 after the prompt is frozen | new contracts c6-c7 | to be added | Independent result. |

## Contamination note for c4-c5

Seen during baseline; some prompt examples mirror these items; not independent.
The baseline report listed the c4/c5 misses and was read during calibration, so
the c4-c5 run (formerly `docs/eval/heldout/`) is a post-calibration check, not a
held-out result. Only the c6-c7 run, done once after the prompt is frozen, may be
called held-out.

## Commands (run from `backend/`)

Baseline on the tuning contracts only (from now on, so c4-c7 stay unseen):

    python -m scripts.recall_eval --contracts c1 c2 c3 --runs 2 --lang en --label baseline-tuning --out ../docs/eval/tuning

Post-calibration check on c4-c5:

    python -m scripts.recall_eval --contracts c4 c5 --runs 2 --lang en --label post-calibration --out ../docs/eval/post-calibration-c4-c5

True held-out test on c6-c7 (once, after the prompt is frozen):

    python -m scripts.recall_eval --contracts c6 c7 --runs 2 --lang en --label held-out --out ../docs/eval/heldout-c6-c7

Each report header shows the contracts evaluated and the optional label.
