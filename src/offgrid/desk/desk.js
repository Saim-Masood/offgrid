// Everything from a bill was written by a stranger. It goes on the page with textContent, never as HTML.
import { createCounter } from "./counter.js";

const $ = (id) => document.getElementById(id);
const key = location.hash.slice(1) || sessionStorage.getItem("key") || "";
sessionStorage.setItem("key", key); // so that reloading the page still works
history.replaceState(null, "", "/");

let state = null, last = "", current = null, problem = null, shown = null, busy = false;
let counter = null;
try {
  counter = createCounter($("scene"), (row) => pick(row));
} catch (error) { // no 3D on this computer: the text version does the same work
  console.warn(error);
  asText(true);
  $("as-text").hidden = true;
}

function asText(on) {
  $("paper").hidden = !on;
  $("scene").hidden = on;
  $("as-text").setAttribute("aria-pressed", on);
}

async function call(path, body) {
  const options = { headers: { "X-Offgrid-Key": key } };
  if (body) Object.assign(options, { method: "POST", body: JSON.stringify(body) });
  let answer;
  try {
    answer = await fetch(path, options);
  } catch {
    throw new Error("Offgrid is closed. Start it again with: offgrid open");
  }
  const words = await answer.json();
  if (!answer.ok) throw new Error(words.error);
  return words;
}

function complain(message) {
  $("error").textContent = message;
  $("error").hidden = !message;
}

const rupees = (text) => "Rs " + thousands(text);
const thousands = (text) => String(text).replace(/\B(?=(\d{3})+(?!\d))(?<!\.\d*)/g, ",");
const count = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
const open = (id) => state.findings.filter((f) => f.bill === id && f.state === "waiting");
const finished = (bill) => bill.state === "done" && !open(bill.id).length;
const bill = () => state.bills.find((b) => b.id === current);

function element(name, text, className = "") {
  const one = document.createElement(name);
  one.textContent = text;
  one.className = className;
  return one;
}

function step(b) {
  if (!b.text) return "Opening the file";
  if (!b.lines.length) return "Reading the bill";
  return b.lines.some((x) => x.agreed) ? "Working out special terms" : "Looking up agreed prices";
}

function label(b) {
  if (b.state === "working") return step(b);
  if (b.state === "unfinished") return "Check by hand";
  if (b.state === "broken") return "Cannot be opened";
  if (b.state === "new") return "Not checked";
  return open(b.id).length ? `${open(b.id).length} to decide` : "Decided";
}

function drawBills() {
  $("bills").replaceChildren(...state.bills.map((b) => {
    const button = element("button", b.file);
    button.type = "button";
    button.append(element("small", label(b)));
    button.classList.toggle("todo", open(b.id).length > 0 || ["unfinished", "broken"].includes(b.state));
    button.setAttribute("aria-current", b.id === current);
    button.addEventListener("click", () => choose(b.id));
    const item = document.createElement("li");
    item.append(button);
    return item;
  }));
}

function drawTop() {
  const left = state.bills.filter((b) => b.state !== "done").length, now = state.bills.find((b) => b.state === "working");
  $("folder").textContent = `${count(state.bills.length, "bill")} in ${state.folder}`;
  $("progress").textContent = state.running ? (now ? `${now.file}: ${step(now).toLowerCase()}` : "Getting ready") : "";
  $("check").hidden = state.running || !left;
  $("check").textContent = `Check ${count(left, "bill")}`;
  const approved = state.findings.filter((f) => f.state === "approved").length;
  $("open-letter").textContent = `Letter (${approved})`;
}

// What the panel says about the bill, from most to least urgent.
function words(b) {
  if (problem) {
    const line = problem.line ? b.lines[problem.line - 1] : null;
    return [line ? line.name : "The whole bill", sentence(problem.why)];
  }
  if (!b) return ["There are no bills here", "Put bills in the folder as .txt, .pdf, .jpg or .png, then reload this page."];
  if (b.state === "working") return [step(b), "This takes some minutes for each bill. You can decide about other bills while you wait."];
  if (b.state === "unfinished") return ["Check this bill by hand", "The AI did not finish it, so nothing here has been judged."];
  if (b.state === "broken") return ["This file cannot be opened", "Check the paper bill by hand, and ask the supplier for a new copy."];
  if (b.state === "new") return ["Not checked yet", state.running ? "It is waiting for its turn." : "Start the check at the top of the page."];
  if (state.findings.some((f) => f.bill === b.id)) return ["You have decided everything on this bill", "The letter holds the problems you put in it."];
  return ["No overcharge found", "Look at the products below before you pay. A wrong match can hide a mistake."];
}
const sentence = (text) => text.charAt(0).toUpperCase() + text.slice(1) + ".";

function drawLedger() {
  const b = bill(), [title, why] = words(b);
  $("title").textContent = title;
  $("why").textContent = why + (b?.photo ? " This bill was read from a photo, so compare it with the paper." : "");
  $("sums").hidden = $("decide").hidden = !problem;
  if (problem) {
    $("charged").textContent = rupees(problem.charged);
    $("expected").textContent = rupees(problem.expected);
    $("over").textContent = rupees(problem.over);
    $("over").parentElement.hidden = Number(problem.over) === 0; // a question, not an accusation
  }
  $("matches").hidden = !b?.lines.some((x) => x.agreed) && b?.state !== "done";
  $("matches").tBodies[0].replaceChildren(...(b?.lines ?? []).map((line, i) => {
    const row = document.createElement("tr"), name = document.createElement("td"), button = element("button", line.name);
    button.type = "button";
    button.addEventListener("click", () => { mark(line.rows); counter?.ring(line.rows); });
    name.append(button);
    const agreed = element("td", line.agreed ?? "Not on the price list");
    // An honest bill is never below the agreed price, so this is a sign of a wrong match.
    if (line.fair && Number(line.fair) > Number(line.charged)) {
      row.className = "strange";
      agreed.append(element("small", "Charged less than agreed. Is this the right product?"));
    }
    row.append(name, agreed, element("td", line.fair ? thousands(line.fair) : "?"), element("td", thousands(line.charged)));
    if (problem?.line === i + 1) row.classList.add("here");
    return row;
  }));
}

function mark(rows) {
  [...$("paper").children].forEach((row, i) => row.classList.toggle("here", Boolean(rows) && i >= rows[0] && i < rows[1] && row.textContent.trim() !== ""));
  $("paper").querySelector(".here")?.scrollIntoView({ block: "nearest" });
}

function pick(row) {
  const line = bill()?.lines.find((x) => x.rows && row >= x.rows[0] && row < x.rows[1]);
  if (!line) return;
  mark(line.rows);
  counter?.ring(line.rows);
}

const rowsOf = (b, finding) => {
  if (finding.line) return b.lines[finding.line - 1]?.rows;
  const total = b.text.split("\n").findLastIndex((row) => /total/i.test(row));
  return total < 0 ? null : [total, total + 1];
};

async function drawPaper(b) {
  const text = b.text || `${b.file}\n\n${b.state === "broken" ? "This file cannot be opened." : "This file is opened\nwhen the check starts."}`;
  if (shown?.id !== b.id || shown.text !== text) {
    shown = { id: b.id, text, read: 0 };
    $("paper").replaceChildren(...text.split("\n").map((row) => element("li", row || " ")));
    const landing = counter?.show(text);
    for (const f of state.findings.filter((f) => f.bill === b.id && f.state !== "waiting")) counter?.imprint(rowsOf(b, f), f.state === "approved");
    await landing;
  }
  if (shown.id !== b.id || shown.text !== text) return; // another bill was chosen meanwhile
  for (const line of b.lines.slice(shown.read)) counter?.dot(line.rows);
  shown.read = b.lines.length;
  if (problem && shown.problem !== problem.id) {
    shown.problem = problem.id;
    mark(rowsOf(b, problem));
    await counter?.ring(rowsOf(b, problem));
  }
}

function draw() {
  current = bill()?.id ?? (state.bills.find((b) => open(b.id).length) ?? state.bills.find((b) => b.state === "working") ?? state.bills[0])?.id;
  problem = current ? open(current)[0] ?? null : null;
  drawTop();
  drawBills();
  drawLedger();
  counter?.pile(state.bills.filter((b) => finished(b) && b.id !== current).length);
  if (bill()) drawPaper(bill());
}

function choose(id) {
  if (busy) return;
  current = id;
  complain(state.stopped);
  draw();
}

function take(next) {
  const text = JSON.stringify(next);
  if (text === last) return false;
  last = text;
  state = next;
  return true;
}

async function refresh() {
  if (busy) return;
  try {
    const next = await call("/api/state");
    if (!busy && take(next)) { complain(state.stopped); draw(); }
  } catch (error) {
    complain(error.message);
  }
}

async function decide(approved) {
  if (busy || !problem) return;
  busy = true;
  $("yes").disabled = $("no").disabled = true;
  const b = bill(), rows = rowsOf(b, problem);
  try {
    take(await call("/api/decide", { id: problem.id, seen: problem.seen, approved }));
    complain("");
    await counter?.press(rows, approved);
    if (finished(bill())) {
      const next = state.bills.find((x) => open(x.id).length);
      if (next) { await counter?.file(); current = next.id; shown = null; }
    }
  } catch (error) {
    complain(error.message);
  }
  busy = false;
  $("yes").disabled = $("no").disabled = false;
  draw();
  // Not on the button: a second press of Enter would decide about something nobody has read yet.
  $("title").focus();
}

$("yes").addEventListener("click", () => decide(true));
$("no").addEventListener("click", () => decide(false));
$("as-text").addEventListener("click", () => asText($("paper").hidden));
$("check").addEventListener("click", async () => {
  $("check").disabled = true;
  try { take(await call("/api/check", {})); complain(state.stopped); draw(); } catch (error) { complain(error.message); }
  $("check").disabled = false;
});
$("open-letter").addEventListener("click", () => {
  const any = state?.findings.some((f) => f.state === "approved");
  $("letter-text").textContent = any ? state.letter : "The letter is empty. It fills when you put a problem in it.";
  $("copy").hidden = !any;
  $("copy").textContent = "Copy the letter";
  $("letter").showModal();
});
$("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(state.letter);
  $("copy").textContent = "Letter copied";
});
$("close").addEventListener("click", () => $("letter").close());

await refresh();
setInterval(() => { if (state?.running && !document.hidden) refresh(); }, 3000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
