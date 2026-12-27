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
    config.WORK.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.WORK / "offgrid.db")
    db.executescript(TABLES)
    return db


def run_id(messages, prices):
    """The same bill, prices, instructions and model give the same id. Change one and it is a new run.

    Hash (SHA-256) one JSON text of config.MODEL, the messages and str() of each price. 12 characters.
    """
    raise NotImplementedError("stage 7")


class Journal:
    """Every step of one run, written down before the next step starts."""

    def __init__(self, db, run, case):
        self.db, self.run, self.case = db, run, case

    def save(self, messages, **info):
        """Write one step: the new messages, the whole case as it is now, and the info.

        n is the number of steps this run already has. Turn the case into JSON with
        json.dumps(self.case.as_dict(), default=str). Use `with self.db:` so it is all or nothing.
        """
        raise NotImplementedError("stage 7")

    def load(self):
        """Put the case back as it was, and return the conversation so far.

        Read this run's steps in order. The newest state goes to self.case.restore(...).
        Return all their messages as one list, which is empty for a new run.
        """
        raise NotImplementedError("stage 7")
