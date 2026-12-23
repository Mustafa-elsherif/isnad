# Evaluation

Raw numbers: [`results.json`](results.json). Reproduce them with `scripts/prepare_data.py`, `scripts/train.py` and `scripts/evaluate.py`.

## Setup

| Part | Source | Size |
|---|---|---|
| Search pool | Every passage of ARCD and Arabic-SQuAD | 10,821 passages |
| Training | Sampled Arabic-SQuAD questions | 4,000 questions |
| Development | ARCD train file | 693 questions |
| Test | ARCD test file, without articles that also appear in the development file | 615 questions |

Nine articles appear in both ARCD files. Questions about them are left out of the test set, which removes 87 questions.

Intervals are 95% bootstrap intervals over passages, because about three questions share each passage.

## Retrieval, test set

| Method | Recall@1 | Recall@5 | MRR@10 |
|---|---|---|---|
| Latent vectors | 21.0% | 44.2% | 0.313 |
| BM25, stems | 67.0% | 86.5% | 0.759 |
| BM25 fusion | 69.6% | 89.9% | 0.786 |
| BM25, character n-grams | 70.2% | 90.4% | 0.792 |
| Learned reranker | 72.4% | 91.4% | 0.806 |

The reranker gains 2.1 points of Recall@1 over character n-grams, with an interval from -0.2 to 4.4. That is a likely small gain, not a proven one. On the development set the gain is 0.4 points.

Two ideas did not pay off. Fusing two BM25 indexes was no better than the best one, and latent vectors were weak alone. They stay as a reranker feature.

## Reading, test set

The score is the share of questions whose chosen sentence contains the reference answer.

| Setting | First sentence | Learned reader | Any of three quotes |
|---|---|---|---|
| Right passage given | 55.4% | 86.5% | 98.5% |
| Full system | 41.1% | 67.3% | 79.5% |

An earlier reader scored 68.6% on the test set and 63.5% on development. The current one was chosen because it scores 65.2% on development. The test score did not decide it.

## Knowing when it does not know

For each question the right passage is hidden, and the top score is compared with the score when it is present. The area under the ROC curve is 0.83. At the shipped threshold, 85.5% of unanswerable questions are marked `uncertain`, and so are 47.0% of answerable ones. This is why an uncertain answer is shown with a warning and not hidden.

## What these numbers do not show

- Arabic-SQuAD is machine translated. Its passages differ in topic and style from ARCD, so they are easier to rule out than real near-duplicates.
- ARCD questions were written while looking at the passage, so they share words with it. Real questions will share fewer, and lexical search will do worse.
- Some passages hold a single long sentence, where choosing the right sentence is automatic.
- Token F1 against the short reference is low, 0.18, because the system returns whole sentences.
- Everything here is encyclopedic Modern Standard Arabic. Dialects were not measured.
