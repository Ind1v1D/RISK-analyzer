# Final presentation: content spec (20 slides, 10 minutes, 5 presenters × about 2 min)

Assets:
- charts: `docs/portfolio/charts/*.png` (light) and `*_dark.png`;
- screenshots: `docs/portfolio/screenshots/*.png`.

Rule: **one message per slide**. The title states the message; little text, visuals carry the evidence. Detailed tables stay in the Portfolio. Speaker notes contain what to say (≈ 60–80 words per slide).

Presenters:
- Kopbergen A.: slides 1–5
- Manarbekuly A.: slides 6–10
- Makhambet Y.: slides 11–13
- Altynbek M.: slides 14–16
- Dinmukhamed Z.: slides 17–20

---

### 1. Title (dark) · Kopbergen
- **ClauseCheck**: AI contract risk review
- IT Project Management · Final Exam · Team [№] ☐
- Makhambet Y. · Kopbergen A. (Product Owner) · Dinmukhamed Z. · Altynbek M. · Manarbekuly A. (Scrum Master)
- clausecheck-d6d5.onrender.com · github.com/Ind1v1D/RISK-analyzer
- Visual: screenshot `02-landing-dark.png` on the right half, in a rounded frame.
- Notes: "We are Team [№]. ClauseCheck checks a contract before you sign it. Over four sprints we planned, built, tested and deployed it; today we show the product and how we managed the project."

### 2. Project overview · Kopbergen
- Title: "Paste a contract, see which clauses can hurt you and why"
- 3 icon rows:
  - **Find** risky clauses (quoted + highlighted);
  - **Explain** in plain words (EN / RU / KK);
  - **Rank** Low / Medium / High.
- Small line: + summary, PDF report, version comparison, OCR.
- Visual: `03-results-business-light.png`.
- Notes: the main purpose; a first-pass review, not a lawyer.

### 3. Problem statement · Kopbergen
- Title: "People sign contracts they cannot fully evaluate"
- Big stat callouts:
  - "15,000–30,000 KZT": one lawyer review (assumption, SIS 6–7);
  - "Days": waiting for a lawyer.
- The risky clauses people miss (chips): unlimited liability · automatic renewal · hidden fees · one-sided termination · 90-day payment · non-compete.
- Notes: why it matters; the cost of a missed clause is much higher than the cost of checking.

### 4. Target audience & value proposition · Kopbergen
- Title: "Three user groups, one promise: understand before you sign"
- Three columns (no card borders, icon + header + 2 lines):
  - Small businesses → Business plan, version comparison;
  - Freelancers → Basic plan, protect payment and IP;
  - Students → Free plan, one contract a month.
- Value line: minutes instead of days · local languages · file deleted after analysis · costs less than one consultation.
- Notes: user needs from tests.

### 5. Business case · Kopbergen
- Title: "Profitable from Month 6, payback in Month 11"
- Visual: chart `profit-forecast.png` (large).
- Side stats: revenue Y1 13.09M KZT · net after investment +1.39M KZT · break-even ≈ 193 paying users · measured AI cost ≈ 4 KZT (assumed 40).
- Notes: freemium 0 / 2,990 / 9,990 KZT; sensitivity (−20 % customers → −0.59M); the AI cost lower than assumed improves the case by about 2.1M KZT.

### 6. Product vision & objectives · Manarbekuly
- Title: "Vision: nobody should sign a contract without understanding its risks"
- Objectives table (compact, 5 rows: target → status):
  - recall ≥ 80 % → 76 %, re-measuring (S4-04);
  - explanations clear ≥ 80 % → usability test;
  - < 60 s per analysis → ≈ 4 s ✓;
  - no file kept → ✓;
  - 3 languages → ✓.
- Notes: the vision format; measurable objectives; be honest about recall.

### 7. Requirements & user stories · Manarbekuly
- Title: "12 user stories with testable acceptance criteria"
- Left: list US1–US8 short names with MoSCoW tags.
- Right: one example story box: US2 "As a small-business owner, I want risky clauses found automatically…", with 4 acceptance criteria and ✓/✗ marks (recall ✗ open).
- Notes: AC are linked to test cases (TC-xx).

### 8. Product backlog & prioritisation · Manarbekuly
- Title: "MoSCoW kept the core first; CR-01 grew the backlog from 21 to 37 SP"
- Visual: a horizontal stacked bar or blocks: Must (US1–5, US8, US11, recall) · Should (US6, US9, US10, TD-3/4, S4-08) · Could (US7, US12) · Won't (payments, email verification…).
- Small note: Change request CR-01 on 09.11, decided the same day with an impact table.
- Notes: MoSCoW method; AI tasks first; Planning Poker from Sprint 3.

### 9. Product roadmap · Manarbekuly
- Title: "Six stages from idea to launch"
- Visual: a horizontal timeline with 6 milestones:
  - Idea & plan (SIS 1–7);
  - S1 MVP core 19–30.10;
  - S2 improvements + CR-01 02–13.11;
  - S3 complete MVP 16–27.11;
  - S4 release 30.11–04.12;
  - Launch 2027.
- Notes: what each stage delivered; the defense on 20.12 (moved from 09.12).

### 10. Sprint planning · Manarbekuly
- Title: "Sprint goals met; estimates improved from 28 % to 9 % error"
- Left: 4 sprint goals (one line each).
- Right: chart `velocity.png`.
- Notes: 1 SP = 4 h; capacity 66 h per sprint (5 × 13.2 h); Planning Poker with draft / review / test split.

### 11. Project management tools · Makhambet
- Title: "ClickUp for tasks, GitHub for code review"
- Visual: ClickUp board screenshot ☐ (team adds `clickup-sprint4.png`; leave a clearly marked image placeholder frame with caption "ClickUp Sprint 4 board (screenshot)") + small GitHub PR list facts.
- Callout box (honest note): "Sprints 1–3: work done on time, cards entered after each sprint → lesson. Sprint 4: board updated live (25 cards)."
- Second callout: "Branch protection since 30.11: every merge needs a teammate's approval."
- Notes: assignment by role, priorities, due dates; the corrections card.

### 12. Product development · Makhambet
- Title: "What we built: analysis, comparison, plans, OCR, three languages"
- Visual: 2×2 screenshot grid:
  - `04-results-highlight-light.png`;
  - `08-compare-result-light.png`;
  - `07-pricing-light.png`;
  - `06-results-free-ru-light.png`.
- Caption per image (1 line each).
- Notes: traceability, story → feature → test; tech stack React + FastAPI + Gemini on Render; 392 + 42 automated tests.

### 13. Product demonstration · Makhambet
- Title: "Live demo (backup video ready)"
- Visual: the demo flow as 5 numbered steps with icons: analyse → see flags & highlight → switch language → compare versions → plans & upgrade.
- Footer: link + "backup video: [link] ☐".
- Notes: follow the demo script (Portfolio doc 5 §5.6); warm-up done before the slot.

### 14. Testing & quality assurance · Altynbek
- Title: "32 test cases; testing found real defects that we fixed"
- Left: big stats:
  - 17 passed on the live site (01.12);
  - 392 backend + 42 frontend automated tests;
  - 2 open (recall, Low level).
- Right: "Found → fixed" mini table (4 rows):
  - unstable levels → temperature 0;
  - quote cut → show full clause;
  - 45 s comparison → 2.5 s;
  - live outage (INC-01) → model fallback.
- Visual: chart `tests-growth.png` (small) or icons.
- Notes: test plan levels; real-API verification.

### 15. Risk & issue management · Altynbek
- Title: "We registered 16 risks; one happened, and we were ready"
- Left: chart `risk-matrix.png`.
- Right: an INC-01 mini timeline: 30.11 every analysis failed → diagnosed (model timeout + retired fallback) → same-day config fix → permanent fix S4-06 (real API: 502 → 4 s).
- Small line: 22 issues logged (14 closed) · 18 technical-debt items (3 repaid, 8 accepted).
- Notes: risk vs issue; tech debt process.

### 16. Resource & financial management · Altynbek
- Title: "0 KZT cash spent; time was the real resource"
- Left: chart `workload-s2.png`.
- Right stats: about 156 team hours in S1–S3 · budget 1.2M KZT (not spent before launch) · free tiers (Gemini, Render, ClickUp, GitHub) · the AI cost per analysis 4 vs 40 KZT.
- Notes: the PO was at 106 % in Sprint 2 → REP cards; feasibility.

### 17. Project performance · Dinmukhamed
- Title: "Burndown: behind on the critical path in Sprint 1, idle days in Sprint 2"
- Visual: two charts side by side: `burndown-s1.png`, `burndown-s2.png`; small `burnup-s4.png` if space allows (else only mention).
- Notes: Daily Performance Report; Sprint 2 reconstructed; Sprint 4 tracked live.

### 18. Sprint retrospective · Dinmukhamed
- Title: "What we learned and changed"
- Visual: a mini event timeline strip (E-02 CR-01, E-03 one-day build, E-05 key on one laptop, E-14 unreviewed merges, E-15 INC-01).
- Then 4 lesson → action rows:
  - plan all work → REP cards;
  - AI code needs review → branch protection + review checklist;
  - "deployed ≠ working" → smoke test;
  - board after the fact → live board.
- Notes: SIS 13 actions A-1…A-5 results; Sprint 4 lessons.

### 19. Final results & future development · Dinmukhamed
- Title: "MVP delivered; next: paid AI tier, payments, persistent data"
- Left "Achieved" (✓ icons):
  - all Must/Should stories;
  - live product;
  - 3 languages;
  - plans;
  - OCR;
  - comparison.
- Middle "Limitations": recall not yet ≥ 80 %; no Low level yet; free-tier limits; data reset on restart.
- Right "Next": roadmap stage 5.
- Notes: honest limitations.

### 20. Team contributions & references (dark) · Dinmukhamed
- Title: "Team contributions and references"
- A table of 5 rows: member · role · main contributions (one line) · share % ☐.
- References:
  - SIS 1–13 reports;
  - ClickUp, GitHub, Render;
  - Google Gemini API docs.
- **AI tools:**
  - Claude (Anthropic): code drafting, code review, document drafting;
  - Gemini: inside the product;
  - ☐ other tools.
  - "We reviewed and can explain all content."
- Notes: thank you; questions.
