# 9. Project Performance and Retrospective Report: ClauseCheck

> Portfolio document 9 (Criterion 9: Project Monitoring & Retrospective). Sources: SIS 8–9 (Sprint 1 daily report and burndown), SIS 12 (Sprint 2 board snapshots of 09.11 and 10.11), SIS 13 (retrospective of Sprint 2, improvement actions), ClickUp, GitHub, Sprint 4 work log.
> Charts: `charts/burndown-s1.png`, `charts/burndown-s2.png`, `charts/burnup-s4.png`, `charts/velocity.png`.

## 9.1 Sprint performance overview

| Sprint | Dates | Planned | Done | Velocity | Main issue |
|---|---|---|---|---|---|
| 1 | 19.10–30.10 | 16 tasks · 52 h · 13 SP | 15 tasks · 49 h · 11 SP (94 %) | 11 SP | Critical prompt task 2.2 finished one day late, which delayed 8 dependent tasks |
| 2 | 02.11–13.11 | 12 tasks · 44 h · 11 SP (incl. CR-01) | 12 of 12 on 10.11 (3 days early) | 11 SP | Idle days; 22.5 h of course work off the board; PO at 106 % |
| 3 | 16.11–27.11 | 17 cards · 55 h | 17 of 17; 50 h actual by 24.11 (partial) | ≈ 13 SP | Estimate error down to 9 % (from 28 %) |
| 4 | 30.11–04.12 | 25 cards (10 development / operations, 15 review / test / deliverables) | 19 of 27 cards complete on 06.12 (2 cards added on 06.12); development / operations 9 of 11, the other 2 in review (PR #9, #10) | 9 development cards | Live incident INC-01; reviews found real bugs; AI free-tier limit |

## 9.2 Daily Performance Report

### Sprint 1 (complete, from SIS 8–9)

| Day | Date | Completed | Remaining | Problems | Plan check |
|---|---|---|---|---|---|
| 1 | Mon 19.10 | — (planning) | 52 h / 16 | Board and repository set up | On plan |
| 2 | Tue 20.10 | 2.1 (Manarbekuly) | 49 h / 15 | — | On plan |
| 3 | Wed 21.10 | 1.1 (Makhambet), 4.1 (Manarbekuly) | 44 h / 13 | Review of 1.4: upload page breaks on mobile | On plan |
| 4 | Thu 22.10 | 3.2 (Dinmukhamed) | 41 h / 12 | 1.2 failed review: tables and two-column PDFs | 6 h late |
| 5 | Fri 23.10 | 1.2 (Kopbergen), 1.4 (Dinmukhamed) | 35 h / 10 | 1.3 deletion test moved to Monday | 3 h late |
| 6 | Mon 26.10 | 1.3 (Altynbek) | 32 h / 9 | 2.2 invalid JSON on long contracts | 5 h late |
| 7 | Tue 27.10 | 2.2 (Kopbergen) | 27 h / 8 | 2.3 and 3.1 waited for the JSON schema | 7 h late |
| 8 | Wed 28.10 | 2.3 (Makhambet), 3.1 (Kopbergen) | 20 h / 6 | API rate limit → retry with back-off | 11 h late |
| 9 | Thu 29.10 | 2.4 (Altynbek), 3.3 (Dinmukhamed), 4.2 (Makhambet) | 9 h / 3 | 4.3 can only start now | 9 h late |
| 10 | Fri 30.10 | 2.5, 3.4 (Manarbekuly) | 3 h / 1 | 4.3 not finished → Sprint 2 | 3 h late |

### Sprint 2 (reconstructed: board snapshots 09.11 and 10.11 + ClickUp close dates)

| Date | State | Remaining (estimate h) | Note |
|---|---|---|---|
| Mon 02.11 | Planning: 11 SP / 32 h; process rules: same-day reviews, AI tasks first | 32 h | E-01 |
| 03.11–06.11 | Improvements in progress; colour badges (4.3) finished | ☐ from Telegram stand-ups | No card closed on the board |
| Mon 09.11 | CR-01 approved → Sprint 2 rebuilt to 12 tasks / 44 h. C1–C5 done on the same day with AI-drafted code; IMP-1 done | 44 h → 12 h | Snapshot 09.11: 5 done, 2 in progress, 5 to do |
| Tue 10.11 | IMP-2, IMP-3, TD-1, TD-2, prompt tuning, C6 merge (4 h instead of 1 h) done; live tests TC-02/TC-05 fail (no API key) | 0 h | All 12 done; 3 working days left unused |
| 11.11–13.11 | Course work: CR document, offer, contract, report, slides (22.5 h, not on the board) | — | SIS 10–11 defense 13.11 |

### Sprint 3

There is no daily record. Cards were entered on 17.11, and actual hours were measured once on 24.11 (50 h of 55 h, SIS 13 Part 5). **Lesson:** daily tracking must be done during the sprint, which we did in Sprint 4.

### Sprint 4 (live)

| Day | Date | Completed | In progress | Problems | Plan check |
|---|---|---|---|---|---|
| 1 | Mon 30.11 | S4-01 compare merge + hardening, S4-03 OCR, S4-05 accounts + plans (PR #5 approved), first Render deploy, branch protection, INC-01 workaround | S4-06 fallback, S4-07 compare redesign | INC-01: live analysis 502; PRs #1/#2/#4 merged without review → revert + re-submit + protection; reviews found DoS-level slowness (45 s → 2.5 s) | Ahead on code, behind on review process |
| 2 | Tue 01.12 | 17 live test cases passed; Render config fixed (model, DEMO_CHECKOUT); reference set v2 + recall script; PRs #6/#7 updated; Sprint 4 board created live | S4-04 recall, S4-08 visual refresh, Portfolio | Gemini free tier limit (20 requests/day) blocked the recall baseline | Behind on S4-04 |
| 3 | Wed 02.12 | ☐ | ☐ | ☐ | ☐ |
| 4 | Thu 03.12 (code freeze) | ☐ | ☐ | ☐ | ☐ |
| 5 | Fri 04.12 | ☐ | ☐ | ☐ | ☐ |

## 9.3 Burndown / burnup analysis

- **Sprint 1 burndown** (`charts/burndown-s1.png`): actual work stayed above the ideal line from Day 1 and was furthest behind on Days 6–7 (+11 h). The cause was the critical path through prompt task 2.2. 94 % was done; one 3 h task was carried over. **Action:** AI tasks first, same-day review, and a schema with mock JSON on Day 1 (A-5).
- **Sprint 2 burndown** (`charts/burndown-s2.png`, reconstructed): flat for five days, then a cliff (44 → 12 → 0 h on 09–10.11). The comparison was built in one day with AI-drafted code and finished three days early, but no further item was pulled in. **Action:** a pull rule (A-2) and estimates split into draft, review and test.
- **Sprint 4 burnup** (`charts/burnup-s4.png`): cards complete per day against the 25-card scope; updated daily ☐.
- **Velocity** (`charts/velocity.png`): 11 SP → 11 SP → about 13 SP. Estimate error 28 % (Sprint 2) → 9 % (Sprint 3).

## 9.4 Event Timeline

| ID | Date | Event | Type | Effect |
|---|---|---|---|---|
| E-01 | 02.11 | Sprint 2 planned at 11 SP; same-day reviews, AI tasks first | Decision | Process rules from the Sprint 1 retro |
| E-02 | 09.11 | CR-01 Version comparison approved; US6/US7 moved | Requirement change | Backlog 21 → 37 SP |
| E-03 | 09.11 | C1–C5 done in one day (AI-drafted code) | Achievement | About 12 h instead of 31 h |
| E-04 | 09.11 | PO account got 404 on the private repo | Access problem | All merges through one person |
| E-05 | 10.11 | Live tests failed: API key only on one laptop | Technical problem | 2 of 17 test cases failed |
| E-06 | 10.11 | 29/29 automated tests pass | Achievement | Regression net |
| E-07 | 10.11 | Board done 3 days early, nothing pulled in | Missed opportunity | About 12 h unused |
| E-08 | 10.11 | C6 merge 4 h instead of 1 h | Delay | Integration underestimated |
| E-09 | 13.11 | Sprint 2 end; 22.5 h of course work off the board; PO 106 % | Workload problem | Hidden load |
| E-10 | 17.11 | Retrospective; actions A-1…A-5 | Process | Estimates, Planning Poker, reproducible environment, access, schema first |
| E-11 | 27.11 | Sprint 3 ends: summary, PDF report, limits, Docker / Render config | Milestone | MVP complete |
| E-12 | 30.11 | Final exam plan: Variant C; Sprint 4 starts | Decision | +13 SP |
| E-13 | 30.11 | Review of the CR-01 merge finds a 45 s comparison and missing limits | Quality | Fixed before merge (worst case about 2.5 s) |
| E-14 | 30.11 | PRs #1/#2 merged without review → revert (#3), re-submit (#4); #4 merged in 53 s | Process failure | Branch protection turned on |
| E-15 | 30.11 | First Render deploy; INC-01: every live analysis fails | Incident | Model switched by configuration the same day; S4-06 |
| E-16 | 30.11 | PR #5 approved and merged by a teammate | Process success | First reviewed merge |
| E-17 | 30.11 | User test of compare: print headers shown as changes | User feedback | S4-07 redesign |
| E-18 | 01.12 | 17 live test cases pass, including the INC-01 case | Achievement | Production verified |
| E-19 | 01.12 | Gemini free-tier limit reached (20 requests/day per model) | Resource limit | Recall baseline delayed; paid tier decision card |
| E-20 | 01.12 | ClickUp history check: cards entered after the work; Sprint 4 board run live | Process | Honest evidence; corrections card |
| E-21 | 01.12 | Owner requests a visual refresh | Requirement change | S4-08 |
| E-22 | 06.12 | PRs #7 and #8 approved and merged; a Linux-only timing bug found before release (PR #9); held-out recall 100 % (PR #10) | Achievement | Final features merged; quality target met |

Emotional seismograph for Sprint 2: SIS 13 Part 2 (team average from +3.8 at E-03 down to −3.0 at E-05). ☐ Optional: rate E-12…E-21 at the Sprint 4 retro.

## 9.5 Retrospective: lessons learned

**Sprint 2 retro (SIS 13), actions and results:**

| Action | Result |
|---|---|
| A-1 Estimates on every card | 0 of 12 → estimates on SIS 13 cards; time spent still 0 h (not logged) |
| A-2 Planning Poker + pull rule | Estimate error 28 % → 9 %; idle days 3 → 0 |
| A-3 Reproducible environment | Members able to run the app: 1 → 5 of 5 |
| A-4 Repository access + protected main | Access 1 → 5 of 5 (17.11); **protection only turned on 30.11** |
| A-5 Schema first for AI tasks | Waiting days 1 → 0 |

**Sprint 4 lessons (draft for the team retro):**

| # | What happened | Lesson | What we do differently |
|---|---|---|---|
| 1 | The board was filled in after the work | A board updated afterwards is not evidence and does not help to steer the sprint | Update cards during the sprint; link PRs; log time daily |
| 2 | Merges without real review (#1, #2, #4) | A team rule without a technical guard is not followed under deadline pressure | Branch protection with an approval requirement |
| 3 | Reviews found serious bugs in every card (DoS-level slowness, hidden deadline changes, auth body limits) | AI-drafted code needs a real review and tests for edge cases and performance | Review checklist: performance, security, privacy, edge cases |
| 4 | A green health check while analysis failed (INC-01) | "Deployed" is not "working" | Smoke test of one real analysis after every deploy |
| 5 | First workaround (an old model) chosen from memory failed | Check facts against the real system | Test a workaround before applying it |
| 6 | Dashboard variables did not sync from `render.yaml` | Configuration drift | Compare the Environment tab with `render.yaml` after every change |
| 7 | Free AI tier: 20 requests/day | Free tiers are fine for building, not for testing and demos | Paid tier before user tests; ration usage on the defense day |
| 8 | All tests passed on Windows, but one failed on Linux (clock bug, found 06.12 before merging #7/#8) | The test machine must behave like production | Run the tests on Linux (CI) before every merge |
| 9 | The first "held-out" recall used contracts that had been seen during tuning | A result is only as honest as its test set | New contracts written after the prompt was frozen, run once: 100 % (06.12) |

## 9.6 What we would improve in the next development cycle

1. **Process:**
   - keep the board live;
   - a daily stand-up with remaining hours;
   - a burndown generated from the board, not reconstructed;
   - time tracking (a paid ClickUp plan or a shared sheet).
2. **Quality:**
   - continuous integration: tests run automatically on every PR;
   - a performance test in CI;
   - the recall evaluation run on every prompt or model change.
3. **Product:**
   - paid AI tier;
   - persistent database;
   - real payments;
   - email verification;
   - server-side PDF;
   - legal review of the clause library.
4. **Planning:**
   - estimate review and testing time explicitly for AI-assisted work;
   - keep 20 % buffer for review findings (in Sprint 4 they were about 40 % of development time).
