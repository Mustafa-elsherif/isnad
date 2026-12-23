# Model card

Two pairwise logistic regression models ship in `src/isnad/models`.

| | Reranker | Sentence reader |
|---|---|---|
| Job | Order 30 candidate passages | Order the sentences of five passages |
| Features | 12 | 10 |
| Trained on | 3,585 Arabic-SQuAD questions | 3,484 Arabic-SQuAD questions |
| Tuned on | Nothing | One weight, on ARCD train |

**Meant for:** finding and quoting passages in Modern Standard Arabic collections.

**Not meant for:** medical, legal or religious rulings, or any use where nobody reads the quoted source.

**Data:** Arabic-SQuAD and ARCD, from Mozannar et al., *Neural Arabic Question Answering*, 2019, published in the [SOQAL repository](https://github.com/husseinmozannar/SOQAL). The data is downloaded by script and not stored here.

**Known weaknesses:** questions that share no words with the source, dialects, and questions whose answer spans several sentences. Results are in [evaluation.md](evaluation.md).
