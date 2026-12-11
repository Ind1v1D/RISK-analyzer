# Product Vision, Objectives and Roadmap: ClauseCheck

> Portfolio document 3 (Criterion 3: Product Planning & Roadmap). **DRAFT for team review.** All facts come from SIS 6–7, SIS 8–9, SIS 10–11, SIS 12, SIS 13 and the Sprint 4 work in the repository. Items marked ☐ must be confirmed or filled in by the team.

## 1. Product Vision

**For** freelancers, students and small-business owners in Kazakhstan
**who** sign service, rental, supply or employment contracts without legal help,
**ClauseCheck** is a web assistant
**that** finds risky, unclear or one-sided clauses in a contract within minutes, explains each one in plain language (English, Russian, Kazakh) and marks it Low / Medium / High,
**unlike** paying a lawyer 15,000–30,000 KZT for every first review or pasting the contract into a general AI chatbot,
**our product** shows the reason for every flag, highlights it in the original text, deletes the file after the analysis, and costs less per month than one lawyer consultation.

**Vision statement (one line):** *Nobody should sign a contract without understanding its risks.*

## 2. Project Objectives

| # | Objective | Measure | Target | Status (30.11.2026) |
|---|---|---|---|---|
| O1 | Find the risky clauses users would otherwise miss | Recall on the reference set of 5 contracts / 34 marked clauses | ≥ 80 % (SIS 5 success criterion) | 76 % (26 of 34, Sprint 1) → **100 % (28 of 28) on the held-out set, 06.12** (S4-04, PR #10) |
| O2 | Explain risks so that non-lawyers understand them | Explanations rated "easy to understand" by non-lawyer testers; ≤ 3 sentences each | ≥ 80 % | Readability check with 3 testers in Sprint 1 (task 3.4) ☐ result; usability test in Sprint 4 ☐ |
| O3 | Consistent, ordered risk levels | Same risk levels in repeated runs (IMP-2); High listed first; all three levels used | 100 % repeatable; Low used | Repeatable since IMP-2 (3 of 3 live runs). Low is still never assigned (TC-15, I-05) |
| O4 | Fast first-pass review | Time for a 15–20-page contract | < 60 s (US2 AC4) | About 70 s for 15 pages (Sprint 1); about 4 s for the sample on `gemini-3.5-flash-lite` (S4-06) |
| O5 | Keep contracts private | Uploaded file kept after analysis | 0 files kept | 5 of 5 deleted (TC-16); scanned PDFs only sent to Gemini for OCR, not stored |
| O6 | Reach local users | UI and AI explanations in EN, RU and KK | 3 languages | Done (Sprint 2) |
| O7 | Prove the business model in the product | Free / Basic / Business plans with monthly quotas, as in the business case | 1 / 10 / 40 analyses per month | Built in S4-05 (PR #5) ☐ merged |
| O8 | Financial feasibility | Monthly break-even and payback (SIS 6–7 forecast) | Profit from Month 6; payback in Month 11 | Forecast; not launched commercially |

## 3. Feature Prioritisation (MoSCoW → delivery)

Method: **MoSCoW** for the product backlog (SIS 6–7). Inside a sprint, the "AI tasks first" rule (SIS 8–9 lesson) and, from Sprint 3 on, Planning Poker estimates (SIS 13 action A-2).

| Priority | Feature | User story / change | Delivered in | Why this priority |
|---|---|---|---|---|
| Must | Contract upload (PDF / DOCX / TXT, ≤ 10 MB) + privacy notice | US1 | Sprint 1 | Entry point; answers top risk R1 (data leak) |
| Must | Risky-clause detection | US2 | Sprint 1 | Core value and biggest technical uncertainty (R2) |
| Must | Plain-language explanations | US3 | Sprint 1 | Non-lawyers are the main users |
| Must | Risk level Low / Medium / High | US4 | Sprint 1–2 (badges finished in Sprint 2) | Lets users deal with the worst problems first |
| Must | Highlight clauses in the contract text | US5 | Sprint 2 | Users must find the clause in their document |
| Should | Contract summary (parties, price, deadlines) | US6 | Sprint 3 | Understand the whole contract in a minute; Business-plan feature since S4-05 |
| Could | Download PDF report | US7 | Sprint 3 | Share with a lawyer or partner; Business-plan feature since S4-05 |
| Change | Contract version comparison | CR-01 (8 SP) | Sprint 2 (built), Sprint 4 (merged, redesigned: S4-01, S4-07) | Client request approved 09.11; users negotiate several drafts |
| Should | EN / RU / KK interface and explanations | Product improvement | Sprint 2 | Local market (O6) |
| Could | OCR for scanned PDFs | S4-03 | Sprint 4 | Many local contracts are scans; previously "no text found" |
| Could | Accounts, plans and quotas (mock checkout) | S4-05 | Sprint 4 | Shows the freemium business model working (O7) |
| Must (reliability) | Reliable AI model fallback | S4-06 / INC-01 | Sprint 4 | Live site failed when the default model was overloaded |
| Won't (this semester) | Real payments, email verification, server-side PDF, mobile app | — | Future (stage 5) | Out of scope for the exam timeline; documented as tech debt |

## 4. Product Roadmap

```
 Oct 2026              Nov 2026                                   Dec 2026            2027 →
 ├─ Stage 0 ─┤├─ Stage 1 ─┤├── Stage 2 ──┤├── Stage 3 ──┤├─ Stage 4 ─┤ │  ├── Stage 5 ─────────────┤
  Idea & plan   Sprint 1      Sprint 2       Sprint 3       Sprint 4    │   After the exam
  SIS 1–7       MVP core      Improve + CR   Complete MVP   Release     │   Launch & grow
                19.10–30.10   02.11–13.11    16.11–27.11    30.11–04.12 │
                                                                        └ Defense 20.12
```

| Stage | Dates | Goal | Key deliverables | Milestone / evidence |
|---|---|---|---|---|
| **0. Idea & planning** | Sep – mid-Oct 2026 | Decide what to build and why | Stakeholders + RACI (SIS 1), feature list (SIS 2), ClickUp workspace (SIS 3), roles & working agreement (SIS 4), charter, risks, success criteria (SIS 5), business case, profit forecast, user stories, sprint plan (SIS 6–7) | Business case approved; Sprint 1 backlog of 16 tasks / 52 h |
| **1. MVP core (Sprint 1)** | 19.10 – 30.10 | "Upload a contract and get risky clauses with explanations and a risk level" | US1–US4: upload, extraction, Gemini analysis with JSON schema, explanation prompt, results page, auto-deletion | 15 of 16 tasks done; recall 76 % (target 70 % met for the sprint) |
| **2. Improvement & change (Sprint 2)** | 02.11 – 13.11 | Fix test findings; handle the client's change request | IMP-1 privacy note, IMP-2 stable results, IMP-3 full clause; US5 highlighting; EN/RU/KK + themes; CR-01 comparison (8 SP) built in one day; 29/29 automated tests | CR-01 approved 09.11; SIS 10–11 defense 13.11 |
| **3. Complete MVP (Sprint 3)** | 16.11 – 27.11 | Finish the Should/Could stories; fix the process (SIS 13 actions A-1…A-5) | US6 summary, US7 PDF report, layout-aware PDF extraction (TD-3), Gemini quota handling (TD-4), request limits, Docker + Render config, 172 tests | All 5 retro actions done; estimate error 28 % → 9 % |
| **4. Release (Sprint 4)** | 30.11 – 04.12 (code freeze 03.12) | Public, reliable demo with the full feature set | S4-01 compare merged + hardened, S4-02 Render deploy, S4-03 OCR, S4-04 recall ≥ 80 % + Low level ☐, S4-05 accounts & plans, S4-06 model fallback (INC-01), S4-07 compare results redesign; branch protection on `main` | Public URL ☐; PRs #1–#7; final exam submission by 18.12; defense 20.12 (moved from 09.12) |
| **5. Launch & grow (after the exam)** | 2027 | Turn the MVP into a paying product | Paid Gemini tier (data not used for training, R1), real payments (local provider), email verification and password reset, server-side PDF, persistent database, legal review of the clause library, partnerships with accountants / business associations | Business case: profit from Month 6, payback Month 11 |

## 5. Sprint Goals (all sprints)

| Sprint | Dates | Sprint Goal | Result |
|---|---|---|---|
| 1 | 19.10 – 30.10 | A user uploads a contract and within one minute receives risky clauses, each with a plain-language explanation and a Low / Medium / High level; files are deleted after analysis | Met except colour badges (4.3 → Sprint 2) |
| 2 | 02.11 – 13.11 | Fix the issues found in testing (privacy note, stable results, full clause) and deliver CR-01 version comparison | Met; board done 3 days early (idle days → SIS 13 action A-2) |
| 3 | 16.11 – 27.11 | Deliver contract summary and PDF report, make the app runnable on every member's laptop, and apply the five retrospective actions | Met; 33 of 33 cards estimated; 5 of 5 members can run the app |
| 4 | 30.11 – 04.12 | Release a public, reliable version with OCR, version comparison, plans and a recall of at least 80 % | Met: public site, OCR, version comparison, plans and model fallback merged; recall 100 % on the held-out set (PR #10 and timing fix PR #9 in review on 06.12) |

## 6. Estimation approach

| Sprint | Method | Unit | Planned | Actual | Error |
|---|---|---|---|---|---|
| 1 | Expert estimate per task | hours (1 SP = 4 h) | 52 h (13 SP) | ☐ | ☐ |
| 2 | Expert estimate | hours | 44 h (board) | 31.5 h + 22.5 h off-board course work | 28 % |
| 3 | Planning Poker; AI tasks split into draft / review / test | hours | 55 h | 50 h (partial, measured 24.11) | 9 % |
| 4 | Planning Poker | hours | ☐ | ☐ | ☐ |

**Source for the Sprint 4 backlog:** ClickUp list "Sprint 4" (https://app.clickup.com/1100360000008500/v/l/li/1100360000239879), plus GitHub PRs #1–#10.
