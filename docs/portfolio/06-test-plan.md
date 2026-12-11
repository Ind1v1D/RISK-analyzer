# Test Plan and Testing Report: ClauseCheck

> Portfolio document 6 (Criterion 6: Testing & Quality Management). **DRAFT for team review.**
> TC-01 to TC-17 come from SIS 10–11. TC-18 comes from incident INC-01. TC-19 to TC-33 cover the Sprint 4 features. Cells marked ☐ are filled in during the final test run on the public URL.

## 1. Scope

| In scope | Out of scope |
|---|---|
| Contract input (upload PDF / DOCX / TXT, paste text), extraction, OCR of scanned PDFs | Legal correctness of the advice itself (the product is "not legal advice"; checked only against our reference list) |
| Risk detection, explanations, risk levels, highlighting, summary, PDF report | Load testing beyond the free-hosting limits |
| Version comparison | Payment processing (the checkout is a demo) |
| Accounts, plans, quotas, gating | Native mobile apps (only the responsive web app) |
| Languages EN / RU / KK, light / dark theme, mobile layout | |
| Privacy (no file kept), security limits, AI reliability (fallback) | |

## 2. Test levels and approach

| Level | What | Tool | Who | When |
|---|---|---|---|---|
| Unit + API (automated) | Extraction, analysis post-processing, compare engine, limits, OCR, accounts, plans, fallback chain; **Gemini is mocked** | `pytest` (backend), `vitest` (frontend helpers) | Author of each card | On every change; must pass before a PR |
| Code review | Correctness, security, performance (DoS probes), privacy | GitHub PR review + a reviewer checklist | A team member who is not the author (branch protection on `main`) | Every PR |
| Real-API smoke test | Analysis and fallback with the real Gemini key | Script against the live API | Makhambet Y. | After AI-related changes (e.g. S4-06) |
| System / manual | All TCs below on the deployed app | Browser (desktop + 375 px mobile), real files | Altynbek M. (QA lead) + Manarbekuly A. | Sprint end; final run before submission |
| Accuracy | Recall of risky clauses against the 34 reference clauses on 5 contracts; level agreement | Recall script (TD-2 / S4-04) | Kopbergen A., Manarbekuly A. | After every prompt or model change |
| Usability | 3–5 non-lawyer users complete tasks; rate clarity | Task script + short form | Dinmukhamed Z. | Sprint 4 ☐ |

## 3. Environments

| Environment | Use |
|---|---|
| Local (each member's laptop, `.env` from `.env.example`, shared dev key in the vault) | Development, automated tests |
| Render (Docker, free plan, `main` auto-deploy) | System tests, demo: https://clausecheck-d6d5.onrender.com |
| Browsers | Chrome / Edge desktop 1360 px; mobile emulation 375 px; dark and light theme |

## 4. Entry and exit criteria

**Entry (a card may move to TESTING):**
- Code merged through a reviewed PR.
- Automated tests pass.
- Environment check passed on a second laptop (Definition of Ready, SIS 13 A-3).

**Exit (release for the defense):**
- 100 % of automated tests pass.
- All High-priority TCs pass.
- No open High defect without a workaround.
- Recall ≥ 80 % or the gap is documented.
- Results recorded in section 6.

## 5. Defect management

- Every failed TC → an entry in the **Issue Log** (ID, type, score = Quality + Development impact, owner, status). Live incidents get an incident report (INC-01).
- Review findings → fixed before merge if blocking, otherwise an entry in the **Technical Debt List**.
- A fix is verified by re-running the failed TC and adding an automated regression test where possible.

## 6. Test cases and results

### 6.1 From SIS 10–11 (re-run on the final version)

| ID | Feature | Expected | SIS 10–11 result | Fix | Final result |
|---|---|---|---|---|---|
| TC-01 | Input | Privacy notice + disclaimer visible before upload | Fail | IMP-1 | ✅ Pass (live 01.12: note + "Not legal advice" under the input) |
| TC-02 | Input | Valid DOCX accepted, analysis completes | Fail (no API key on test laptop) | A-3 environment | ✅ Pass (live 01.12: DOCX, RU, 4.4 s, 8 flags) |
| TC-03 | Input | `.xlsx` rejected with a clear message | Pass | — | ✅ Pass (live 01.12: HTTP 400, clear message) |
| TC-04 | Input | File > 10 MB rejected | Pass | — | ✅ Pass (live 01.12: HTTP 413, clear message) |
| TC-05 | Input | Pasted text analysed | Fail (no API key) | A-3 | ✅ Pass (live 01.12: 4.0 s, 8 flags) |
| TC-06 | Detection | Waived fees, non-compete, unlimited revisions flagged | Pass | — | ✅ Pass (live 01.12: all three flagged High, among 8 flags) |
| TC-07 | Detection | Same risk levels in two runs | Fail | IMP-2 (temperature 0, seed) | ✅ Pass (live 01.12: 7 High / 1 Medium in two runs) |
| TC-08 | Detection | Recall ≥ 80 % on reference set | Fail (76 %) | S4-04 | **Pass**: 100 % (28 of 28) on the held-out set, 06.12 |
| TC-09 | Explanation | ≤ 3 sentences, plain language | Pass | — | ☐ |
| TC-10 | Explanation | Disclaimer visible on results | Pass | I-06 made it more visible | ☐ |
| TC-11 | Explanation | Full clause readable in the card | Fail | IMP-3 "Show full clause" | ☐ |
| TC-12 | Risk level | Level shown with colour + text | Pass | — | ✅ Pass (live 01.12) |
| TC-13 | Risk level | Summary counts = number of cards | Pass | — | ✅ Pass (live 01.12: 7 + 1 + 0 = 8 flagged) |
| TC-14 | Risk level | High risk first | Pass | — | ✅ Pass (live 01.12) |
| TC-15 | Risk level | Low used for minor issues | Fail (0 Low) | S4-04 calibration | ❌ Fail (live 01.12: 0 Low) → S4-04 |
| TC-16 | Privacy | No uploaded file kept | Pass (5 of 5) | — | ☐ |
| TC-17 | Speed | 15-page contract < 90 s | Pass (about 70 s) | — | ☐ |

### 6.2 Sprint 4

| ID | Feature | Steps | Expected | Result |
|---|---|---|---|---|
| TC-18 | Deployment / AI | On the public URL click "See Example Analysis" | Analysis completes | **Fail** before fix (502 after about 110 s, INC-01) → ✅ **Pass** after the model switch (live 01.12: example analysis in a few seconds) |
| TC-19 | AI fallback | (Automated + real API) primary model overloaded or retired | Fallback model answers; real cause in logs | Pass (real API: 69.9 s and 4.2 s, S4-06) |
| TC-20 | OCR | Upload a scanned (image-only) PDF of ≤ 20 pages | Text recognised, analysis completes, OCR notice shown | ☐ |
| TC-21 | OCR | Upload a scanned PDF of > 20 pages | Clear "too many pages" message | ☐ |
| TC-22 | Compare | Compare `samples/compare-v1.txt` with `compare-v2.txt` | Verdict "riskier"; payment later 30 → 90 days; non-compete added; liability cap removed; expenses moved; 2 formatting lines ignored | Pass (browser check 01.12) |
| TC-23 | Compare | Insert a clause near the top so all numbers shift | Clauses paired by heading; renumbering alone = unchanged | **Fail** first (wrong pairing) → fixed in S4-07 → Pass |
| TC-24 | Compare | Change only a deadline date in a line with a time ("due by 5:00 PM on 15 December") | Reported as a change, not as formatting | **Fail** in review → fixed in S4-07 → ✅ Pass on re-run 06.12 (one modified clause, 0 formatting lines) |
| TC-25 | Compare | Compare a document with itself | "The versions are identical" | ✅ Pass 06.12 ("No changes") |
| TC-26 | Plans | As a guest, analyse twice in one month | 2nd analysis: "monthly limit reached" + "See plans" | ✅ Pass (live 01.12, checked by Makhambet Y.) |
| TC-27 | Plans | Sign in as `free@demo…`; analyse | Summary locked ("Business plan"), PDF button locked | ✅ Pass (live 01.12, checked by Makhambet Y.) |
| TC-28 | Plans | Switch to Business (demo checkout); analyse again | Summary and PDF report available; usage meter updates | **Fail** first ("Plan changes are not available yet": `DEMO_CHECKOUT` missing on Render, because dashboard variables did not sync from `render.yaml`) → added the variable → ✅ Pass (live 01.12) |
| TC-29 | Plans | A failed analysis (e.g. AI error) | Monthly counter not increased | Pass (automated + live smoke, S4-05) |
| TC-30 | Security | Sign-in without the `X-Requested-With` header; 1 MB sign-in body | 403; 413 | Pass (automated + review probe) |
| TC-31 | i18n / UI | Switch EN → RU → KK; dark ↔ light; 375 px | All texts translated; no horizontal scroll | Pass for compare (browser check 01.12); ☐ for the other pages |
| TC-32 | Usability | 3–5 non-lawyers: "find the riskiest clause and explain why" | ≥ 80 % succeed and rate the explanations as clear | ☐ |
| TC-33 | Reliability | Model slot of exactly 10 s on Linux (fine-grained clock) | The model is called, not skipped | Fail on main 06.12 → ✅ Pass with PR #9 (in review) |

## 7. Automated test summary

| Suite | Sprint 2 | Sprint 3 | Sprint 4 (latest per PR) |
|---|---|---|---|
| Backend `pytest` | 29 | 172 | 250 (OCR, merged) · 344 (PR #5 plans) · 270 (PR #6 fallback) · 296 (PR #7 compare) **455** with PRs #7–#10 merged (06.12) |
| Frontend `vitest` | — | 7 | 17 (PR #5) · 26 (PR #7) · **42** after merges (06.12) |
| Translation check | — | OK | OK (175 keys × 3 languages, PR #7) |

## 8. Improvements made because of testing and feedback

| Finding | Source | Improvement |
|---|---|---|
| Disclaimer and privacy note not visible | TC-01, TC-10 | IMP-1, I-06 |
| Different levels on repeated runs | TC-07 | IMP-2: temperature 0 + fixed seed, deterministic ordering |
| Quote cut in the card | TC-11 | IMP-3: "Show full clause" |
| Live tests depended on one laptop | TC-02, TC-05 | A-3: `.env.example`, setup guide, shared key |
| Compare could freeze the server (45 s on 25k characters) | Code review S4-01 | Work budgets, bounded regexes (about 2.5 s worst case) |
| Live analysis failed (default model) | TC-18, INC-01 | Model switch, fallback chain, per-attempt logging (S4-06) |
| Compare result hard to understand; print headers reported as changes | User test 30.11 | S4-07: plain-language conclusion, noise filter, analysis-style layout |
| Wrong pairing after renumbering | Browser test TC-23 | Pair by heading first (S4-07) |
| Moved deadlines hidden as "formatting" | Review TC-24 | Dates and obligation words never treated as noise (S4-07) |
| Plan switch disabled on the live site | Live TC-28 | `DEMO_CHECKOUT=1` set on Render; lesson: check the Environment tab against `render.yaml` after every Blueprint change |
| Demo password too short / guessable | Live set-up | Minimum length enforced by the app (8+); plan: longer password shared privately, service restart on the defense morning |
