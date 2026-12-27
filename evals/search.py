"""How often is the right price among the three we offer the model? If it is not, the model cannot win."""

import json
import random
import sys
from pathlib import Path

from evals.make_bills import make_prices
from offgrid import prices
from offgrid.model import Ollama


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/practice")
    price_list = prices.PriceList(prices.load(folder / "prices.csv"), Ollama())
    seed = {"practice": 1, "test": 2}[folder.name]
    short = {p["id"]: p["short"] for p in make_prices(random.Random(seed))}
    names, ids = list(short.values()), list(short)
    vectors = price_list.model.embed(names)
    ways = {
        "spelling": [prices.by_spelling(n, price_list.prices)[:3] for n in names],
        "meaning": [prices.by_meaning(v, price_list.prices, price_list.vectors)[:3] for v in vectors],
        "both": price_list.search(names),
    }
    result = {
        way: sum(i in [p.id for p in top] for i, top in zip(ids, tops, strict=True)) for way, tops in ways.items()
    }
    print(f"right price in the top 3, out of {len(ids)} shortened names: {json.dumps(result)}")


if __name__ == "__main__":
    main()
