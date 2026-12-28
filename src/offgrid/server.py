import json
import secrets
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import approval, checks, config, inbox, journal, prices
from .case import money
from .model import ModelError

HERE = Path(__file__).parent / "desk"
# Only these files, by exact name. Never build a path from what a browser asks for.
FILES = {
    "/": ("index.html", "text/html"),
    "/desk.css": ("desk.css", "text/css"),
    "/desk.js": ("desk.js", "text/javascript"),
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
NOT_OURS = "Open the page from the window where you started Offgrid."


def over(finding):
    return str(money(finding["charged"]) - money(finding["expected"]))


class Desk:
    """What the page shows: the bills in one folder, and the one check that may run."""

    def __init__(self, folder, price_file, check_folder, recall):
        self.folder, self.price_file = folder, price_file
        self.check_folder, self.recall = check_folder, recall
        self.agreed = prices.load(price_file)
        self.worker, self.stopped, self.ended, self.lock = None, "", False, threading.Lock()

    def start(self):
        """Start checking, unless it is running already. Two checks would not fit in memory."""
        with self.lock:
            if not self.running():
                self.stopped, self.ended = "", False
                self.worker = threading.Thread(target=self.work, daemon=True)
                self.worker.start()

    def running(self):
        return bool(self.worker and self.worker.is_alive())

    def work(self):
        try:
            for _ in self.check_folder(self.folder, self.price_file, journal.connect()):
                pass  # the page reads each result from the journal
            self.ended = True
        except (ModelError, SystemExit) as error:  # a thread hides SystemExit, and the page must say why
            self.stopped = f"The check stopped, but every finished step is saved. Fix this, then check again: {error}"

    def bill(self, path, db, by_id):
        """One bill as the page needs it. Uses the journal only, so it never waits for the model."""
        shown = {"id": path.stem, "file": path.name, "state": "new", "text": "", "lines": [], "photo": False}
        if not inbox.is_read(path):
            # The check went past it, so the sandbox could not open it. A skipped bill must be seen.
            return shown | {"state": "broken" if self.ended else "new"}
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
            "running": self.running(),
            "stopped": self.stopped,
            "bills": bills,
            "findings": found,
            "letter": letter,
        }

    def decide(self, body):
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
        pass

    def answer(self, status, body, kind="application/json"):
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
        self.answer(status, json.dumps(body).encode())

    def is_ours(self):
        """Other websites in the same browser can send requests here too. They do not know the key.

        The Host check stops a website that points its own name at 127.0.0.1.
        """
        right_host = self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        return right_host and secrets.compare_digest(self.headers.get("X-Offgrid-Key", "").encode(), self.key.encode())

    def do_GET(self):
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
        actions = {"/api/check": lambda body: self.desk.start(), "/api/decide": self.desk.decide}
        if not self.is_ours():
            return self.words(HTTPStatus.FORBIDDEN, error=NOT_OURS)
        if self.path not in actions:
            return self.words(HTTPStatus.NOT_FOUND, error="There is no such page.")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 <= size <= MOST_BYTES:
                raise ValueError("too long")
            actions[self.path](json.loads(self.rfile.read(size) or b"{}"))
        except approval.ApprovalError as error:
            return self.words(HTTPStatus.CONFLICT, error=str(error))
        except (ValueError, KeyError, TypeError):
            return self.words(HTTPStatus.BAD_REQUEST, error="The page sent something that cannot be read.")
        return self.words(HTTPStatus.OK, **self.desk.state())


def serve(folder, price_file, check_folder, recall):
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
