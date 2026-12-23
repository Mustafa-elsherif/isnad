# Architecture

```mermaid
flowchart LR
    Q[Question] --> G[Validate]
    G --> P[Agent: split and carry subject]
    P --> R1[BM25 on stems]
    P --> R2[BM25 on character n-grams]
    R1 --> F[30 candidates]
    R2 --> F
    F --> L[Learned reranker]
    L --> S[Sentence reader]
    S --> E[Quote with exact position]
    E --> W{Language model set?}
    W -- no --> A[Answer]
    W -- yes --> C[Rewrite, then check citations and numbers]
    C -- passes --> A
    C -- fails --> E2[Keep the quote] --> A
```

## Decisions

**Positions survive normalisation.** `normalize.py` maps each simplified character to its source index. Search uses the simplified text and citations use the original, so `passage.text[start:end]` is always the quote.

**Linear models over readable features.** Twelve features rank passages and ten rank sentences. They train on two CPU cores in minutes, every weight can be read, and the files are plain JSON.

**The language model is optional and distrusted.** It rephrases quotes that were already chosen. If its text fails the grounding check, the quote is returned instead.

**The agent is bounded.** At most three parts and six steps. Each step is recorded in a trace that the API returns.

## Limits

The index lives in memory and is rebuilt at start: about 22 seconds for 10,821 passages, and 38 ms for a reranked query on two CPU cores. A collection of millions of passages needs a different index.
