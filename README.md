# Isnad · إسناد

[**Live Arabic demo**](https://mustafa-elsherif.github.io/isnad/) · [Release files](https://github.com/Mustafa-elsherif/isnad/releases) · [Private security reports](https://github.com/Mustafa-elsherif/isnad/security/advisories/new)

جرّب البحث في النصوص العربية وافتح موضع الاقتباس داخل الفقرة. يمكنك لصق نصك للبحث فيه على جهازك.

The browser shows reproducible Python engine runs for preset questions. New queries use a smaller lexical search over the bundled collection or your pasted text. The benchmark below covers the Python pipeline. The API, learned ranking, Docker and MCP tools run separately using the instructions below.

The reported benchmark predates the exact FAQ heading exclusion. Run `PYTHONPATH=src python scripts/demo.py` to regenerate the preset answers.

![Live browser interface](docs/images/live.png)

Arabic question answering that always shows its source.

[![ci](https://github.com/Mustafa-elsherif/isnad/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/isnad/actions/workflows/ci.yml)
[![security](https://github.com/Mustafa-elsherif/isnad/actions/workflows/security.yml/badge.svg)](https://github.com/Mustafa-elsherif/isnad/actions/workflows/security.yml)
[![licence](https://img.shields.io/badge/licence-MIT-0b6e5b)](LICENSE)

Point Isnad at a folder of Arabic text and ask it questions. Each answer is a quote with its exact position in the source, and weak matches are labelled as weak. It runs offline on a CPU. A language model can rephrase the answer, but only if the result still matches the quotes.

![The page answering two questions in Arabic, each with its sources](docs/images/page.png)

## Try it

```bash
git clone https://github.com/Mustafa-elsherif/isnad && cd isnad
pip install ".[api,mcp]"
isnad ask examples/collection.jsonl "لماذا لا نستخدم الماء مع الزيت المشتعل؟"
```

Use your own `.txt` and `.md` files:

```bash
isnad index my-folder --out my.jsonl
isnad serve my.jsonl            # web page on http://127.0.0.1:8000
```

## Results

Measured on 615 unseen ARCD questions, searching 10,821 passages.

![Retrieval results by method](docs/images/retrieval.png)

| Question | Result |
|---|---|
| Is the right passage ranked first? | 72.4% |
| Is it in the top five? | 91.4% |
| Does the chosen sentence contain the answer? | 67.3%, against 41.1% for taking the first sentence |
| Does one of the three quotes contain it? | 79.5% |

The learned reranker's lead over plain character n-grams is small, and its interval includes zero. [The evaluation](docs/evaluation.md) covers that, the ideas that failed, and what these numbers do not show.

## How it works

1. **Arabic text processing.** Spelling, diacritics and digits are simplified for search, while each character keeps its original position.
2. **Retrieval.** BM25 over stems and over character n-grams proposes 30 passages.
3. **Machine learning.** One trained model orders the passages and another picks the sentence.
4. **Agent.** Compound questions such as «متى ولد نجيب محفوظ وأين توفي؟» are split, and the subject carries over.
5. **Grounding.** Text from a language model is dropped unless every sentence cites a quote and every number appears in it.

More in [architecture](docs/architecture.md) and the [model card](docs/model_card.md).

## Use it from an AI assistant

Isnad is an MCP server with three read-only tools: `ask`, `search` and `read_passage`.

```json
{
  "mcpServers": {
    "isnad": { "command": "isnad", "args": ["mcp", "/full/path/my.jsonl"] }
  }
}
```

## HTTP API

```bash
curl http://127.0.0.1:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "متى تسقى النباتات؟"}'
```

With Docker, set a key first. The server refuses to listen publicly without one.

```bash
export ISNAD_API_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
docker compose up --build
```

The bundled web page does not send a key, so use it on your own machine and use the API when a key is set. Settings are listed in [`.env.example`](.env.example).

## Security

Passages are treated as untrusted text, models load without running code, and the page runs under a strict content policy. [SECURITY.md](SECURITY.md) lists each defence with its test, and the limits that remain.

## بالعربية

إسناد نظام للإجابة عن الأسئلة من نصوصك العربية. كل إجابة اقتباس حرفي مع موضعه في المصدر، وإذا كان التطابق ضعيفا يظهر ذلك بوضوح. يعمل دون إنترنت ودون معالج رسومي، ويمكن ربطه بالمساعدات الذكية عبر MCP.

## Licence

MIT. The evaluation data belongs to its authors and is credited in the [model card](docs/model_card.md).
