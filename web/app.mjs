const $ = (id) => document.getElementById(id);
const digits = (n) => n.toLocaleString("ar-EG");
const el = (tag, words, more = {}) => Object.assign(document.createElement(tag), { textContent: words ?? "" }, more);
const pageOf = (page) => (page ? `ج ${digits(page.volume)}، ص ${digits(page.number)}` : "");

const INDEX = [
  "من بنى الجامع الأزهر؟",
  "لماذا سميت القاهرة بهذا الاسم؟",
  "ما القلقاس؟",
  "كم ذراعا يبلغ النيل حتى يتم الخراج؟",
  "من هدم الأهرام الصغار التي بالجيزة؟",
  "ما سبب بناء المارستان المنصوري؟",
  "كيف يفرخ البيض بمصر من غير حضان الدجاج؟",
  "كم يوما أقامت النار في الفسطاط حين أحرقها شاور؟",
  "أين دفنت السيدة نفيسة؟",
  "ما عيد الشهيد بمصر؟",
];

const worker = new Worker(new URL("engine/worker.mjs", import.meta.url), { type: "module" });
const waiting = new Map();
let last = 0;
/** Ask the worker, and wait for the answer that carries the same number. */
const send = (job, more = {}) =>
  new Promise((done, fail) => {
    const id = (last += 1);
    waiting.set(id, { done, fail });
    worker.postMessage({ job, id, ...more });
  });

let shelf = [];
let answers = [];
let chosen = { answer: 0, quote: 0 };
let sheet = null;

const using = () => (own ? ["own"] : [...document.querySelectorAll(".book input:checked")].map((i) => i.value));
let own = false;

worker.onmessage = ({ data }) => {
  const names = { opening: () => `يُفتح ${shelf.find((b) => b.id === data.id).title}…`, reading: () => `تُقرأ الصفحات… ${digits(Math.round(data.done * 100))}٪` };
  if (names[data.kind]) $("state").textContent = names[data.kind]();
  else if (data.kind === "ready") ready(data);
  else {
    const wait = waiting.get(data.id);
    waiting.delete(data.id);
    if (data.kind === "trouble") wait ? wait.fail(new Error(data.words)) : ($("state").textContent = "تعذر فتح الكتب. حدّث الصفحة.");
    else wait?.done(data);
  }
};

function ready({ passages, ms }) {
  $("go").disabled = false;
  $("state").textContent = `${digits(passages)} فقرة قُرئت على جهازك في ${digits(+(ms / 1000).toFixed(1))} ثانية.`;
  const asked = new URLSearchParams(location.hash.slice(1)).get("q");
  $("question").value = asked || INDEX[0];
  ask($("question").value).then(fillIndex);
}

async function ask(question) {
  question = question.trim();
  if (!question) return;
  if (!using().length) {
    $("state").textContent = "اختر كتابًا واحدًا على الأقل من الرف.";
    return;
  }
  history.replaceState(null, "", `#${new URLSearchParams({ q: question })}`);
  $("folio").setAttribute("aria-busy", "true");
  const found = await send("ask", { question, books: using() });
  answers = found.answers;
  await show(0, 0);
  way(found);
  $("folio").setAttribute("aria-busy", "false");
  // How many answers have been shown, for whoever needs to wait for the next one.
  $("folio").dataset.answers = String(Number($("folio").dataset.answers ?? 0) + 1);
}

const VERDICT = {
  confident: "قال:",
  uncertain: "أقرب ما في الكتب، وقد لا يكون هو الجواب:",
  not_found: "ليس في الكتب شيء قريب من هذا السؤال. جرّب كلمات أخرى.",
};

async function show(answer, quote) {
  chosen = { answer, quote };
  const { evidence, status } = answers[answer];
  $("tabs").hidden = answers.length < 2;
  $("tabs").replaceChildren(
    ...answers.map((a, i) => {
      const b = el("button", a.question, { type: "button", onclick: () => show(i, 0) });
      b.setAttribute("aria-pressed", String(i === answer));
      return b;
    }),
  );
  $("verdict").textContent = VERDICT[status];
  const e = evidence[quote];
  for (const part of ["quote", "page", "whole", "copy"]) $(part).hidden = !e;
  $("before").hidden = $("after").hidden = true;
  $("chapter").textContent = e?.chapter ?? "";
  $("chain").replaceChildren(...(e ? chain(e) : []));
  $("notes").replaceChildren(...evidence.flatMap((other, i) => (i === quote ? [] : [note(other, () => show(answer, i))])));
  if (!e) return;
  $("quote").textContent = e.quote.replace(/\s+/g, " ");
  sheet = e.page ? (await send("page", { book: e.book.id, n: e.page.n, to: e.to })).sheet : { from: e.around.from, text: e.around.text };
  $("whole").hidden = false;
  passage(e);
}

/** The printed page around the quote, or as much of it as gives the quote its sense. */
function passage(e, whole = false) {
  const { text, from, turn } = sheet;
  const start = Math.max(0, e.from - from);
  const end = Math.min(text.length, e.to - from);
  let a = 0;
  let b = text.length;
  if (!whole) {
    if (start > 260) a = text.indexOf(" ", start - 230) + 1;
    if (text.length - end > 420) b = text.lastIndexOf(" ", end + 380);
  }
  const piece = (x, y) => {
    if (turn === undefined || turn < x || turn >= y) return [text.slice(x, y)];
    return [text.slice(x, turn), el("span", ` ⁘ ${pageOf({ volume: sheet.volume, number: sheet.number + 1 })} ⁘ `), text.slice(turn, y)];
  };
  const mark = el("mark");
  mark.append(...piece(start, end));
  $("page").replaceChildren(a ? "… " : "", ...piece(a, start), mark, ...piece(end, b), b < text.length ? " …" : "");
  $("whole").hidden = whole || (!a && b === text.length);
  $("before").hidden = !e.page || sheet.n === 0;
  $("after").hidden = !e.page || sheet.n === sheet.last;
}

async function leaf(step) {
  const e = answers[chosen.answer].evidence[chosen.quote];
  sheet = (await send("page", { book: e.book.id, n: sheet.n + step, to: 0 })).sheet;
  $("chapter").textContent = sheet.chapter;
  $("page").replaceChildren(el("span", `${pageOf(sheet)}\n`), sheet.text);
  $("before").hidden = sheet.n === 0;
  $("after").hidden = sheet.n === sheet.last;
  $("whole").hidden = true;
  $("folio").scrollIntoView();
}

function chain({ book, chapter, page }) {
  const link = (words, about, more = "") => {
    const li = el("li");
    li.append(el("b", words, { className: more }), el("span", about));
    return li;
  };
  if (book.id === "own") return [link(book.title, "نصك أنت")];
  const out = [link(book.author, `ت ${digits(book.died)} هـ`), link(book.title, ""), link(chapter, ""), link(pageOf(page), "", "where")];
  const source = el("a", "الأصل في المدونة", { href: book.source });
  out.at(-1).lastChild.append(source);
  return out;
}

function note(e, onclick) {
  const b = $("note").content.firstElementChild.cloneNode(true);
  b.querySelector("q").textContent = e.quote.replace(/\s+/g, " ");
  b.querySelector("cite").textContent = [e.book.author || e.book.title, pageOf(e.page)].filter(Boolean).join("، ");
  b.onclick = onclick;
  return b;
}

/** What was done to get here, in the numbers of this question. */
function way({ answers: [a], passages, ms }) {
  const step = (n, words) => {
    const li = el("li");
    li.append(el("b", digits(n)), el("span", words));
    return li;
  };
  $("steps").replaceChildren(
    step(passages, "فقرة قورنت بالسؤال، بجذوع الكلمات وبمقاطع الحروف"),
    step(a.candidates, "بقيت، وأعاد نموذج متعلَّم ترتيبها"),
    step(a.sentences, "جملة قُرئت في أفضل خمس فقرات"),
    step(ms, "من ألف من الثانية استغرقها ذلك على جهازك"),
  );
  const best = Math.max(...a.hits.map((h) => h.score), 1);
  const row = (h) => {
    const tr = el("tr");
    const place = own ? "" : shelf.find((b) => b.id === h.book)?.author;
    tr.append(el("td", digits(h.rank)), el("td", h.chapter), el("td", place), el("td", `${digits(Math.round(h.row[4] * 100))}٪`), el("td", `${digits(Math.round(h.row[9] * 100))}٪`));
    const cell = el("td");
    cell.innerHTML = '<svg viewBox="0 0 260 18" role="img"><rect height="18" fill="#b98d2e"/></svg>';
    cell.firstChild.setAttribute("aria-label", h.score.toFixed(1));
    const long = Math.max(3, (260 * h.score) / best);
    cell.firstChild.firstChild.setAttribute("width", String(long));
    cell.firstChild.firstChild.setAttribute("x", String(260 - long));
    tr.append(cell);
    return tr;
  };
  const head = el("thead");
  head.append(el("tr"));
  head.firstChild.append(...["", "الباب", "المؤلف", "كلمات السؤال فيها", "وهي متقاربة", "حكم النموذج"].map((t) => el("th", t, { scope: "col" })));
  const body = el("tbody");
  body.append(...a.hits.map(row));
  $("ranks").replaceChildren(head, body);
}

/** An index whose page numbers are found, one question at a time, by asking. */
async function fillIndex() {
  for (const li of $("index").children) {
    const { answers: found } = await send("ask", { question: li.dataset.question, books: shelf.map((b) => b.id) });
    const e = found[0].evidence[0];
    if (e) li.querySelector("span").textContent = `${e.book.author} ${digits(e.page.volume)}/${digits(e.page.number)}`;
  }
}

function tookOwn({ passages }) {
  own = passages > 0;
  $("state").textContent = own ? `يُسأل الآن نصك وحده: ${digits(passages)} فقرة.` : "عادت الكتب الثلاثة.";
  if (own) $("question").focus();
}

$("form").onsubmit = (event) => {
  event.preventDefault();
  if ($("go").disabled) return;
  ask($("question").value);
  $("folio").scrollIntoView({ block: "start" });
};
$("whole").onclick = () => passage(answers[chosen.answer].evidence[chosen.quote], true);
$("before").onclick = () => leaf(-1);
$("after").onclick = () => leaf(1);
$("copy").onclick = async () => {
  const e = answers[chosen.answer].evidence[chosen.quote];
  const from = [e.book.author, e.book.title, pageOf(e.page)].filter(Boolean).join("، ");
  await navigator.clipboard.writeText(`«${e.quote.replace(/\s+/g, " ")}»\n${from}`);
  $("copy").textContent = "نُسخ";
  setTimeout(() => ($("copy").textContent = "انسخ مع المصدر"), 1600);
};
$("use").onclick = async () => {
  // Nothing is asked until the text has been read, or the books would answer instead.
  $("go").disabled = true;
  tookOwn(await send("own", { title: "نصك", text: $("text").value }));
  $("go").disabled = false;
};

$("index").append(
  ...INDEX.map((question) => {
    const li = el("li");
    li.dataset.question = question;
    const b = el("button", "", { type: "button" });
    b.append(el("b", question), el("i"), el("span", "…"));
    b.onclick = () => {
      $("question").value = question;
      $("form").requestSubmit();
    };
    li.append(b);
    return li;
  }),
);

shelf = await (await fetch("books/shelf.json")).json();
$("books").append(
  ...shelf.map((book) => {
    const label = el("label", "", { className: "book" });
    const box = el("input", "", { type: "checkbox", value: book.id, checked: true });
    box.onchange = () => ask($("question").value);
    label.append(box, el("b", book.title), el("span", `${book.author}، ت ${digits(book.died)} هـ`), el("small", `${digits(book.pages)} صفحة، ${digits(book.words)} كلمة`));
    return label;
  }),
);
worker.postMessage({ job: "open", books: shelf });
