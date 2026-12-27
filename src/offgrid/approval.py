import json


class ApprovalError(Exception):
    pass


def digest(body):
    """A fingerprint of the finding (SHA-256, as hex). If one character changes, so does this."""
    raise NotImplementedError("stage 6")


def propose(db, finding):
    body = json.dumps(finding.as_dict(), sort_keys=True)
    with db:
        db.execute("INSERT OR IGNORE INTO findings (body) VALUES (?)", (body,))


def waiting(db):
    """Findings a person has not judged yet: a list of (id, finding, digest of its body)."""
    raise NotImplementedError("stage 6")


def decide(db, id, seen, approved):
    """Record a person's answer, but only for exactly what they saw, and only once.

    1. Read the body WHERE the id matches AND state = 'waiting'. Nothing there: ApprovalError
       "already decided, or it does not exist".
    2. If digest(body) is not `seen`: ApprovalError "this finding changed after you looked at it".
    3. Set the state to 'approved' or 'rejected'. Do all three inside one `with db:`.
    """
    raise NotImplementedError("stage 6")


def report(db):
    """A letter to the supplier. Only what a person approved can appear in it.

    One row per finding: the bill, the line (or "whole bill" for line 0), why, "Charged Rs ...,
    should be Rs ...".
    """
    raise NotImplementedError("stage 6")
