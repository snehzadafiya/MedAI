# Development plan

1. Inspect the workspace, scaffold an isolated monorepo and install CPU dependencies.
2. Define the PostgreSQL schema, constraints, pgvector HNSW index and migration.
3. Implement short-lived access tokens, rotating sessions, account controls and authorization.
4. Build validated background PDF ingestion, token windows and filtered cosine retrieval.
5. Wire provider streaming, memory and evidence checking.
6. Design the responsive landing, authentication and streaming chat views.
7. Add durable history, export, feedback and settings.
8. Add administrator indexing controls, account management and aggregate analytics.
9. Exercise safety boundaries, harden the API and measure a licensed evaluation set.
10. Test with isolated PostgreSQL and browsers, inspect screenshots, package and document.

## Implemented

All ten implementation phases have code and documentation. The original workspace was empty. The repository includes the API, SPA, asynchronous indexing worker, migrations, CI definitions, Docker configuration, source register, screenshots, regression dataset and measured results.

## Local verification

| Check | Observed result |
| --- | --- |
| Database | Isolated PostgreSQL 17.10 with pgvector 0.8.6. Fresh upgrade to 0001 succeeded. Alembic check detected no pending model changes. |
| Ingestion | The four-page sample reached ready with four 384-dimensional MiniLM vectors on CPU. |
| Backend | 32 Pytest tests passed with the compact cloud profile, compiled UI and isolated PostgreSQL/pgvector. Ruff passed. The sample sleep query retrieved Health Basics page 1. |
| Provider adapters | HTTP transport mocks for Gemini, OpenAI and Ollama passed. No paid API requests. |
| Client | Five Vitest tests passed. Prettier, TypeScript and Vite production build passed. npm audit reported zero production dependency findings at the time of the run. |
| Browser | Four Playwright Chromium flows passed twice against the test API. Checked layout widths from 320 to 1440 pixels, inline citations, keyboard search, chat management, interactive examples and theme persistence. Inspected dark mode, alternate viewport sizes, document preview and dashboard controls. |
| Evaluation | 15/15 expected outcomes with source excerpts. See evaluation/REPORT.md for caveats and failures in secondary retrieval. |
| Packaging | Generated configuration and validated it with standalone Compose. Runtime images and hosted CI were not executed. |

## Frontend redesign

The question composer, example dialog, source links and illustrated topic cards share the same visual language as the chat workspace. Custom WebP artwork is bundled locally. The dashboard offers seven or thirty active days, a PDF drop area and confirmation dialogs. The profile, login, registration and conversation management screens use the same theme. Example answers are static summaries of the bundled handout. Chat uses the configured backend.

## Outstanding verification and production work

- Added a Render Free Blueprint with a same-origin UI/API, compact ONNX MiniLM inference, Neon TLS configuration, automatic sample import and PostgreSQL PDF storage. The Render Blueprint passed schema validation. Local cloud-profile tests used a separate PostgreSQL database. The real cloud deployment and public URL require account access and verification.

- No cloud API credentials or running Ollama were available. Verify actual provider models, output quality and multilingual behavior before deployment.
- Docker Engine was unavailable. Run image builds and a Compose smoke test on a Docker host. The GitHub Actions workflow has not run on GitHub.
- Evaluate on a larger licensed corpus with independent medical reviewers. Current safety rules can miss emergencies and create false positives. Citation IDs establish provenance, not entailment.
- The default deployment uses one API process, a process-local limiter and a trusted administrator for ingestion. Add isolation, remote logging controls, backup testing and operational monitoring before wider deployment.
- No public release, clinical validation, healthcare compliance audit or live hosting was performed.
