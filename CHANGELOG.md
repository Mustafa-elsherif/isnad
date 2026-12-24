# Changelog

## 0.2.0 - 2026-12-24

- Three books about Egypt, from OpenITI: al-Baghdadi's *al-Ifada wa-l-I'tibar*, al-Maqrizi's *Khitat* and al-Suyuti's
  *Husn al-Muhadara*, 904,000 words. Every quote is cited by volume and page.
- `isnad ask` and the other commands take a book, a folder of books, or a `.jsonl` collection.
- Rankers for old books, trained on questions that the books' own chapters answer. On fifty unseen questions about
  Egypt, the first quote holds the answer 52% of the time, against 36% for the ranker trained on modern text.
- The page is new: it asks the books in the browser, with the same engine written again in JavaScript, and shows the
  chain of the quote, the printed page around it, and other places in the margin. Both engines give the same answers
  to all 715 test questions, and CI checks this.
- Old books' dates, written-out numbers and names are recognised.
- Removed the latent vectors, which added nothing. Asking needs only NumPy and SciPy.
- Fixed: "he built" and "son of" were the same stem.

## 0.1.0 - 2026-12-23

First release: Arabic text processing, two-stage retrieval, a trained sentence reader, a bounded agent, grounded
rewriting, a web page, an HTTP API, an MCP server and a reproducible evaluation.
