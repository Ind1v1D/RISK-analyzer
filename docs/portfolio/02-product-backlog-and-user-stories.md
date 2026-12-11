# 2. Product Backlog, User Stories and Acceptance Criteria: ClauseCheck

> Portfolio document 2 (Criterion 2: Requirements & Product Backlog). US1–US7 come from SIS 6–7, US8 (CR-01) from SIS 10–11, US9–US12 from Sprint 4. Story points (SP): 1 SP = 4 h (SIS 6–7).
> **Prioritisation method: MoSCoW** for the backlog (Must / Should / Could / Won't). Inside a sprint, items were ordered by dependency ("AI tasks first", SIS 8–9) and, from Sprint 3, estimated with Planning Poker.

## 2.1 User Stories with Acceptance Criteria

### US1: Contract upload · Must · 3 SP · Done (Sprint 1, IMP-1 in Sprint 2)
*As a freelancer, I want to upload my contract as a PDF or DOCX file, so that the system can analyse it without me copying the text by hand.*
1. The user can upload a PDF, DOCX or TXT file of up to 10 MB, or paste text.
2. Other formats and bigger files are rejected with a clear message. ✅ TC-03, TC-04 (live 01.12)
3. Text is extracted correctly from at least 9 of 10 sample contracts.
4. A privacy notice and the "not legal advice" note are visible before upload; the file is deleted after the analysis. ✅ TC-01, TC-16
5. *(Sprint 4)* A scanned PDF (no text layer, ≤ 20 pages) is read with OCR and marked as such. ☐ TC-20

### US2: Risky clause detection · Must · 5 SP · Done (Sprint 1), recall 100 % on the held-out set (S4-04, PR #10)
*As a small-business owner, I want the system to find risky, unclear or unfavourable clauses automatically, so that I do not miss dangerous terms before signing.*
1. The system checks at least 10 common risky-clause types (reference list, SIS 8–9 task 2.1).
2. Each flagged clause is shown with its original text. ✅ TC-06
3. Recall ≥ 80 % of the risky clauses marked by the team on the reference set. ✅ 100 % (28 of 28) on the held-out set c6–c7, 06.12; 76 % in Sprint 1 and 65 % at the S4-04 baseline before calibration (TC-08)
4. A contract of up to 20 pages is analysed in < 60 s. ✅ about 4 s on the live site (TC-05)
5. *(Sprint 2)* The same contract analysed twice gives the same risk levels. ✅ TC-07

### US3: Plain-language explanation · Must · 3 SP · Done (Sprint 1, IMP-3 in Sprint 2)
*As a user without legal knowledge, I want each flagged clause explained in plain language, so that I understand why it may be a problem.*
1. Every explanation has ≤ 3 sentences, without legal jargon, in the selected language (EN / RU / KK). ✅ TC-09, TC-02 (RU)
2. It says why the clause may be risky and what to check or ask.
3. At least 80 % of explanations are rated "easy to understand" by non-lawyer testers. ☐ TC-32
4. A "not legal advice" disclaimer is visible on every result page. ✅ TC-10
5. *(Sprint 2)* The full clause can be opened from its card. ✅ TC-11

### US4: Risk level · Must · 2 SP · Done (Sprints 1–2), Low calibrated in S4-04 (PR #10)
*As a small-business owner, I want every flagged clause to have a risk level (Low / Medium / High), so that I can deal with the most serious problems first.*
1. Exactly one level per clause; colour + text label; High listed first. ✅ TC-12, TC-13, TC-14
2. Levels follow the written rubric (backend `prompts.py`, rule 3).
3. At least 70 % of levels match the team's reference levels. ✅ 86 % exact and 100 % within one level; Low found for 8 of 8 Low items (held-out set, S4-04)
4. Minor issues receive Low. ❌ TC-15 (0 Low on the live site) → S4-04

### US5: Highlight clauses in the text · Must · 3 SP · Done (Sprint 2)
*As a user, I want risky clauses highlighted directly in the contract text, so that I can quickly find them in the document.*
1. Each flagged clause is highlighted in the full text in its risk colour.
2. Clicking a card scrolls to its clause, and clicking a highlight selects its card.
3. Clause text is quoted verbatim, so the highlight matches the original.

### US6: Contract summary · Should · 3 SP · Done (Sprint 3), Business plan only since Sprint 4
*As a small-business owner, I want a short summary of the main terms (parties, subject, price, deadlines, duration), so that I understand the whole contract in one minute.*
1. The summary shows contract type, parties (as written), a 2–3 sentence overview and up to 6 key terms.
2. It gives no advice and makes no risk judgement; unclear points are hedged.
3. On the Free and Basic plans, the summary is not sent by the server; a "Business plan" notice is shown instead. ✅ TC-27

### US7: Download PDF report · Could · 2 SP · Done (Sprint 3), Business plan only since Sprint 4
*As a freelancer, I want to download the analysis as a PDF report, so that I can save it and send it to my lawyer or business partner.*
1. The report contains the flags, levels, explanations, the summary (if available) and the disclaimer.
2. Free and Basic plans see a locked button that opens the plans. ✅ TC-27 / TC-28

### US8: Contract version comparison (CR-01) · Must · 8 SP · Built Sprint 2, merged Sprint 4 (S4-01), improved (S4-07)
*As a small-business owner, I want to compare two versions of a contract, so that I can see what changed and whether the new version is riskier.*
1. Each changed clause is shown as added, removed, modified or moved, with word-level changes.
2. Changed periods, amounts and percentages are listed as key terms.
3. Each change shows its effect on risk, and the report gives an overall verdict.
4. Both files are discarded after the comparison, and a "not legal advice" note is visible.
5. *(S4-07)* A plain-language conclusion comes first ("The new version is riskier for you: …").
6. *(S4-07)* Print headers, page numbers and URLs are ignored, but changed dates and deadlines are always reported. ✅ TC-22, TC-23, TC-24
7. *(S4-07)* Renumbered clauses are paired by heading; renumbering alone is not a change.

### US9: Interface in three languages · Should · 2 SP · Done (Sprint 2)
*As a user in Kazakhstan, I want the interface and the explanations in Kazakh, Russian or English, so that I understand them fully.*
1. All interface texts exist in EN / RU / KK (automated parity check). ✅
2. The AI explanations and summary are written in the selected language; quotes stay in the contract's language. ✅ TC-02

### US10: Plans and monthly quotas · Should · 5 SP · Done (S4-05)
*As the product owner, I want Free / Basic / Business plans with monthly limits, so that the business model from the business case works in the product.*
1. Free 1, Basic 10, Business 40 analyses per month; guests get Free. ✅ TC-26
2. Only successful analyses count; a failed analysis does not use the quota. ✅ TC-29
3. Over the limit → a clear message with "See plans". ✅ TC-26
4. Plan change through a demo checkout with no payment, switched off by default. ✅ TC-28

### US11: Reliable analysis when the AI provider has problems · Must · 3 SP · Done (S4-06, PR #6; timing fix PR #9 in review)
*As a user, I want my analysis to finish even when one AI model is overloaded or retired, so that the product works when I need it.*
1. If the main model fails, another model is tried within the same time limit. ✅ TC-19 (real API)
2. A request never runs longer than the browser timeout (140 s server budget < 150 s).
3. The real cause of every failed attempt is logged.

### US12: OCR for scanned contracts · Could · 3 SP · Done (S4-03)
*As a user with a scanned contract, I want it read automatically, so that I don't have to retype it.* Acceptance: see US1, criterion 5.

## 2.2 Prioritised Product Backlog (01.12.2026)

| # | ID | Item | MoSCoW | SP | Status | Sprint |
|---|---|---|---|---|---|---|
| 1 | US1 | Contract upload + privacy | Must | 3 | ✅ Done | 1 (+2) |
| 2 | US2 | Risky clause detection | Must | 5 | ✅ Done; recall 🔧 | 1 (+4) |
| 3 | US3 | Plain-language explanation | Must | 3 | ✅ Done | 1 (+2) |
| 4 | US4 | Risk level | Must | 2 | ✅ Done; Low 🔧 | 1–2 (+4) |
| 5 | US5 | Highlight clauses | Must | 3 | ✅ Done | 2 |
| 6 | US8 | Version comparison (CR-01) | Must | 8 | ✅ Merged (S4-01); 🔧 redesign in review (S4-07) | 2, 4 |
| 7 | US11 | Reliable AI fallback | Must | 3 | 🔧 In review (S4-06) | 4 |
| 8 | S4-04 | Recall ≥ 80 % + Low calibration | Must | 2 | 🔧 In progress | 4 |
| 9 | US6 | Contract summary | Should | 3 | ✅ Done | 3 |
| 10 | US9 | EN / RU / KK | Should | 2 | ✅ Done | 2 |
| 11 | US10 | Plans + quotas | Should | 5 | ✅ Done | 4 |
| 12 | TD-3 / TD-4 | Layout-aware PDF; queue + limits | Should | 4 | ✅ Done | 3 |
| 13 | S4-08 | Visual refresh | Should | 2 | 🔧 In progress | 4 |
| 14 | US7 | PDF report | Could | 2 | ✅ Done | 3 |
| 15 | US12 | OCR | Could | 3 | ✅ Done | 4 |
| 16 | — | Real payments, email verification, persistent DB, server-side PDF | Won't (this semester) | — | 📌 Roadmap stage 5 | — |

**Backlog growth:** 21 SP (SIS 6–7) → 37 SP (CR-01, SIS 10–11) → about 54 SP (Sprint 4 additions: US10, US11, US12, S4-04, S4-08).

## 2.3 How requirement changes were managed

| Change | Date | Process | Impact |
|---|---|---|---|
| CR-01 Version comparison (requested by a potential client, Demo Trade LLP, fictional) | 09.11 | Change Request document + impact table; PO decision the same day | +8 SP; US6/US7 moved to Sprint 3; Sprint 2 kept at 11 SP |
| Exam scope: Variant C (OCR, plans, usability test, recall) | 30.11 | Team decision, trimmed (mock checkout instead of real payments) | +13 SP in Sprint 4; code freeze 03.12 |
| Compare results redesign (user feedback) | 30.11 | User test → new card S4-07 | Shown before merge; built in 1 day |
| Summary + PDF gated to Business | 30.11 | Mismatch between the pricing cards and the app found in review; owner decided | App now matches the business case |
| Visual refresh (owner request) | 01.12 | New card S4-08 | Appearance and copy only; no behaviour change |
