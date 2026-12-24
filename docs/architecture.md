# Architecture

```mermaid
flowchart LR
    Q[Question] --> G[Validate]
    G --> P[Agent: split and carry subject]
    P --> R1[BM25 on stems]
    P --> R2[BM25 on character n-grams]
    P --> H[Headings that fit, for books]
    R1 --> F[30 candidates]
    R2 --> F
    H --> F2[12 chapter openings]
    F --> L[Learned reranker]
    F2 --> L
    L --> S[Sentence reader]
    S --> E[Quote with exact position, and its page]
    E --> W{Language model set?}
    W -- no --> A[Answer]
    W -- yes --> C[Rewrite, then check citations and numbers]
    C -- passes --> A
    C -- fails --> E2[Keep the quote] --> A
```

## Decisions

**Positions survive normalisation.** `normalize.py` maps each simplified character to its source index. Search uses the simplified text and citations use the original, so `passage.text[start:end]` is always the quote.

**A book keeps its pages.** `books.py` reads an OpenITI file once: it joins the sentences that a page break cuts, drops the corpus's marks and the editors' note numbers, and records where every chapter and printed page begins. A quote is then cited by volume and page, and the page shows the whole printed page around it. Very long sentences, common in these books, get a line break at a comma so that a quote stays a sentence and not half a page. No letter moves.

**The books teach the ranker.** Nobody labelled questions about the books. The openings of chapters answer questions that can be written from the heading, and those are learned from together with questions about modern text. See [evaluation](evaluation.md#how-the-books-taught-the-ranker).

**Linear models over readable features.** Eleven features rank passages and ten rank sentences, with four and three more for books. They train on two CPU cores in minutes, every weight can be read, and the files are plain JSON.

**The language model is optional and distrusted.** It rephrases quotes that were already chosen. If its text fails the grounding check, the quote is returned instead.

**The agent is bounded.** At most three parts and six steps. Each step is recorded in a trace that the API returns.

## The page

The page in `web` asks the books itself: there is no server behind it. `web/engine` is the same engine written again in JavaScript, and a worker holds the three books, 2.5 MB packed, so that typing never waits for it.

A second copy of an engine drifts. So `scripts/compare_engines.py` asks both engines 715 questions and fails unless every first passage, every quote and every verdict is the same. It runs in CI before the page goes up.

The JavaScript index is built differently. Python keeps a column for every group of letters, which would take seconds to build in a browser. The page keeps only the list of distinct words, and finds the groups of letters a question has inside that list when the question comes. The scores are the same; the books are ready in about a second and a half.

## Limits

The index lives in memory and is rebuilt at start: about 16 seconds in Python for 10,821 passages, and 27 ms for a reranked query on two CPU cores. A collection of millions of passages needs a different index.
