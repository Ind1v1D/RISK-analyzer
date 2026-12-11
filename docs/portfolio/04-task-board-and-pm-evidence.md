# 4. Task Board and Project Management Evidence: ClauseCheck

> Portfolio document 4 (Criterion 4: Project Management & Task Board).

## 4.1 Tools

| Tool | Used for | Link (view access ☐ check before submission) |
|---|---|---|
| **ClickUp** (Free Forever) | Sprint backlogs, task assignment, priorities, due dates, statuses | Workspace "Team Space": https://app.clickup.com/1100360000008500/v/l/li/1100360000239879 (Sprint 4) |
| **GitHub** | Code, pull requests, code review, branch protection, history | https://github.com/Ind1v1D/RISK-analyzer |
| **Telegram** | Daily written stand-ups, quick decisions | Screenshots ☐ (card "REP Telegram stand-up screenshots") |
| **Render** | Deployment, logs | https://clausecheck-d6d5.onrender.com |
| Google Forms / Sheets | Seismograph ratings (SIS 13), profit forecast (SIS 6–7) | — |

**Board workflow** (SIS 6–7 working agreement): BACKLOG → TO DO → IN PROGRESS → TESTING → DONE. One task in progress per member. TESTING only after review. DONE only when the Definition of Done is met. Our ClickUp space statuses are *to do / in progress / complete*; "in review" is marked with a tag.

## 4.2 Lists on the board (one list per sprint)

| List | Sprint / assignment | Dates | Cards | Content |
|---|---|---|---|---|
| SIS 8-9 | Sprint 1 | 19.10 – 30.10 | 16 (15 complete, 1 carried over) | US1–US4 tasks 1.1–4.3 |
| SIS 10-11 | Sprint 2 | 02.11 – 13.11 | 12 | IMP-1…3, TD-1, TD-2, prompt tuning, CR-01 C1–C6 |
| SIS12 | Sprint 3 | 16.11 – 27.11 | 17 | US6, US7, TD-3, TD-4, I-05, I-06, DEP, REG, REP |
| SIS 13 | Retrospective + improvement actions | 17.11 – 24.11 | 16 | R1–R7 report tasks, A-1…A-5 actions |
| **Sprint 4** | **Final sprint, kept live** | **30.11 – 04.12** | **25** | S4-01…S4-08, INC-01, reviews, tests, deliverables, submission, rehearsal |

## 4.3 How tasks are assigned

Each card has one owner, chosen by role (SIS 4 roles, SIS 6–7 RACI). Shared team tasks (ratings, rehearsals) have all 5 members.

| Member (ClickUp name) | Role | Typical cards |
|---|---|---|
| Makhambet Y. ("Yerdaulet") | Requirements & backend | Upload endpoint, analysis service, risk output, JSON schema (TD-1), compare verdict, PDF export, layout-aware extraction, retro report, Sprint 4 development |
| Kopbergen A. ("Ashirali-Dulat Kopbergen") | AI lead, Product Owner | Extraction + clause split, detection prompt + schema, explanations, IMP-2, compare core, summary prompt, Low calibration, quota handling, Planning Poker, schema-first rule |
| Dinmukhamed Z. ("Dinmukhamed Zhiger") | UI/UX, presentation | Upload page, results page, explanations style, IMP-1, comparison page, summary UI, PDF button, disclaimer, slides, seismograph chart |
| Altynbek M. ("Altynbek Maksat") | Risk & security, QA | Encrypted temporary storage, end-to-end pipeline, risk badges, IMP-3, recall script, compare API, merge C6, PDF test set, request queue, deploy, reproducible environment |
| Manarbekuly A. ("Azizbek") | Research, Scrum Master | Risky-clause reference list, recall test, readability check, risk rubric, prompt tuning, compare tests, regression run, time tracking (A-1), retro form and measurements |

**Cards per member, Sprints 1–3 + SIS 13** (not counting 2 shared cards): Makhambet 13 · Kopbergen 11 · Dinmukhamed 11 · Altynbek 11 · Manarbekuly 13.

## 4.4 Statuses, deadlines and priorities

- Every card has a **priority** (urgent / high / normal) and a **due date** (Sprint 1: 21.10–29.10; Sprint 2: 09.11–12.11; Sprint 3: 24.11–26.11).
- Sprint 1 ended with 15 of 16 complete; "Colour-coded risk badges" stayed *in progress* and was carried over to Sprint 2. The board shows the carry-over honestly.
- Sprint 4 shows the live state: 6 complete (S4-01, S4-02, S4-03, S4-05, branch protection, INC-01), 4 in progress (S4-04, S4-06, S4-07, S4-08), 15 to do (reviews, tests, deliverables, submission).
- Screenshots: ☐ board view of each list; ☐ one card's detail with assignee, priority and due date; ☐ the Sprint 4 list at submission time.

## 4.5 Evidence of actual project management activity, and an honest note

**What happened:** in Sprints 1–3 the team planned and coordinated the work in daily written stand-ups in Telegram and on GitHub, and did the work on schedule. **The ClickUp cards were entered after each sprint, shortly before each SIS submission.** ClickUp's activity history therefore shows the cards being created or closed in bulk (for example, the Sprint 1 cards were closed on 03.11 within one minute, and the Sprint 3 cards were created on 17.11).

**Evidence of the work at the time it happened:**
| Evidence | Where |
|---|---|
| Daily written stand-ups with dates | Telegram screenshots ☐ |
| Commits and pull requests with timestamps | GitHub history: Sprint 2 commits 04.11–10.11, Sprint 3 commit 17.11, Sprint 4 PRs #1–#7 on 30.11–01.12 |
| Dated SIS reports and defenses | SIS 8–9 (Sprint 1), SIS 10–11 (13.11), SIS 12, SIS 13 |
| Change Request CR-01 with a same-day decision | SIS 10–11, 09.11 |

**Corrections made in Sprint 4:**
- Five Sprint 1–3 cards say "complete" where the repository shows a different date or result: TD-2 recall script, I-05 Low calibration, paid Gemini key, deploy to a public URL, A-4 branch protection. Each owner adds a comment with what was actually done and when, or reopens the card (card "FIX …", due 02.12).

**Lesson applied:** the **Sprint 4 list is kept up to date during the sprint**. Cards were created at sprint start (30.11–01.12), statuses change as work happens, and every code card links its pull request. Estimates are entered only for work that has not started; no time is entered after the fact.

## 4.6 Code workflow on GitHub

| Rule | Since | Evidence |
|---|---|---|
| Every change through a branch and a pull request | Sprint 4 | PRs #1–#10 |
| 1 approval from a non-author before merge; stale approvals dismissed; applies to admins | **30.11.2026** (branch protection) | Settings → Branches screenshot ☐ |
| Tests run before every PR (backend pytest, frontend vitest, translation check, build) | Sprint 2 (29 tests) → Sprint 4 (455 + 42 on 06.12) | PR descriptions |

**What went wrong and how it was fixed:**
- PRs #1 and #2 were merged by their author without review, and PR #4 was merged 53 s after it was opened.
- We reverted (#3), re-submitted (#4) and turned on branch protection.
- PR #5 is the first PR approved by a teammate (Dulatzz) before merge. Since 30.11 GitHub blocks any merge without an approval.
- PRs #6 and #7 were approved by a teammate before merge (01.12 and 06.12). PR #8 was stacked on #7: it was merged into the S4-07 branch and reached `main` together with the approved #7 (06.12). PRs #9 (timing fix) and #10 (S4-04) wait for approval.
