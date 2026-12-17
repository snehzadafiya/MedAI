# MedAI

A medical information assistant that searches a curated PDF library, answers questions with page references and lets readers inspect the underlying text. Run a CPU-only retrieval demo without a provider account or configure Gemini, OpenAI or Ollama for generation.

**For education only.** MedAI can miss emergencies and give incomplete or incorrect answers. It cannot diagnose, prescribe or replace professional care. In an emergency, contact local emergency services immediately. The project has no clinical validation, certification or verified healthcare compliance.

![MedAI desktop landing page](docs/screenshots/landing.png)

[Architecture](ARCHITECTURE.md) · [Evaluation report](evaluation/REPORT.md) · [Sources](data/SOURCES.md) · [Development status](DEVELOPMENT_STATUS.md)

## What you can do

- Open **Try an example** before signing in. Switch between three illustrated topics, expand the handout citation and follow the CDC source link. These are curated examples. Continuing in chat places the question in the composer for you to review.
- Press **Ctrl+K** or **⌘K** to search saved chats. Select an inline citation number to jump to its source. With a connected model, select a response language in the composer.

- Ask follow-ups in a persistent chat, switch configured providers, stop generation, regenerate the latest response and rate answers. Select English, Hindi or Gujarati in Settings. The UI labels are English.
- Trace a numeric reference to its original page and passage. Search, rename, resume, export or delete your own conversations. Manage your profile, password, language and theme.
- Upload multiple reviewed PDFs as an administrator. Track individual jobs, detect duplicates, inspect extracted chunks, retry failed jobs and remove files with their vectors.
- Review aggregate latency, retrieval, volume, outcomes, provider use and feedback without a transcript browser. Manage account status and roles.
- Reproduce retrieval and safety checks without sending data to an external LLM.

## Quick start with Docker

Use Docker Desktop with Linux containers and Compose v2, or Docker Engine with Compose. Use Python 3.11+ for the one-time secret generator. A network connection is needed for packages, images and the first model download. No GPU is required.

From this directory on Windows with uv installed, run the following. If you already have Python, substitute `python scripts/configure.py` for the first line.

~~~powershell
uv run --no-project --python 3.12 scripts/configure.py
docker compose up --build -d
docker compose ps
docker compose exec backend python -m app.seed
docker compose exec backend python -m app.admin
~~~

The configuration script creates a private `.env` with random credentials on first use. If `.env` already exists, the script leaves it unchanged and exits successfully. You can skip this step on later runs.

For foreground startup use `docker compose up --build` and run the seed and administrator commands in another terminal after the backend is healthy. The API entrypoint applies migrations before serving. The sample import is idempotent and optional. The administrator command prompts for a new email, name and password. Public registration always creates ordinary users.

Open [MedAI](http://localhost:8080), [Swagger](http://localhost:8000/docs) or [OpenAPI JSON](http://localhost:8000/openapi.json). Log in as the administrator, open the profile menu and choose **Admin dashboard → Knowledge base**. Wait for Health Basics to show **ready**. Choose **Source excerpts** in chat and ask “How much sleep do adults need?” Expand the citation to inspect page 1. Without this sample or another indexed PDF, normal questions will return an evidence limitation.

Use `docker compose stop` to stop services and `docker compose up -d` to restart. Database, documents and weights have separate persistent volumes. Removing volumes destroys their contents.

## Screenshots

These are actual Chromium captures with synthetic accounts and a real local database. The overview reflects requests made during browser verification. The source excerpts view uses no generative model.

![Start a conversation with an illustrated topic](docs/screenshots/welcome.png)
![Retrieved passage in a persistent chat](docs/screenshots/chat.png)
![Administrator overview](docs/screenshots/admin.png)

[Sign-in screen](docs/screenshots/login.png) · [Knowledge base](docs/screenshots/documents.png)

<img src="docs/screenshots/mobile.png" alt="Phone landing page" width="300"> <img src="docs/screenshots/chat-mobile.png" alt="Phone chat in dark mode" width="300">

## Stack

| Layer | Implementation |
| --- | --- |
| Client | React 19, Vite, TypeScript, Tailwind CSS, Lucide, React Router, Axios, React Markdown, remark-gfm and Recharts |
| API | Python 3.11+, FastAPI, Pydantic, httpx, POST streaming with SSE |
| Retrieval | PyMuPDF, LangChain text splitting and prompts, Hugging Face Sentence Transformers, CPU PyTorch, pgvector cosine HNSW |
| Data | PostgreSQL 17, SQLAlchemy 2 async sessions, asyncpg and Alembic |
| Identity | Argon2id, short-lived JWTs, rotating hashed refresh sessions and role checks |
| Delivery | Docker Compose, Nginx, GitHub Actions, Pytest, Vitest and Playwright |

## System architecture

~~~mermaid
flowchart LR
    U[Reader] --> UI[React client]
    A[Administrator] --> UI
    UI -->|REST and streamed POST| API[FastAPI]
    API --> Auth[JWT and role checks]
    Auth --> DB[(PostgreSQL + pgvector)]
    API --> RAG[Retrieval and safety]
    RAG <--> DB
    RAG --> LLM[Gemini / OpenAI / Ollama]
    LLM --> Gate[Output and reference checks]
    RAG -->|Excerpts| Gate
    Gate -->|SSE| UI
    API --> Jobs[Document queue]
    Jobs --> PDF[PyMuPDF and MiniLM]
    PDF --> DB
~~~

## Data model

~~~mermaid
erDiagram
    USERS ||--o{ REFRESH_SESSIONS : authenticates
    USERS ||--o{ CONVERSATIONS : owns
    CONVERSATIONS ||--o{ MESSAGES : contains
    USERS o|--o{ DOCUMENTS : uploads
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : contains
    DOCUMENT_CHUNKS ||--o{ MESSAGE_CITATIONS : supports
    MESSAGES ||--o{ MESSAGE_CITATIONS : references
    USERS ||--o{ FEEDBACK : submits
    MESSAGES ||--o{ FEEDBACK : receives
    USERS {
      uuid id PK
      string email UK
      string role
      boolean active
    }
    DOCUMENTS {
      uuid id PK
      string file_hash UK
      string processing_status
    }
    DOCUMENT_CHUNKS {
      uuid id PK
      uuid document_id FK
      int page_number
      vector embedding
    }
    MESSAGE_CITATIONS {
      uuid message_id FK
      uuid document_chunk_id FK
      int citation_index
      float similarity_score
    }
~~~

The [schema](backend/app/models/__init__.py) and [initial migration](backend/alembic/versions/0001_initial.py) define the complete fields, UUIDs, uniqueness, cascades and indexes.

## How retrieval works

~~~mermaid
flowchart TD
    Upload[Check file, hash and permissions] --> Pages[Normalize each page]
    Pages --> Split[Recursive split 800 tokens / 150 overlap]
    Split --> Embed[Batch and pool MiniLM windows]
    Embed --> Store[(Ready chunks with 384D vectors)]
    Ask[Question] --> Check{Safety gate}
    Check -->|Urgent or restricted| Fixed[Localized safety message]
    Check -->|General| Search[Bounded memory and query embedding]
    Search --> Store
    Store --> Match{Relevant pages?}
    Match -->|No| Abstain[Explain insufficient evidence]
    Match -->|Yes| Context[Ranked evidence with numbered IDs]
    Context --> Generate[LLM or exact excerpt]
    Generate --> Validate[Filter output and resolve citations]
    Validate --> Save[Stream text and persist answer]
~~~

## Native Windows development

Prerequisites are Git, Node.js 24 with npm, Python 3.12 or uv, and PostgreSQL with [pgvector](https://github.com/pgvector/pgvector) installed for the matching server version. A short checkout path helps Windows tooling. Add PostgreSQL's bin directory to PATH. The following uses a dedicated database and a password set interactively. The database administrator must allow the vector extension. Skip role and database creation if already provisioned.

~~~powershell
uv run --no-project --python 3.12 scripts/configure.py
createuser -U postgres --login --pwprompt medai
createdb -U postgres -O medai medai
psql -U postgres -d medai -c "CREATE EXTENSION IF NOT EXISTS vector;"
~~~

Set `POSTGRES_PASSWORD` in `.env` to the password you chose for medai. Alternatively supply a URL with the `postgresql+asyncpg://` scheme and a URL-encoded password. For a non-default port, use that URL. Use a separate API terminal from the repository root.

~~~powershell
Set-Location backend
uv venv --python 3.12
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m app.admin
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

In a second terminal from the root, run the client. The Vite proxy forwards API calls to the local server.

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
~~~

Open [localhost:5173](http://localhost:5173). The first model download may take several minutes. The defaults use four CPU threads and embedding batches of 16. Reduce batch size for a memory-constrained laptop. Keep one Uvicorn worker. Local inference can be considerably slower than retrieval.

## Configuration

Start from [.env.example](.env.example). No provider key is required for source excerpts. Keep the file outside version control and never put secrets in Vite variables.

| Variables | Meaning |
| --- | --- |
| POSTGRES_HOST, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB | Native defaults target localhost and medai. Compose supplies database as the host. |
| DATABASE_URL | Optional override, including for remote Postgres. Leave empty with the bundled database. |
| JWT_SECRET_KEY, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS | Random signing secret of at least 32 characters, 15 minutes and 7 days by default. |
| CORS_ORIGINS, COOKIE_SECURE | Exact comma-separated origins and HTTPS-only cookie flag. Set true behind TLS. |
| LLM_PROVIDER, LLM_MODEL | Preferred provider and optional model override for that provider. Leave the override blank to use the individual model settings. |
| GOOGLE_API_KEY, GEMINI_MODEL | Gemini is preferred when configured. Default model alias is gemini-flash-latest. |
| OPENAI_API_KEY, OPENAI_MODEL | Optional OpenAI Chat Completions model. |
| OLLAMA_BASE_URL, OLLAMA_MODEL | Blank disables local generation. Use a trusted private endpoint. |
| EMBEDDING_MODEL, EMBEDDING_DIMENSION | sentence-transformers/all-MiniLM-L6-v2 and 384. Set before migration. |
| RAG_TOP_K, MIN_SIMILARITY | Four candidates and 0.38 cosine threshold. Calibrate for your library. |
| CHUNK_SIZE, CHUNK_OVERLAP, BATCH_SIZE, CPU_THREADS | 800, 150, 16 and 4. Changes affect future indexing. |
| MAX_UPLOAD_SIZE_MB, UPLOAD_DIR | 20 MiB per PDF, local uploads directory or Compose volume. |
| REQUEST_TIMEOUT, RATE_LIMIT | 90 seconds per turn and 100 API calls per IP per minute. Sensitive routes have a lower cap. |

Restart the backend when settings change. With Compose run `docker compose up -d --force-recreate backend frontend`. The configured provider list is server-derived. A key's presence does not verify model availability. For generation use [Gemini streaming](https://ai.google.dev/api/generate-content), [OpenAI chat completions](https://platform.openai.com/docs/api-reference/chat/create) or [Ollama chat](https://docs.ollama.com/api/chat). Choose a model available to your account.

For local Ollama, install it, run `ollama pull gemma3:4b`, and ensure its service is running. Use `ollama serve` if needed. Set `LLM_PROVIDER=ollama`, leave `LLM_MODEL` blank, and set `OLLAMA_BASE_URL=http://127.0.0.1:11434` for native use. In Docker use `http://host.docker.internal:11434` with a host service reachable from Docker. Keep it off public networks. The default excerpt mode needs much less memory.

## API reference

Versioned endpoints start at `/api/v1`. Supply `Authorization: Bearer <access_token>` for protected requests. Refresh and logout require the refresh cookie and `X-MedAI: 1` header. Browser origins must be explicitly allowed. Use the [interactive docs](http://localhost:8000/docs) for payload schemas.

| Area | Operations |
| --- | --- |
| Accounts | POST /auth/register, /auth/login, /auth/refresh, /auth/logout and /users/change-password. GET /auth/me and /users/profile. PATCH /users/profile. |
| Chat | GET /providers. POST /chat or /chat/stream with question, optional conversation_id, provider, language, document_id, page_number and regenerate. POST /messages/{id}/feedback. |
| History | GET, POST or DELETE /conversations. GET, PATCH or DELETE /conversations/{id}. GET /conversations/{id}/messages. |
| Library | POST /admin/documents/upload with multipart file, source_license and optional source_url. GET /admin/documents. GET or DELETE /admin/documents/{id}. POST /admin/documents/{id}/reindex. |
| Administration | GET /admin/analytics and /admin/users. PATCH /admin/users/{id}. |
| System | GET /health and /ready. Swagger at /docs. |

List endpoints accept limit and offset. Chats, users and documents accept q. The chat client decodes JSON SSE events and handles cancellation using AbortController. See [the implementation](frontend/src/services/api.ts).

## Tests and evaluation

Use a dedicated empty database ending in `_test` with pgvector. Database integration tests skip otherwise. From backend with the virtual environment activated, run the following after creating the database and extension using the same steps as above. Leave DATABASE_URL unset or override it to point at this database.

~~~powershell
$env:POSTGRES_DB = "medai_test"
python -m alembic upgrade head
python -m alembic check
ruff check .
ruff format --check .
python -m pytest -q
python -m app.seed
python -m uvicorn app.main:app --no-access-log
~~~

Run the browser suite against that API after indexing completes. Playwright launches Vite if needed. Use an isolated database because browser tests create synthetic accounts.

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run check
npm.cmd test
npm.cmd run build
npx.cmd playwright install chromium --only-shell
npm.cmd run e2e
~~~

For evaluation use a separate `medai_eval` database. From backend in an activated environment run the following.

~~~powershell
$env:POSTGRES_DB = "medai_eval"
python -m alembic upgrade head
python ../evaluation/evaluate.py
~~~

Measured locally with the bundled PDF, 15/15 outcome checks passed, top-1 reference retrieval was 7/7, mean context precision was 0.7857, and warm mean chat latency was 71.34 ms. This was a small source-excerpt evaluation. See [the full methodology](evaluation/REPORT.md) and [actual JSON](evaluation/results.json). Provider protocol tests use mocks. [CI](.github/workflows/ci.yml) checks the code, runs PostgreSQL integration tests and browser flows, and builds both images.

## Deployment

For a portfolio site on a free Render web service backed by Neon Postgres, follow [the cloud deployment guide](docs/HOSTING.md). The included Blueprint builds one same-origin service and uses a quantized MiniLM model. The site can wake on a visit with your computer off. By default it quotes retrieved evidence with page references. Enable a cloud language model separately if needed.

For a single host, run Compose behind an HTTPS reverse proxy pointing at the frontend. Keep ports 8000 and 5432 private. Disable proxy buffering for SSE. Use exact production origins and secure cookies. Back up PostgreSQL and documents together. Test restoration and migrations before release.

For managed hosting, provision [Neon with pgvector](https://neon.com/docs/extensions/pgvector) and enable vector with a migration role. Use the provider's direct TLS connection string adapted to SQLAlchemy asyncpg. Deploy the backend Dockerfile with the repository as its build context. On [Render](https://render.com/docs/disks), mount a persistent disk under /srv/uploads and configure UPLOAD_DIR accordingly. Keep a single API replica, configure secrets through the host and run Alembic before startup. Deploy the frontend Dockerfile from frontend, replacing the internal backend upstream in nginx.conf with the actual private API host. Keep frontend and API under one browser origin. Restrict trusted proxy headers at the network edge. These cloud steps have not been exercised here.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| No evidence | Verify a ready document, matching embedding model and supported language. Check threshold before tuning. |
| Failed upload | Check duplicate hashes, PDF text layer, source license, encryption, page limit, storage and model access. Retry only failed jobs. |
| Missing vector extension | Install pgvector for the exact PostgreSQL major version, enable it in the target database and rerun migrations. |
| Dimension mismatch | Plan a new migration and re-embed into a compatible column. Changing environment settings alone will not alter existing vectors. |
| Sign-in loop | Use a consistent host, verify CORS_ORIGINS, cookie security, system clock and secret stability. |
| Delayed stream | Check buffering, model startup and timeouts. Generation streams after complete lines pass checks. |
| Provider errors | Verify API quota, configured model and endpoint reachability. Use source excerpts to isolate retrieval. |

## Privacy and limitations

Chat history is persisted until deleted. Avoid personal identifiers and patient information. Cloud providers can receive questions, recent context and retrieved passages. Administrators can manage the library and accounts. Infrastructure operators with database access remain privileged. Neither the safety patterns nor source checks guarantee medical accuracy. PDFs need human review. No OCR is included. The starter corpus is intentionally narrow.

Next priorities are independent multilingual evaluation, clinical review, isolated parser workers, better semantic support checks, distributed throttling and retention controls. Read [the operational boundaries](ARCHITECTURE.md) before public use.

## License

Project code uses [AGPL-3.0-only](LICENSE). Review the terms of each dependency and model before redistribution. The educational handout has its own [source and license record](data/SOURCES.md). References to CDC material imply no endorsement by CDC, ATSDR, HHS or the U.S. Government.
