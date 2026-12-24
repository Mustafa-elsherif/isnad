// BM25 twice over one list of words: once by stems, once by groups of three to five letters.
//
// Python keeps a column for every group of letters. Here the groups are found when a question
// comes, by looking for them in the list of distinct words, so ten thousand passages are ready
// in about a second and the answers are the same.
import { gramsOf, isStop, stem, terms, words } from "./arabic.mjs";

const K1 = 1.2;
const B = 0.75;
const count = (items) => {
  const seen = new Map();
  for (const x of items) seen.set(x, (seen.get(x) ?? 0) + 1);
  return seen;
};

export class Index {
  /** `texts` are the passages with their titles in front, as Python indexes them. */
  constructor(texts, tick = () => {}) {
    this.size = texts.length;
    const ids = new Map();
    const rows = [];
    const total = [];
    this.stemLength = new Float64Array(this.size);
    this.gramLength = new Float64Array(this.size);
    const grams = [];
    texts.forEach((text, row) => {
      const here = new Map();
      for (const w of words(text)) {
        let id = ids.get(w);
        if (id === undefined) {
          id = ids.size;
          ids.set(w, id);
          total.push(0);
          // How many groups of 3, 4 and 5 letters the word has, with a mark at each end.
          const n = w.length + 2;
          grams.push(Math.max(0, n - 2) + Math.max(0, n - 3) + Math.max(0, n - 4));
        }
        here.set(id, (here.get(id) ?? 0) + 1);
      }
      for (const [id, n] of here) {
        total[id] += 1;
        this.gramLength[row] += n * grams[id];
      }
      rows.push(here);
      if (row % 500 === 0) tick(row / this.size);
    });
    this.words = [...ids.keys()];
    // Where each word is: `at[from[w] .. from[w + 1]]` are passages, and `tf` how often.
    this.from = new Uint32Array(this.words.length + 1);
    total.forEach((n, id) => (this.from[id + 1] = this.from[id] + n));
    this.at = new Uint32Array(this.from[this.words.length]);
    this.tf = new Uint16Array(this.at.length);
    const next = this.from.slice();
    rows.forEach((here, row) => {
      for (const [id, n] of here) {
        this.at[next[id]] = row;
        this.tf[next[id]++] = n;
      }
    });
    this.byStem = new Map();
    this.words.forEach((w, id) => {
      if (isStop(w)) return;
      const s = stem(w);
      if (!this.byStem.has(s)) this.byStem.set(s, []);
      this.byStem.get(s).push(id);
    });
    rows.forEach((here, row) => {
      for (const [id, n] of here) if (!isStop(this.words[id])) this.stemLength[row] += n;
    });
    // One long line of all the words, so that a group of letters is found by a plain search.
    this.line = this.words.map((w) => `_${w}_`).join(" ");
    this.start = new Uint32Array(this.words.length);
    let position = 0;
    this.words.forEach((w, id) => {
      this.start[id] = position;
      position += w.length + 3;
    });
    const mean = (a) => Math.max(a.reduce((s, x) => s + x, 0) / Math.max(a.length, 1), 1);
    this.stemMean = mean(this.stemLength);
    this.gramMean = mean(this.gramLength);
  }

  #add(scores, wordsWithTimes, lengths, average, weight) {
    const tf = new Map();
    for (const [id, times] of wordsWithTimes)
      for (let i = this.from[id]; i < this.from[id + 1]; i++) tf.set(this.at[i], (tf.get(this.at[i]) ?? 0) + this.tf[i] * times);
    if (tf.size === 0) return;
    const idf = Math.log1p((this.size - tf.size + 0.5) / (tf.size + 0.5));
    for (const [row, n] of tf)
      scores[row] += (weight * idf * n * (K1 + 1)) / (n + K1 * (1 - B + (B * lengths[row]) / average));
  }

  stemScores(question) {
    const scores = new Float64Array(this.size);
    for (const [s, weight] of count(terms(question)))
      this.#add(scores, (this.byStem.get(s) ?? []).map((id) => [id, 1]), this.stemLength, this.stemMean, weight);
    return scores;
  }

  gramScores(question) {
    const scores = new Float64Array(this.size);
    for (const [gram, weight] of count(words(question).flatMap((w) => gramsOf(w)))) {
      const holders = new Map();
      for (let at = this.line.indexOf(gram); at >= 0; at = this.line.indexOf(gram, at + 1)) {
        const id = this.#wordAt(at);
        holders.set(id, (holders.get(id) ?? 0) + 1);
      }
      this.#add(scores, holders, this.gramLength, this.gramMean, weight);
    }
    return scores;
  }

  #wordAt(position) {
    let low = 0;
    let high = this.start.length - 1;
    while (low < high) {
      const middle = (low + high + 1) >> 1;
      if (this.start[middle] <= position) low = middle;
      else high = middle - 1;
    }
    return low;
  }
}
