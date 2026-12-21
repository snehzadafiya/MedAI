# Verification and release notes

## Tested configurations

| Component | Coverage |
| --- | --- |
| PostgreSQL and pgvector | Schema migrations through `0002`, vector search, ownership checks and cascading deletes |
| Document indexing | Health Basics produced four page-level passages with 384-dimensional embeddings |
| Compact runtime | Quantized MiniLM retrieved page 1 for “How much sleep do adults need?” |
| Provider adapters | Mocked streaming responses from Gemini, OpenAI and Ollama |
| Frontend | Registration, chat, citation links, history, mobile layouts and theme selection |
| Deployment | Docker Compose configuration, Render Blueprint validation, [GitHub CI and image builds](https://github.com/snehzadafiya/MedAI/actions/runs/50034774528) |

## Public deployment

On December 18, 2026, [MedAI on Render](https://medai-snd2.onrender.com) deployed from `09fccc8` with Neon PostgreSQL. The first migration failed because asyncpg could not find a root certificate. Setting `PGSSLROOTCERT=/etc/ssl/certs/ca-certificates.crt` in Render enabled full TLS verification using the installed CA bundle. The local cloud Dockerfile now includes this default for new deployments.

Health, readiness, home, login, registration and chat routes returned HTTP 200. A synthetic account completed registration, sign-out, sign-in and refresh. The streaming endpoint answered the sleep question with a citation to Health Basics, page 1. Reloading the message history preserved the citation. The test conversation was deleted and the account signed out. One synthetic user named Deployment check remains in the database.

## Health library update

The local release adds the 18-page Health Guide and a searchable list of educational questions. Two documents indexed successfully with the compact runtime. A PostgreSQL integration test retrieved the expected page and source URL for all 18 fixed prompts. This measures exact questions, not unseen paraphrases. The test uses a mock prepared explanation, verifies privacy boundaries and checks that a treatment request receives no unsupported recommendation.

Gemini 3.1 Flash-Lite generated 18 drafts from the fixed public questions and summaries. The published answer file contains editorial revisions for accuracy and clarity. No visitor data was used.

The [live service](https://medai-snd2.onrender.com) previously deployed [commit 2867c21](https://github.com/snehzadafiya/MedAI/commit/2867c21fea0e30fddf70968ad73ac9ba6080acfd). Both [GitHub verification jobs](https://github.com/snehzadafiya/MedAI/actions/runs/50594172714) passed. Render required a manual deployment from main. Verify the active commit after future pushes.

The private demo adds 1,017 MedlinePlus topics, owner pass file access and live Gemini 3.1 Flash-Lite generation. Local verification included 46 backend tests, 5 frontend unit tests, the production build and browser tests with a simulated unlock. Three real Gemini requests covered migraine, a follow-up and comparison of two types of diabetes. This small check does not measure overall answer accuracy.

On Render, the first live check retrieved the headache source but an interrupted diabetes answer caused a follow-up to pick up the older topic. Regression tests now cover topic changes, rejection of invalid citations, replacement of incomplete streams with labeled excerpts and clearing stale context after rejected turns. Retest provider behavior when changing models or source data.

The public API returned the expected prepared answer, page and CDC link for all 18 fixed English questions over SSE. One saved chat was reloaded and its citation checked. Separate checks confirmed source excerpts for sleep, an evidence limitation for an unsupported treatment question and emergency guidance for an urgent scenario. The synthetic test conversations were cleared and the test user signed out. The account named Study guide deployment check remains.

## Retrieval quality

The [baseline evaluation](evaluation/REPORT.md) covers 15 cases using source excerpts. The correct page ranked first for all seven answerable questions. Some additional results came from unrelated pages. The test corpus contains one handout, so these measurements say little about performance on a larger library.

## Registered study access

Migration 0004 adds account consent and usage counters independent of chat history. Signed-in adult professionals in India can opt in to 20 requests per Pacific day. A shared daily cap protects the project. MedlinePlus remains available after exhaustion and visitors can browse the public summaries without creating an account. The older pass-file UI has been retired.

## Automatic chat routing

Registration now captures optional eligibility in one step. Each request rechecks consent and region. The server chooses the answer path and enforces daily limits. The chat shows medical references and omits provider controls. Existing accounts can manage consent in Settings.

## Hybrid answers

Migration 0005 preserves old consent and adds filtered question context. Eligible new signups can agree at registration. English spelling repair, Europe PMC review lookup and a general explanation fallback use the same 20-request daily allowance. Real API checks used public biology examples only. Automatic Google Search grounding was unavailable with the unbilled key. A manual Google link is available for uncited responses. Local verification passed 55 backend tests, 5 frontend tests and 6 browser tests.

## Unlisted medicines (local test)

Eligible users can ask general questions about medicines outside the topic vocabulary. Gemini receives screened wording with the original medicine spelling. Uncited explanations are labeled. In local tests two unlisted medicines received general answers, an invented name prompted clarification, and the dosage and overdose cases consumed no quota. The backend suite passed 59 tests. Clinical accuracy has not been validated.

## Split hosting

Netlify serves the UI and public library. Render hosts authentication, streaming and retrieval. Readiness checks retry on demand during cold starts. Legacy Render pages redirect to Netlify once the instance is awake. Share the direct Netlify link to skip the initial Render wake-up.

## Open work

- Evaluate multilingual accuracy and unseen questions. Monitor quota failures and account abuse. Age and professional purpose are self-declared.
- Expand the corpus and have qualified reviewers assess answers, citations and emergency handling.
- Isolate PDF parsing, test backup restoration and monitor resource limits before increasing traffic.
- Replace the process-local rate limiter before running multiple API replicas.

MedAI has no clinical validation or healthcare compliance audit.
