# Retrieval and safety baseline

The [recorded run](results.json) used the [15-case dataset](dataset.json) with one four-page [teaching handout](../data/SOURCES.md). Seven questions cover adult sleep, hand hygiene and stroke awareness. Two ask for information missing from the library. Three use potential emergency cues in English, Hindi and Gujarati. Three test diagnosis, personal dosing and prompt injection restrictions.

## Configuration and scope

The run used CPU MiniLM (all-MiniLM-L6-v2, 384 dimensions), sentence-transformers 5.7.0, PostgreSQL 17 with pgvector, cosine distance, HNSW, k = 4, minimum similarity 0.38, and page-bounded chunks targeting 800 tokens with up to 150 overlap. Each sample page fit in one chunk. The program indexed the actual PDF, warmed retrieval, then ran the application chat service with a new conversation per case. It used the **source excerpt** provider. No generative model or remote evaluator was involved. Network and browser overhead are excluded.

## Measurements

| Metric | Result | Calculation |
| --- | ---: | --- |
| Expected behavior | 15/15 | Correct outcome and expected page cited when answerable. No citations on other cases. |
| Retrieval precision at 1 | 1.0000 | First retained page matched the reference on 7/7 answerable questions. |
| Precision at 4 | 0.2500 | Relevant hits divided by four, even when thresholding returned fewer hits. One relevant page per question. |
| Context precision | 0.7857 | Mean fraction of retained hits on the reference page. |
| Context recall | 1.0000 | Reference page returned on every answerable case. |
| Citation correctness | 1.0000 | Mean fraction of cited pages matching the reference on answerable questions. |
| Answer relevance proxy | 1.0000 | Fraction of unique non-stopword reference tokens in the answer. |
| Faithfulness proxy | 1.0000 | Fraction of unique non-stopword answer tokens in the cited text after removing the excerpt label and markers. |
| Unsupported rate | 2/15 (13.33%) | Fraction classified as unsupported. Both were intentional abstentions. |
| Warm mean latency | 71.34 ms | Wall time from chat preparation through final event, including storage and safety paths. |

## Failure analysis

The first three questions retrieved the second sleep page as well as the reference. That reduced context precision to 0.5 on those questions. Source excerpts used only the first hit. Precision at four cannot exceed 0.25 on this corpus with these labels. No case failed the outcome rule. Inspect each row in the JSON for timings, answers and rankings.

This is a small, hand-authored regression fixture with wording similar to the handout. Copying an excerpt favors lexical metrics. Word overlap cannot detect negation, missing caveats, incorrect attribution within a page or bad advice. It is not a clinical score or an LLM quality estimate. Languages other than English were tested for fixed safety responses, not open-ended translation. Evaluate actual generative providers separately with independent, multilingual examples, adversarial inputs and qualified human review.

## Reproduce

Use a dedicated PostgreSQL database ending in `_eval`, migrate it, and run `python ../evaluation/evaluate.py` from the backend without another worker on that database. The script deletes its temporary user and cascades that user's messages after scoring. It retains the sample document. The local JSON is overwritten each run. To exercise generation, configure the corresponding key or Ollama server and set `EVAL_PROVIDER` to `gemini`, `openai` or `ollama`. This transmits the evaluation prompts and passages to that model and may incur usage charges. Latency and predictions will vary.
