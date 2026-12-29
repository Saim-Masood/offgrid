"""The agreed price list, and the search for the product that a bill means.

Used by:        tools.py (three offers for each line), cli.py, server.py and mcp_server.py.
Start reading:  PriceList.scored(). by_meaning() is the search in use. by_spelling() is kept for evals/script.py.
The idea:       every name becomes a point on a map, and names with the same meaning lie close together.
                So "sabun" is found near "soap", although they share almost no letters.
"""

import csv
import json
from dataclasses import dataclass
from decimal import Decimal

from . import config
from .case import money, plain


@dataclass(frozen=True)
class Price:
    """One agreed product. terms is empty, or a special rule such as "1 free with every 12"."""

    id: str
    name: str
    price: Decimal
    terms: str  # "" or words such as "1 free with every 10"


def load(path):
    """Read the price list from a CSV file, as Excel saves it."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [Price(r["id"], r["name"], money(r["price"]), r["terms"].strip()) for r in csv.DictReader(f)]


def pieces(text):
    """Every run of three characters in the name, as a set.

    Use plain(text), with two spaces in front and one behind, so word starts count too.
    """
    text = f"  {plain(text)} "
    return {text[i : i + 3] for i in range(len(text) - 2)}


def by_spelling(name, prices):
    """All prices, best first, by how many pieces they share with the name.

    Score = 2 x shared pieces / (pieces in the name + pieces in the price's name).
    """
    wanted = pieces(name)

    def score(price):
        other = pieces(price.name)
        return 2 * len(wanted & other) / (len(wanted) + len(other))

    return sorted(prices, key=score, reverse=True)


def closeness(one, other):
    """Multiply two vectors number by number and add it all up. 1 means the same meaning.

    Ollama's vectors all have length 1, so this is the cosine.
    """
    return sum(a * b for a, b in zip(one, other, strict=True))


def by_meaning(vector, prices, vectors):
    """All prices, best first, by how close their vector is to this one. vectors[price.name] holds each one."""
    return sorted(prices, key=lambda price: closeness(vector, vectors[price.name]), reverse=True)


class PriceList:
    """The price list, ready for searching by meaning."""

    def __init__(self, prices, model):
        """Gets the vector of every product once. That is slow only the first time."""
        self.prices = prices
        self.model = model
        self.by_id = {p.id: p for p in prices}
        self.vectors = self._vectors()

    def _vectors(self):
        """Turning names into vectors is slow, so keep them on disk between runs."""
        path = config.WORK / f"vectors-{config.EMBED_MODEL}.json"
        saved = json.loads(path.read_text()) if path.exists() else {}
        missing = [p.name for p in self.prices if p.name not in saved]
        if missing:
            saved.update(zip(missing, self.model.embed(missing), strict=True))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(saved))
        return saved

    def search(self, names, count=3):
        """For each name, the best few prices by meaning. Decision note 5 says why spelling is not used."""
        return [[price for price, _ in best] for best in self.scored(names, count)]

    def scored(self, names, count=3):
        """The same prices with their closeness, so a person can see why they were offered."""
        return [
            [
                (p, closeness(vector, self.vectors[p.name]))
                for p in by_meaning(vector, self.prices, self.vectors)[:count]
            ]
            for vector in self.model.embed(names)
        ]
