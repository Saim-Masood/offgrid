"""The page of "offgrid open": a tiny web server that only this computer can reach.

Used by:        cli.open_desk() calls serve(). The browser then calls Handler.do_GET and do_POST.
Start reading:  serve() at the end, then Desk (what the page shows), then Handler (who may ask).
The idea:       a counter with a doorman. Handler asks for the key and looks at the size, Desk does the work.
"""

import json
import secrets
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from . import approval, checks, config, inbox, journal, prices, trace
from .case import money
from .model import ModelError

HERE = Path(__file__).parent / "desk"
# Only these files, by exact name. Never build a path from what a browser asks for.
FILES = {
    "/": ("index.html", "text/html"),
    "/desk.css": ("desk.css", "text/css"),
    "/desk.js": ("desk.js", "text/javascript"),
    "/thinking.js": ("thinking.js", "text/javascript"),
    "/thinking.css": ("thinking.css", "text/css"),
    "/counter.js": ("counter.js", "text/javascript"),
    "/three.module.js": ("three.module.js", "text/javascript"),
    "/three.core.js": ("three.core.js", "text/javascript"),
}
# A bill is written by a stranger. If its text ever reached the page as code, this still stops it.
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
MOST_BYTES = 10_000
MOST_FILE_BYTES = 25_000_000  # a phone photo of 108 megapixels has about 16 million
CHUNK = 64_000
NOT_OURS = "Open the page from the window where you started Offgrid."


def explain(case, by_id):
    """Why each line was matched and judged as it was. Only facts that are in the case."""
    matches, judged = [], []
    why = {f.line: f.why for f in reversed(checks.findings(case, by_id))} if case.done else {}
    for n, line in enumerate(case.lines, 1):
        options = case.offered[n - 1] if case.offered else []
        scores = case.scores[n - 1] if case.scores else [None] * len(options)
        chosen = case.chosen[n - 1] if case.chosen else ""
        matches.append(
            {
                "name": line.name,
                "options": [
                    {"name": by_id[id].name, "score": score, "chosen": id == chosen}
                    for id, score in zip(options, scores, strict=True)
                ],
                "none": bool(case.chosen) and chosen is None,
            }
        )
        if case.done:
            price = by_id.get(chosen)
            judged.append(
                {
                    "name": line.name,
                    "quantity": str(line.quantity),
                    "agreed": str(price.price) if price else None,
                    "terms": price.terms if price else "",
                    "fair": str(case.worked.get(n, line.quantity * price.price)) if price else None,
                    "charged": str(line.line_total),
                    "why": why.get(n, ""),
                }
            )
    return {"matches": matches, "judged": judged, "whole": why.get(0, "")}


def over(finding):
    """How much too much was charged, as text."""
    return str(money(finding["charged"]) - money(finding["expected"]))


class Desk:
    """What the page shows: the bills in one folder, and the one check that may run."""

    def __init__(self, folder, price_file, check_folder, recall):
        """check_folder and recall come from cli.py. They are handed in, so the two files need not import each other."""
        self.folder, self.price_file = folder, price_file
        self.check_folder, self.recall = check_folder, recall
        self.agreed = prices.load(price_file)
        self.worker, self.only, self.stopped, self.tried, self.lock = None, None, "", set(), threading.Lock()

    def start(self, only=None):
        """Check one bill or all, unless a check is running already. Two would not fit in memory."""
        with self.lock:
            if not self.running():
                self.only, self.stopped = only, ""
                self.worker = threading.Thread(target=self.work, args=(only,), daemon=True)
                self.worker.start()

    def running(self):
        """Is a check going on right now?"""
        return bool(self.worker and self.worker.is_alive())

    def work(self, only):
        """The check itself, in the background, so that the page stays usable for the minutes it takes."""
        try:
            for _ in self.check_folder(self.folder, self.price_file, journal.connect(), only):
                pass  # the page reads each result from the journal
            self.tried |= {path.stem for path in inbox.files(self.folder) if only in (None, path.stem)}
        except (ModelError, SystemExit) as error:  # a thread hides SystemExit, and the page must say why
            self.stopped = f"The check stopped, but every finished step is saved. Fix this, then check again: {error}"

    def bill(self, path, db, by_id):
        """One bill as the page needs it. Uses the journal only, so it never waits for the model."""
        shown = {"id": path.stem, "file": path.name, "state": "new", "text": "", "lines": [], "photo": False}
        if self.running() and self.only == path.stem:
            shown["state"] = "working"  # also before the first step is in the journal
        elif path.stem in self.tried and not inbox.is_read(path):
            shown["state"] = "broken"  # the sandbox could not open it. A skipped bill must be seen
        if not inbox.is_read(path):
            return shown
        bill = inbox.open_bill(path, None)
        case, _, messages, _ = self.recall(bill, self.agreed, db)
        shown |= {"text": bill.text, "photo": bill.from_photo, "steps": sum(m["role"] == "assistant" for m in messages)}
        if case.done:
            shown["state"] = "done"
        elif messages:
            shown["state"] = "unfinished" if shown["steps"] >= config.MAX_STEPS or not self.running() else "working"
        names = []
        for n, (line, parts) in enumerate(zip(case.lines, checks.places(bill.text, case.lines), strict=True), 1):
            price = by_id.get(case.chosen[n - 1]) if case.chosen else None
            fair = case.worked.get(n, line.quantity * price.price) if price else None
            names.append(line.name)
            shown["lines"].append(
                {
                    "name": line.name,
                    "charged": str(line.line_total),
                    "agreed": f"{price.name} {price.terms}".strip() if price else None,
                    "fair": None if fair is None else str(fair),
                    # The same item twice: the second line belongs to the second place.
                    "rows": parts[min(names.count(line.name), len(parts)) - 1] if parts else None,
                }
            )
        return shown

    def state(self):
        """Everything the page shows, freshly read from the journal. The page asks for it again and again."""
        db, by_id = journal.connect(), {p.id: p for p in self.agreed}
        try:
            bills = [self.bill(path, db, by_id) for path in inbox.files(self.folder)]
            ids = {bill["id"] for bill in bills}
            found = [
                {**finding, "id": id, "seen": seen, "state": state, "over": over(finding)}
                for id, finding, seen, state in approval.every(db)
                if finding["bill"] in ids
            ]
            letter = approval.report(db)
        finally:
            db.close()
        return {
            "folder": self.folder.name,
            "products": len(self.agreed),
            "running": self.running(),
            "stopped": self.stopped,
            "bills": bills,
            "findings": found,
            "letter": letter,
        }

    def story(self, body):
        """How one bill was checked: every step, how close each product was, and the sums of the code."""
        db, by_id = journal.connect(), {p.id: p for p in self.agreed}
        try:
            path = next(path for path in inbox.files(self.folder) if path.stem == body["bill"])
            if not inbox.is_read(path):
                return {"bill": path.stem, "steps": [], "matches": [], "judged": []}
            case, log, _, _ = self.recall(inbox.open_bill(path, None), self.agreed, db)
            return {"bill": path.stem, "steps": trace.steps(db, log.run), **explain(case, by_id)}
        except StopIteration:
            raise ValueError("there is no such bill") from None
        finally:
            db.close()

    def correct(self, body):
        """A person repaired the words that the AI read from a photo. Then the bill is checked again.

        Only for a bill that was not finished. A finished one has findings, and a yes to those belongs to the old
        words. The photo itself never changes.
        """
        path = next((path for path in inbox.files(self.folder) if path.stem == body["bill"]), None)
        text = body["text"]
        if path is None or path.suffix.lower() == ".txt" or not isinstance(text, str) or not text.strip():
            raise ValueError("there is nothing to correct")
        db = journal.connect()
        try:
            state = self.bill(path, db, {p.id: p for p in self.agreed})["state"]
        finally:
            db.close()
        if self.running() or state != "unfinished":
            raise ValueError("this bill cannot be corrected now")
        inbox.kept_text(path.read_bytes()).write_text(text, encoding="utf-8", newline="\n")
        self.start(path.stem)

    def decide(self, body):
        """A person pressed yes or no. approval.py checks it, then the letter is written again."""
        db = journal.connect()
        try:
            approval.decide(db, int(body["id"]), str(body["seen"]), approved=body["approved"] is True)
            (config.WORK / "report.md").write_text(approval.report(db), encoding="utf-8")
        finally:
            db.close()


class Handler(BaseHTTPRequestHandler):
    """Answers the browser. `serve` fills in the desk and the key."""

    desk, key = None, ""

    def log_message(self, *_):  # do not fill the window with one row for every request
        """Stay silent."""

    def answer(self, status, body, kind="application/json"):
        """Send one answer, always with the headers that protect the page."""
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def words(self, status, **body):
        """Send an answer as JSON."""
        self.answer(status, json.dumps(body).encode())

    def is_ours(self):
        """Other websites in the same browser can send requests here too. They do not know the key.

        The Host check stops a website that points its own name at 127.0.0.1.
        """
        right_host = self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        return right_host and secrets.compare_digest(self.headers.get("X-Offgrid-Key", "").encode(), self.key.encode())

    def do_GET(self):
        """The browser wants to see something: a file of the page, or the state."""
        if self.path in FILES:
            name, kind = FILES[self.path]
            self.answer(HTTPStatus.OK, (HERE / name).read_bytes(), kind)
        elif not self.is_ours():
            self.words(HTTPStatus.FORBIDDEN, error=NOT_OURS)
        elif self.path == "/api/state":
            self.words(HTTPStatus.OK, **self.desk.state())
        else:
            self.words(HTTPStatus.NOT_FOUND, error="There is no such page.")

    def do_POST(self):
        """The browser wants to do something. First who asks, then how large it is, and only then what it says."""
        actions = {
            "/api/check": lambda body: self.desk.start(body.get("bill")),
            "/api/decide": self.desk.decide,
            "/api/correct": self.desk.correct,
            "/api/story": self.desk.story,
        }
        size = self.headers.get("Content-Length", "0")
        if not self.is_ours():
            return self.refuse(HTTPStatus.FORBIDDEN, NOT_OURS)
        if self.path != "/api/add" and self.path not in actions:
            return self.refuse(HTTPStatus.NOT_FOUND, "There is no such page.")
        most = MOST_FILE_BYTES if self.path == "/api/add" else MOST_BYTES
        if not size.isdecimal() or int(size) > most:
            return self.refuse(HTTPStatus.BAD_REQUEST, f"That is larger than {most:,} bytes.")
        size = int(size)
        if self.path == "/api/add":
            return self.add(size)
        try:
            told = actions[self.path](json.loads(self.rfile.read(size) or b"{}"))
        except approval.ApprovalError as error:
            return self.words(HTTPStatus.CONFLICT, error=str(error))
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.words(HTTPStatus.BAD_REQUEST, error="The page sent something that cannot be read.")
        return self.words(HTTPStatus.OK, **(told or self.desk.state()))

    def refuse(self, status, error):
        """Say no without using what was sent, then throw it away.

        Windows cuts the line if we close it with something unread, and the answer can be lost with it.
        """
        self.words(status, error=error)
        self.connection.settimeout(2)  # for a sender that promises more than it sends
        for _ in range(MOST_FILE_BYTES // CHUNK):
            if len(self.rfile.read1(CHUNK)) == 0:
                return

    def add(self, size):
        """A new bill from the page. It is only saved here. Opening it is the sandbox's job."""
        try:
            if not size:
                raise ValueError("This file is empty.")
            path = inbox.put(self.desk.folder, unquote(self.headers.get("X-File-Name", "")), self.rfile.read(size))
        except ValueError as error:
            return self.words(HTTPStatus.BAD_REQUEST, error=str(error))
        return self.words(HTTPStatus.OK, added=path.stem, **self.desk.state())


def serve(folder, price_file, check_folder, recall):
    """Start the server with a new secret key, open the browser, and stay until Ctrl+C."""
    key = secrets.token_urlsafe(24)
    # 127.0.0.1 and not "": other computers in the shop's network must not reach it. Port 0: any free one.
    ours = type("Ours", (Handler,), {"desk": Desk(folder, price_file, check_folder, recall), "key": key})
    with ThreadingHTTPServer(("127.0.0.1", 0), ours) as web:
        # After the #, so the browser never sends the key anywhere by itself.
        address = f"http://127.0.0.1:{web.server_port}/#{key}"
        print(f"Offgrid is open in your browser. If not, open this address yourself:\n{address}\nCtrl+C closes it.")
        webbrowser.open(address)
        try:
            web.serve_forever()
        except KeyboardInterrupt:
            print("Closed. Everything is saved.")
