# Isnad · إسناد

**Ask Egypt's old books a question in Arabic, and get their own words back, with the volume and the page.**

[**Open the page**](https://mustafa-elsherif.github.io/isnad/) · [The books](web/books/README.md) · [Evaluation](docs/evaluation.md) · [Release files](https://github.com/Mustafa-elsherif/isnad/releases)

[![ci](https://github.com/Mustafa-elsherif/isnad/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/isnad/actions/workflows/ci.yml)
[![page](https://github.com/Mustafa-elsherif/isnad/actions/workflows/pages.yml/badge.svg)](https://github.com/Mustafa-elsherif/isnad/actions/workflows/pages.yml)
[![security](https://github.com/Mustafa-elsherif/isnad/actions/workflows/security.yml/badge.svg)](https://github.com/Mustafa-elsherif/isnad/actions/workflows/security.yml)
[![licence](https://img.shields.io/badge/licence-MIT-a82517)](LICENSE)

![Who built al-Azhar? The answer is al-Suyuti's sentence, with the chain of the quote beside it and other books' words in the margin](docs/images/folio.webp)

Three scholars lived in Cairo and wrote down what they saw: Abd al-Latif al-Baghdadi around 1200, al-Maqrizi in the
1400s, al-Suyuti around 1500. Isnad holds the whole text of their books, 904,000 words, and answers a question with a
sentence from them: who said it, in which book and chapter, on which page. It opens that page around the sentence, and
puts what the other places say in the margin. It never writes a word of its own, and says so when it is not sure.

The page needs no server. The books, the search and the trained models, about 3 MB in all, run in the browser, and nothing
is sent anywhere. The same engine reads any Arabic text from the command line, as an HTTP API, and as an MCP server for
AI assistants.

<img src="docs/images/phone.webp" width="300" alt="The same page on a phone">

## Results

**On the old books.** A hundred questions about the history of Egypt, written before any answer was seen. Fifty chose
the settings; these are the other fifty:

![Does the first quotation hold the answer?. Fifty unseen questions about Egypt.](docs/diagrams/results.webp)

| | Ranker trained on modern text | Ranker that also learned from the books |
|---|---|---|
| The first quote holds the answer | 36% | **52%** [38–66] |
| One of three quotes holds it | 62% | 68% |
| Right, when it says it is sure | 41% of 32 | **67%** of 18 |

Nobody labelled a question about the books. They label themselves: a chapter called "the mosque of X" that opens "this
mosque was founded by Y" answers *who built X?*. 3,545 such questions were written from the openings of chapters, and
learned from together with 4,000 questions about modern text.

**On modern text**, 615 unseen ARCD questions over 10,821 passages: the right passage comes first 72.5% of the time
and is in the top five 91.7%, and the chosen sentence holds the answer 68.1% of the time, against 41.3% for taking the
first sentence.

**The page is the same engine.** Written twice, in Python and in JavaScript, the two give the same first passage, the
same three quotes and the same verdict for all 715 test questions. CI checks this before the page goes up.

[The evaluation](docs/evaluation.md) has the intervals, what goes wrong, and what the numbers do not show.

## Try it

```bash
git clone https://github.com/Mustafa-elsherif/isnad && cd isnad
pip install ".[api,mcp]"
isnad ask web/books "أين دفنت السيدة نفيسة؟"
```

```
وتوفيت السيدة نفيسة في شهر رمضان سنة ثمان ومائتين، ودفنت في منزلها، وهو الموضع الذي به قبرها الآن، ويعرف بخط درب السباع، ودرب بزرب.
  [1] المقريزي، المواعظ والاعتبار بذكر الخطط والآثار، مشهد السيدة نفيسة (ج 4، ص 325)
```

Your own `.txt` and `.md` files:

```bash
isnad index my-folder --out my.jsonl
isnad ask my.jsonl "سؤالك؟"
isnad serve my.jsonl            # a page and an API on http://127.0.0.1:8000
```

Or paste a text into the page, under the shelf. It is read on your device.

## How it works

![How it works. Question: Vowel marks and spelling are made even, for searching only. 30 passages: BM25 over stems and letter groups, and the chapters whose titles fit. Ranker: Learned from the books’ own chapters. Quotation: Copied letter for letter from the source (Unsure: it says so). Citation: Book, volume and page.](docs/diagrams/how-it-works.webp)

1. **Arabic text.** Spelling, vowel marks and digits are simplified for search, and every character keeps its place in
   the original, so a quote is always an exact piece of its source.
2. **Books.** OpenITI files are read once: sentences that a page cuts are joined, the corpus's marks are dropped, and
   where every chapter and printed page begins is kept.
3. **Retrieval.** BM25 over stems and over groups of letters proposes 30 passages. In books, the openings of the 12
   chapters whose headings fit the question join them.
4. **Machine learning.** One trained model orders the passages and another picks the sentence. For books they also
   know whether the heading fits, whether the passage opens its chapter, and whether it tells of the deed asked about.
5. **Agent.** A question of two parts, such as «من بنى باب زويلة وأين يقع؟», is split, and the subject carries over.
6. **Grounding.** A language model can rephrase the answer, but its text is dropped unless every sentence cites a quote
   and every number appears in it.

More in [architecture](docs/architecture.md) and the [model card](docs/model_card.md).

## Use it from an AI assistant

Isnad is an MCP server with three read-only tools: `ask`, `search` and `read_passage`.

```json
{
  "mcpServers": {
    "isnad": { "command": "isnad", "args": ["mcp", "/full/path/isnad/web/books"] }
  }
}
```

## HTTP API

```bash
curl http://127.0.0.1:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "من بنى الجامع الأزهر؟"}'
```

Each source in the answer carries its book and page. With Docker, set a key first: the server refuses to listen publicly
without one. The image holds the three books at `/data/books`.

```bash
export ISNAD_API_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
docker compose up --build
```

Settings are listed in [`.env.example`](.env.example).

## Security

Passages are treated as untrusted text, models load without running code, and the page runs under a content policy
that allows nothing from anywhere else. [SECURITY.md](SECURITY.md) lists each defence with its test, and the limits that
remain.

## بالعربية

إسناد يجيب عن سؤالك من ثلاثة كتب عن مصر: «الإفادة والاعتبار» لعبد اللطيف البغدادي، و«الخطط» للمقريزي، و«حسن
المحاضرة» للسيوطي. الجواب جملة من الكتاب نفسه، ومعها اسم المؤلف والباب والجزء والصفحة، وتُفتح الصفحة كلها حولها. لا يكتب
شيئًا من عنده، ويقول حين لا يكون واثقًا. كل شيء يعمل داخل المتصفح، ولا يُرسل أي شيء إلى أي مكان. ويمكن استعماله على نصوصك
أنت، من سطر الأوامر، أو عبر واجهة برمجية، أو مع المساعدات الذكية عبر MCP.

## Licence

The code is MIT. **The books are not**: they come from the [OpenITI](https://openiti.org) corpus under CC BY-NC-SA 4.0,
and so do the files made from them ([details](web/books/README.md)). The typeface is
[Amiri](https://www.amirifont.org), under the SIL Open Font License. The photograph of Bab al-Futuh is by
[Djehouty](https://commons.wikimedia.org/wiki/File:Bab_al-Futuh_2019-11-02a.jpg), CC BY-SA 4.0. The evaluation data for
modern text belongs to its authors and is credited in the [model card](docs/model_card.md).
