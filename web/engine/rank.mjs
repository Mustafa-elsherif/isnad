// What a passage and a sentence are worth, as src/isnad/reranker.py, question.py and reader.py say.
import { charNgrams, sentences, stem, terms, words } from "./arabic.mjs";

const share = (query, target) => (query.size ? [...query].filter((x) => target.has(x)).length / query.size : 0);
const pairs = (list) => new Set(list.slice(1).map((w, i) => `${list[i]} ${w}`));

export function score(model, row) {
  return row.reduce((sum, x, i) => sum + ((x - model.mean[i]) / model.scale[i]) * model.weights[i], 0);
}

/** The highest `k` scores above nothing. Equal ones keep the order of the books. */
export function topK(scores, k, among = null) {
  const list = among ?? Array.from(scores.keys()).filter((i) => scores[i] > 0);
  return list
    .filter((i) => scores[i] > 0)
    .sort((a, b) => scores[b] - scores[a] || a - b)
    .slice(0, k);
}

function proximity(query, tokens) {
  if (!query.size) return 0;
  const hits = tokens.flatMap((t, i) => (query.has(t) ? [i] : []));
  let best = 0;
  hits.forEach((start, n) => {
    const near = new Set();
    for (let i = n; i < hits.length && hits[i] < start + 20; i++) near.add(tokens[hits[i]]);
    best = Math.max(best, near.size);
  });
  return best / query.size;
}

/** The facts that depend only on the question and one passage. */
export function pairFacts(question, title, text) {
  const asked = terms(question);
  const said = terms(text);
  const askedSet = new Set(asked);
  const saidWords = new Set(words(text));
  const titleWords = new Set(words(title));
  const numbers = words(question).filter((w) => /^\p{Nd}+$/u.test(w));
  return [
    share(askedSet, new Set(said)),
    share(new Set(terms(question, { stemming: false })), saidWords),
    share(new Set(terms(title, { stemming: false }).map(stem)), askedSet),
    share(pairs(asked), pairs(said)),
    numbers.some((n) => !saidWords.has(n) && !titleWords.has(n)) ? 1 : 0,
    proximity(askedSet, said),
    Math.log1p(said.length),
  ];
}

const set = (text) => new Set(text.split(" "));
const CUES = [
  ["time", set("متي تاريخ سنه عام")],
  ["number", set("كم عدد مساحه نسبه طول")],
  ["place", set("اين")],
  ["reason", set("لماذا سبب")],
];
const MONTHS = set(
  "يناير فبراير مارس ابريل مايو يونيو يوليو اغسطس سبتمبر اكتوبر نوفمبر ديسمبر " +
    "محرم المحرم صفر ربيع جمادي رجب شعبان رمضان شوال القعده الحجه",
);
const COUNTS = set(
  "الف الاف مليون ملايين مليار عشرون عشرين ثلاثون ثلاثين اربعون اربعين خمسون خمسين ستون ستين " +
    "سبعون سبعين ثمانون ثمانين تسعون تسعين",
);
const NAMED = set("بن ابن بنت ابو ابي ابا");
const PLACE = set("في مدينه دوله شمال جنوب شرق غرب قرب تقع يقع");
const REASON = set("بسبب لان نتيجه ادي لذلك بهدف سببه وسبب لاجل");
const HUNDREDS = /ماي(?:ه|تين|تان)$/u;
const YEAR = /^(?:1\d{3}|20\d{2})$/;

export function answerKind(question) {
  const asked = words(question);
  if (asked[0] === "من") return "person";
  return CUES.find(([, cues]) => asked.some((w) => cues.has(w)))?.[0] ?? "other";
}

export function matchesKind(kind, text) {
  const said = new Set(words(text));
  const any = (test) => [...said].some(test);
  const hundreds = any((w) => HUNDREDS.test(w));
  if (kind === "time") return any((w) => MONTHS.has(w) || YEAR.test(w)) || (hundreds && said.has("سنه"));
  if (kind === "number") return hundreds || any((w) => COUNTS.has(w) || /\p{Nd}/u.test(w));
  if (kind === "person") return any((w) => NAMED.has(w));
  if (kind === "place") return any((w) => PLACE.has(w));
  if (kind === "reason") return any((w) => REASON.has(w));
  return false;
}

/** Every sentence of a passage, with what the reader looks at. */
export function sentenceFacts(question, title, text, rank) {
  const spans = sentences(text);
  const texts = spans.map(([a, b]) => text.slice(a, b));
  const kind = answerKind(question);
  const asked = new Set(terms(question));
  const grams = new Set(charNgrams(question));
  const covered = texts.map((t) => new Set(terms(t).filter((x) => asked.has(x))));
  const named = new Set(terms(title));
  const fresh = new Set([...asked].filter((x) => !named.has(x)));
  const size = Math.max(asked.size, 1);
  const checkable = kind !== "person" && kind !== "other";
  return spans.map((span, i) => {
    const around = new Set([...(covered[i - 1] ?? []), ...covered[i], ...(covered[i + 1] ?? [])]);
    const said = new Set(charNgrams(texts[i]));
    const matched = matchesKind(kind, texts[i]);
    return {
      span,
      row: [
        covered[i].size / size,
        [...covered[i]].filter((x) => fresh.has(x)).length / Math.max(fresh.size, 1),
        around.size / size,
        [...grams].filter((g) => said.has(g)).length / Math.max(grams.size, 1),
        matched ? 1 : 0,
        checkable && !matched ? 1 : 0,
        i === 0 ? 1 : 0,
        i / texts.length,
        Math.log1p(words(texts[i]).length),
        1 / rank,
      ],
    };
  });
}
