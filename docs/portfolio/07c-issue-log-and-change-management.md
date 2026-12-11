# Issue Log and Change Management: ClauseCheck

> Portfolio document 7 (Criterion 7), together with the Risk Register (`07-risk-register.md`) and the Technical Debt List (`07b-technical-debt-list.md`).
> **Priority:** Quality impact (1–5) + Development impact (1–5) = score. 7+ High, 5–6 Medium, ≤ 4 Low (method from SIS 10–11).

## 1. Issue Log

| ID | Date found | Type | Problem | Found by | Score | Priority | Owner | Resolution | Status |
|---|---|---|---|---|---|---|---|---|---|
| S1-a | 22.10 | Bug | Tables and two-column PDFs broke clause splitting (task 1.2) | Code review | 4+3 = 7 | High | Kopbergen A. | Fixed in Sprint 1; layout-aware extraction TD-3 in Sprint 3 | ✅ Closed |
| S1-b | 26.10 | Bug | Invalid JSON from the model on long contracts (2.2) | Testing | 4+4 = 8 | High | Kopbergen A. | JSON schema in the request + validation (TD-1) | ✅ Closed |
| S1-c | 28.10 | Problem | API rate limit during tests | Testing | 3+3 = 6 | Medium | Makhambet Y. | Retry with back-off; later queue + limits (TD-4) | ✅ Closed |
| S1-d | 21.10 | Bug | Upload page broke on mobile (1.4) | Review | 3+2 = 5 | Medium | Dinmukhamed Z. | Fixed in Sprint 1 | ✅ Closed |
| I-01 | 10.11 | Bug | Privacy notice and disclaimer not visible before upload (TC-01) | Testing | 5+2 = 7 | High | Dinmukhamed Z. | IMP-1 | ✅ Closed (live 01.12) |
| I-02 | 10.11 | Bug | Risk levels change between two runs (TC-07) | Testing | 4+3 = 7 | High | Kopbergen A. | IMP-2: temperature 0, fixed seed | ✅ Closed (live 01.12) |
| I-03 | 30.10 | Weakness | Recall 76 % < 80 % target (TC-08) | Recall test | 5+3 = 8 | High | Kopbergen A., Manarbekuly A. | Prompt tuning (Sprint 2); reference set v2 + automated evaluation (S4-04): held-out recall 100 %, 06.12 | ✅ Fixed in PR #10 (closes on merge) |
| I-04 | 10.11 | Usability | Clause quote cut in the card (TC-11) | Testing | 3+2 = 5 | Medium | Altynbek M. | IMP-3 "Show full clause" | ✅ Closed |
| I-05 | 10.11 | Weakness | Low level never assigned (TC-15) | Testing | 3+3 = 6 | Medium | Kopbergen A. | Calibration attempted in Sprint 3; still 0 Low on the live site 01.12 → S4-04: Low found for 8 of 8 Low items on the held-out set, 06.12 | ✅ Fixed in PR #10 (closes on merge) |
| I-06 | 10.11 | Usability | Result disclaimer is small grey text (over-trust, R2) | Testing | 3+1 = 4 | Low | Dinmukhamed Z. | Stronger disclaimer (Sprint 3) | ✅ Closed |
| S2-a | 09.11 | Access | Product Owner got 404 on the private repository (E-04) | Team | 3+4 = 7 | High | Makhambet Y. | All members added as collaborators (A-4, 17.11) | ✅ Closed |
| S2-b | 10.11 | Environment | Live tests failed: API key only on one laptop (E-05) | Testing | 4+4 = 8 | High | Altynbek M. | `.env.example`, setup guide, shared key in a vault (A-3) | ✅ Closed |
| S2-c | 13.11 | Process | 22.5 h of course work not on the board; PO at 106 % (E-09) | Resource report | 3+4 = 7 | High | Manarbekuly A. | REP cards + estimates (A-1) | ✅ Closed |
| S4-a | 30.11 | Process | PRs #1, #2, #4 merged without a real review | Self-check | 3+4 = 7 | High | Makhambet Y. | Revert (#3) + re-submit (#4); branch protection on `main` | ✅ Closed |
| S4-b | 30.11 | Bug (performance) | Version comparison took 45 s on 25k characters; server event loop blocked (DoS risk) | Code review | 4+5 = 9 | High | Makhambet Y. | Work budgets, analysis queue, bounded regexes → worst case about 2.5 s | ✅ Closed |
| S4-c | 30.11 | Bug (security) | No body-size limit on `/api/compare` and the auth endpoints | Security review | 3+5 = 8 | High | Makhambet Y. | 2 MB / 16 KB limits | ✅ Closed |
| **INC-01** | 30.11 | **Incident** | Every live analysis failed (502): default model timed out, fallback picked a retired model, error lost | Live smoke test | 5+5 = 10 | High | Makhambet Y. | Same day: model switched by configuration (about 4 s). Permanent fix: S4-06 (PR #6). Report: `docs/incidents/INC-01…` | ✅ Workaround · 🔧 fix in review |
| S4-d | 30.11 | User feedback | Compare result hard to understand; print headers reported as changes | User test | 4+2 = 6 | Medium | Makhambet Y. | S4-07 redesign (PR #7) | ✅ Closed (merged 06.12) |
| S4-e | 01.12 | Bug | Compare paired renumbered clauses wrongly; changed deadlines hidden as "formatting" | Browser test + review | 4+3 = 7 | High | Makhambet Y. | Pair by heading; dates and obligation words never noise (PR #7) | ✅ Closed (merged 06.12) |
| S4-f | 01.12 | Config | Plan change disabled on the live site (`DEMO_CHECKOUT` not synced from `render.yaml`) | Live test TC-28 | 3+2 = 5 | Medium | Makhambet Y. | Variable set on Render | ✅ Closed |
| S4-g | 01.12 | Resource limit | Gemini free tier: 20 requests per day per model; quota ran out | Recall baseline run | 4+4 = 8 | High | Kopbergen A. | Fallback models (PR #6); paid-tier decision card; usage rationing | 🔧 Open |
| S4-h | 01.12 | Process | ClickUp cards for Sprints 1–3 entered after the work; 5 cards contradict the repository | Evidence check | 3+3 = 6 | Medium | All | Honest note in the Portfolio; corrections card; Sprint 4 board kept live | 🔧 In progress |
| S4-i | 06.12 | Bug (reliability) | A model slot of exactly 10 s was skipped on Linux (fine-grained clock), so a model with time left could be skipped; hidden on Windows | Test run before merging #7/#8 | 3+3 = 6 | Medium | Makhambet Y. | CLOCK_SLACK_SECONDS + a Linux-like clock test (PR #9) | 🔧 In review |

**Summary:** 23 issues logged (06.12); 16 closed, 7 open or in review. All High issues found in Sprint 4 were caught **before merge** by review or testing, except INC-01, which was caught by the first live smoke test.

## 2. How unexpected situations were handled (examples for the defense)

1. **INC-01 (live outage).**
   - Detect: user-visible error.
   - Contain: switch the model by configuration.
   - Diagnose: direct API calls to every candidate model.
   - Fix: fallback chain + logging, with tests and real-API verification.
   - Document: incident report and lessons learned.
2. **Unreviewed merges.** We did not hide them: revert, re-submit for review, and add a technical guard (branch protection) so it cannot happen again.
3. **Lost reference set (Sprint 1).** We built reference set v2 with the answers fixed before testing and a tuning / held-out split, so the new recall number is honest and not compared with the old one.

## 3. Change management

| Change | Requested by / date | Process followed | Impact analysis | Decision |
|---|---|---|---|---|
| **CR-01 Version comparison** | Potential client (Demo Trade LLP, fictional), 09.11 | Change Request document (scope in/out, priority, estimate) → impact table → PO decision | +8 SP (32 h, 160,000 KZT at 5,000 KZT/h); AI cost ×2 per comparison; workload 48 % → 67 %; US6/US7 moved one sprint | Approved 09.11 |
| Final-exam scope (Variant C) | Team, 30.11 | Options A/B/C compared against the deadline | +13 SP; real payments cut (risk) → mock checkout | Approved, trimmed |
| Summary + PDF only for Business | Review finding, 30.11 | The pricing cards and the app disagreed → two options presented → owner decided | App matches the business case; UI lock only for the PDF (TD-13) | Approved |
| Compare redesign (S4-07) | User feedback, 30.11 | New card; must not weaken the earlier performance limits | 1 day; 3 review rounds | Done, merged 06.12 |
| Visual refresh (S4-08) | Owner, 01.12 | Appearance and copy only; no behaviour change | Built on PR #7 | Done, merged 06.12 |

**Rule we use:** a change is accepted only with a written impact on scope, time, cost and workload, and is decided by the PO on the day it arrives (keep-rule I-07 from SIS 13).
