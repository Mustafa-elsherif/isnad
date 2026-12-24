// Where things stand in a book: its chapters, its printed pages, and the passages cut from it.
import { sentences } from "./arabic.mjs";

/** A book as scripts/build_web.py packed it. Some hosts unpack it on the way, so look first. */
export async function unpack(bytes) {
  const packed = bytes[0] === 0x1f && bytes[1] === 0x8b;
  const body = new Response(bytes);
  return packed ? new Response(body.body.pipeThrough(new DecompressionStream("gzip"))).json() : body.json();
}

/** The last thing in an ordered list that starts at or before a place. */
function lastBefore(list, place) {
  let low = 0;
  let high = list.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (list[middle][0] <= place) low = middle + 1;
    else high = middle;
  }
  return low - 1;
}
/** Which page holds a place. A page is written down by where it ends. */
export const pageAt = (book, place) => lastBefore(book.pages, place) + 1;
export const chapterAt = (book, place) => book.chapters[lastBefore(book.chapters, place)]?.[2] ?? "";

/** The passages, each with its chapter's title and how far into the chapter it stands. */
export function passagesOf(book) {
  let chapter = -2;
  let nth = 0;
  return book.passages.map(([start, end], n) => {
    const here = lastBefore(book.chapters, start);
    nth = here === chapter ? nth + 1 : 0;
    chapter = here;
    return { id: `${book.id}:${n}`, title: book.chapters[here]?.[2] ?? "", text: book.text.slice(start, end), book: book.id, start, nth };
  });
}

/** Someone's own text as a book with one chapter and no pages, cut at its sentences. */
export function fromText(title, text) {
  const spans = sentences(text);
  const passages = [];
  for (let i = 0; i < spans.length; ) {
    let j = i + 1;
    while (j < spans.length && spans[j][1] - spans[i][0] <= 700) j++;
    passages.push([spans[i][0], spans[j - 1][1]]);
    if (j === spans.length) break;
    i = Math.max(j - 1, i + 1);
  }
  return { id: "own", title, author: "", died: 0, text, chapters: [[0, 1, title]], pages: [[text.length + 1, 0, 0]], passages };
}

/** One quote as the page shows it: who says it, where, and the passage around it. */
export function placed(book, { passage, start, end, quote, score }) {
  const from = passage.start + start;
  const to = passage.start + end;
  const n = pageAt(book, from);
  const page = book.pages[n];
  const { id, title, author, died, source } = book;
  return {
    quote,
    score,
    from,
    to,
    book: { id, title, author, died, source },
    chapter: passage.title,
    page: page?.[2] ? { n, volume: page[1], number: page[2] } : null,
    around: { from: passage.start, text: passage.text },
  };
}

/** A printed page, and the rest of a quote that runs over its foot. `turn` is where the page ends. */
export function sheet(book, n, to = 0) {
  const [end, volume, number] = book.pages[n];
  const from = n ? book.pages[n - 1][0] : 0;
  const over = to > end ? { turn: end - from } : {};
  const text = book.text.slice(from, Math.max(end, to));
  return { id: book.id, n, from, text, volume, number, last: book.pages.length - 1, chapter: chapterAt(book, from), ...over };
}
