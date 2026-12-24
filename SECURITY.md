# Security

Report a problem privately through **Security → Report a vulnerability** on this repository. Please do not open a public issue for it.

## What is protected

| Risk | Defence | Test |
|---|---|---|
| A passage tells the model what to do | The extractive path never follows text. The optional model gets JSON data, has no tools, and suspicious passages are withheld from it. | `test_engine.py`, `test_llm.py` |
| The model invents facts | A rewrite is dropped unless each sentence cites a quote and every number appears in that quote | `test_llm.py` |
| A model file runs code when loaded | Models are JSON with a checked shape. Pickle is not used. | `test_retriever.py` |
| Script injection in the page | `textContent` only, and a content policy with a new nonce per response | `test_api.py` |
| Key guessing and overload | Constant-time comparison, rate limit applied before the key check, body limit, bounded agent steps | `test_api.py`, `test_agent.py` |
| Accidental public server | Listening beyond this machine is refused without a key of 24 characters or more | `test_api.py` |
| A link in a folder exposes other files | The indexer skips links that leave the folder | `test_cli.py` |
| Script injection in the public page | Book text and pasted text are only ever set with `textContent`. The page's policy allows no script, style, font or connection from anywhere else | `tests/browser_smoke.py` pastes HTML and checks that none of it becomes an element |
| The public page sends what is asked | Nothing is sent: the books are searched in a worker inside the browser | `tests/browser_smoke.py` fails on any request that leaves the page's own address |
| A changed book on the way in | `scripts/build_web.py` fetches each text at a pinned commit and refuses it unless its SHA-256 is the one recorded | — |

## Known limits

- The injection check matches known phrases. New wording can pass it, which is why the structural defences above do not depend on it.
- The number check does not catch a false statement that contains no number.
- The rate limit lives in memory, so it is per process. Behind a reverse proxy all visitors share one address: set the limit there.
- Traffic is plain HTTP. Put a TLS proxy in front of any public deployment.
