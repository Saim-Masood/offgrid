"""Counts: how many planted mistakes were caught, and how often somebody was accused wrongly.

Used by:        evals/run.py.
Start reading:  score(). likely_range() says how much to trust a percentage that comes from only a few bills.
The idea:       the referee. It does not know who played, so that it cannot favour anybody.
"""

from math import sqrt


def score(findings, answers):
    """Compare what was reported with what was planted. Both are lists of dicts.

    A mistake is caught when its bill and line are reported, whatever kind was named.
    A false alarm is a reported line that has no planted mistake. Questions about unknown items
    are counted apart, because they ask a person rather than accuse the supplier.

    Return "caught", "planted", "false_alarms", "questions" and "by_kind", where by_kind looks like
    {"wrong_sum": (caught, planted)}. Use sets of (bill, line), so one line never counts twice.
    """

    def places(rows):
        return {(row["bill"], row["line"]) for row in rows}

    planted = places(answers)
    accused = places(f for f in findings if f["kind"] != "unknown_item")
    by_kind = {}
    for kind in sorted({a["kind"] for a in answers}):
        of_kind = places(a for a in answers if a["kind"] == kind)
        by_kind[kind] = (len(of_kind & accused), len(of_kind))
    return {
        "caught": len(planted & accused),
        "planted": len(planted),
        "false_alarms": len(accused - planted),
        "questions": len(places(f for f in findings if f["kind"] == "unknown_item")),
        "by_kind": by_kind,
    }


def likely_range(hits, total, z=1.96):
    """The Wilson range: where the true rate probably lies, given how few examples we tried."""
    rate, spread = hits / total, z * z / total
    middle = (rate + spread / 2) / (1 + spread)
    half = z * sqrt(rate * (1 - rate) / total + spread / total / 4) / (1 + spread)
    return max(0.0, middle - half), min(1.0, middle + half)
