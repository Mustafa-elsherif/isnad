// The books and the search live here, off the page's own thread, so that typing never waits.
import { Engine, askAll } from "./engine.mjs";
import { fromText, passagesOf, placed, sheet, unpack } from "./shelf.mjs";

const tell = (kind, more = {}) => postMessage({ kind, ...more });
const get = async (path) => {
  const answer = await fetch(new URL(path, import.meta.url));
  if (!answer.ok) throw new Error(`${path}: ${answer.status}`);
  return answer;
};
let shelf = [];
let models = null;
let engine = null;
let own = null;
const bookOf = (id) => (id === "own" ? own.book : shelf.find((b) => b.id === id));

const jobs = {
  async open({ books }) {
    const started = performance.now();
    for (const book of books) {
      tell("opening", { id: book.id });
      const bytes = new Uint8Array(await (await get(`../books/${book.id}.json.gz`)).arrayBuffer());
      shelf.push({ ...book, ...(await unpack(bytes)) });
    }
    models = await (await get("models.json")).json();
    engine = new Engine(shelf.flatMap(passagesOf), models, { classical: true, tick: (done) => tell("reading", { done }) });
    tell("ready", { passages: engine.passages.length, ms: Math.round(performance.now() - started) });
  },
  ask({ id, question, books }) {
    const using = own && books.includes("own") ? own.engine : engine;
    const allow = using === engine && books.length < shelf.length ? (p) => books.includes(p.book) : null;
    const started = performance.now();
    const answers = askAll(using, question, allow).map((a) => ({
      question: a.question,
      status: a.status,
      candidates: a.candidates,
      sentences: a.sentences,
      evidence: a.evidence.map((e) => placed(bookOf(e.passage.book), e)),
      hits: a.hits.map(({ passage, row, score, rank }) => ({ chapter: passage.title, book: passage.book, row, score, rank })),
    }));
    tell("answer", { id, answers, passages: using.passages.length, ms: Math.round(performance.now() - started) });
  },
  page({ id, book, n, to }) {
    tell("page", { id, sheet: sheet(bookOf(book), n, to) });
  },
  own({ id, title, text }) {
    if (!text.trim()) own = null;
    else {
      const book = fromText(title, text);
      own = { book, engine: new Engine(passagesOf(book), models) };
    }
    tell("own", { id, passages: own?.engine.passages.length ?? 0 });
  },
};

onmessage = async ({ data }) => {
  try {
    await jobs[data.job](data);
  } catch (e) {
    tell("trouble", { id: data.id, words: String(e?.message ?? e) });
  }
};
