# 5. Product, MVP Links and Demonstration: ClauseCheck

> Portfolio document 5 (Criterion 5: Product Development & Demonstration).

## 5.1 Links

| What | Link |
|---|---|
| Live product | https://clausecheck-d6d5.onrender.com (free hosting: the first request after 15 min idle takes 30–60 s) |
| Code repository | https://github.com/Ind1v1D/RISK-analyzer |
| Backup demo video (2–3 min) | ☐ link (view access) |
| Demo accounts | `free@demo.clausecheck`, `basic@…`, `business@…`; password shared privately with the instructor ☐ |

## 5.2 What the product does

A user pastes a contract or uploads a PDF, DOCX, TXT or scanned PDF. ClauseCheck:
1. Extracts the text, using OCR for scans.
2. Asks an AI model (Google Gemini) to find risky clauses using a written rubric. The output must follow a strict JSON schema.
3. Shows each clause quoted and highlighted in the original text, with a plain-language explanation and a Low / Medium / High level, the most serious first.
4. Adds a contract summary and a PDF report (Business plan).
5. Can compare two versions and say whether the new one is worse for the user.

Interface and explanations in EN / RU / KK, light and dark theme, works on mobile.

## 5.3 Requirements traceability (user story → feature → evidence)

| Story | Implemented feature | Where in the code | Verified by |
|---|---|---|---|
| US1 Upload | PDF/DOCX/TXT/paste, 10 MB limit, privacy note, deletion after analysis | `backend/main.py`, `extraction.py`, `InputCard.jsx` | TC-01–05, TC-16 (live 01.12) |
| US2 Detection | Gemini call with a JSON schema, temperature 0 + fixed seed, rubric in the prompt | `analysis.py`, `prompts.py` | TC-06, TC-07 (live) |
| US3 Explanation | 1–3 sentences in the user's language, "Show full clause" | `prompts.py`, `FlagPanel.jsx` | TC-09–11 |
| US4 Risk level | Colour + label, High first, counts | `Results.jsx` | TC-12–14 (live); TC-15 open |
| US5 Highlight | Clause highlighted in the full text, click to scroll | `HighlightedText.jsx`, `lib/spans.js` | Live demo |
| US6 Summary | Type, parties, overview, key terms; Business only | `SummaryCard.jsx`, `plans.py` | TC-27/28 (live) |
| US7 PDF report | Print-ready report; Business only | `PrintReport.jsx` | TC-28 (live) |
| US8 Comparison | Added / removed / modified / moved, word diff, key terms, risk verdict, conclusion, noise filter | `contract_compare.py`, `CompareResult.jsx` | TC-22–25 |
| US9 Languages | 226 keys × EN/RU/KK, parity check | `i18n/translations.js` | Automated check |
| US10 Plans | Accounts, quotas, demo checkout | `accounts.py`, `plans.py`, `PricingModal.jsx` | TC-26–29 (live) |
| US11 Reliability | Model fallback chain, per-attempt logging | `analysis.py` (PR #6) | TC-19 (real API) |
| US12 OCR | Gemini text recognition for scans ≤ 20 pages | `ocr.py` | TC-20 ☐ |

## 5.4 Architecture and stack

```
Browser (React 18 + Vite; EN/RU/KK; light/dark)
   │  same origin, HTTPS
FastAPI (Python 3.12) ── rate limits, analysis queue, body-size limits, sessions (SQLite)
   ├─ extraction: pypdf, python-docx  → OCR (Gemini) for scans
   ├─ analysis: Gemini (gemini-3.5-flash-lite + fallback chain), JSON schema, rubric
   └─ compare: rule-based engine (no AI call), work budgets
Docker → Render (free plan, auto-deploy from main)
```
Quality: 392 backend + 36 frontend automated tests (latest branch); every PR is reviewed; incident INC-01 is documented.

## 5.5 User experience decisions

- **Plain language first.** Every flag says why it matters in 1–3 sentences; the compare result starts with a one-sentence conclusion.
- **Find it in your document.** Highlights and click-to-scroll, because users must locate the clause (TC-11 feedback).
- **Trust and honesty.** "Not legal advice" is visible before upload and on every result. The OCR notice says "check quotes against the original".
- **Local users.** RU / KK explanations; KZT prices.
- **Visual refresh (S4-08).** One brand colour, solid surfaces, one icon set, plain copy (owner request 01.12).

## 5.6 Demo scenario (live, about 3 min) = backup video script

| # | Time | Action | What to say |
|---|---|---|---|
| 1 | 0:00 | Open the site; point to the privacy note | "Paste or upload a contract. The file is deleted after the analysis." |
| 2 | 0:15 | Sign in as `business@demo…` (or Free, to show gating) | "Plans from our business case: Free 1, Basic 10, Business 40 per month." |
| 3 | 0:30 | Paste or upload the sample freelance agreement → Analyse | "About 4 seconds on the live server." |
| 4 | 0:45 | Results: counts, summary, the first High card, click → highlight | "Each risky clause is quoted, explained in plain words and ranked." |
| 5 | 1:15 | Switch the language to RU or KK; analyse again or show the stored RU run | "Explanations in the user's language." |
| 6 | 1:30 | PDF report | "Business plan feature." |
| 7 | 1:45 | Compare: `samples/compare-v1.txt` vs `compare-v2.txt` | "The conclusion first: the new version is riskier. Payment moved from 30 to 90 days, a non-compete was added, the liability cap was removed. Print headers are ignored." |
| 8 | 2:30 | As a Free user: summary locked → Change plan → Business | "The business model works in the product. Demo checkout, no payment." |
| 9 | 2:50 | Close on the disclaimer | "An assistant for a first review, not a lawyer." |

**Before recording or presenting:**
- Restart the Render service; this resets the demo accounts.
- Open the site 2 minutes early.
- Remember the free AI tier allows 20 analyses per day, so record the video once and keep it offline.
