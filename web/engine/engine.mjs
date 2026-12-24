// Ask a question, get a quote and the exact place it stands. The steps and the numbers are those of
// src/isnad: tests/engine.test.mjs holds both to the same answers.
import { terms, words } from "./arabic.mjs";
import { learnWords, moreOfSentence, passageFacts } from "./classical.mjs";
import { Index } from "./index.mjs";
import { pairFacts, score, sentenceFacts, topK } from "./rank.mjs";

export class Engine {
  /** `passages` are {id, title, text, nth}; `models` is web/engine/models.json. Old books have rankers
   * of their own, because their chapters are named once and then called "this". */
  constructor(passages, models, { classical = false, tick } = {}) {
    this.passages = passages;
    this.classical = classical;
    this.models = { ...models, ...(classical ? models.books : models.modern) };
    this.index = new Index(passages.map((p) => `${p.title}\n${p.text}`), tick);
    if (classical) {
      learnWords(models.words);
      this.headings = new Index(passages.map((p) => p.title));
    }
  }

  /** The first passages of the chapters whose headings are nearest to the question. */
  #openings(question, already, allow) {
    const scores = this.headings.stemScores(question);
    return topK(scores, scores.length)
      .filter((i) => this.passages[i].nth < 3 && !already.has(i) && (!allow || allow(this.passages[i])))
      .slice(0, this.models.chapters);
  }

  search(question, k = 5, allow = null) {
    const stems = this.index.stemScores(question);
    const grams = this.index.gramScores(question);
    if (allow) this.passages.forEach((p, i) => allow(p) || (stems[i] = grams[i] = 0));
    const { candidates } = this.models;
    const fused = new Map();
    for (const list of [topK(stems, candidates), topK(grams, candidates)])
      list.forEach((i, rank) => fused.set(i, (fused.get(i) ?? 0) + 1 / (61 + rank)));
    const chosen = [...fused.keys()].sort((a, b) => fused.get(b) - fused.get(a) || a - b).slice(0, candidates);
    if (this.classical) chosen.push(...this.#openings(question, new Set(chosen), allow));
    if (!chosen.length) return { hits: [], candidates: 0 };
    const most = (s) => Math.max(...chosen.map((i) => s[i]), 1e-9);
    const place = (s) => {
      const order = chosen.map((_, n) => n).sort((a, b) => s[chosen[b]] - s[chosen[a]] || a - b);
      const rank = [];
      order.forEach((n, at) => (rank[n] = 1 / (1 + at)));
      return rank;
    };
    const [stemMost, gramMost, stemPlace, gramPlace] = [most(stems), most(grams), place(stems), place(grams)];
    const hits = chosen.map((i, n) => {
      const passage = this.passages[i];
      const row = [stems[i] / stemMost, grams[i] / gramMost, stemPlace[n], gramPlace[n], ...pairFacts(question, passage.title, passage.text)];
      if (this.classical) row.push(...passageFacts(question, passage));
      return { passage, at: i, row, score: score(this.models.reranker, row) };
    });
    hits.sort((a, b) => b.score - a.score || a.at - b.at);
    return { hits: hits.slice(0, k).map((h, n) => ({ ...h, rank: n + 1 })), candidates: chosen.length };
  }

  ask(question, allow = null) {
    const { hits, candidates } = this.search(question, 5, allow);
    const asked = words(question).join(" ");
    const found = [];
    for (const { passage, rank } of hits)
      for (const { span, row } of sentenceFacts(question, passage.title, passage.text, rank)) {
        const quote = passage.text.slice(...span);
        // A heading that repeats the question is not its answer.
        if (/[؟?]\s*$/u.test(quote) && words(quote).join(" ") === asked) continue;
        if (this.classical) row.push(...moreOfSentence(question, passage.title, quote));
        found.push({ passage, start: span[0], end: span[1], quote, score: score(this.models.reader, row) });
      }
    found.sort((a, b) => b.score - a.score);
    const evidence = found.slice(0, 3);
    const status = !evidence.length ? "not_found" : hits[0].score >= this.models.confident ? "confident" : "uncertain";
    return { question, status, evidence, hits, candidates, sentences: found.length };
  }
}

const SPLIT = /\s*[؟?]\s*(?=\S)|\s+(?=و(?:متى|أين|اين|كم|من هو|من هي|ما هو|ما هي|ماذا|لماذا|كيف)\s)/u;
const JOINED = /^و(متى|أين|اين|كم|من|ما|ماذا|لماذا|كيف)\s/u;

export function splitQuestion(question) {
  const parts = question
    .split(SPLIT)
    .map((p) => p.replace(/^[\s؟?]+|[\s؟?]+$/gu, ""))
    .filter(Boolean);
  return parts.map((p, i) => (i && JOINED.test(p) ? p.slice(1) : p)).slice(0, 3);
}

/** A question of up to three parts. What the first is about is carried into the others. */
export function askAll(engine, question, allow = null) {
  let subject = "";
  const answers = [];
  for (const part of splitQuestion(question)) {
    const query = subject && terms(part).length <= 2 ? `${part} ${subject}` : part;
    let answer = engine.ask(query, allow);
    if (answer.status !== "confident" && subject && !query.includes(subject)) {
      const again = engine.ask(`${part} ${subject}`, allow);
      if (again.status === "confident") answer = again;
    }
    answers.push(answer);
    if (answer.evidence.length && !subject) subject = answer.evidence[0].passage.title;
  }
  return answers;
}
