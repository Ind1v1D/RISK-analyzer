# 1. Business Case: ClauseCheck

> Portfolio document 1 (Criterion 1: Project Concept & Business Case). Based on SIS 6–7 (business case, profit forecast `SIS 6-7 Profit Forecast.xlsx`), updated with what was actually built and measured by 01.12.2026.

## 1.1 Problem

Freelancers, students and small-business owners in Kazakhstan often sign contracts without legal help. Risky, unclear or one-sided clauses are easy to miss: unlimited liability, hidden fees, automatic renewal, one-sided termination, high penalties, long payment terms. A lawyer's first review of one contract costs an assumed 15,000–30,000 KZT and takes days, so many people sign and only find the problem later.

**Why it matters:** the cost of a missed clause (unpaid work, lost IP, a penalty, an unwanted renewal) is usually far higher than the cost of checking the contract before signing.

## 1.2 Target audience and user needs

| Segment | Typical contracts | Need | Plan |
|---|---|---|---|
| Small-business owners (main paying segment) | Supply, rental, service | Check many contracts quickly; see what changed between versions | Business |
| Freelancers and self-employed specialists | Client service agreements | Not lose payment or IP; understand clauses without a lawyer | Basic |
| Students and individuals | Rental, employment, loans | Understand a single contract; free to try | Free |
| Legal consultants (partners) | — | Receive prepared high-risk cases from users | Partnership |

User needs, confirmed in Sprint 1 user tests and the 30.11 user test:
1. Find the risky clauses.
2. Understand **why** they are risky, in plain language and in their own language (RU / KK / EN).
3. Know what to deal with first.
4. Keep the contract private.

## 1.3 Value proposition

- **Clause-by-clause review in plain language:** each risky clause is quoted, highlighted in the original text, explained in 1–3 sentences and marked Low / Medium / High.
- **Priorities:** High-risk clauses come first. A one-minute contract summary (parties, price, deadlines) is included.
- **Version comparison** (CR-01): what changed between two drafts, and whether the new draft is worse for you.
- **Local:** interface and explanations in Kazakh, Russian and English; prices in KZT.
- **Privacy:** the file is deleted after the analysis; scanned PDFs are only sent to the AI provider for text recognition.
- **Honest scope:** "not legal advice" on every result; for High-risk clauses it recommends a professional review.
- **Price:** a monthly plan costs less than one lawyer consultation (2,990 KZT vs 15,000–30,000 KZT).

## 1.4 Business model

Freemium subscription (SaaS), monthly payment by card, cancel at any time. **Implemented in the product in Sprint 4 (S4-05):** plans, monthly quotas, a summary and PDF report gated to Business, and a demo checkout (no payment is taken).

| Plan | Price / month | Contracts / month | Includes |
|---|---|---|---|
| Free | 0 KZT | 1 | Risky clauses, explanations, risk levels |
| Basic | 2,990 KZT | 10 | Full analysis with highlighting |
| Business | 9,990 KZT | 40 | + contract summary, PDF report download |

## 1.5 Business justification (12-month forecast, from SIS 6–7)

| Item | Value |
|---|---|
| Initial investment (Month 0) | 1,200,000 KZT (MVP development 500k, legal review 200k, UI/UX 60k, cloud/security 120k, registration and payments 50k, launch marketing 220k, reserve 50k) |
| Fixed costs | 610,000 KZT / month (team 350k, marketing 150k, hosting 40k, legal consultant 50k, tools 20k) |
| Variable costs | AI 40 KZT / analysis (forecast assumption), payment fee 2.5 %, tax 4 % |
| Customers Month 1 → 12 | Basic 25 → 430, Business 5 → 88, Free 300 → 3,400 |
| Revenue, Months 1–12 | **13,088,750 KZT** |
| Operating profit, Months 1–12 | **2,593,177 KZT** |
| First profitable month | **Month 6** (230 paying customers) |
| Payback (cumulative break-even) | **Month 11** (+358,271 KZT) |
| Net result after the investment, year 1 | **+1,393,177 KZT** (about 116 % return on the initial investment) |
| Maximum funding need | 2,655,991 KZT (end of Month 5) |
| Monthly break-even | about 193 paying customers |

**Scenarios:**

| Scenario | Net result, year 1 | First profitable month | Payback |
|---|---|---|---|
| Base | +1,393,177 | 6 | 11 |
| −20 % customers | −589,457 | 7 | after 12 |
| +20 % customers | +3,375,816 | 5 | 10 |
| AI cost doubles | −931,623 | 7 | after 12 |

## 1.6 What we learned since the forecast (01.12.2026)

| Assumption in SIS 6–7 | Measured in the project | Effect |
|---|---|---|
| AI cost 40 KZT per analysis | About 3.8 KZT on Gemini Flash-Lite paid prices (about 8,000 input + 2,000 output tokens; SIS 12) | The "AI cost doubles" risk is much smaller. Margin improves |
| Analysis < 60 s | About 4 s for the sample contract on the live site (01.12) | Better user experience than planned |
| Hosting 40,000 KZT / month | Render free plan for the MVP (0 KZT), with limits: sleeps when idle, data wiped on restart | A paid plan and a persistent database are needed before launch |
| Free AI tier is enough for testing | Free tier = 20 requests per day per model; it ran out during testing (01.12) | Paid tier needed for the usability test and launch (decision card in Sprint 4) |
| — | Live incident INC-01 (AI model unavailable) | Model fallback built (S4-06): vendor risk managed in the product |

## 1.7 Feasibility

- **Technical:** proven. A working product is deployed at https://clausecheck-d6d5.onrender.com with all Must and Should stories, comparison, OCR and plans. 17 test cases passed on the live site (01.12).
- **Financial:** profitable from Month 6 in the base case. The main sensitivities are customer growth and AI cost, and the measured AI cost is about 10× lower than assumed.
- **Operational:** a 5-person part-time team delivered 4 sprints. Open work before launch: real payments, email verification, a persistent database, the paid AI tier, and a legal review of the clause library.

**Recommendation:** continue to launch, after the items in the Roadmap's stage 5 (see document 3).
