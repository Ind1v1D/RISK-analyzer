# Makhambet Y.: Requirements & backend developer

**Your slides:** 11–13 (task board, product development, live demo). About 2 min plus the demo.

## Your contribution (say this)
- Sprint 1: upload endpoint + validation (1.1), analysis service with retry (2.3), risk level in the output (4.2).
- Sprint 2: JSON-schema validation (TD-1), compare verdict and key terms (C2).
- Sprint 3: PDF export (US7), layout-aware PDF extraction (TD-3).
- SIS 13: event timeline, insight backlog, action plan, report; repository access (A-4).
- Sprint 4:
  - development of S4-01 (compare merge and hardening), S4-03 OCR, S4-05 accounts and plans, S4-06 model fallback, S4-07 compare redesign, S4-08 visual refresh;
  - Render deployment and INC-01 diagnosis;
  - live tests;
  - the live Sprint 4 board.
- **Be ready to say how you used the AI assistant:** it drafted code and reviews; you directed the work, checked results in the browser and on the real API, and decided what to merge.

## Likely questions and model answers
1. **Show how a feature meets its user story.**
   Example, US8 comparison: added / removed / modified / moved, key terms, risk verdict. Demo with `compare-v1/v2`: "Payment later 30 → 90 days — worse for you", "non-compete added", "liability cap removed", and print headers ignored.
2. **What happened in INC-01?**
   The first deploy worked, but every analysis returned 502. Direct API calls showed the default model timed out (504) and our fallback picked a retired model (404). Our code also lost the real error. The same day I switched the model by configuration (about 4 s). Then S4-06 added a fallback chain, a time-budget split and per-attempt logging, verified with the real API (69.9 s and 4.2 s instead of 502).
3. **Why were PRs merged without review?**
   Deadline pressure, and branch protection was not actually on, although the A-4 card said so. I reverted (#3), re-submitted (#4) and turned protection on (30.11). Since then GitHub blocks any merge without a teammate's approval; PR #5 was approved by a teammate.
4. **How do you know the code is good if AI wrote much of it?**
   Every card had a code review with performance and security probes, and those found real bugs: a 45 s comparison, missing body limits, hidden deadline changes. All were fixed before merge. 392 automated tests; browser checks on desktop and mobile; 17 live test cases passed.
5. **Why is data reset on Render?**
   The free plan has an ephemeral disk. It's accepted for the exam (demo accounts are re-created; TD-16); a persistent database is needed before launch.
6. **What does the free AI tier limit mean for the demo?**
   20 requests per day per model. We restart and warm up once on the morning, and the backup video is ready.
