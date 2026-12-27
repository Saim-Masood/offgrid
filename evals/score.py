from math import sqrt


def score(findings, answers):
    """Compare what was reported with what was planted. Both are lists of dicts.

    A mistake is caught when its bill and line are reported, whatever kind was named.
    A false alarm is a reported line that has no planted mistake. Questions about unknown items
    are counted apart, because they ask a person rather than accuse the supplier.

    Return "caught", "planted", "false_alarms", "questions" and "by_kind", where by_kind looks like
    {"wrong_sum": (caught, planted)}. Use sets of (bill, line), so one line never counts twice.
    """
    raise NotImplementedError("stage 9")


def likely_range(hits, total, z=1.96):
    """The Wilson range: where the true rate probably lies, given how few examples we tried."""
    rate, spread = hits / total, z * z / total
    middle = (rate + spread / 2) / (1 + spread)
    half = z * sqrt(rate * (1 - rate) / total + spread / total / 4) / (1 + spread)
    return max(0.0, middle - half), min(1.0, middle + half)
