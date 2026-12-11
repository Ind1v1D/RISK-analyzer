# Kopbergen A.: Product Owner, AI lead

**Your slides:** 1–5 (title, overview, problem, audience & value, business case). About 2 min.

## Your contribution (say this)
- Sprint 1: text extraction and clause splitting (1.2), the detection prompt + JSON schema (2.2, the critical task), the explanation prompt (3.1).
- Sprint 2: IMP-2 stable results (temperature 0 + fixed seed), comparison core C1, the **CR-01 change request and impact analysis**, the offer and the contract.
- Sprint 3: the summary prompt (US6), Low-level calibration (I-05), quota handling (TD-4).
- SIS 13: Planning Poker + pull rule (A-2), schema first for AI tasks (A-5).
- Sprint 4: ☐ PR reviews / approvals, paid-tier decision, submission.

## Likely questions and model answers
1. **Why freemium?**
   Users must trust the tool before paying, so Free lets them try one contract a month. Basic is priced below one lawyer consultation (2,990 vs 15–30k KZT). Business adds the summary and PDF report for teams. Break-even is about 193 paying customers.
2. **Why did you accept CR-01 in the middle of a sprint?**
   High client value: suppliers send edited drafts. The impact table showed +8 SP, still inside capacity (67 %), so I moved US6/US7 (Should / Could) by one sprint. I decided the same day, and we lost no velocity (11 SP).
3. **How did you prioritise?**
   MoSCoW. The Musts formed the end-to-end core (upload → detect → explain → rank). Summary and PDF were Should / Could. Inside a sprint: AI tasks first, because prompt task 2.2 blocked 8 tasks in Sprint 1.
4. **Is the business really feasible?**
   Base case: profit from Month 6, payback Month 11. Sensitive to customer growth (−20 % → −589k in year 1). AI cost is not a problem: measured ≈ 4 KZT vs 40 assumed, which adds about 2.1M KZT of operating profit in year 1.
5. **Why does the model still not give Low?**
   It over-escalates compared with our rubric (e.g. a 90-day payment term should be Medium, but it says High). My Sprint 3 calibration didn't hold on the newer model. In S4-04 we measure on reference set v2 and recalibrate.
6. **Why not the paid Gemini tier?**
   ☐ your decision. Paid ≈ 4 KZT per analysis; it removes the 20-requests-per-day limit and the privacy concern R1.
