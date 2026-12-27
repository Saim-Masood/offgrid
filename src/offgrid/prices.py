import csv
import json
from dataclasses import dataclass
from decimal import Decimal

from . import config
from .case import money, plain


@dataclass(frozen=True)
class Price:
    id: str
    name: str
    price: Decimal
    terms: str  # "" or words such as "1 free with every 10"


def load(path):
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


def by_meaning(vector, prices, vectors):
    """All prices, best first, by how close their vector is to this one.

    Closeness = multiply the two vectors number by number and add it all up. vectors[price.name]
    holds each price's vector. Ollama's vectors all have length 1, so this is the cosine.
    """

    def closeness(price):
        return sum(a * b for a, b in zip(vector, vectors[price.name], strict=True))

    return sorted(prices, key=closeness, reverse=True)


class PriceList:
    def __init__(self, prices, model):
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
        return [by_meaning(vector, self.prices, self.vectors)[:count] for vector in self.model.embed(names)]
