# INC-01: Live analysis failed on Render (Gemini model unavailable)

| Field | Value |
|---|---|
| ID | INC-01 |
| Date | Mon 30.11.2026 (Sprint 4) |
| Environment | Production demo on Render (free plan, Docker), branch `main` |
| Severity | **High**: core feature (US2–US4 analysis) unusable on the live site |
| Status | Workaround: config change on Render. Permanent fix: card **S4-06** (PR to `main`) |
| Detected by | Manual smoke test after the first Render deploy (S4-02) |
| Related | S4-02 Deploy, S4-06 Fallback fix, TC-02 / TC-05 (analysis starts), TC-15 (Low level) |

## 1. What happened

After the first deploy to Render, every analysis on the live site failed. The user saw the generic error:

> RU: "Сервис ИИ сейчас не смог обработать документ. Повторите попытку через несколько минут."
> EN: "The AI service couldn't process this document right now. Please try again in a few minutes."

This is the `ai_failed` message (HTTP 502). The rest of the service looked healthy: `GET /api/health` kept returning `200 OK`.

## 2. Impact

- No contract could be analysed on the public URL: example, pasted text and uploaded files all failed.
- OCR of scanned PDFs was also affected, because it uses the same Gemini model.
- Compare was not affected: it is rule-based and makes no AI call for text files.
- No data was lost and nothing was stored. The request failed after about 110 s, each time.

## 3. Timeline (30.11.2026)

1. **Deploy.** The Render Blueprint created the `clausecheck` web service from `render.yaml`. Health checks pass.
2. **Detection.** The first manual test ("See Example Analysis") shows the `ai_failed` error.
3. **First look at the logs.** Render logs show:
   ```
   gemini-3.6-flash unavailable; retrying with fallback: gemini-2.5-flash-lite
   Gemini request failed: NoneType: None
   ```
4. **First workaround (did not work).** We set `GEMINI_MODEL=gemini-2.5-flash` and `GEMINI_TIMEOUT_SECONDS=40` on Render. The error stayed the same.
5. **Diagnosis.** We called the Gemini API directly with the team's key from a developer laptop and tested each model (section 4).
6. **Working workaround.** We set `GEMINI_MODEL=gemini-3.5-flash-lite` on Render (configuration only, no code change), then redeployed.
7. **Permanent fix.** Card S4-06 was opened to make the model fallback reliable and the logs useful.

## 4. Diagnosis

Direct calls with the team's API key (prompt: "Reply with the word OK", 40 s timeout):

| Model | Result | Time |
|---|---|---|
| `gemini-3.6-flash` (our default) | ❌ `504 DEADLINE_EXCEEDED` | 39.5 s |
| `gemini-2.5-flash` | ❌ `404 NOT_FOUND`: "no longer available to new users" | 0.2 s |
| `gemini-2.5-flash-lite` (our automatic fallback) | ❌ `404 NOT_FOUND`: "no longer available to new users" | 0.1 s |
| `gemini-3.8-flash` | ❌ `503 UNAVAILABLE`: "high demand" | 2.0 s |
| **`gemini-3.5-flash-lite`** | ✅ OK | 0.8 s |
| `gemini-3.1-flash-lite` | ✅ OK | 1.7 s |
| `gemini-3-flash-preview` | ✅ OK | 1.2 s |

A full real analysis with `gemini-3.5-flash-lite` (our prompt, JSON schema, sample `freelance-agreement.txt`):

| Language | Time | Flags | Risk levels |
|---|---|---|---|
| EN | 4.2 s | 8 | 4 High, 4 Medium |
| RU | 4.5 s | 7 | 6 High, 1 Medium |

## 5. Root cause

**External (Google):**
- Our default model `gemini-3.6-flash` was timing out (504) even on a trivial prompt.
- The 2.5 models are still returned by `models.list()`, but they answer 404 for new API keys.

**Internal (our code). This is why one slow model took down the whole feature:**
1. **The time budget went entirely to the primary model.** Each call could wait 60 s, and retries add 2/4/8 s back-off, so the primary model used up the whole 110 s analysis deadline. The fallback model was then never actually called.
2. **The fallback was a single model, chosen from `models.list()`.** It picked `gemini-2.5-flash-lite`, which is listed but closed to new keys (404). There was no second candidate.
3. **The real error was lost.** When the fallback had no time left it returned "no error", and that overwrote the primary model's 504. The log therefore said `NoneType: None`.
4. **Failed attempts were not logged one by one,** so the cause was not visible in Render's logs.
5. **The health check does not cover Gemini.** `/api/health` stayed green while the core feature was down.

Why our first workaround failed: we chose `gemini-2.5-flash` from memory, without testing it against our key first. It is one of the models closed to new keys.

## 6. Resolution

| Step | Change | Code change? | Status |
|---|---|---|---|
| Workaround | Render → Environment: `GEMINI_MODEL=gemini-3.5-flash-lite`, `GEMINI_TIMEOUT_SECONDS=40` | No | Verified locally with the real API (section 4). **On Render: ☐ verified on ____ by ____** |
| Permanent fix (S4-06) | Default model `gemini-3.5-flash-lite`. The primary model may use only part of the time budget. Ordered fallback chain (`GEMINI_FALLBACK_MODELS`, default `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview`); models answering 404 are skipped for 10 minutes. Extra models are discovered only after the configured ones fail; discovery is time-limited (≤ 5 s) and cached for 10 minutes. Every failed attempt is logged with its real cause. Call timeout 40 s | Yes, PR to `main` with tests (Gemini mocked) | In review |

### Real-API check of the S4-06 code (30.11.2026, developer laptop, team key)

Full analysis of `samples/freelance-agreement.txt` (EN) through the new fallback chain. The broken models were forced in as the primary model on purpose:

| Scenario | Primary model | What happened (from the new per-attempt logs) | Result |
|---|---|---|---|
| A: default | `gemini-3.5-flash-lite` | No failed attempts | ✅ 4.2 s, 8 flags |
| B: primary overloaded | `gemini-3.6-flash` | 4 attempts → `503 UNAVAILABLE` ("high demand"), each logged → fallback `gemini-3.1-flash-lite` | ✅ 31.4 s, 7 flags |
| C: primary retired | `gemini-2.5-flash` | 1 attempt → `404 NOT_FOUND`, no retry → fallback `gemini-3.1-flash-lite` → `503` (a fallback gets one retry) → answer | ✅ 8.2 s, 7 flags |

Before S4-06, scenarios B and C ended in HTTP 502 with the log line `Gemini request failed: NoneType: None`.

**Run 2, after the review fixes (same day, later).** By then several Gemini models were timing out at once:

| Scenario | What happened | Result |
|---|---|---|
| A: default | `gemini-3.5-flash-lite` answered directly | ✅ 4.3 s, 8 flags |
| B: primary `gemini-3.6-flash` | 3× `503`, then `504` → `gemini-3.1-flash-lite` `504` (21.6 s) → `gemini-3-flash-preview` `504` (11.2 s) → time budget used up | ❌ 99.2 s, `ai_failed`, **but the log shows the real cause** (`ServerError: 504 DEADLINE_EXCEEDED`), not `NoneType` |
| C: primary `gemini-2.5-flash` | `404` → `3.1-flash-lite` `503` + `504` → `3-flash-preview` `504` → discovery: `2.5-flash-lite` `404` → `gemini-3.5-flash-lite` answered | ✅ 79.5 s, 8 flags |

**What we learned from run 2:** the model that answered reliably (`gemini-3.5-flash-lite`) was not in the default fallback list. It was only reached through discovery, too late in B. We therefore put it first in `GEMINI_FALLBACK_MODELS` (it is skipped automatically when it is already the primary).

**Run 3, final S4-06 code** (fallback order `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3-flash-preview`):

| Scenario | What happened | Result |
|---|---|---|
| A: default | `gemini-3.5-flash-lite` answered directly | ✅ 4.1 s, 8 flags |
| B: primary `gemini-3.6-flash` | `504` (39.4 s), then read timeout (24.6 s) → its 60 % share is used up → `gemini-3.5-flash-lite` | ✅ 69.9 s, 8 flags (was ❌ 99.2 s in run 2) |
| C: primary `gemini-2.5-flash` | `404`, no retry → `gemini-3.5-flash-lite` | ✅ 4.2 s, 8 flags (was 79.5 s in run 2) |

## 7. Verification checklist (fill in after the Render deploy)

| Test | Expected | Result |
|---|---|---|
| See Example Analysis (EN) | Flags with explanations and risk levels, < 30 s | ☐ |
| Same in RU and KK | Explanations in the selected language | ☐ |
| Upload a DOCX contract (TC-02) | Analysis completes | ☐ |
| Paste contract text (TC-05) | Analysis completes | ☐ |
| Upload a scanned PDF (OCR) | OCR notice and analysis complete | ☐ |
| Compare two versions | Changes listed (no AI call) | ☐ |
| Render logs during these tests | No `Gemini request failed` lines | ☐ |

## 8. Lessons learned and preventive actions

| # | Lesson | Action | Owner | Card |
|---|---|---|---|---|
| 1 | A green health check does not mean the product works | Run a real smoke test (one live analysis) after every deploy; add it to the Definition of Done for deployment | Altynbek M. | DoD |
| 2 | Models are retired or overloaded without warning | Primary model and fallback list are configurable (`GEMINI_MODEL`, `GEMINI_FALLBACK_MODELS`); the fallback skips models that answer 404 | Makhambet Y. | S4-06 |
| 3 | One slow model must not use the whole time budget | The primary model is limited to a share of the deadline, so the fallback always gets a real attempt | Makhambet Y. | S4-06 |
| 4 | Logs must show the real cause | Log every failed attempt (model, status, message, time); never overwrite the error with "none" | Makhambet Y. | S4-06 |
| 5 | Test a workaround before applying it | Check model availability with the real key before changing production config | Whole team | Retro |

**Tech debt:** a "deep" health check that calls Gemini (rate-limited, cached for a few minutes) would make outages like this visible on the Render dashboard (TD-10).

**Follow-up:** in the runs above, `gemini-3.5-flash-lite` produced **no Low risk levels**. That is the same symptom as TC-15. Low-level calibration must be re-tested on the new model in S4-04.

## 9. Ready-to-paste rows

**Issue Log**

| ID | Type | Problem | Priority | Owner | Status / resolution |
|---|---|---|---|---|---|
| INC-01 | Incident | Live analysis on Render failed (502) for every request: default Gemini model timed out, automatic fallback picked a retired model, and the time budget was used up before the fallback ran | High | Makhambet Y. | Workaround: model switched by configuration (`gemini-3.5-flash-lite`). Permanent fix: S4-06 (budget split, fallback chain, per-attempt logging) |

**Test case**

| ID | Feature | Test steps | Expected result | Actual result | Result |
|---|---|---|---|---|---|
| TC-18 | Deployment | On the public Render URL click "See Example Analysis" | Analysis completes with flags | Before fix: HTTP 502 `ai_failed` after about 110 s. After switching the model: ☐ | Fail → ☐ |
