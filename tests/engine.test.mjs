// The page's engine, on the real books. That it gives Python's answers is checked by
// scripts/compare_engines.py, which asks both.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test, { before } from "node:test";
import { normalize, sentences, stem, words } from "../web/engine/arabic.mjs";
import { Engine, askAll, splitQuestion } from "../web/engine/engine.mjs";
import { fromText, passagesOf, placed, sheet, unpack } from "../web/engine/shelf.mjs";

const read = (path) => readFileSync(new URL(`../web/${path}`, import.meta.url));
const models = JSON.parse(read("engine/models.json"));
let shelf;
let engine;
before(async () => {
  const list = JSON.parse(read("books/shelf.json"));
  shelf = await Promise.all(list.map(async (b) => ({ ...b, ...(await unpack(read(`books/${b.id}.json.gz`))) })));
  engine = new Engine(shelf.flatMap(passagesOf), models, { classical: true });
});
const bookOf = (id) => shelf.find((b) => b.id === id);

test("the shelf says what the books hold, and where they came from", () => {
  for (const b of JSON.parse(read("books/shelf.json"))) {
    const book = bookOf(b.id);
    assert.deepEqual([book.passages.length, book.pages.length], [b.passages, b.pages]);
    assert.match(b.source, /^https:\/\/github\.com\/OpenITI\/\w+\/blob\/[0-9a-f]{40}\//);
  }
});

test("the first question finds who founded al-Azhar", () => {
  const [{ evidence, status }] = askAll(engine, "من بنى الجامع الأزهر؟");
  assert.notEqual(status, "not_found");
  assert.ok(evidence.some((e) => e.quote.includes("جوهر")), evidence.map((e) => e.quote).join("\n"));
});

test("a quote is an exact piece of its book, and its printed page holds it", () => {
  for (const question of ["ما القلقاس؟", "أين دفنت السيدة نفيسة؟", "ما عيد الشهيد بمصر؟", "كم طول الهرم الكبير؟"]) {
    for (const found of engine.ask(question).evidence) {
      const book = bookOf(found.passage.book);
      const e = placed(book, found);
      assert.equal(book.text.slice(e.from, e.to), e.quote);
      const page = sheet(book, e.page.n, e.to);
      assert.ok(page.text.includes(e.quote));
      assert.equal(page.text, book.text.slice(page.from, page.from + page.text.length));
      if (page.turn !== undefined) assert.ok(e.from - page.from < page.turn && e.to - page.from > page.turn);
    }
  }
});

test("a book can be asked alone", () => {
  const only = engine.ask("ما القلقاس؟", (p) => p.book === "ifada");
  assert.ok(only.hits.length);
  assert.ok(only.hits.every((h) => h.passage.book === "ifada"));
});

test("words that nobody wrote find nothing", () => {
  const { status, evidence } = engine.ask("xylophone");
  assert.deepEqual([status, evidence.length], ["not_found", 0]);
});

test("a question of two parts carries its subject into the second", () => {
  assert.deepEqual(splitQuestion("من بنى باب زويلة وأين يقع؟"), ["من بنى باب زويلة", "أين يقع"]);
  assert.deepEqual(splitQuestion("من هو والد المعز؟"), ["من هو والد المعز"]);
});

test("one's own text is quoted from its own letters", () => {
  const text = "تُفتَحُ المكتبةُ في السابعةِ صباحًا. وتُغلَق في العاشرة مساءً.";
  const book = fromText("نصي", text);
  const mine = new Engine(passagesOf(book), models);
  const [found] = mine.ask("متى تفتح المكتبة؟").evidence;
  const e = placed(book, found);
  assert.equal(e.quote, "تُفتَحُ المكتبةُ في السابعةِ صباحًا.");
  assert.equal(text.slice(e.from, e.to), e.quote);
  assert.equal(e.page, null);
});

test("a host that unpacks the file on the way does no harm", async () => {
  const plain = new TextEncoder().encode('{"id":"x"}');
  assert.deepEqual(await unpack(plain), { id: "x" });
});

test("spelling, stems and sentences", () => {
  assert.equal(normalize("أُسِّسَت إلى آخِرٍ ٱلمدينة ١٢"), "اسست الي اخر المدينه 12");
  assert.deepEqual(words("بناه/بناها، «سنة»"), ["بناه", "بناها", "سنه"]);
  assert.equal(stem("والمدينه"), "مدين");
  assert.deepEqual(sentences("قال: نعم. ثم مضى\nوعاد"), [[0, 9], [10, 16], [17, 21]]);
});
