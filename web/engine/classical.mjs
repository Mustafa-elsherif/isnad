// Chapters of old books are named once and then called "this". See src/isnad/classical.py.
import { stem, terms, words } from "./arabic.mjs";

let deeds = [];
let pointing = new Set();
let empty = new Set();
/** The lists of words are written once, in Python, and come with the models. */
export function learnWords(lists) {
  deeds = lists.deeds.map(([asked, told]) => ({ asked: new RegExp(asked, "u"), told: new RegExp(told, "u") }));
  pointing = new Set(lists.pointing);
  empty = new Set(lists.empty);
}

const deedOf = (question) => {
  const asked = words(question);
  return deeds.find((d) => asked.some((w) => d.asked.test(w)));
};
const tells = (deed, said) => (deed && said.some((w) => deed.told.test(w)) ? 1 : 0);
const bare = (text) => terms(text, { stemming: false });
const subjectOf = (question, deed) => new Set(bare(question).filter((w) => !deed?.asked.test(w)).map(stem));

function headingMatch(subject, title) {
  const heading = new Set(bare(title).map(stem).filter((s) => !empty.has(s)));
  const shared = [...heading].filter((s) => subject.has(s)).length;
  return shared ? (2 * shared) / (heading.size + subject.size) : 0;
}
function covered(question, title, text) {
  const asked = new Set(terms(question));
  const said = new Set(terms(`${title} ${text}`));
  return asked.size ? [...asked].filter((s) => said.has(s)).length / asked.size : 0;
}

export function passageFacts(question, { title, text, nth }) {
  const deed = deedOf(question);
  const match = headingMatch(subjectOf(question, deed), title);
  return [match, match / (1 + nth), tells(deed, words(text)), covered(question, title, text)];
}

export function moreOfSentence(question, title, sentence) {
  const deed = deedOf(question);
  const said = words(sentence);
  const points = said.slice(0, 6).some((w) => pointing.has(w)) ? 1 : 0;
  return [tells(deed, said), points * headingMatch(subjectOf(question, deed), title), covered(question, title, sentence)];
}
