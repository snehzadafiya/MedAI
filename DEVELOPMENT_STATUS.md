# Verification and release notes

## Tested configurations

| Component | Coverage |
| --- | --- |
| PostgreSQL and pgvector | Schema migrations through `0002`, vector search, ownership checks and cascading deletes |
| Document indexing | Health Basics produced four page-level passages with 384-dimensional embeddings |
| Compact runtime | Quantized MiniLM retrieved page 1 for “How much sleep do adults need?” |
| Provider adapters | Mocked streaming responses from Gemini, OpenAI and Ollama |
| Frontend | Registration, chat, citation links, history, mobile layouts and theme selection |
| Deployment | Docker Compose configuration and Render Blueprint schema validation |

## Retrieval quality

The [baseline evaluation](evaluation/REPORT.md) covers 15 cases using source excerpts. The correct page ranked first for all seven answerable questions. Some additional results came from unrelated pages. The test corpus contains one handout, so these measurements say little about performance on a larger library.

## Open work

- Verify live provider responses and multilingual accuracy. Test the Docker images, hosted CI and public deployment.
- Expand the corpus and have qualified reviewers assess answers, citations and emergency handling.
- Isolate PDF parsing, test backup restoration and monitor resource limits before increasing traffic.
- Replace the process-local rate limiter before running multiple API replicas.

MedAI has no clinical validation or healthcare compliance audit.
