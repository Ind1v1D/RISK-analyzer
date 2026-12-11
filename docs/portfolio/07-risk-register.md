# Risk Register: ClauseCheck

> Portfolio document 7 (Criterion 7: Risk, Issue & Change Management). **DRAFT for team review.**
> R1 and R2 are the risks from SIS 5 that SIS 6–7 refers to. The business risks come from the SIS 6–7 business case table. The rest were identified during Sprints 1–4. If SIS 5 numbered further risks, re-number to match ☐.

**Scales**
- **Probability (P):** 1 = rare, 2 = possible, 3 = likely, 4 = almost certain.
- **Impact (I):** 1 = minor, 2 = moderate, 3 = serious, 4 = critical.
- **Score = P × I.** 9–16 is 🔴 High, 5–8 🟠 Medium, 1–4 🟢 Low.
- **Response types:** Avoid · Mitigate · Transfer · Accept.
- **Status:** Open · Monitoring · Occurred (became an issue) · Closed.

## 1. Register

| ID | Risk (cause → event → effect) | Category | P | I | Score | Response (type: actions) | Owner | Trigger / early warning | Status (30.11.2026) |
|---|---|---|---|---|---|---|---|---|---|
| **R1** | Confidential contracts are stored or leak → loss of user trust, personal-data problems | Security / legal | 2 | 4 | 🟠 8 | **Mitigate:** file deleted right after analysis (TC-16: 5 of 5); text-only processing; scanned PDFs sent to Gemini only for OCR, never written to disk; HttpOnly cookies; privacy notice before upload (IMP-1). **Planned:** paid Gemini tier, which does not use data for training, before real client documents | Altynbek M. | Any file found on the server; Gemini free-tier terms | Monitoring |
| **R2** | AI misses a risky clause or explains it wrongly, and users over-trust it → wrong decisions, complaints | Product quality | 3 | 4 | 🔴 12 | **Mitigate:** recall test on 34 reference clauses (76 %, target 80 %, S4-04); a reason shown for every flag; "not legal advice" disclaimer, made stronger in I-06; temperature 0 + fixed seed for repeatable results (IMP-2). **Accept:** the final decision stays with the user | Kopbergen A. | Recall below 80 %; Low level never used (TC-15) | Open |
| R3 | AI provider unavailable, overloaded or a model retired → analysis fails for every user | Technical / vendor | 3 | 4 | 🔴 12 | **Mitigate:** configurable model (`GEMINI_MODEL`); ordered fallback chain that skips retired models; part of the time budget kept for fallbacks; every failed attempt logged (S4-06) | Makhambet Y. | 5xx/404 in logs; analysis time > 30 s | **Occurred** 30.11 → INC-01, fixed by config + S4-06 |
| R4 | AI provider quota or price changes (free tier caps; AI cost doubles) → errors at peak times or payback moves past Month 12 | Financial / vendor | 3 | 3 | 🔴 9 | **Mitigate:** quota errors shown as "limit reached, retry after" (TD-4); per-IP rate limits; monthly plan quotas (S4-05); a cheaper "lite" model as default (about 4 KZT per analysis on the paid tier vs 40 KZT in the forecast) | Kopbergen A. | 429 errors; Google pricing page | Monitoring |
| R5 | Only one account or one laptop can run, test or merge → work blocked, demos fail | Process / technical | 3 | 3 | 🔴 9 | **Mitigate:** all 5 members are collaborators (A-4); `.env.example` + "Run locally" guide + shared dev key in a vault (A-3); public deployment on Render (S4-02) | Makhambet Y. / Altynbek M. | "404" on the repo; "works only on my machine" | **Occurred** in Sprint 2 (E-04, E-05) → Closed in Sprint 3 |
| R6 | Code merged without a real review → defects and no evidence of quality control | Process / quality | 3 | 3 | 🔴 9 | **Avoid:** branch protection on `main` since 30.11 (1 approval from a non-author, stale approvals dismissed, applies to admins); PR description template with test results | Manarbekuly A. | PR merged with "Review required" | **Occurred** (PRs #1, #2, #4 merged without review) → mitigated 30.11 |
| R7 | Hidden or unplanned work (course documents, live tests) → overloaded members, missed deadlines | Resource | 3 | 2 | 🟠 6 | **Mitigate:** every task is a ClickUp card with an estimate, including REP cards for course work (A-1); hours in the daily stand-up; utilisation limit of 90 % | Manarbekuly A. | Utilisation > 90 %; work not on the board | Occurred in Sprint 2 (PO at 106 %) → Monitoring |
| R8 | Scope creep (change requests, Variant C features) → core quality or the deadline suffers | Scope | 3 | 3 | 🔴 9 | **Mitigate:** CR process with an impact table and a same-day decision (CR-01); MoSCoW; trimmed Variant C (mock checkout instead of real payments); code freeze 03.12 | Kopbergen A. | New feature requests after 03.12 | Monitoring |
| R9 | Demo fails at the defense (Render cold start, Gemini outage, network) → lower score for criterion 5 | Schedule / technical | 3 | 4 | 🔴 12 | **Mitigate:** backup demo video (2–3 min) + screenshots; open the site 2 minutes before to wake it; demo accounts re-created on start; local run as fallback. **Accept:** free hosting limits | Dinmukhamed Z. | Health check slow; Gemini errors on the day | Open |
| R10 | Server overload or abuse (huge uploads, quadratic compare inputs, sign-in floods) → the app freezes for everyone | Security / technical | 2 | 3 | 🟠 6 | **Mitigate:** 10 MB upload limit; body limits (16 KB for auth); analysis queue; rate limits; bounded regexes and work budgets in compare (worst case 45 s → about 2.5 s); a cap on parallel password hashing | Altynbek M. | Slow `/api/health`; 503 "busy" | Closed for found cases (security reviews S4-01, S4-05) |
| R11 | Scanned or badly formatted documents give wrong text → missed clauses | Product quality | 3 | 2 | 🟠 6 | **Mitigate:** OCR through Gemini (S4-03), with a notice to "check quotes against the original"; layout-aware PDF extraction (TD-3); compare ignores print headers and page numbers (S4-07) | Makhambet Y. | User reports wrong quotes | Monitoring |
| R12 | Data loss on free hosting (ephemeral disk) → accounts and usage counters reset | Technical | 4 | 1 | 🟢 4 | **Accept** for the exam (demo accounts re-created on start). **Planned:** a persistent database before launch | Makhambet Y. | Redeploy or restart | Accepted (documented) |
| R13 | Slower customer growth than forecast → payback after Month 12 (−589,457 KZT at −20 % customers) | Business | 2 | 3 | 🟠 6 | **Mitigate:** Free plan; partnerships with accountants and business associations; monthly KPI review; cut marketing and pay if growth is below plan for 2 months (SIS 6–7) | Kopbergen A. | Paying customers below plan 2 months in a row | Open (after launch) |
| R14 | Competition from general AI chatbots and foreign legal-tech → pressure on price | Business | 3 | 2 | 🟠 6 | **Mitigate:** local focus (RU/KK, KZT prices), privacy, clear risk levels, a reason for every flag, partner lawyers | Kopbergen A. | Similar local product appears | Open (after launch) |
| R15 | Limited team time (students, exam period) → delays | Resource | 3 | 2 | 🟠 6 | **Mitigate:** realistic sprint capacity (13.2 h per member per sprint, SIS 12); RACI back-ups; AI coding assistant for drafts with human review; the transparent ClickUp board | Manarbekuly A. | Cards overdue > 1 day | Monitoring |
| R16 | Legal liability if users treat results as legal advice | Legal | 2 | 3 | 🟠 6 | **Transfer / Mitigate:** "not legal advice" disclaimer on every result page and in the PDF; Terms of Use reviewed by a legal consultant (budget 200,000 KZT, SIS 6–7); for High risk, the tool recommends a professional review | Altynbek M. | User complaint | Open |

## 2. Risk matrix (current scores)

| P \ I | 1 minor | 2 moderate | 3 serious | 4 critical |
|---|---|---|---|---|
| **4 almost certain** | R12 | | | |
| **3 likely** | | R7, R11, R14, R15 | R4, R5, R6, R8 | R2, R3, R9 |
| **2 possible** | | | R10, R13, R16 | R1 |
| **1 rare** | | | | |

## 3. Risks that occurred (link to the Issue Log)

| Risk | What happened | Date | Issue / evidence | Response taken | Result |
|---|---|---|---|---|---|
| R3 | Default Gemini model timed out; the fallback picked a retired model; every live analysis returned 502 | 30.11.2026 | INC-01, `docs/incidents/INC-01-…md` | Model switched by configuration; S4-06 fallback chain and logging | Live analysis about 4 s; fallback verified with the real API |
| R5 | Product Owner got 404 on the private repo; live tests failed because the key was only on one laptop | 09.11–10.11 | E-04, E-05 (SIS 13) | A-3 environment, A-4 collaborators | 5 of 5 members have access and can run the app |
| R6 | PRs #1 and #2 merged by their author; #4 merged 53 s after creation with no review | 30.11 | GitHub PR history | Revert + re-submit (#3, #4); branch protection on `main` | Merging without approval is now blocked by GitHub |
| R7 | 22.5 h of course work off the board; PO at 106 % | Sprint 2 | SIS 12, E-09 | A-1 time estimates + REP cards | Highest utilisation 106 % → 88 % |
| R2 (partly) | Recall 76 % < 80 %; Low level never used | Sprints 1–4 | TC-08, TC-15, I-03, I-05 | S4-04 prompt calibration + reference set v2 | ✅ Reduced: recall 100 % and Low used on the held-out set (06.12) |

## 4. Review routine

- The Scrum Master reviews the register at every Sprint Planning and Retrospective.
- Any risk whose trigger fires gets an Issue Log entry the same day.
- Owners update the status in ClickUp ☐ (custom field "Risk ID").
