# ⚖️ ClauseCheck

**AI contract risk analysis assistant for non-lawyers**

Upload a contract and get a short summary of it, plus a clause-by-clause list of risky
or unclear provisions. Each one is highlighted in the text, explained in plain language,
and can be downloaded as a PDF report.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini-4285F4?logo=google&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest%20%2B%20vitest-brightgreen)
![Status](https://img.shields.io/badge/status-MVP%20·%20Sprint%204-orange)

> [!WARNING]
> **This tool does not provide legal advice and does not replace a licensed attorney.**
> Flags and summaries are AI-generated starting points for your own review.

**Team:** Makhambet Y. (backend), Kopbergen A. (AI lead, Product Owner), Dinmukhamed Z. (UI/UX),
Altynbek M. (security, testing, integration), Manarbekuly A. (research, QA, Scrum Master).

## Table of contents

- [Features](#features)
- [What's new in Sprint 4](#whats-new-in-sprint-4)
- [What's new in Sprint 3](#whats-new-in-sprint-3)
- [Tech stack](#tech-stack)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Using the app](#using-the-app)
- [How it works](#how-it-works)
- [Limits and quotas](#limits-and-quotas)
- [API reference](#api-reference)
- [Testing](#testing)
- [Deployment](#deployment)
- [Project structure](#project-structure)
- [Languages and themes](#languages-and-themes)
- [Privacy](#privacy)
- [Troubleshooting](#troubleshooting)
- [Limitations and roadmap](#limitations-and-roadmap)
- [Disclaimer](#disclaimer)

---

## Features

- 📄 **Upload or paste**: drag-and-drop or file picker (PDF, DOCX, TXT/MD), or plain-text paste.
  PDF text is cleaned up: hyphenated words are rejoined, line breaks inside sentences are removed,
  and page numbers and repeated headers or footers are dropped.
- 🔍 **OCR for scanned PDFs**: an image-only PDF (up to 20 pages) is read by Gemini, then analysed as
  usual. The results show a notice to check quotes against the original. Can be switched off with
  `OCR_ENABLED=0`.
- 🧾 **Contract summary** (Business plan): contract type, parties, a 2–3 sentence overview and up
  to 6 key terms (payment, duration, termination, liability, IP, and so on).
- 🤖 **AI risk analysis**: Gemini flags risky, unclear or unusually one-sided clauses and rates each
  one **High / Medium / Low** against a calibrated rubric, judged from the signer's point of view.
  Explanations are hedged and use everyday language. At most 12 flags are returned, most serious first.
- 🖍️ **Results view**: the original text with color-coded highlights, plus a side panel linked to
  them. Click a highlight to scroll to its explanation, or the other way round. Long excerpts can be
  expanded to their full text.
- 📥 **PDF report**: **Download PDF report** builds a print-ready report (summary, risk counts,
  every flag with its quote and explanation, disclaimer) and opens the browser's *Save as PDF* dialog.
- 🔎 **Version comparison**: compare two pasted versions or two PDF/DOCX/TXT/MD files. The result
  is laid out like the analysis page: a plain-language conclusion ("The new version is riskier for
  you: …", main changes, topics affected), the new version with changed clauses highlighted and
  removed clauses marked where they used to be, and filterable change cards with key terms
  (e.g. `30 days → 90 days`), the risk change and the word-by-word diff. Print headers/footers with
  timestamps, page markers and bare URLs are ignored as formatting noise.
  The comparison is rule-based and makes no AI call, except OCR of scanned PDFs (see above). Nothing is stored.
- 🛡️ **Disclaimers**: a clear AI disclaimer at the top of the results, a privacy note before
  upload, and a persistent disclaimer on every screen.
- 🌍 **Three interface languages**: English, Русский, Қазақша. The AI's summary, explanations and
  error messages follow the selected language. Quoted clauses always stay verbatim.
- 🌗 **Light / dark theme**: follows your OS until you choose; your choice is remembered.
- 🚦 **Fair use**: per-user rate limits, a queue for concurrent analyses, and clear messages
  when the Gemini quota runs out.
- 👤 **Accounts and plans (freemium)**: sign up with email + password, see your plan and a
  "3 / 10 analyses this month" meter in the navbar, and switch plans in a **demo checkout** (no
  payment is taken, there are no card fields). Free: 1 analysis/month, Basic (2,990 KZT): 10,
  Business (9,990 KZT): 40 plus the contract summary and the PDF report. Guests get the Free plan.
  Comparing versions and the bundled example are never counted.
- 🔒 **Documents are never stored**: they are processed in memory for the duration of the request
  only. The only data kept is the account (email + password hash), sessions and monthly counters.

**Out of scope (intentionally):** real payments, editing/redlining, document storage,
automated decisions.

## What's new in Sprint 4

| Card  | Item | What changed |
| ----- | ---- | ------------ |
| S4-05 | Plan tiers (freemium business model) | Email + password accounts, sessions and the business-case plans: **Free** 0 KZT / 1 analysis per month, **Basic** 2,990 KZT / 10, **Business** 9,990 KZT / 40 (`backend/plans.py`, one dict). Guests get the Free quota per IP. Only successful analyses count; quota exceeded returns HTTP 402 with a translated message and a "See plans" button. Navbar account menu with plan badge and usage meter, sign-in/sign-up dialog, pricing dialog with a **demo checkout** (no payment). SQLite storage (`DATABASE_PATH`), optional demo accounts (`DEMO_ACCOUNTS`, `DEMO_PASSWORD`), switchable with `PLANS_ENABLED`. |
| S4-03 | OCR for scanned PDFs | A PDF with no text layer is sent to Gemini for text recognition (`backend/ocr.py`), at most `OCR_MAX_PAGES` pages (default 20, otherwise a clear error). The OCR step and the analysis share one queue slot. `/api/analyze` and `/api/compare/files` return `ocr: true/false`, and the UI shows a "check quotes against the original" notice. `OCR_ENABLED=0` restores the old "no text found" behaviour. |

## What's new in Sprint 3

These are the Sprint 3 product items from the *SIS 12 Resource Management Report*,
plus fixes found in a code review.

| ID | Item | What was done |
| -- | ---- | ------------- |
| US6 | Contract summary | New `summary` object in the AI schema and prompt; summary card on the results screen and in the PDF report |
| US7 | Download report | Print-only report layout + **Download PDF report** button (works with Cyrillic and Kazakh text, no extra libraries) |
| I-05 | Calibrate Low level | Prompt rubric with criteria and examples for each risk level; harmless boilerplate is no longer flagged as Low |
| I-06 | Stronger result disclaimer | Disclaimer banner at the top of the results and in the PDF report |
| TD-3 | Layout-aware PDF extraction | Hyphen joins, line rejoining, page-number and repeated header/footer removal, a clear error for password-protected PDFs |
| TD-4 | Gemini quota handling, queue, per-user limits | Per-IP minute/day limits (429 + `Retry-After`), concurrency queue (503 when busy), a separate "AI quota reached" message |
| DEP | Deploy to a public URL | One-service `Dockerfile` (FastAPI also serves the built frontend), `render.yaml`, configurable CORS |
| DEP | Paid Gemini key and data settings | `.env.example` documents every setting and the free-tier data-use warning |
| REG | Regression run | 172 backend tests (pytest) + frontend tests (Vitest) |

**Fixes from the code review**

- The setup step `cp .env.example .env` failed because `.env.example` was git-ignored. The file is now in the repo.
- One analysis blocked the whole server (blocking Gemini calls inside an `async` route). It now runs in a worker thread.
- Retries were decided by searching error text for numbers like `"500"`. They now use the SDK's HTTP status code.
- Raw Gemini error text was shown to users. It now goes to the server log only, and users see a translated message.
- Uploads were fully read into memory before the size check. The read is now capped at 10 MB + 1 byte.
- The fallback model could be a preview or experimental model. Only stable models are chosen now, in a fixed order.
- The prompt allowed 12 flags while the code capped at 20. There is now one `MAX_FLAGS = 12`.
- Pasted text skipped the cleanup and minimum length that uploads get. Both now go through the same steps.
- Going home during an analysis still jumped to the results when they arrived. The request is now cancelled.
- Pasted text was lost after an error. The input now survives errors.
- Overlapping highlights were counted as "not found". They are now reported correctly.
- Characters whose lowercase form has a different length (e.g. `İ`) shifted the highlights. This is fixed.
- Dependencies now have upper version bounds, and there is a 150-second request timeout in the frontend.

**Hardening from the independent review**

- The rate limit could be bypassed with a fake `X-Forwarded-For` header. The proxy-added entry is used now, and the limiter's memory is capped.
- Gemini calls had no timeout. Every call is now time-limited, with a total deadline under the frontend timeout. Health and static routes no longer wait on worker threads.
- Quota errors were retried with backoff for about 30 s. They now fail fast, after one fallback attempt.
- Oversized request bodies are rejected while they stream in, and file uploads are rate-limited before parsing.
- `Retry-After` is now exposed through CORS, the retry hint is no longer shown twice, and the missing-key message no longer reveals server setup.
- Missing `/assets/*` files return 404 (no HTML served as JavaScript), and hashed assets are cached as immutable.
- The Docker image builds on Node 22 and runs as a non-root user.

## Tech stack

| Layer    | Technology                                                    |
| -------- | ------------------------------------------------------------- |
| Frontend | React 18 + Vite, plain CSS (no UI framework), Vitest          |
| Backend  | Python 3.10+ / FastAPI, pytest                                |
| LLM      | Google Gemini (`google-genai` SDK, JSON-schema output)        |
| Parsing  | `pypdf` (PDF), `python-docx` (DOCX)                           |
| Deploy   | Docker (one service), Render blueprint (`render.yaml`)         |
| Database | None, everything is in memory per request                     |

---

## Quick start

### Prerequisites

- **Python 3.10+** and **Node.js 18+**
- A **Gemini API key**, free at <https://aistudio.google.com/apikey> (see [Privacy](#privacy)
  before using real contracts)
- **Git**

### 1. Clone the repository

```bash
git clone https://github.com/Ind1v1D/RISK-analyzer.git
cd RISK-analyzer
```

### 2. Set up the backend

<details open>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
```

</details>

<details>
<summary><b>macOS / Linux</b></summary>

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

</details>

Then open `backend/.env` and set your key:

```env
GEMINI_API_KEY=your-real-key
```

> [!IMPORTANT]
> Never commit `.env`. It is listed in `.gitignore`. Only `.env.example`
> (with placeholder values) belongs in the repository.

### 3. Set up the frontend

```bash
cd frontend
npm install
```

### 4. Run locally

You need two terminals.

**Terminal 1: backend** (port 8000)

```bash
cd backend
# activate the virtual environment first (see step 2)
uvicorn main:app --reload --port 8000
```

**Terminal 2: frontend** (port 5173)

```bash
cd frontend
npm run dev
```

Open <http://localhost:5173>. The Vite dev server proxies `/api` to the backend.

### Run backend regression tests

With the dev dependencies installed (`pip install -r backend/requirements-dev.txt`), run from the
repository root:

```bash
backend/.venv/Scripts/python.exe -m pytest backend/tests -q   # Windows; on Linux/macOS: backend/.venv/bin/python
```

Gemini is mocked, so no API key or network is needed. The suite covers analysis ordering and
retries, extraction, limits, messages, the HTTP API and the version comparison (including its
work bounds).

**Health check:** <http://localhost:8000/api/health> should return `{"status":"ok"}`.

---

## Configuration

All backend settings live in `backend/.env` (copy `backend/.env.example`).

| Variable                  | Default                                        | Meaning |
| ------------------------- | ---------------------------------------------- | ------- |
| `GEMINI_API_KEY`          | none (required)                                | Gemini API key |
| `GEMINI_MODEL`            | `gemini-3.5-flash-lite`                        | Primary model |
| `GEMINI_FALLBACK_MODELS`  | `gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3-flash-preview` | Comma-separated fallbacks tried in order if the primary fails (previews allowed; the primary itself is dropped); stable models found via the API are tried after them. Models that answer 404 are skipped for 10 minutes |
| `PRIMARY_BUDGET_SHARE`    | `0.6`                                          | Largest share of the remaining time the primary model may use, so fallbacks always get a real attempt |
| `GEMINI_SEED`             | `42`                                           | Fixed seed (with temperature 0) for repeatable results |
| `RATE_LIMIT_PER_MINUTE`   | `5`                                            | Analyses per client per minute (`0` = off) |
| `RATE_LIMIT_PER_DAY`      | `50`                                           | Analyses per client per day (`0` = off) |
| `MAX_CONCURRENT_ANALYSES` | `2`                                            | Gemini calls running at once; extra requests wait in the queue |
| `QUEUE_TIMEOUT_SECONDS`   | `30`                                           | How long a request may wait for a slot before HTTP 503 |
| `OCR_ENABLED`             | `1`                                            | `0` = no OCR; scanned PDFs get the "no text found" error |
| `OCR_MAX_PAGES`           | `20`                                           | Longest scanned PDF (in pages) that is sent to OCR |
| `GEMINI_TIMEOUT_SECONDS`  | `40`                                           | Timeout of a single Gemini call |
| `REQUEST_BUDGET_SECONDS`  | `140`                                          | One shared deadline for queue wait + OCR + analysis of a request; must stay below the frontend's 150 s timeout |
| `ANALYSIS_DEADLINE_SECONDS` | `110`                                        | Total time budget for all attempts plus the fallback model (stays under the frontend's 150 s timeout) |
| `TRUST_PROXY`             | `0`                                            | `1` = read the client IP from `X-Forwarded-For` (only behind a trusted proxy) |
| `TRUSTED_PROXY_HOPS`      | `1`                                            | Which `X-Forwarded-For` entry, counted from the end, is the real client (1 = the last, added by your proxy) |
| `MAX_TRACKED_CLIENTS`     | `10000`                                        | Memory cap of the rate limiter (least recently seen clients are dropped first) |
| `ALLOWED_ORIGINS`         | `http://localhost:5173,http://127.0.0.1:5173`  | CORS origins (comma-separated) |
| `PLANS_ENABLED`           | `1`                                            | `1` = monthly plan quotas on `/api/analyze`; `0` = no quota (nothing checked or counted) |
| `DATABASE_PATH`           | `backend/data/clausecheck.db`                  | SQLite file for accounts, sessions and monthly usage; the folder is created at startup |
| `DEMO_ACCOUNTS`           | `0`                                            | `1` = create `free@demo.clausecheck`, `basic@demo.clausecheck`, `business@demo.clausecheck` at startup (one per plan) |
| `DEMO_PASSWORD`           | empty                                          | Password of the demo accounts (8+ characters). Not set = no demo accounts, a warning is logged. Never hard-coded |
| `AUTH_RATE_LIMIT_PER_MINUTE` | `10`                                        | Sign-in / sign-up attempts per client IP per minute |
| `AUTH_RATE_LIMIT_PER_DAY` | `200`                                          | Sign-in / sign-up attempts per client IP per day |
| `DEMO_CHECKOUT`           | `0`                                            | `1` = enable the mock checkout (`POST /api/account/plan` switches plans **without payment**). Set to `1` for the exam demo (`render.yaml`); **must be `0` for a real launch** |
| `AUTH_HASH_CONCURRENCY`   | `4`                                            | Password hashes (scrypt, 16 MB each) computed at once; bounds memory on small instances |
| `PORT`                    | `8000`                                         | Port used by the Docker image |

Frontend (optional, build time): `VITE_API_BASE`. Set it only when the frontend and backend are
hosted separately, e.g. `VITE_API_BASE=https://api.example.com`. Leave it empty for the
single-service deployment.

---

## Using the app

1. **Paste** contract text or **upload** a PDF/DOCX/TXT using the chips under the input card,
   then press the circular **→** button.
2. Wait a few seconds while the analysis runs. Clicking the logo cancels it, and your input is kept.
3. The results screen shows the **disclaimer banner**, the **contract summary**, the risk counts,
   and two linked columns: click any **highlight** or **panel entry** to scroll the other column to it.
4. Press **Download PDF report**, then choose *Save as PDF* in the print dialog.
   The file name is suggested as `ClauseCheck-report-YYYY-MM-DD`.
5. Use **☀️/🌙** to switch the theme and **⚙️ Settings** to change the interface language.
6. No contract at hand? Click **See Example Analysis** to run the bundled sample
   (`samples/freelance-agreement.txt`, a freelance agreement with planted risky clauses).
7. Choose **Compare versions** in the navigation to paste two versions or upload both files.
   Review the conclusion, the highlighted new version and the change cards. To try it, paste
   `samples/compare-v1.txt` and `samples/compare-v2.txt` (they show every kind of change). Uploaded files
   are processed in memory and discarded after the request (uploads over 1 MB may be briefly spooled to a temp file that is deleted on close).
8. **Sign in** (navbar) to get a monthly quota for your account. The account menu shows your plan,
   `used / limit` analyses this month, **Change plan** and **Sign out**. **Change plan** opens the
   pricing dialog; switching is a demo checkout: the plan changes at once and no payment is taken.
   When the monthly limit is reached, the error box offers **See plans** (and **Sign in** for guests).

---

## How it works

```
upload/paste → extract + clean → limits  → Gemini call      → validate + sort → render / PDF report
 (main.py)     (extraction.py)  (limits.py) (analysis.py +     (analysis.py)    (Results.jsx,
                                             prompts.py)                          PrintReport.jsx)
```

1. **Upload**: `POST /api/analyze` receives a multipart file *or* pasted text (`backend/main.py`).
   Uploads are read up to 10 MB; text is limited to 200k characters. Documents are not stored; the server keeps no copy of your documents (framework upload buffering may briefly spool files over 1 MB to a temporary file that is deleted on close).
2. **Extract and clean**: `pypdf` / `python-docx` / direct decode (`backend/extraction.py`).
   PDF pages are cleaned up: hyphen joins, rejoined lines, page numbers and repeated headers or
   footers removed. A scanned PDF (no text layer) goes to Gemini OCR (`backend/ocr.py`, inside the
   same queue slot as the analysis) when `OCR_ENABLED=1` and it has at most `OCR_MAX_PAGES` pages.
   Empty or password-protected documents get a clear error.
3. **Limits**: the client's minute/day quota is checked, one unit of the monthly plan quota is
   reserved (`backend/plans.py`, refunded if the analysis fails) and the request takes a slot in the
   analysis queue (`backend/limits.py`).
4. **LLM call**: the text is sent to Gemini with a system prompt (`backend/prompts.py`). The prompt
   asks for a summary, verbatim clause excerpts, a calibrated risk level and hedged explanations
   in the UI language. Output is **schema-constrained JSON**. Temporary errors are retried with
   exponential backoff, then one stable fallback model is tried.
5. **Validate**: Pydantic checks the schema. Duplicates are dropped (the most severe is kept), flags
   are sorted High → Medium → Low and then by position in the contract, and capped at 12.
6. **Render**: the frontend locates each excerpt in the original text (ignoring case and spacing,
   `frontend/src/lib/spans.js`) and highlights it. Excerpts that can't be located still appear in
   the panel. The same data feeds the print-only PDF report.

---

## Limits and quotas

| Situation                                   | HTTP | What the user sees |
| ------------------------------------------- | ---- | ------------------ |
| No input, text under 50 characters, unreadable/unsupported/encrypted file | 400 | Translated explanation |
| Scanned PDF with more than `OCR_MAX_PAGES` pages | 400 | "Too many pages for text recognition" (translated) |
| File over 10 MB or text over 200,000 characters | 413 | Translated explanation (oversized bodies are cut off before they are fully received) |
| More than `RATE_LIMIT_PER_MINUTE` / `RATE_LIMIT_PER_DAY` analyses | 429 + `Retry-After` | "Too many requests" + "try again in N s" |
| Gemini quota exhausted (no backoff; one fallback attempt) | 429 + `Retry-After` | "AI quota reached, try later" |
| All analysis slots busy for `QUEUE_TIMEOUT_SECONDS` | 503 + `Retry-After` | "Server is busy" + "try again in N s" |
| Missing `GEMINI_API_KEY` | 503 | "Service not configured yet" (the setup hint goes to the server log) |
| Any other AI failure | 502 | Generic translated message (details go to the server log only) |
| Monthly plan limit reached (`PLANS_ENABLED=1`) | 402 + `X-Quota-Exceeded: 1` | "Monthly limit reached on the Free plan: 1 of 1 analyses used" + **See plans** |
| State-changing request without `X-Requested-With: ClauseCheck` | 403 | "Request blocked for security reasons" |
| Wrong email or password | 401 | One generic message (does not reveal whether the email exists) |
| Plan change while `DEMO_CHECKOUT` is off | 403 | "Changing plans is not available yet" (the pricing dialog disables its buttons) |
| Sign-in/up/out or plan-change body over 16 KB | 413 | "This request is too large" (cut off before parsing, CSRF and rate limits) |
| Malformed body (wrong JSON types, missing upload fields) | 422 | One translated "invalid request" message; the input is never echoed back |
| More than `AUTH_RATE_LIMIT_PER_MINUTE` sign-in/up attempts | 429 + `Retry-After` | "Too many requests" |

**What counts against the rate limit:** file uploads are counted *before* parsing, so repeatedly
uploading heavy PDFs is limited too. Pasted text is counted once it passes validation. Requests with
no input, or with an oversized body, are free. Behind a proxy, the client IP is the
`X-Forwarded-For` entry your proxy added (`TRUSTED_PROXY_HOPS`), so a client can't fake an IP to
bypass the limit. Limits and the queue are in memory per server process, so run a single instance
(or move them to Redis) when scaling out.

### Plans and monthly quotas

| Plan     | Price            | Analyses per month |
| -------- | ---------------- | ------------------ |
| Free     | 0 KZT            | 1 (also for guests) |
| Basic    | 2,990 KZT/month  | 10 |
| Business | 9,990 KZT/month  | 40 |

**Features per plan** (business case, SIS 6–7):

| Feature                                          | Free | Basic | Business |
| ------------------------------------------------ | :--: | :---: | :------: |
| Risky clauses, explanations, risk levels         | ✓    | ✓     | ✓        |
| Highlighting in the contract text                | ✓    | ✓     | ✓        |
| Contract summary (US6)                           | –    | –     | ✓        |
| PDF report download (US7)                        | –    | –     | ✓        |
| Version comparison (not counted)                 | ✓    | ✓     | ✓        |

- The numbers and the feature map live in one dict, `PLANS` in `backend/plans.py`; the UI reads
  them from `GET /api/plans` and `GET /api/account` (`features: { summary, pdf_report }`).
- The summary is enforced **on the server**: for Free, Basic and guests `/api/analyze` returns
  `"summary": null` plus `"features": {"summary": false, "pdf_report": false}`, and the UI shows a
  locked card with **See plans**. The PDF report is built in the browser from the analysis, so its
  lock is a UI gate (button locked, print view not rendered); the summary it would contain is never
  sent. After an upgrade, the next analysis includes both (the current result says "analyze again").
  The bundled example follows the caller's plan like any other analysis.
- With `PLANS_ENABLED=0` every feature is allowed (the behaviour before S4-05).
- A month is a calendar month in UTC (`YYYY-MM`). Signed-in users are counted per account, guests
  per client IP (the same key as the rate limiter) on the Free quota.
- **Only successful analyses count.** The quota is checked *after* input validation and the rate
  limit, *before* the request takes a queue slot: one unit is reserved with an atomic
  `UPDATE usage SET count = count + 1 WHERE … AND count < limit`. If the analysis then fails
  (AI error, OCR error, busy queue, timeout, crash) the unit is refunded. So parallel requests can
  never go past the limit, and no Gemini call is made for a request the plan does not cover.
- Not counted: `/api/compare` and `/api/compare/files` (rule-based; OCR of a scanned compare file
  does use Gemini but is left uncounted as a minor cost) and the bundled example contract.
- Upgrading or downgrading keeps this month's counter: after using 1 analysis on Free, Basic
  allows 9 more this month.
- The per-minute/per-day rate limits above still apply on every plan.

### Demo script (plans)

Needs `DEMO_ACCOUNTS=1`, `DEMO_PASSWORD` and `DEMO_CHECKOUT=1` (preset in `render.yaml` except the
password). Demo accounts keep their monthly usage until the service restarts, so redeploy/restart
before the presentation.

1. As a guest, note "Free plan: 1 analysis per month" under the input. Analyze a contract, then try
   a second one: **402** with "See plans" / "Sign in".
2. Sign in as `free@demo.clausecheck`. Run **See Example Analysis** (free of quota): the flags are
   there, but the summary is a **locked card** ("available on the Business plan") and
   **Download PDF report** is locked.
3. Click **See plans**: three cards, "Demo checkout — no payment is taken", Business lists
   "Contract summary" and "PDF report download". Choose **Switch to Business (demo, no payment)**.
   The locked card now says "analyze again", and the meter shows the Business limit (40).
4. Analyze again: the **contract summary** appears and **Download PDF report** works.
5. Optional: `basic@demo.clausecheck` shows 10 per month without the summary;
   `business@demo.clausecheck` has everything from the start.

---

## API reference

| Method | Route          | Body / query                                   | Response |
| ------ | -------------- | ---------------------------------------------- | -------- |
| `POST` | `/api/analyze` | multipart: `file` (PDF/DOCX/TXT/MD) **or** `text`; optional `lang` (`en` \| `ru` \| `kk`) | `{ full_text, summary, flags, ocr, usage }` |
| `GET`  | `/api/sample`  | optional `?lang=en\|ru\|kk`                    | `{ text }` (demo contract) |
| `GET`  | `/api/config`  | none                                           | `{ max_file_mb, max_chars, max_flags }` |
| `GET`  | `/api/health`  | none                                           | `{ status: "ok" }` |
| `POST` | `/api/compare` | JSON: `{ "v1": "...", "v2": "..." }`; optional `?lang=` | `{ verdict, summary, conclusion, changes, new_text, disclaimer }` |
| `POST` | `/api/compare/files` | multipart: `v1`, `v2` (PDF/DOCX/TXT/MD); optional `?lang=` | `{ verdict, summary, conclusion, changes, new_text, disclaimer, ocr }` |
| `POST` | `/api/auth/signup` | JSON `{ email, password }`; optional `?lang=` | account state + session cookie (409 if the email exists, 422 for an invalid email or a password under 8 characters) |
| `POST` | `/api/auth/signin` | JSON `{ email, password }`; optional `?lang=` | account state + session cookie (401 generic error otherwise) |
| `POST` | `/api/auth/signout` | optional `?lang=` | guest account state; session deleted, cookie cleared |
| `GET`  | `/api/account` | none (uses the session cookie if present) | `{ signed_in, email?, plan, used, limit, period, plans_enabled, demo_checkout }`, also for guests |
| `POST` | `/api/account/plan` | JSON `{ plan: "free" \| "basic" \| "business" }`; optional `?lang=` | new account state. **Demo checkout: no payment; only with `DEMO_CHECKOUT=1`** (403 otherwise). 401 for guests, 422 for an unknown plan |
| `GET`  | `/api/plans` | none | `{ plans: [{ id, price_kzt, monthly_limit }], currency: "KZT", plans_enabled, demo_checkout }` |

**Sessions and CSRF.** Sign-in sets `clausecheck_session`: a random token (only its SHA-256 is
stored), `HttpOnly`, `SameSite=Lax`, `Path=/`, valid for 30 days, and `Secure` when the request came
over HTTPS (directly, or `X-Forwarded-Proto: https` with `TRUST_PROXY=1`). Every state-changing
request (sign-up, sign-in, sign-out, plan change, and `/api/analyze` when a session cookie is sent)
must carry the header `X-Requested-With: ClauseCheck`, otherwise it gets 403. A cross-site HTML form
can't send custom headers, and a cross-origin `fetch` with one needs a CORS preflight that only
`ALLOWED_ORIGINS` pass. The frontend's `api.js` adds the header to every request.

**Quota exceeded (402)** keeps `detail` a translated string and adds machine-readable fields:

```json
{
  "detail": "Monthly limit reached on the Free plan: 1 of 1 analyses used. See the plans to get more.",
  "code": "quota_exceeded",
  "usage": { "plan": "free", "used": 1, "limit": 1, "period": "2026-12" }
}
```

The response also has the header `X-Quota-Exceeded: 1` (exposed to CORS clients).

Both compare routes share the per-client rate limit and the concurrency queue of `/api/analyze`
(429 / 503 with `Retry-After`), accept up to 10 MB and 200,000 characters per version and at most
1,000 clauses per version. Comparison makes no AI call, except OCR of scanned PDFs in
`/api/compare/files`, which uses Gemini.

Each item of `changes` has `status` (`modified` | `added` | `removed` | `moved` | `unchanged` |
`noise`), the before/after text, risk levels, `key_terms`, `word_diff`, plus `clause_ref`
(`{ number, title }`), `topic`, `explain` (a list of `{ key, params }` the UI translates),
`importance` (`high` | `medium` | `low`) and its position in `new_text` (`after_start`/`after_end`,
or `anchor` for a removed clause). Real changes come first, by importance and then document order.
`conclusion` holds the verdict, `highlights` (indices of the top 3 changes), `counts`, `noise_count`,
`topics_changed` and the riskier / safer / protections-removed counts. Noise (print headers with a
clock time, page markers such as "Page 1 of 3" / "Стр. 1 из 3", bare URLs) is excluded from the
counts and the verdict; numbers with contract meaning (days, %, money) are never treated as noise.

Noise rules in short:
- A short line (at most 160 characters) that is *only* a page marker, a bare URL or a date/time
  stamp is noise, and so is a pair of such lines.
- A pair of short header-like lines (a clock time, page marker or URL, no closing period, at most
  8 other words) is noise only if they differ just in timestamps, clock times, page numbers, URLs
  or fractions. A *timestamp* is a date with a clock time directly before or after it
  ("11/30/26, 10:31 PM", "30 ноября 2026 г. в 22:30", "2026-11-30T10:31"), so print headers from
  different days match. Next to a timestamp, an ISO date glued to a file name
  ("ClauseCheck-report-2026-11-30") is ignored too. Any other date is kept:
  "Draft of 15 December 2026" vs "…15 January 2027" is a real change.
- Never noise: the first line of a numbered clause ("4. FEES. … on page 3"), and any line with an
  obligation word (EN *due, pay, deliver, deadline, effective, by, until, no later*; RU *срок,
  оплат, постав, вступает, не позднее, до*; KK *мерзім, төле, жеткіз, күшіне*), so
  "due by 5:00 PM" → "6:00 PM" and "Effective 15 December 2026 10:00 AM" → "15 January 2027" are
  reported. "Printed/created/generated by" is authorship, not a deadline "by".

Known limits: an *unnumbered* wrapped line that has no obligation word and ends without a period,
but contains a page cross-reference or clock time (e.g. "Fees are listed in Schedule B on page 3"
on its own line), can still be taken for a page footer and ignored. A line with a clock time that
contains none of the obligation words above is treated the same way.

**Response of `/api/analyze`**

```json
{
  "full_text": "…",
  "summary": {
    "contract_type": "Freelance services agreement",
    "parties": ["Client", "Contractor"],
    "overview": "…",
    "key_terms": ["Payment within 60 days of invoice", "…"]
  },
  "flags": [
    { "clause_text": "…verbatim excerpt…", "risk_level": "High", "explanation": "…" }
  ],
  "ocr": false,
  "usage": { "plan": "business", "used": 3, "limit": 40, "period": "2026-12" },
  "features": { "summary": true, "pdf_report": true }
}
```

`summary` is `null` unless the caller's plan includes it (Business, or `PLANS_ENABLED=0`); `features` says which plan features this analysis had.

Errors return `{ "detail": "..." }`, translated into the requested `lang` (see [Limits and quotas](#limits-and-quotas)).

**Example request**

```bash
curl -X POST http://localhost:8000/api/analyze \
  -F "lang=en" \
  -F "text=The Client may terminate this Agreement at any time without payment for work already completed by the Contractor."
```

---

## Testing

```bash
# Backend: 344 regression tests (Gemini is mocked, no API quota used)
cd backend
pip install -r requirements-dev.txt
python -m pytest -q

# Frontend: highlight-matching and usage-helper tests, translation check, production build
cd frontend
npm test
npm run check:i18n
npm run build
```

The backend tests cover text extraction and PDF cleanup, deduplication and ordering, error
classification, translations (every message in en/ru/kk with matching placeholders), the rate
limiter and queue, and every API status code above. `tests/test_accounts.py` and
`tests/test_plans.py` cover sign-up/in/out, password hashing, cookie flags, CSRF, expired sessions,
the demo checkout, demo seeding, every plan quota, refunds on failure, month rollover and
concurrent requests. Each test gets its own SQLite file; quotas are off by default in the tests
(`PLANS_ENABLED=0` in `conftest.py`) and switched on explicitly where they are tested.

---

## Deployment

The app deploys as **one service**: the `Dockerfile` builds the frontend, and FastAPI serves
`frontend/dist` next to the `/api` routes, so no CORS setup is needed.

**Render (blueprint)**

1. Push the repository to GitHub and choose **New → Blueprint** in Render; it reads `render.yaml`.
2. Set `GEMINI_API_KEY` in the service's environment (use a **paid** key for real documents).
3. Deploy; Render checks `/api/health`. `TRUST_PROXY=1` is preset so rate limits use the real client IP.
4. For the demo accounts, `DEMO_ACCOUNTS=1` is preset; set `DEMO_PASSWORD` (8+ characters) in the
   Render dashboard (it is `sync: false`, so it never lives in the repository).
5. `DEMO_CHECKOUT=1` is preset so plans can be switched in the demo **without payment**. Set it to
   `0` (or remove it) before any real launch; then plan changes return 403 until real payments exist.

> [!IMPORTANT]
> **Render's free plan has an ephemeral disk.** The SQLite database (`DATABASE_PATH`) is lost on
> every redeploy and restart (including the spin-down after inactivity), so sign-ups, plan changes
> and monthly counters reset. That is acceptable for the exam demo because the three demo accounts
> are re-created at startup. For real use, attach a persistent disk or move to a managed database.

**Any Docker host**

```bash
docker build -t clausecheck .
docker run -p 8000:8000 -e GEMINI_API_KEY=your-key clausecheck
# optional: keep accounts across container restarts
#   -v clausecheck-data:/app/backend/data
# open http://localhost:8000
```

---

## Project structure

```
RISK-analyzer/
├── Dockerfile           # one-service image: builds frontend, runs FastAPI
├── render.yaml          # Render blueprint
├── backend/
│   ├── main.py          # FastAPI app, routes, status codes, static frontend serving
│   ├── extraction.py    # PDF/DOCX/TXT → clean text (incl. PDF layout cleanup)
│   ├── ocr.py           # Gemini OCR for scanned (image-only) PDFs
│   ├── limits.py        # per-client rate limiter + analysis queue
│   ├── db.py            # SQLite connection, schema (users, sessions, usage)
│   ├── plans.py         # PLANS (prices, monthly limits), quota reserve/refund
│   ├── accounts.py      # password hashing (scrypt), users, sessions, demo seeding
│   ├── account_router.py # /api/auth/*, /api/account, /api/account/plan, /api/plans, CSRF
│   ├── contract_compare.py # clause alignment, key terms, diffs, risk verdict (rule-based)
│   ├── compare_router.py # POST /api/compare and /api/compare/files
│   ├── analysis.py      # Gemini call, retries/fallback, validation, ordering
│   ├── prompts.py       # system prompt, risk rubric, JSON schema (summary + flags), MAX_FLAGS
│   ├── messages.py      # user-facing messages in en / ru / kk
│   ├── tests/           # pytest regression suite
│   ├── requirements.txt / requirements-dev.txt
│   └── .env.example     # all settings; copy to .env
├── frontend/
│   ├── vite.config.js   # dev proxy /api → :8000
│   ├── scripts/check-i18n.mjs
│   └── src/
│       ├── App.jsx      # screen flow, request cancelling, input state
│       ├── api.js       # fetch wrappers, timeout, VITE_API_BASE, Retry-After
│       ├── i18n/        # translations (en / ru / kk) + I18nContext
│       ├── theme/       # ThemeContext (light / dark)
│       ├── lib/spans.js # locate excerpts for highlighting (+ spans.test.js)
│       ├── lib/usage.js # usage meter / price helpers (+ usage.test.js)
│       ├── components/  # Navbar, AccountMenu, UsageMeter, Hero, InputCard, Compare, LoadingState,
│       │                # Results, SummaryCard, HighlightedText, FlagPanel, PrintReport, Disclaimer,
│       │                # modals (HowItWorks, Settings, Auth, Pricing)
│       └── styles/      # global.css, Hero.css, Results.css, Print.css, Compare.css, Account.css
├── samples/             # demo contract with planted risky clauses
└── README.md
```

---

## Languages and themes

- **Language**: stored in `localStorage` (`clausecheck.lang`); on the first visit it is taken from the
  browser language. It is sent as `lang` with every request, and the backend uses it for the summary,
  the explanations and error messages. Quoted clauses always stay verbatim.
- **Theme**: stored as `clausecheck.theme`; colors are CSS variables in `frontend/src/styles/global.css`.
  The PDF report always uses a light, printer-friendly palette.

**Adding another language**

1. Add `{ code: 'xx', label: 'Native name' }` to `LANGUAGES` and a full copy of the `en` block in
   `frontend/src/i18n/translations.js`.
2. Add the code to `SUPPORTED_LANGS` / `LANGUAGE_NAMES` and a translation for every message in
   `backend/messages.py`.
3. Run `npm run check:i18n` (frontend) and `python -m pytest tests/test_messages.py` (backend).

---

## Privacy

ClauseCheck never stores documents: they live in memory for the request only, and the PDF report
is generated in your browser. **What is stored** (SQLite, `DATABASE_PATH`): for an account, the
**email address and a password hash** (scrypt with a random salt; the password itself is never
stored), the plan and sign-up time; for each session, a SHA-256 hash of the session token and its
expiry; and per account or guest IP, the number of analyses in each month. Signing out deletes the
session. On Render's free plan this database is on an ephemeral disk and is wiped on every
redeploy or restart. However, **the contract text is sent to the Google Gemini API**.
Scanned (image-only) PDFs are sent to Gemini **as a file** so it can read the text (OCR); they are
not stored or written to disk by ClauseCheck.
On the **free tier, Google may use submitted content to improve its products**. Use a paid key
(billing enabled) before analysing real client documents, and don't upload confidential contracts
until you have reviewed Google's API terms.

## Troubleshooting

| Problem                                   | Fix |
| ----------------------------------------- | --- |
| "Service not configured yet" (503)        | `GEMINI_API_KEY` is missing (the server log says so): create `backend/.env` from `.env.example`, set the key, restart the backend. |
| Frontend shows a network error            | Make sure the backend is running on port 8000 (`/api/health`). |
| "Too many requests" (429)                 | Wait for the time shown, or raise `RATE_LIMIT_PER_MINUTE` / `RATE_LIMIT_PER_DAY` for local testing. |
| "AI quota reached" (429)                  | The Gemini free-tier quota is used up; wait or switch to a paid key. |
| All analyses fail with "AI service couldn't process…" (502) | Check the server logs for the per-attempt `Gemini attempt failed` warnings (model, error class, status, elapsed). If a model returns 404 or times out, set `GEMINI_MODEL` / `GEMINI_FALLBACK_MODELS` to models your key can use. |
| "Server is busy" (503)                    | Too many analyses at once; retry, or raise `MAX_CONCURRENT_ANALYSES`. |
| "No text found" for a PDF                 | The PDF is probably a scan and OCR is off (`OCR_ENABLED=0`) or the text could not be read. Paste the text instead. Scans over `OCR_MAX_PAGES` pages get a separate "too many pages" message. |
| Password-protected PDF error              | Remove the password (re-save the PDF) and upload again. |
| PowerShell blocks `activate`              | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again. |
| Some flags have no inline highlight       | The model paraphrased the excerpt; the explanation is still in the side panel. |
| PDF report is blank or shows the app      | Use the **Download PDF report** button (not Ctrl+P from another screen) and choose *Save as PDF*. |

---

## Limitations and roadmap

**Current limitations**

- Single LLM call; documents over **200k characters** are rejected.
- Rate limits and the queue are in memory and per process (single-instance deployment).
- Accounts reset on Render free redeploys/restarts: SQLite lives on the service's ephemeral disk.
- No email verification or password reset.
- Old sessions stay valid after a new sign-in; there is no "sign out everywhere".
- Split deployments (`VITE_API_BASE` on another origin) are not supported for accounts (same-origin cookie).
- Compare OCR (scanned files in `/api/compare/files`) uses Gemini but is outside the analysis quota.
- The bundled example calls Gemini without using the quota; caching its result is future work.
- Guests are counted per IP; IPv6 guests are not grouped by /64, and people behind one shared IP share one Free analysis.
- The checkout is a demo (`DEMO_CHECKOUT=1`): plans change without payment.
- Free/Basic analyses still ask Gemini for the summary and the server drops it, so those calls pay for summary tokens that are never shown (a summary-free prompt variant is future work).
- The PDF report is generated in the browser, so its Business-only lock is a UI gate; the summary in it is server-enforced.
- The PDF cleanup is heuristic: multi-column layouts and complex tables may still come out imperfect.
- The PDF report uses the browser's print dialog (*Save as PDF*) rather than a direct file download.
- Highlights require the model to reproduce clause text verbatim; unmatched flags appear only in the panel.
- The model can miss issues or flag imperfectly. Always confirm with a licensed attorney.

**Possible next steps**

- [ ] Chunking for long documents
- [ ] Shared rate limits (Redis) for multi-instance deployments
- [ ] Real payments (e.g. a Kazakh payment provider), email verification and password reset
- [ ] Persistent database (managed Postgres or a persistent disk)
- [ ] Multi-language contract support beyond the three UI languages
- [ ] Markdown/DOCX export of the analysis

---

## Disclaimer

This software is provided for informational purposes only and does **not** constitute
legal advice. It does not create an attorney–client relationship and is not a substitute
for advice from a qualified lawyer.
