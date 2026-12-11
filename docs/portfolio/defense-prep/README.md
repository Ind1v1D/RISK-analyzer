# Defense preparation (10 minutes, about 2 minutes each, then questions)

The instructor may ask **anyone** about **anything**. Read your own sheet carefully, and the "everyone must know" list below.

## Everyone must know (15 facts)

1. **Product:** ClauseCheck finds risky clauses in contracts, explains them in plain words (EN / RU / KK) and ranks them Low / Medium / High. Live at clausecheck-d6d5.onrender.com.
2. **Users:** small-business owners (Business plan), freelancers (Basic), students and individuals (Free).
3. **Business:** Free 1 / Basic 10 (2,990 KZT) / Business 40 (9,990 KZT) analyses per month. Profit from Month 6, payback in Month 11, +1.39M KZT net in year 1 (base case).
4. **Method:** Scrum, 4 two-week sprints (Sprint 4 shortened to the exam week). PO Kopbergen A., SM Manarbekuly A. MoSCoW backlog; Planning Poker from Sprint 3.
5. **Sprints:** S1 MVP core (US1–US4) · S2 improvements + CR-01 · S3 summary, PDF, limits · S4 release (compare, OCR, plans, deploy, reliability).
6. **CR-01:** version comparison requested on 09.11, +8 SP, decided the same day with an impact table; US6/US7 moved one sprint.
7. **Velocity:** 11 → 11 → about 13 SP. Estimate error 28 % → 9 % after Planning Poker.
8. **Testing:** 32 test cases; 17 passed on the live site on 01.12. 392 backend + 36 frontend automated tests. Open: recall (TC-08) and the Low level (TC-15).
9. **INC-01:** on 30.11 every live analysis failed, because the AI model timed out and the fallback picked a retired model. Fixed by configuration the same day; permanent fix S4-06.
10. **Top risks:** R2 (AI accuracy, over-trust), R3 (AI provider, which occurred), R9 (demo failure). Responses are in the Risk Register.
11. **Money:** 0 KZT cash spent (free tiers); about 156 h of team time in S1–S3. Measured AI cost ≈ 4 KZT per analysis vs 40 KZT assumed.
12. **Board honesty:** in Sprints 1–3 the work was done on time but entered into ClickUp afterwards. Since Sprint 4 the board is updated live.
13. **Code review:** branch protection since 30.11, after PRs were merged without review. Since then every merge needs a teammate's approval.
14. **AI use:** Claude helped draft code and documents; Gemini runs inside the product. We reviewed, tested and can explain everything.
15. **Next cycle:** paid AI tier, persistent database, real payments, CI, and a board updated live.

## Rules for answers

- Give a number with a source ("28 % → 9 %, SIS 13").
- Admit gaps honestly, then say what you did about them.
- Don't guess. Say "that was X's part, but what I know is…".

Sheets: `kopbergen.md`, `manarbekuly.md`, `makhambet.md`, `altynbek.md`, `dinmukhamed.md`.
