"""The waiting list. A finding is only a suggestion until a person says yes or no to it.

Used by:        cli.py (offgrid review) and server.py (the page) to ask, mcp_server.py to look.
Start reading:  propose() puts a finding on the list, decide() records the person's answer, report() writes the letter.
The idea:       a cheque and a signature. The digest is a fingerprint of what the person saw. If the finding
                changed after they looked, the fingerprint no longer fits and their "yes" does not count.
"""

import hashlib
import json


class ApprovalError(Exception):
    """The answer cannot be recorded, and the message says why."""


def digest(body):
    """A fingerprint of the finding (SHA-256, as hex). If one character changes, so does this."""
    return hashlib.sha256(body.encode()).hexdigest()


def propose(db, finding):
    """Put a finding on the waiting list. The same finding twice is kept only once."""
    body = json.dumps(finding.as_dict(), sort_keys=True)
    with db:
        db.execute("INSERT OR IGNORE INTO findings (body) VALUES (?)", (body,))


def every(db):
    """All findings: a list of (id, finding, digest of its body, state)."""
    rows = db.execute("SELECT id, body, state FROM findings ORDER BY id")
    return [(id, json.loads(body), digest(body), state) for id, body, state in rows]


def waiting(db):
    """Findings a person has not judged yet: a list of (id, finding, digest of its body)."""
    return [(id, finding, seen) for id, finding, seen, state in every(db) if state == "waiting"]


def decide(db, id, seen, approved):
    """Record a person's answer, but only for exactly what they saw, and only once.

    1. Read the body WHERE the id matches AND state = 'waiting'. Nothing there: ApprovalError
       "already decided, or it does not exist".
    2. If digest(body) is not `seen`: ApprovalError "this finding changed after you looked at it".
    3. Set the state to 'approved' or 'rejected'. Do all three inside one `with db:`.
    """
    with db:
        # Writing first takes the database lock, so nobody can change the body between check and decision.
        # Raising inside `with db` undoes the write.
        changed = db.execute(
            "UPDATE findings SET state = ? WHERE id = ? AND state = 'waiting' RETURNING body",
            ("approved" if approved else "rejected", id),
        ).fetchall()
        if not changed:
            raise ApprovalError("already decided, or it does not exist")
        if digest(changed[0][0]) != seen:
            raise ApprovalError("this finding changed after you looked at it")


def report(db):
    """A letter to the supplier. Only what a person approved can appear in it.

    One row per finding: the bill, the line (or "whole bill" for line 0), why, "Charged Rs ...,
    should be Rs ...".
    """
    rows = ["Please check these points on your bills:", ""]
    for (body,) in db.execute("SELECT body FROM findings WHERE state = 'approved' ORDER BY id"):
        f = json.loads(body)
        where = f"line {f['line']}" if f["line"] else "whole bill"
        rows.append(f"- {f['bill']}, {where}: {f['why']}. Charged Rs {f['charged']}, should be Rs {f['expected']}.")
    return "\n".join(rows) + "\n"
