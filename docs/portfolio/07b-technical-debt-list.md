# Technical Debt List: ClauseCheck

> Portfolio document 7 (Criterion 7, "Technical Debt List and how it was managed"). **DRAFT for team review.**
> TD-1 to TD-4 come from SIS 10–11. TD-5 and later were found in the Sprint 4 code reviews (GitHub PRs #4–#10) and in incident INC-01.

**How we manage technical debt**
1. Each item is logged with where it came from, what happens if it is not repaid, an effort estimate and a priority.
2. High items are planned into the next sprint as ClickUp cards (e.g. TD-3 and TD-4 → Sprint 3).
3. From Sprint 4 on, every PR gets a code review, and **non-blocking review findings become TD items** instead of being forgotten. Blocking findings are fixed before merge.
4. Accepted debt is documented in the README "Limitations and roadmap" section, so users and the instructor can see it.

**Status values:** ✅ Repaid · 🔧 In progress · 📌 Planned · ⚖️ Accepted (deliberate, documented).

## 1. Debt from Sprints 1–3

| ID | Technical debt | Origin | Consequence if not repaid | Effort | Priority | Status / how it was managed |
|---|---|---|---|---|---|---|
| TD-1 | Invalid AI output handled by retries instead of schema validation | Sprint 1, task 2.2 | Slow, expensive runs; errors reach the results page | 3 h | High | ✅ **Repaid (Sprint 2):** Gemini is called with a `response_schema`, and the output is validated with Pydantic before use |
| TD-2 | Recall measured by hand; no automated regression check | Sprint 1, task 2.5 | Prompt changes can lower quality unnoticed | 3 h | High | ✅ **Repaid (S4-04, PR #10):** `backend/scripts/recall_eval.py` with baseline, tuning, post-calibration and held-out reports in `docs/eval/` |
| TD-3 | Clause splitting uses special cases for tables and two-column PDFs | Sprint 1, task 1.2 | New PDF layouts break detection | 8 h | Medium | ✅ **Repaid (Sprint 3):** layout-aware PDF extraction, plus a test set ☐ confirm |
| TD-4 | Rate limits handled only by retry; no queue or per-user limit | Sprint 1, Day 8 | Requests fail at peak load | 8 h | Medium | ✅ **Repaid (Sprint 3):** analysis queue, per-IP rate limits, `Retry-After`; per-plan quotas added in S4-05 |

## 2. Debt found in Sprint 4 (code reviews and INC-01)

| ID | Technical debt | Origin | Consequence if not repaid | Effort | Priority | Status |
|---|---|---|---|---|---|---|
| TD-5 | Compare: the similarity work budget means some modified clauses in mid-size unnumbered contracts show as "removed + added" (9 of 12 found in the test) | S4-01 review (PR #4) | Less precise comparison for long unnumbered contracts | 4 h | Low | ⚖️ Accepted: a deliberate trade-off for server safety (worst case 45 s → about 2.5 s). Fix idea: check neighbouring clauses first |
| TD-6 | Compare: the similarity check for numbered pairs has no budget (worst case 3.9 s) | S4-01 review | Slower requests on unusual inputs | 2 h | Low | 📌 Planned |
| TD-7 | Compare: amounts longer than 17 characters (e.g. "1,000,000,000,000 USD") may be cut off | S4-01 review | Rare wrong key-term chip | 1 h | Low | ⚖️ Accepted |
| TD-8 | OCR: scans whose text layer has only a watermark (e.g. "Scanned by CamScanner") skip OCR | S4-03 review (PR #4) | Such scans are analysed as almost-empty text | 2 h | Medium | 📌 Planned: a characters-per-page threshold |
| TD-9 | OCR: two scanned files in compare are OCR'd one after the other; a failure on the second wastes the first call | S4-03 review | Slower compare, extra AI cost | 3 h | Low | ⚖️ Accepted |
| TD-10 | `/api/health` does not check Gemini; the site looks healthy while analysis fails | INC-01 | Outages are only noticed by users | 3 h | Medium | 📌 Planned: a "deep" health check (rate-limited, cached) |
| TD-11 | Model fallback: a request may wait about 5 s on another request's model discovery; the last fallback gets only half of the remaining time | S4-06 review (PR #6) | Slightly slower failures during outages | 2 h | Low | ⚖️ Accepted (absorbed by the 10 s gap to the 150 s browser timeout) |
| TD-12 | Plans: Free and Basic analyses still ask Gemini for a summary that is then dropped | S4-05 review (PR #5) | Extra AI tokens per analysis | 3 h | Low | 📌 Planned: summary-less prompt for those plans |
| TD-13 | Plans: the PDF report lock is UI-only (the PDF is built in the browser) | S4-05 | A determined user can print the flags (never the summary) | 8 h | Low | ⚖️ Accepted: server-side PDF after the exam |
| TD-14 | Accounts: no email verification or password reset; old sessions stay valid after a new sign-in; no "sign out everywhere" | S4-05 review | Account security below production level | 8 h | Medium | 📌 Before real launch |
| TD-15 | Accounts: compare OCR is not counted in the plan quota; IPv6 guests are not grouped by /64; the bundled example is not cached | S4-05 review | Quotas can be bypassed or extra AI cost | 4 h | Low | ⚖️ Accepted for the demo |
| TD-16 | Hosting: Render free disk is ephemeral, so accounts and usage reset on redeploy or restart | S4-05 | Users lose accounts in production | 4 h | Medium | ⚖️ Accepted for the exam (demo accounts re-created); persistent DB before launch |
| TD-17 | Accounts do not work when frontend and API are hosted on different origins | S4-05 review | Limits deployment options | 3 h | Low | ⚖️ Accepted (single-origin deploy) |
| TD-18 | Compare: a page cross-reference inside a wrapped, unnumbered line can count as formatting noise | S4-07 review (PR #7) | Rare missed change | 2 h | Low | ⚖️ Accepted (documented in the README) ☐ confirm after the S4-07 fix |
| TD-19 | A rejected Gemini API key was retried like a temporary error; the user saw a generic failure | S4-04 recall run | Wasted time and quota; unclear error | 1 h | Medium | ✅ Repaid (S4-04, PR #10): clear 503 "API key rejected", no retries (also for 400 API_KEY_INVALID) |

## 3. Summary

| | Count |
|---|---|
| Total items | 19 |
| ✅ Repaid | 5 (TD-1, TD-3, TD-4; TD-2 and TD-19 in PR #10) |
| 🔧 In progress | 0 |
| 📌 Planned | 6 |
| ⚖️ Accepted and documented | 8 |

**Lesson:** debt that is written down gets repaid. TD-1, TD-3 and TD-4 were all planned into the next sprint as cards. Debt nobody wrote down, like the missing Gemini health check, only showed up as an incident (INC-01).
