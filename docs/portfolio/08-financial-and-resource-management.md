# 8. Financial and Resource Management Report: ClauseCheck

> Portfolio document 8 (Criterion 8). Sources: SIS 6–7 (budget, profit forecast, `SIS 6-7 Profit Forecast.xlsx`), SIS 12 (resource inventory, workload), Sprint 4 measurements.
> **Correction:** SIS 12 listed the start-up budget as 1,000,000 KZT; the SIS 6–7 business case and forecast say **1,200,000 KZT**. This report uses 1,200,000 KZT ☐ team to confirm.

## 8.1 Project budget (planned, SIS 6–7)

| Start-up item (Month 0) | KZT |
|---|---|
| MVP development and testing (3 months, part-time team) | 500,000 |
| Legal review: clause library, disclaimer, Terms of Use, Privacy Policy | 200,000 |
| UI/UX design and usability tests | 60,000 |
| Cloud setup, domain, SSL, security check | 120,000 |
| Business registration and payment gateway | 50,000 |
| Launch marketing | 220,000 |
| Reserve | 50,000 |
| **Total** | **1,200,000** |

| Monthly operating cost (after launch) | KZT / month |
|---|---|
| Team part-time pay (5 × 70,000) | 350,000 |
| Marketing | 150,000 |
| Hosting, storage, monitoring | 40,000 |
| Legal consultant (part-time) | 50,000 |
| Tools (ClickUp, Figma, GitHub, domain, email) | 20,000 |
| **Fixed total** | **610,000** |
| AI (per analysis) · payment fee · tax | 40 KZT · 2.5 % · 4 % of revenue |

## 8.2 Profit forecast and financial feasibility

| | Base case (12 months) |
|---|---|
| Revenue | 13,088,750 KZT |
| Total costs (Months 1–12) | 10,495,573 KZT |
| Operating profit | 2,593,177 KZT |
| First profitable month | Month 6 (break-even ≈ 193 paying customers) |
| Payback | Month 11 |
| Net result after the 1.2M investment | +1,393,177 KZT |
| Maximum funding need | 2,655,991 KZT (end of Month 5) |

**Sensitivity:**
- −20 % customers → −589,457 KZT (payback after Month 12).
- AI cost × 2 → −931,623 KZT.
- +20 % customers → +3,375,816 KZT.

**Feasibility verdict:** feasible in the base case. Growth is the main risk; AI cost is a much smaller risk than assumed (section 8.4).

## 8.3 Spending analysis (what the project actually spent this semester)

| Resource | Planned for the MVP period | Actually used | Actual cost | Comment |
|---|---|---|---|---|
| AI API (Gemini) | 40 KZT × analyses (forecast) | Free tier: about 100 requests in Sprint 2 (SIS 12), dozens in Sprint 4 | **0 KZT** | Free tier limit: 20 requests per day per model. It ran out during testing on 01.12. Paid ≈ 3.8 KZT per analysis |
| Hosting | 40,000 KZT / month | Render free plan since 30.11 | **0 KZT** | Sleeps when idle; data wiped on restart (TD-16) |
| ClickUp | Core $9/user (22,950 KZT / month for 5) | Free Forever | **0 KZT** | Limits: no time tracking without trial; 1-day activity history |
| GitHub | Team $4/user (10,200 KZT / month) | Free (public repository, branch protection) | **0 KZT** | |
| AI coding assistant | — | Personal accounts | **0 KZT** (project) | Listed on the References slide |
| Start-up budget (1.2M) | Before launch | **Not spent**: no launch yet | 0 KZT | Needed at launch |
| **Total cash spent** | | | **0 KZT** | The MVP was built only with free tiers and team time |

**Team time as the main resource** (valued at 5,000 KZT per hour, the SIS 10–11 rate assumption):

| Sprint | Capacity (5 × 13.2 h) | Planned | Actual | Value of actual time |
|---|---|---|---|---|
| 1 (19.10–30.10) | 66 h | 52 h | ☐ about 52 h (49 h of board tasks done + carry-over) | ≈ 260,000 KZT |
| 2 (02.11–13.11) | 66 h | 44 h | 54 h (31.5 h board + 22.5 h course work off the board) | 270,000 KZT |
| 3 (16.11–27.11) | 66 h | 55 h | 50 h (measured to 24.11, partial) | ≈ 250,000 KZT |
| 4 (30.11–04.12) | ☐ | ☐ (Sprint 4 board estimates) | ☐ | ☐ |
| **Sprints 1–3** | 198 h | 151 h | ≈ 156 h | ≈ 780,000 KZT (vs 500,000 KZT budgeted for "MVP development") |

**Analysis:** cash spending was zero because every tool has a usable free tier. The real cost is team time, about 156 h in Sprints 1–3, which is about 1.6× the 500,000 KZT development line once valued at market rate. The free tiers created three operational risks for the demo:
- the AI request limit;
- the hosting sleep and data reset;
- ClickUp without time tracking.

## 8.4 Updated unit economics

| Item | SIS 6–7 assumption | Measured | Source |
|---|---|---|---|
| AI cost per analysis | 40 KZT | ≈ 3.8 KZT (8,000 input + 2,000 output tokens on Flash-Lite paid prices) | SIS 12 |
| Analysis time | < 60 s | ≈ 4 s (sample contract, live 01.12) | Test plan TC-05 |
| Free-plan cost per user | 1 analysis × 40 KZT | ≈ 4 KZT | — |

**Recalculated with the forecast's own inputs.** Analyses in year 1 = Free 1 + Basic 8 + Business 30 per user per month = **58,120 analyses**. The model reproduces the forecast's Month-1 cost of 644,106 KZT.

| | AI at 40 KZT (forecast) | AI at 4 KZT (measured) |
|---|---|---|
| AI cost, year 1 | 2,324,800 KZT | 232,480 KZT |
| Operating profit, year 1 | 2,593,177 KZT | **≈ 4,685,497 KZT** (+2,092,320) |
| Net result after the investment | +1,393,177 KZT | **≈ +3,485,497 KZT** |

So the "AI cost doubles" scenario (−931,623 KZT) is far less likely than the forecast assumed. Update the xlsx assumption "AI cost per analysis" to 4 KZT ☐ to keep the file consistent.

## 8.5 Resource allocation and workload

**Inventory (SIS 12):**
- 5 people × 13.2 h per sprint. This is 10 h/week × 2 weeks, minus 2.4 h of Scrum events, times a 0.75 focus factor.
- Technical: Gemini API, React/Vite, FastAPI, GitHub, ClickUp, Render, Telegram.

**Workload per sprint (hours):**

| Member | S1 plan | S2 plan → actual | S2 utilisation | S3 plan | S3 utilisation (plan) |
|---|---|---|---|---|---|
| Makhambet Y. | 10 | 9 → 8.5 | 64 % | 11 | 83 % |
| Kopbergen A. | 11 | 9 → **14** | **106 %** | 10 | 76 % |
| Dinmukhamed Z. | 10 | 9 → 9 | 68 % | 10 | 76 % |
| Altynbek M. | 10 | 9 → 12 | 91 % | 12 | 91 % |
| Manarbekuly A. | 11 | 8 → 10.5 | 80 % | 12 | 91 % |
| **Team** | 52 | 44 → 54 | 82 % | 55 | 83 % |

**Findings and actions:**
1. Sprint 2 load was uneven (64 %–106 %), because 22.5 h of course work was not on the board, most of it on the PO. → REP cards and time estimates on every card (action A-1). Sprint 3 plan: 76–91 % for everyone.
2. AI-assisted coding made estimates wrong (comparison: 31 h estimated vs about 12 h actual). → Estimate draft + review + test separately; Planning Poker (action A-2). Estimate error 28 % → 9 %.
3. In Sprint 4 most code was written by Makhambet Y. with an AI coding assistant, while the others focused on review, testing and the exam documents (see the Sprint 4 board). ☐ Sprint 4 hours per member, to be filled at the Sprint 4 review.

## 8.6 Before launch: money needed

| Item | Cost |
|---|---|
| Paid AI tier at about 4 KZT per analysis | About 2,000 KZT / month at 500 analyses |
| Paid hosting + persistent database | About 40,000 KZT / month (forecast line) |
| Payment provider integration | Within the 50,000 KZT start-up line |
| Legal review of the clause library | 200,000 KZT (start-up line) |
