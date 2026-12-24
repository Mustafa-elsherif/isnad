// Spelling, stems and letter groups, the same as src/isnad/normalize.py and tokenize.py.

const MAP = new Map(Object.entries({ أ: "ا", إ: "ا", آ: "ا", ٱ: "ا", ى: "ي", ی: "ي", ئ: "ي", ؤ: "و", ة: "ه", ک: "ك", ۀ: "ه" }));
for (let i = 0; i < 10; i++) {
  MAP.set(String.fromCharCode(0x0660 + i), String(i));
  MAP.set(String.fromCharCode(0x06f0 + i), String(i));
}
const MAPPED = new RegExp(`[${[...MAP.keys()].join("")}]`, "gu");
// Vowel marks, the long dash inside words, and characters nobody sees.
const DROPPED = /[\p{Mn}\p{Cf}\u0640]/gu;
const WORD = /[\p{L}\p{N}]+/gu;

export const normalize = (text) =>
  text.replace(DROPPED, "").replace(MAPPED, (c) => MAP.get(c)).toLowerCase().replace(DROPPED, "");

export const words = (text) => normalize(text).match(WORD) ?? [];

const STOP = new Set(
  (
    "في من على إلى عن مع هو هي هم هذا هذه ذلك تلك التي الذي الذين ما ماذا متى أين كيف " +
    "كم أي هل لماذا أن إن كان كانت يكون تكون قد لقد لم لن لا أو ثم و ف ب ل ك كل بعض بين " +
    "بعد قبل عند حتى إذا كما أما لكن بل غير منذ حيث عام بن"
  )
    .split(" ")
    .map(normalize),
);
export const isStop = (word) => STOP.has(word);

const PREFIXES = ["وال", "بال", "كال", "فال", "لل", "ال", "و"];
const SUFFIXES = ["ها", "ان", "ات", "ون", "ين", "يه", "ه", "ي"];

export function stem(word) {
  for (const prefix of PREFIXES) {
    if (word.startsWith(prefix) && word.length - prefix.length >= (prefix === "و" ? 3 : 2)) {
      word = word.slice(prefix.length);
      break;
    }
  }
  for (const suffix of SUFFIXES) {
    if (word.endsWith(suffix) && word.length - suffix.length >= 2) word = word.slice(0, -suffix.length);
  }
  return word;
}

export function terms(text, { stemming = true, stopwords = true } = {}) {
  let found = words(text);
  if (stopwords) found = found.filter((w) => !STOP.has(w));
  return stemming ? found.map(stem) : found;
}

export function gramsOf(word, low = 3, high = 5) {
  const padded = `_${word}_`;
  const out = [];
  for (let n = low; n <= high; n++) for (let i = 0; i + n <= padded.length; i++) out.push(padded.slice(i, i + n));
  return out;
}
export const charNgrams = (text) => words(text).flatMap((w) => gramsOf(w));

/** [start, end) of each sentence, as src/isnad/chunk.py finds them. */
export function sentences(text) {
  const out = [];
  let start = 0;
  const close = (end) => {
    const raw = text.slice(start, end);
    if (raw.trim()) out.push([start + raw.length - raw.trimStart().length, start + raw.trimEnd().length]);
  };
  for (const m of text.matchAll(/(?<=[.!?؟؛])\s+|\s*\n\s*/gu)) {
    close(m.index);
    start = m.index + m[0].length;
  }
  close(text.length);
  return out;
}
