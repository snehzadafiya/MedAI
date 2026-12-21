## Netlify frontend and Render API

The public app runs at https://medai-snehzadafiya.netlify.app. Render serves the API at https://medai-snd2.onrender.com. After the instance wakes up, old page URLs return HTTP 308 to the matching Netlify route. Query strings are dropped for privacy. API endpoints, assets and Swagger remain on Render. The production hostname in frontend/src/services/connection.ts must match the trusted origin in deploy/start.py. Update both when moving domains. Do not allow arbitrary preview origins.

The static bundle includes the public topic summaries. On a visit or a request after idle, a shared readiness check retries for about two minutes. It never schedules idle pings. Read errors can be retried once. Writes and chat sends are never automatically replayed after gateway errors. Auth requests use the same-site proxy for HttpOnly refresh cookies. Account eligibility and streaming go directly to Render. Sign in again on the new domain.

To publish from the repository root with Node 24 and an authenticated Netlify CLI run the build command in netlify.toml, then netlify deploy --prod --no-build --dir frontend/dist --site medai-snehzadafiya. The CLI deployment is separate from GitHub pushes. Publish only frontend/dist. Check free usage limits before deploying.

# MedAI on Render and Neon

Render serves React and FastAPI from one HTTPS origin. Neon stores accounts, conversations, PDF files and embeddings in PostgreSQL. The first deployment starts with an empty database and imports the Health Basics handout. Your local accounts and chats stay on your computer.

## One-time setup

1. Create a new **Free** project in [Neon](https://console.neon.tech/). Choose Singapore if available. Use a dedicated database. In **Connect**, disable connection pooling. Copy just the direct PostgreSQL URL, without the surrounding shell command. Keep it private.
2. In [Render](https://dashboard.render.com/), choose **New → Blueprint**. Connect the GitHub repository and select `main`. Render reads [render.yaml](../render.yaml). Confirm one **Free** web service. Supply the direct URL as the secret `DATABASE_URL`. Render generates the signing secret and supplies the public HTTPS origin. Do not paste secrets in GitHub, screenshots or chat.
3. Deploy. The image builds React, verifies both MiniLM assets by checksum and starts a single Python process after applying migrations and queuing the teaching PDF. Wait for the live status, then open the assigned `onrender.com` URL. The first load after idle can take a minute.
4. Check `/api/v1/ready` for a ready status. Register using test details, leave eligibility unchecked and ask “How much sleep do adults need?” After indexing, check the citation for Health Basics, page 1. Sign out and back in to confirm persistence. Use synthetic questions only.
5. To provision an administrator, sign up first. Verify your signed-in account UUID from the authenticated `/api/v1/auth/me` response in your browser's Network panel. In Neon's SQL editor run the statement below using your own verified UUID and email. Confirm exactly one row returned. Sign in again. Never promote a stranger based on an unverified email alone.

```sql
UPDATE users SET role = 'admin'
WHERE id = 'YOUR-VERIFIED-ACCOUNT-UUID' AND email = 'your-lowercase-email'
RETURNING id;
```

## Limits and operation

- A [free Render service](https://render.com/docs/free) sleeps after inactivity and has a disposable filesystem. [Neon Free](https://neon.com/docs/introduction/plans) has usage limits. Monitor storage, compute and bandwidth, keep to the free plan and avoid uptime pings. Free hosting has no availability guarantee.
- The cloud image uses the [all-MiniLM-L6-v2 quantized ONNX graph](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/onnx) with 384-dimensional vectors. Use a new database or re-index when changing encoders. The cloud PDF limit is 4 MB. File data is separate from dashboard metadata and deleted with its document. Keep off-site backups before changing or removing the database.
- Render runs a single API worker. Password hashing and CPU embedding jobs are each serialized to bound memory. The worker wakes on uploads and retries. Health probes use the lightweight liveness route to avoid keeping Postgres active. Limits may be shared across clients behind a proxy.
- The demo indexes Health Basics and Health Guide. Open **Browse health questions** in a new chat to see indexed questions. The cloud launcher clears live model credentials. It never needs a Gemini key. The laptop's Ollama server stays private.
- The free configuration is intended for light traffic. Avoid personal health data. Check retrieval quality and safety independently before broader use. Test restoration, add abuse prevention and monitor provider quotas before enabling public model access.
- Continuous deployment waits for successful GitHub checks. Use Render logs to investigate build failures. Never include database URLs or credentials in issue reports.

## Educational demo

The owner can enable fresh Gemini 3.1 Flash-Lite explanations for general educational questions. The server matches topics and focus locally using names, aliases, prior citations and MiniLM vectors. The original consent sends public passages, predefined focus labels and language only. With permission for filtered questions, MedAI sends screened English wording, including unfamiliar medicine names to Google. Accepted wording may match what the user wrote. For follow-ups, topic keywords from the last answered question can be included. Automated filters cannot guarantee anonymization.

For difficult questions MedAI searches Europe PMC by topic keywords and may include up to two attributed CC BY review abstracts in the prompt. The numbered citations identify passages. Check each claim against the cited text. If no passage answers the question, Gemini may give a labeled general explanation without citations. A manual Google link searches NIH, WHO and CDC sites. No Google results are scraped or automatically retrieved. The vocabulary limits automatic Europe PMC lookups and supports local spelling suggestions. It no longer gates Gemini. Non-English input retains local topic and intent matching. Messages and generated answers are saved in MedAI. Keep sensitive information out of chat.

1. Verify eligibility under [Google's terms](https://ai.google.dev/gemini-api/terms) and confirm an unbilled project. The live demo is for signed-in adults in India evaluating MedAI professionally. Unpaid inputs and outputs may be reviewed or used to improve Google's services. Age and purpose are self-declared. Use a trusted edge that replaces the country header and blocks direct traffic.
2. With the local key in the ignored `.env`, run `python scripts/seal_study.py --unbilled-project` once. Set private Render variables `STUDY_ENVELOPE` from MedAI-envelope.env and `STUDY_SERVER_KEY` to the contents of MedAI-private.key. Together these are equivalent to the API key. Keep both private. Remove either to disable live generation.
3. Run alembic upgrade head from backend for migration 0005. Existing opt-ins can allow filtered questions under AI and privacy. New users can confirm eligibility at registration. Existing users can review or withdraw consent under Settings → Preferences and privacy. Consent persists until withdrawn. Each account gets up to 20 requests per Pacific day. PostgreSQL reserves an account slot and a shared slot together before dispatch. Regenerations, cancellations after reservation and provider failures count. Rejected questions and local retrieval do not. The shared daily ceiling `STUDY_DAILY_BUDGET` defaults to 100. Google may enforce lower limits. The UI shows the reset in browser local time. Deleting chats or toggling consent does not reset the count. Multiple accounts can still exhaust shared capacity.
4. Chat routes eligible requests automatically. Check linked sources. Relevance and citation checks cannot establish medical accuracy. At the daily limit, chat continues with cited excerpts. Remove the variable and redeploy to disable access. Revoke the Google key if compromised.

## Preparing educational answers

The optional study guide uses precomputed text. Selecting a prepared guide makes no live request. The preparation script sends fixed public questions and original summaries from the page register. Never supply private data or request medical advice.

1. Confirm an eligible project **without Cloud Billing** in Google AI Studio and check [model availability and free quota](https://ai.google.dev/gemini-api/docs/pricing). Put its key in the local ignored `.env` as `GOOGLE_API_KEY`. Leave `GEMINI_LIVE_CHAT=false`.
2. From the repository root with backend dependencies installed, run `python scripts/prepare_lessons.py --unbilled-project`. The flag confirms your check. The script cannot inspect billing. It sends a single Gemini 3.1 Flash-Lite request. Errors do not overwrite published text.
3. Check each draft against the corresponding source, keeping the original page order. Reject unsafe text, missing qualifications and unsupported claims. Only after review, copy `lessons.draft.json` to `data/lessons.json`. Publish only the reviewed file. Remove the local key when finished.
4. After deployment, test an English guide question using an account without live generation. The matched PDF page is required. Other questions use source excerpts or an evidence warning. Changes to the source register invalidate prepared explanations. Missing reviewed text falls back to retrieval.
