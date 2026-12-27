class ToolError(Exception):
    """Something the model did wrong. The message goes back to it so it can try again."""


def spec(name, description, properties):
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
    spec(
        "calculate",
        "Step 3, only for lines with special terms. Python that prints the fair total for that line. "
        "The variables quantity and price are already set.",
        {"line": {"type": "integer"}, "code": TEXT},
    ),
    spec("finish", "Last step. Call it when every line is done.", {}),
]


class Tools:
    def __init__(self, case, price_list):
        self.case = case
        self.price_list = price_list

    def use(self, call):
        """Run one tool call from the model. Mistakes come back as words, never as a crash.

        1. The call looks like {"function": {"name": ..., "arguments": {...}}}.
        2. Allow only save_lines, choose_prices, calculate and finish. Anything else is a ToolError.
        3. Catch ToolError, TypeError, KeyError and ValueError. Answer "error: ...", then next_step().
        4. Return {"role": "tool", "tool_name": name, "content": result}.
        """
        raise NotImplementedError("stage 3")

    def next_step(self):
        case = self.case
        if not case.lines:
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
        raise NotImplementedError("stage 3")

    def choose_prices(self, price_ids):
        """Save which price belongs to each line. None means it is not on the price list.

        1. ToolError if nothing was offered yet, or "3 lines need 3 ids" if the count is wrong.
        2. Each choice must be None or one of that line's offered ids ("choose from ...").
        3. Store the choices and empty worked. For each lines_with_terms(), show the quantity and the
           terms, then add next_step().
        """
        raise NotImplementedError("stage 3")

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
        raise NotImplementedError("stage 4")

    def finish(self):
        """Mark the case done, but only if next_step() says there is nothing left. Otherwise ToolError."""
        raise NotImplementedError("stage 3")
