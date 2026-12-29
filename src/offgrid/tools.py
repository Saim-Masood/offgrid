"""The four things the model may ask for: save_lines, choose_prices, calculate and finish.

Used by:        loop.py calls Tools.use() for everything the model wants. The model never touches anything itself.
Start reading:  Tools.use() checks the request, next_step() says what comes next.
The idea:       a vending machine. Four buttons, and each looks at the coin before it gives something out.
                A mistake comes back as a sentence, so that the model can try again.
"""

import json

from . import checks, sandbox
from .case import Line, money


class ToolError(Exception):
    """Something the model did wrong. The message goes back to it so it can try again."""


def spec(name, description, properties):
    """Describe one tool in the form that Ollama expects."""
    schema = {"type": "object", "properties": properties, "required": list(properties)}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": schema}}


NUMBER, TEXT = {"type": "number"}, {"type": "string"}
BILL_LINE = {
    "type": "object",
    "properties": {"name": TEXT, "quantity": NUMBER, "unit_price": NUMBER, "line_total": NUMBER},
    "required": ["name", "quantity", "unit_price", "line_total"],
}
SPECS = [
    spec(
        "save_lines",
        "Step 1. Save the bill number, every item line in order, and the final total, exactly as written.",
        {"bill_number": TEXT, "lines": {"type": "array", "items": BILL_LINE}, "total": NUMBER},
    ),
    spec(
        "choose_prices",
        "Step 2. For each line in order, the id of the matching price, or null if none of them match.",
        {"price_ids": {"type": "array", "items": {"type": ["string", "null"]}}},
    ),
    # Letters, not numbers: a small model copies examples. A copied number is a quiet wrong price,
    # a copied letter is an error that it gets to see.
    spec(
        "calculate",
        "Step 3, only for lines with special terms. Python code that prints the fair total for that line. "
        "Only the variables quantity and price exist. If the quantity is too small for the terms, the full "
        "price is fair. Patterns, where you replace the capital letters with the numbers in the terms: "
        "'G free with every N': print((quantity - quantity // (N + G) * G) * price) "
        "'Rs R less each from N units': print(quantity * (price - R) if quantity >= N else quantity * price)",
        {"line": {"type": "integer"}, "code": TEXT},
    ),
    spec("finish", "Last step. Call it when every line is done.", {}),
]


class Tools:
    """The four tools, all working on the same case."""

    def __init__(self, case, price_list):
        """case is filled in step by step. price_list knows the agreed prices."""
        self.case = case
        self.price_list = price_list

    def use(self, call):
        """Run one tool call from the model. Mistakes come back as words, never as a crash.

        1. The call looks like {"function": {"name": ..., "arguments": {...}}}.
        2. Allow only save_lines, choose_prices, calculate and finish. Anything else is a ToolError.
        3. Catch ToolError, TypeError, KeyError and ValueError. Answer "error: ...", then next_step().
        4. Return {"role": "tool", "tool_name": name, "content": result}.
        """
        name = call["function"]["name"]
        try:
            if name not in [s["function"]["name"] for s in SPECS]:
                raise ToolError(f"there is no tool called {name}")
            if self.case.done:
                raise ToolError("this bill is already finished")
            result = getattr(self, name)(**call["function"]["arguments"])
        except (ToolError, TypeError, KeyError, ValueError) as error:
            result = f"error: {error}. {self.next_step()}"
        return {"role": "tool", "tool_name": name, "content": result}

    def next_step(self):
        """What is still missing. It is told to the model after every step, because a small model loses the thread."""
        case = self.case
        if not case.offered:
            return "Next: save_lines."
        if not case.chosen:
            return "Next: choose_prices."
        if waiting := self.lines_with_terms():
            return f"Next: calculate for line {waiting[0]}."
        return "Next: finish."

    def lines_with_terms(self):
        """Lines whose price has special terms that nobody has worked out yet."""
        prices = [self.price_list.by_id.get(i) for i in self.case.chosen]
        return [n for n, p in enumerate(prices, 1) if p and p.terms and n not in self.case.worked]

    def save_lines(self, bill_number, lines, total):
        """Save what the model read, then offer three possible prices for each line.

        1. Build a Line for each item, using money() for the numbers. No lines is a ToolError.
        2. If checks.misread(...) finds problems, raise ToolError with the first four.
        3. Store number, lines and total on self.case, and empty chosen and worked.
        4. If the lines do not add up to the total, ask "Did you miss a line?" and stop here. If the
           model sends exactly the same again, believe it: the bill itself is wrong.
        5. Search the prices. Remember the offered ids in case.offered. Answer with one row per line,
           "line 1, name: P014 full name | P015 ...", under "Possible prices:", ending with
           "Next: choose_prices."
        """
        case, text = self.case, self.case.bill.text
        lines = [Line(x["name"], money(x["quantity"]), money(x["unit_price"]), money(x["line_total"])) for x in lines]
        number, total = str(bill_number), money(total)
        if not lines:
            raise ToolError("there are no lines")
        problems = checks.misread(text, lines)
        if number not in text:
            problems.append(f"bill number {number} is not on the bill")
        if total not in checks.numbers_in(text):
            problems.append(f"the total {total} is not on the bill")
        if problems:
            raise ToolError("; ".join(problems[:4]))

        sent_again = (lines, total) == (case.lines, case.total)
        case.number, case.lines, case.total = number, lines, total
        case.offered, case.chosen, case.worked = [], [], {}
        added = sum(x.line_total for x in lines)
        if added != total and not sent_again:
            return (
                f"The lines add up to {added}, but the total is {total}. Did you miss a line? "
                "Call save_lines again with every line. If the bill really says this, send the same again."
            )

        offers = self.price_list.scored([x.name for x in lines])
        case.offered = [[p.id for p, _ in options] for options in offers]
        case.scores = [[round(score, 3) for _, score in options] for options in offers]
        rows = [
            f"line {n}, {x.name}: " + " | ".join(f"{p.id} {p.name}" for p, _ in options)
            for n, (x, options) in enumerate(zip(lines, offers, strict=True), 1)
        ]
        return "\n".join(["Saved. Possible prices:", *rows, "Next: choose_prices."])

    def choose_prices(self, price_ids):
        """Save which price belongs to each line. None means it is not on the price list.

        1. ToolError if nothing was offered yet, or "3 lines need 3 ids" if the count is wrong.
        2. Each choice must be None or one of that line's offered ids ("choose from ...").
        3. Store the choices and empty worked. For each lines_with_terms(), show the quantity and the
           terms, then add next_step().
        """
        case = self.case
        if not case.offered:
            raise ToolError("no prices were offered yet")
        if len(price_ids) != len(case.lines):
            raise ToolError(f"{len(case.lines)} lines need {len(case.lines)} ids")
        # Small models write null as the word "null", and repeat it until they run out of steps.
        price_ids = [None if choice == "null" else choice for choice in price_ids]
        for n, (choice, options) in enumerate(zip(price_ids, case.offered, strict=True), 1):
            if choice is not None and choice not in options:
                raise ToolError(f"line {n}: choose from {', '.join(options)} or null")
        case.chosen, case.worked = price_ids, {}
        rows = [
            f"line {n}: quantity {case.lines[n - 1].quantity}, "
            f"terms: {self.price_list.by_id[case.chosen[n - 1]].terms}."
            for n in self.lines_with_terms()
        ]
        return "\n".join(["Saved.", *rows, self.next_step()])

    def calculate(self, line, code):
        """Run the model's Python in the sandbox to work out a line with special terms.

        1. ToolError unless this line exists, has a chosen price, and that price has terms.
        2. Put `setup` before the code. It reads quantity and price from stdin as JSON:
           setup = "import json, sys\\nquantity, price = map(float, json.load(sys.stdin))\\n"
           Send json.dumps([str(quantity), str(price)]).encode(). Turn SandboxError into ToolError.
        3. Read the printed text with money() and round to 2 places. The fair total must be above 0
           and never above quantity x price ("cannot be right"). Think about why before you write it.
        4. Store it in case.worked[line], and answer with the amount and next_step().
        """
        if not 1 <= line <= len(self.case.chosen):
            raise ToolError(f"line {line} has no chosen price")
        price = self.price_list.by_id.get(self.case.chosen[line - 1])
        if not price or not price.terms:
            raise ToolError(f"line {line} has no special terms")
        quantity = self.case.lines[line - 1].quantity
        setup = "import json, sys\nquantity, price = map(float, json.load(sys.stdin))\n"
        try:
            printed = sandbox.run(setup + code, json.dumps([str(quantity), str(price.price)]).encode())
        except sandbox.SandboxError as error:
            raise ToolError(
                f"the code failed: {error} Write Python that uses quantity and price, and print it"
            ) from error
        if not printed.strip():
            raise ToolError("the code printed nothing. Put print( ) around the sum")
        fair, full = money(printed.decode()), quantity * price.price
        # A bill could trick the model into a huge "fair" total, and the overcharge would vanish.
        # Compare first: round() crashes on a number such as 10**40, and again after every restart.
        if not -1 < fair < full + 1 or not 0 < (fair := round(fair, 2)) <= full:
            raise ToolError(f"that total cannot be right: the full price is {full}")
        self.case.worked[line] = fair
        return f"Line {line} should cost {money(fair)}. {self.next_step()}"

    def finish(self):
        """Mark the case done, but only if next_step() says there is nothing left. Otherwise ToolError."""
        if self.next_step() != "Next: finish.":
            raise ToolError("not finished yet")
        self.case.done = True
        return "Done."
