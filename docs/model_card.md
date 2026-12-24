# Model card

Four pairwise logistic regression models ship in `src/isnad/models`, as plain JSON that loads without running code.

| | Reranker | Sentence reader | Book reranker | Book sentence reader |
|---|---|---|---|---|
| File | `reranker.json` | `reader.json` | `books_reranker.json` | `books_reader.json` |
| Used for | `.jsonl` collections | `.jsonl` collections | Books | Books |
| Job | Order 30 candidate passages | Order the sentences of five passages | Order 30 passages and 12 chapter openings | Order the sentences of five passages |
| Features | 11 | 10 | 15 | 13 |
| Trained on | 3,585 Arabic-SQuAD questions | 3,484 Arabic-SQuAD questions | The same, and 3,545 questions written from the books, counting 0.3 each | The same, both kinds |
| Tuned on | Nothing | One weight, on ARCD train | Nothing | One weight, on 50 questions about Egypt |

**Meant for:** finding and quoting passages in Arabic, modern or classical, with the place of every quote.

**Not meant for:** medical, legal or religious rulings, or any use where nobody reads the quoted source. A quote from a
book of the fifteenth century tells what its author wrote, not what is true.

**Data:** Arabic-SQuAD and ARCD, from Mozannar et al., *Neural Arabic Question Answering*, 2019, published in the
[SOQAL repository](https://github.com/husseinmozannar/SOQAL), downloaded by script and not stored here. Three books
from the [OpenITI corpus](../web/books/README.md), under CC BY-NC-SA 4.0.

**Known weaknesses:** questions that share no words with the source, questions about who a person was, numbers written
out in words, dialects. Results are in [evaluation.md](evaluation.md).
