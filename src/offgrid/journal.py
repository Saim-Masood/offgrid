"""The diary of every check, in one SQLite file. After a power cut the work goes on from the last step.

Used by:        cli.py (save and load steps), server.py and trace.py (tell what happened).
Start reading:  Journal.save() writes one step, Journal.load() brings everything back.
The idea:       write it down before you do the next thing. run_id() is the name of a diary: the same bill, prices,
                rules and model give the same name, so an unfinished check is found again.
"""

import hashlib
import json
import sqlite3

from . import config

TABLES = """
CREATE TABLE IF NOT EXISTS steps (
    run TEXT, n INTEGER, messages TEXT NOT NULL, state TEXT NOT NULL, info TEXT NOT NULL,
    PRIMARY KEY (run, n)
);
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY, body TEXT UNIQUE NOT NULL, state TEXT NOT NULL DEFAULT 'waiting'
);
"""


def connect():
    """Open the diary, and create it the first time."""
    config.WORK.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.WORK / "offgrid.db")
    db.executescript(TABLES)
    return db


def run_id(messages, prices):
    """The same bill, prices, instructions and model give the same id. Change one and it is a new run.

    Hash (SHA-256) one JSON text of config.MODEL, the messages and str() of each price. 12 characters.
    """
    facts = json.dumps([config.MODEL, messages, [str(price) for price in prices]])
    return hashlib.sha256(facts.encode()).hexdigest()[:12]


class Journal:
    """Every step of one run, written down before the next step starts."""

    def __init__(self, db, run, case):
        """db: the open diary. run: the name from run_id(). case: what is saved after each step."""
        self.db, self.run, self.case = db, run, case

    def save(self, messages, **info):
        """Write one step: the new messages, the whole case as it is now, and the info.

        n is the number of steps this run already has. Turn the case into JSON with
        json.dumps(self.case.as_dict(), default=str). Use `with self.db:` so it is all or nothing.
        """
        state = json.dumps(self.case.as_dict(), default=str)
        with self.db:
            (n,) = self.db.execute("SELECT count(*) FROM steps WHERE run = ?", (self.run,)).fetchone()
            self.db.execute(
                "INSERT INTO steps VALUES (?, ?, ?, ?, ?)",
                (self.run, n, json.dumps(messages), state, json.dumps(info)),
            )

    def load(self):
        """Put the case back as it was, and return the conversation so far.

        Read this run's steps in order. The newest state goes to self.case.restore(...).
        Return all their messages as one list, which is empty for a new run.
        """
        rows = self.db.execute("SELECT messages, state FROM steps WHERE run = ? ORDER BY n", (self.run,)).fetchall()
        if rows:
            self.case.restore(json.loads(rows[-1][1]))
        return [message for messages, _ in rows for message in json.loads(messages)]
