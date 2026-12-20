# MedAI on Render and Neon

Render serves React and FastAPI from one HTTPS origin. Neon stores accounts, conversations, PDF files and embeddings in PostgreSQL. The first deployment starts with an empty database and imports the Health Basics handout. Your local accounts and chats stay on your computer.

## One-time setup

1. Create a new **Free** project in [Neon](https://console.neon.tech/). Choose Singapore if available. Use a dedicated database. In **Connect**, disable connection pooling. Copy just the direct PostgreSQL URL, without the surrounding shell command. Keep it private.
2. In [Render](https://dashboard.render.com/), choose **New → Blueprint**. Connect the GitHub repository and select `main`. Render reads [render.yaml](../render.yaml). Confirm one **Free** web service. Supply the direct URL as the secret `DATABASE_URL`. Render generates the signing secret and supplies the public HTTPS origin. Do not paste secrets in GitHub, screenshots or chat.
3. Deploy. The image builds React, verifies both MiniLM assets by checksum and starts a single Python process after applying migrations and queuing the teaching PDF. Wait for the live status, then open the assigned `onrender.com` URL. The first load after idle can take a minute.
4. Check `/api/v1/ready` for a ready status. Register using test details, choose **Source excerpts** and ask “How much sleep do adults need?” After indexing, check the citation for Health Basics, page 1. Sign out and back in to confirm persistence. Use synthetic questions only.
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

## Private developer demo

The owner can enable fresh Gemini 3.1 Flash-Lite explanations for general educational questions. The server matches topics and focus locally using names, aliases, prior citations and MiniLM vectors. Only selected public MedlinePlus summaries, predefined focus labels and a language are sent to Google. This limits how well the model can understand nuance, especially in multilingual follow-ups. Messages and generated answers are saved in MedAI. Keep sensitive information out of chat.

1. Verify eligibility under [Google's terms](https://ai.google.dev/gemini-api/terms) and confirm an unbilled project. This demo is restricted to the adult developer in India. Unpaid inputs and outputs may be reviewed or used to improve Google's services.
2. With the local key in the ignored `.env`, run `python scripts/seal_study.py --unbilled-project` once. In Render add only the encrypted `STUDY_ENVELOPE` variable from the generated MedAI-envelope.env and deploy. Keep both output files private and outside the repository.
3. Sign in, open Settings, select **Unlock private Gemini** and choose MedAI-private.key. Confirm eligibility and select **Enable live Gemini**. Anyone with the pass file and a signed-in account could unlock the service. Keep it private. Access expires after eight hours. Lock it from the same menu or sign out to clear the browser cookie.
4. Select **Gemini · live** for open-ended study questions. Check linked sources. Relevance and citation checks cannot establish medical accuracy. Quota failures can return labeled source excerpts. Remove the variable and redeploy to disable access. Revoke the Google key if compromised.

## Preparing educational answers

The optional Gemini study guide uses precomputed text. No visitor can trigger a Gemini request. The model only receives the fixed public questions and original summaries in the page register. Search, accounts, chat history and uploaded PDFs stay out of this step. Anyone using the tool must meet [Google's terms](https://ai.google.dev/gemini-api/terms), including age and regional restrictions. Never supply private data or request medical advice.

1. Confirm an eligible project **without Cloud Billing** in Google AI Studio and check [model availability and free quota](https://ai.google.dev/gemini-api/docs/pricing). Put its key in the local ignored `.env` as `GOOGLE_API_KEY`. Leave `GEMINI_LIVE_CHAT=false`.
2. From the repository root with backend dependencies installed, run `python scripts/prepare_lessons.py --unbilled-project`. The flag confirms your check. The script cannot inspect billing. It sends a single Gemini 3.1 Flash-Lite request. Errors do not overwrite published text.
3. Check each draft against the corresponding source, keeping the original page order. Reject unsafe text, missing qualifications and unsupported claims. Only after review, copy `lessons.draft.json` to `data/lessons.json`. Publish only the reviewed file. Remove the local key when finished.
4. After deployment, select **Gemini · study guides** and an English library question. The matched PDF page is required. Other questions use source excerpts or an evidence warning. Changes to the source register invalidate prepared explanations. Without valid reviewed text, the Gemini guide option stays hidden.
