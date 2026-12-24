# Evaluation

Raw numbers: [`results.json`](results.json) for modern text and [`books_results.json`](books_results.json) for the
books. Reproduce them with `scripts/prepare_data.py`, `scripts/train.py`, `scripts/evaluate.py`,
`scripts/build_web.py`, `scripts/train_books.py` and `scripts/evaluate_books.py`.

## Old books

### The questions

A hundred questions about the history of Egypt, written from general knowledge before any answer in the books was
seen: who built a gate, when a mosque was founded, what a Coptic feast was, how eggs were hatched without hens. Fifty,
in [`data/shelf_dev.json`](../data/shelf_dev.json), were used to choose settings. The other fifty, in
[`data/shelf_test.json`](../data/shelf_test.json), only measure.

A quote counts as right when it holds one of the expected names, dates or words. A right quote that puts it another
way is counted as wrong, and a quote that happens to hold the word without answering is counted as right. Reading the
fifty test answers by hand finds both kinds, a few of each.

The three books hold 904,000 words in 11,291 passages, all searched at once.

### Results on the fifty test questions

| | Ranker trained on modern text | Ranker that also learned from the books |
|---|---|---|
| The first quote holds the answer | 36% [24–50] | **52%** [38–66] |
| One of the three quotes holds it | 62% [48–76] | 68% [56–80] |
| Marked as sure of itself | 32 of 50 | 18 of 50 |
| Right, of those marked sure | 41% | **67%** |

The ranker that learned from the books gains 16 points on the first quote, with a 95% bootstrap interval from 2 to
30. On the fifty development questions it gained 12 points, from 46% to 58%.

The test questions were asked twice. The first time gave 56% against 36%. Two faults then found on the development
questions were fixed: the stem of *banā*, "he built", is spelled like *ibn*, "son of", so every genealogy matched
every question about a building; and the editors' note marks «1» and * were left in some headings. After the fixes the
test gave 52%. Both runs are reported because the second is not independent of the first.

### How the books taught the ranker

No question about the books was labelled by hand. They label themselves. A chapter headed "the mosque of X" that
opens "this mosque was founded by Y in the year Z" answers three questions: who built X, when, and where it stands.
`scripts/train_books.py` writes 3,545 such questions from the openings of chapters, naming the subject in full or in
part as people do, and learns from them together with the 4,000 questions about modern text, which count for more.

The books needed four facts that modern text does not:

| Fact | Why |
|---|---|
| The heading fits the question | A chapter is named after its subject and then calls it "this mosque" |
| The passage opens its chapter | What a place is, who built it and when, is said first |
| The passage tells of the deed asked about | Questions say *built*; the books say *founded*, *raised*, *marked out* or *renewed* |
| The heading's words count as the passage's | So a passage that never names the mosque can still be about it |

Besides the 30 passages that the words find, the first passages of the 12 chapters whose headings fit best are always
looked at.

### What still goes wrong

- **People.** "Who was Badr al-Jamali?" finds a passage that mentions him, not the one that says who he was.
- **Numbers in words.** "For how many years did the great famine last?" needs *seven years* written out, and the
  sentence that says it shares few words with the question.
- **Dates of death.** "When did al-Shafi'i die?" finds a passage about a mosque near his tomb.

## Modern text

### Setup

| Part | Source | Size |
|---|---|---|
| Search pool | Every passage of ARCD and Arabic-SQuAD | 10,821 passages |
| Training | Sampled Arabic-SQuAD questions | 4,000 questions |
| Development | ARCD train file | 693 questions |
| Test | ARCD test file, without articles that also appear in the development file | 615 questions |

Nine articles appear in both ARCD files. Questions about them are left out of the test set, which removes 87
questions. Intervals are 95% bootstrap intervals over passages, because about three questions share each passage.

### Retrieval, test set

| Method | Recall@1 | Recall@5 | MRR@10 |
|---|---|---|---|
| BM25, stems | 66.5% | 86.8% | 0.757 |
| BM25 fusion | 69.3% | 89.9% | 0.785 |
| BM25, character n-grams | 70.2% | 90.4% | 0.792 |
| Learned reranker | **72.5%** | **91.7%** | **0.809** |

The reranker gains 2.3 points of Recall@1 over character n-grams, with an interval from 0.2 to 4.4.

Latent vectors from a truncated SVD were a feature of the reranker in version 0.1. Trained the same way with and
without them, the reranker scored 72.4% and 72.4% on the test set, and 67.1% and 68.0% on development. They were
removed, and with them the need for scikit-learn when asking a question.

### Reading, test set

The score is the share of questions whose chosen sentence contains the reference answer.

| Setting | First sentence | Learned reader | Any of three quotes |
|---|---|---|---|
| Right passage given | 55.5% | 86.5% | 98.5% |
| Full system | 41.3% | 68.1% | 79.7% |

### Knowing when it does not know

For each question the right passage is hidden, and the top score is compared with the score when it is present. The
area under the ROC curve is 0.84. At the shipped threshold, 85.4% of unanswerable questions are marked `uncertain`,
and so are 42.1% of answerable ones. This is why an uncertain answer is shown with a warning and not hidden.

## The page is the same engine

The page runs its own copy of the engine, in JavaScript. `scripts/compare_engines.py` asks both engines every
question: the hundred about the books and the 615 of the ARCD test.

| | Questions | Same first passage | Same three quotes | Same verdict | Reading the passages | Per question |
|---|---|---|---|---|---|---|
| The three books | 100 | 100 | 100 | 100 | 1.5 s | 106 ms |
| ARCD test | 615 | 615 | 615 | 615 | 1.8 s | 112 ms |

Times are for Node on one core of the two that measured everything here. A phone is slower.

Both put the same passage first, quote the same three sentences at the same places, and say the same about being
sure, for every question. Their scores differ by at most 0.000002, which is the difference between 32-bit and 64-bit
floating point. The check runs before every change to the page goes up.

## What these numbers do not show

- A hundred questions about books are few. The intervals above are wide, and they say so.
- The questions about the books were written by one person who knows the history, so they use the words of the
  period. Someone who does not may ask in words the books never use.
- Arabic-SQuAD is machine translated, and ARCD questions were written while looking at the passage. Real questions
  share fewer words with their answers.
- A page number is the page of the edition that OpenITI marks, which came from the Shamela library. It is close to the
  printed page, and not always the same.
- Nothing here is in a dialect.
