// Tests the public page with the photos from draw_receipts.py, in a real browser without a window.
//
//   node evals/page.mjs <folder with photos> [part of a name]
//
// Used by:        you, after a change to site/. It needs Node.js and Microsoft Edge. Nothing is sent anywhere.
// Start reading:  browser() opens the page, the block after it gives each photo to readPhoto(), count() compares.
// The idea:       an exam with the answers in a closed envelope (answers.json). The page never sees them.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join, resolve, sep } from "node:path";

const [folder, only = ""] = process.argv.slice(2);
const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  site = resolve("site"),
  photos = resolve(folder);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg" };
const answers = JSON.parse(readFileSync(join(photos, "answers.json"), "utf8")),
  names = Object.keys(answers).filter((name) => name.includes(only));

const server = createServer((request, reply) => {
  const path = decodeURIComponent(new URL(request.url, "http://x").pathname),
    root = path.startsWith("/photos/") ? photos : site;
  const file = resolve(root, `.${root === photos ? path.slice(7) : path === "/" ? "/index.html" : path}`);
  if (!file.startsWith(root + sep)) return void reply.writeHead(404).end();
  try {
    reply
      .writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream" })
      .end(readFileSync(file));
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    reply.writeHead(404).end();
  }
}).listen(0, "127.0.0.1");
await new Promise((done) => server.once("listening", done));
const home = `http://127.0.0.1:${server.address().port}`;

/** One browser, and a function that runs code in the page. */
async function browser() {
  const own = mkdtempSync(join(tmpdir(), "offgrid-page-"));
  const edge = spawn(
    EDGE,
    ["--headless=new", "--no-first-run", "--remote-debugging-port=0", `--user-data-dir=${own}`, `${home}/`],
    { stdio: ["ignore", "ignore", "pipe"] },
  );
  const port = await new Promise((done) =>
    edge.stderr.on("data", (text) => {
      const found = /127\.0\.0\.1:(\d+)/.exec(text);
      if (found) done(found[1]);
    }),
  );
  let page;
  while (!page)
    page = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(
      (one) => one.type === "page" && one.url.startsWith(home),
    );
  const line = new WebSocket(page.webSocketDebuggerUrl),
    waiting = new Map();
  await new Promise((done) => {
    line.onopen = done;
  });
  line.onmessage = ({ data }) => {
    const { id, result } = JSON.parse(data);
    waiting.get(id)?.(result);
  };
  let count = 0;
  const run = async (code) => {
    const { result, exceptionDetails } = await new Promise((done) => {
      waiting.set(++count, done);
      line.send(
        JSON.stringify({
          id: count,
          method: "Runtime.evaluate",
          params: { expression: code, awaitPromise: true, returnByValue: true },
        }),
      );
    });
    if (exceptionDetails) throw new Error(exceptionDetails.exception.description);
    return result.value;
  };
  while (!(await run("typeof readPhoto === 'function' && document.readyState === 'complete'")));
  process.once("exit", () => edge.kill()); // also after an error, so that no invisible browser stays behind
  return { run, close: () => edge.kill() };
}

const table = {},
  key = (line) => [line.quantity, line.price, line.total].join();
const share = [0, 1, 2]
  .map((part) => names.filter((name, n) => n % 3 === part))
  .filter((some) => some.length);
await Promise.all(
  share.map(async (some) => {
    const { run, close } = await browser();
    for (const name of some) {
      const { bill, found, without } = await run(`(async () => {
      const photo = await readPhoto(await (await fetch("/photos/${name}.jpg")).blob());
      const bill = photo.table ?? Bill.readTwice(photo.rows);
      // The letter reader alone: no digit network, and no table reader.
      const { rows } = photo.table ? await readCanvas(photo.canvas) : photo;
      const without = Bill.readTwice(rows.map((row) => ({ ...row, digits: [] })));
      return { bill: { lines: bill.lines, total: bill.total }, found: Bill.judge(bill).found, without: without.lines };
    })()`);
      count(name, bill, found, without);
    }
    close();
  }),
);
server.close();
console.table(table);

function count(name, bill, found, without) {
  const { kind, rows, total, wrong } = answers[name],
    truth = rows.map((row) => row.slice(1).join()),
    got = bill.lines.map(key);
  const one = (table[kind] ??= {
    photos: 0,
    rows: 0,
    "right without the network": 0,
    "right with it": 0,
    "asked about": 0,
    "false accusations": 0,
    "wrong and silent": 0,
  });
  one.photos++;
  one.rows += truth.length;
  one["right without the network"] += truth.filter((line) => without.map(key).includes(line)).length;
  one["right with it"] += truth.filter((line) => got.includes(line)).length;
  one["asked about"] += found.filter((x) => x.doubt).length;
  const real = (x) => wrong !== null && x.line !== null && got[x.line] === truth[wrong];
  if (found.some((x) => !x.ask && !real(x))) one["false accusations"]++;
  const perfect = wrong === null && got.join(";") === truth.join(";") && bill.total === total;
  if (bill.lines.length && !perfect && !found.length) {
    one["wrong and silent"]++;
    console.log("SILENT", name, got.join(" ; "), bill.total, "| on paper:", truth.join(" ; "), total);
  }
}
