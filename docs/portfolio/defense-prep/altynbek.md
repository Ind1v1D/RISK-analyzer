# Altynbek M.: Risk & security lead, QA, deployment

**Your slides:** 14–16 (testing & QA, risk & issue management, resources & finance). About 2 min.

## Your contribution (say this)
- Sprint 1: encrypted temporary storage with deletion after analysis (1.3), the end-to-end pipeline (2.4), colour risk badges + sorting (4.3, finished in Sprint 2).
- Sprint 2: IMP-3 full clause, compare API routes (C3), merging the module into the app (C6, 4 h instead of 1 h), author of the CR-01 commit `ae205c1`; ☐ recall script (TD-2: say honestly what was done).
- Sprint 3: TD-3 test set, request queue + per-user limits (TD-4), ☐ deploy (say honestly: the public deploy happened on 30.11).
- SIS 13: reproducible environment (A-3): `.env.example`, setup guide, shared key, environment check.
- Sprint 4: ☐ reviews of PR #6/#7, backup video, defense-day operations.

## Likely questions and model answers
1. **What is in your test plan?**
   Scope, test levels (unit/API, code review, real-API smoke test, system tests on Render, accuracy, usability), entry/exit criteria, and defect management. 32 test cases, with 17 passing on the live site on 01.12.
2. **Which errors did testing find, and what improved?**
   TC-01 privacy note → IMP-1. TC-07 unstable levels → IMP-2. TC-11 cut quote → IMP-3. TC-02/05 only one laptop had the key → A-3. TC-18 INC-01 → S4-06. TC-23/24 compare pairing and hidden deadlines → S4-07. TC-28 a config not synced → fixed on Render.
3. **What are your main risks?**
   - R2 AI accuracy / over-trust (score 12): reason for every flag, disclaimer, recall testing.
   - R3 AI provider (12, occurred as INC-01): fallback chain.
   - R9 demo failure (12): backup video, warm-up, restart.
   - R1 data leak (8): file deleted, never written to disk, paid tier planned.
4. **Issue vs risk?**
   A risk may happen; an issue already happened. When R3 happened, it became incident INC-01 in the Issue Log.
5. **How did you manage technical debt?**
   18 items, each with origin, consequence, effort, priority and status. High items go into the next sprint as cards (TD-1, TD-3, TD-4 repaid). Non-blocking review findings become TD items; accepted debt is written in the README.
6. **What did the project cost?**
   0 KZT cash (free tiers). About 156 h of team time in S1–S3, worth ≈ 780k KZT at 5,000 KZT/h. Measured AI cost ≈ 4 KZT per analysis vs 40 KZT assumed.
