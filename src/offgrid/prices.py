import csv
import json
from dataclasses import dataclass
from decimal import Decimal

from . import config
from .case import money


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
    raise NotImplementedError("stage 3")


def by_spelling(name, prices):
    """All prices, best first, by how many pieces they share with the name.

    Score = 2 x shared pieces / (pieces in the name + pieces in the price's name).
    """
    raise NotImplementedError("stage 3")


def by_meaning(vector, prices, vectors):
    """All prices, best first, by how close their vector is to this one.

    Closeness = multiply the two vectors number by number and add it all up. vectors[price.name]
    holds each price's vector. Ollama's vectors all have length 1, so this is the cosine.
    """
    raise NotImplementedError("stage 3")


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
        """For each name, the best few prices, using spelling and meaning together.

        1. Get the vectors of all names with one self.model.embed(names) call.
        2. Rank all prices both ways. In each ranking, give a price 1 / (10 + its place) points.
        3. Add up the points and return the best `count` prices for each name.
        Adding places, not scores, is fair because the two scores are on different scales.
        """
        raise NotImplementedError("stage 3")
