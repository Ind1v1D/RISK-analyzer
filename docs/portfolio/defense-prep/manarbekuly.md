# Manarbekuly A.: Scrum Master, research lead

**Your slides:** 6–10 (vision & objectives, user stories, backlog & prioritisation, roadmap, sprint planning). About 2 min.

## Your contribution (say this)
- Sprint 1: the reference list of 10 risky-clause types (2.1), the risk rubric (4.1), the recall test (2.5: 76 %), the readability test with 3 non-lawyers (3.4).
- Sprint 2: prompt tuning + recall re-run, comparison tests and testing report (C5), live tests, report assembly.
- Sprint 3: summary tests, regression run TC-02–17, SIS 12 report and time log.
- SIS 13: seismograph rating form, time estimates on cards (A-1), before/after evidence, measuring results.
- Sprint 4: ☐ confirm reference set v2, Telegram stand-up evidence.

## Likely questions and model answers
1. **What is your product vision?**
   "Nobody should sign a contract without understanding its risks." Objectives O1–O8 have targets: recall ≥ 80 %, 80 % of explanations clear, < 60 s per analysis, no file kept, 3 languages.
2. **How did you estimate?**
   Sprint 1–2: expert hours, 1 SP = 4 h. From Sprint 3: Planning Poker, with AI-assisted tasks split into draft / review / test. Error 28 % → 9 %.
3. **What does your burndown show?** (Sprint 1)
   We were behind the ideal from Day 1, worst on Days 6–7 (+11 h), because the critical prompt task finished a day late and 8 tasks depended on it. We finished 94 %; one 3 h task was carried over.
4. **Why was the Sprint 2 board done 3 days early?**
   The comparison was built in one day with AI-drafted code (12 h instead of 31 h). We had no pull rule, so the capacity was unused. Fix: the pull rule (A-2), and estimating review and test time separately.
5. **Is your ClickUp board real?**
   Assignments, priorities and due dates are real. The work was done on time, coordinated in daily Telegram stand-ups and GitHub, but we entered the cards after each sprint. That was our mistake. Since Sprint 4 the board is updated live (25 cards), and we documented it in the retro.
6. **How do you measure recall now?**
   The Sprint 1 set was not available, so we built reference set v2: 5 contracts in EN/RU/KK with 40 marked risky clauses and 25 fair ones, fixed before testing. We tune on 3 contracts and report on 2 unseen ones. The script computes it automatically.
