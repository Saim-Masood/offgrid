// Tells the story of one check, step by step: what was read, how close each product was, what was judged.
//
// Used by:        desk.js here, and page.js on the public page. site/thinking.js is the same file, and a test compares them.
// Start reading:  parts() turns the data into steps, item() draws one of them.
// The idea:       "show your work", as in a maths exam. You can check the way, not only the answer.
// A plain script, not a module, so that it also works when the public page is opened as a file.
// Every word can come from a stranger's bill: textContent only, never HTML.
(() => {
  const el = (name, text = "", className = "") => {
    const one = document.createElement(name);
    one.textContent = text;
    one.className = className;
    return one;
  };
  const thousands = (value) =>
    String(value).replace(/^(\d+)/, (digits) => digits.replace(/\B(?=(\d{3})+$)/g, ","));
  const list = (value) => (Array.isArray(value) ? value : []);
  const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

  /** A small table with a heading. */
  function table(heads, rows) {
    const one = el("table"),
      top = el("tr"),
      body = el("tbody"),
      head = el("thead");
    top.append(
      ...heads.map((text) => {
        const cell = el("th", text);
        cell.scope = "col";
        return cell;
      }),
    );
    head.append(top);
    body.append(
      ...rows.map((cells) => {
        const row = el("tr");
        row.append(...cells.map((text) => el("td", text)));
        return row;
      }),
    );
    one.append(head, body);
    return one;
  }

  // How near each offered product is in meaning. The longest bar is what the search liked best.
  function bars(matches) {
    const all = el("ul", "", "bars");
    for (const match of matches) {
      const item = el("li");
      item.append(el("p", match.name));
      for (const option of match.options) {
        const row = el("div", "", option.chosen ? "option chosen" : "option");
        const bar = el("span", "", "bar"),
          fill = el("i");
        fill.style.width = `${Math.max(0, Math.min(1, option.score ?? 0)) * 100}%`;
        bar.append(fill);
        row.append(
          el("span", (option.chosen ? "✓ " : "") + option.name),
          bar,
          el("b", option.score === null ? "not saved" : `${Math.round(option.score * 100)}%`),
        );
        item.append(row);
      }
      const [first, second] = match.options.map((x) => x.score);
      if (first && second && first - second < 0.01)
        item.append(
          el(
            "p",
            "Close call: the scores are nearly the same, so this match is close to a guess. Check it yourself.",
            "bad",
          ),
        );
      if (match.none) item.append(el("p", "The AI said: none of these.", "bad"));
      all.append(item);
    }
    return all;
  }

  /** What the model asked for, in plain words. */
  function asked(call, data) {
    const given = call.arguments ?? {};
    if (call.name === "save_lines") {
      const lines = list(given.lines);
      return [
        "It copied the bill",
        `${plural(lines.length, "line")}, bill number ${given.bill_number}, total ${thousands(given.total)}.`,
        table(
          ["Name", "Quantity", "Price", "Total"],
          lines.map((x) =>
            [x?.name, x?.quantity, x?.unit_price, x?.line_total].map((v, i) => (i ? thousands(v) : v)),
          ),
        ),
      ];
    }
    if (call.name === "choose_prices") {
      const without = list(given.price_ids).filter((x) => x === null || x === "null").length;
      return [
        "It chose a product for each line",
        `It may only choose from the three that the search offered. ${without ? `${plural(without, "line")} without a match.` : "Every line got one."}`,
      ];
    }
    if (call.name === "calculate") {
      const name = data.matches[given.line - 1]?.name;
      return [
        `It wrote a sum for line ${given.line}`,
        `${name ? name + " has" : "This line has"} special terms, so a plain price is not enough. The sum runs in the locked room.`,
        el("pre", given.code),
      ];
    }
    if (call.name === "finish") return ["It said that it is finished", ""];
    return [`It asked for something that does not exist: ${call.name}`, ""];
  }

  /** What the code answered. */
  function answered(step, data, before) {
    if (/^error: /.test(step.said))
      return [
        "It was refused",
        "The AI reads this message and tries again.",
        el("pre", step.said.replace(/^error: /, "")),
      ];
    if (step.said.startsWith("The lines add up to"))
      return [
        "It asked a question",
        "The lines and the total do not agree. Was a line missed, or is the bill wrong?",
        el("pre", step.said),
      ];
    if (before === "save_lines")
      return [
        "It searched the price list",
        "Every name and number is really on the bill. Then it compared the meaning of each name with every agreed product. 100% would be the same meaning. ✓ is what the AI chose.",
        bars(data.matches),
      ];
    if (before === "choose_prices")
      return [
        "It accepted the choices",
        /terms:/.test(step.said)
          ? "Some products have special terms, so it asks for a sum."
          : "Nothing special to work out.",
      ];
    if (before === "calculate")
      return [
        "It checked the result",
        step.said.split(". ")[0] + ". It is above zero, and not above the full price.",
      ];
    if (before === "finish") return ["It checked that nothing is open", ""];
    return ["It answered", step.said];
  }

  /** The sums for each line. */
  function judged(data) {
    const all = el("ul", "", "judged");
    for (const x of data.judged) {
      const item = el("li", "", x.why ? "wrong" : "");
      item.append(el("p", x.name));
      const sum =
        x.agreed === null
          ? "Not on the price list, so a person must look."
          : `${thousands(x.quantity)} x ${thousands(x.agreed)}${x.terms ? `, with "${x.terms}"` : ""} = ${thousands(x.fair)}. Charged ${thousands(x.charged)}.`;
      item.append(el("p", sum));
      if (x.why) item.append(el("p", `Problem: ${x.why}`, "bad"));
      all.append(item);
    }
    if (data.whole) all.append(el("li", `The whole bill: ${data.whole}`, "wrong bad"));
    return all;
  }

  /** The whole story as a list of steps. */
  function parts(data) {
    const told = [];
    let before = "";
    for (const step of data.steps) {
      const cost = step.seconds
        ? `${Math.round(step.seconds)} seconds. Read ${thousands(step.read)} word pieces${step.cached ? ` (${thousands(step.cached)} from memory)` : ""}, wrote ${thousands(step.written)}.`
        : "";
      if (step.who === "assistant") {
        if (!step.calls.length)
          told.push({ who: "AI", words: ["It talked instead of working", "", el("pre", step.said)], cost });
        for (const call of step.calls)
          told.push({
            who: "AI",
            words: asked(call, data),
            cost,
            raw: `${call.name}(${JSON.stringify(call.arguments, null, 1)})`,
          });
        before = step.calls.at(-1)?.name ?? "";
      } else if (step.who === "tool")
        told.push({ who: "Code", words: answered(step, data, before), raw: step.said });
      else if (!told.length)
        told.push({
          who: "Code",
          words: [
            "It gave the bill to the AI",
            "Together with the rules: copy, choose, never judge. The bill's words are marked as a stranger's words.",
          ],
          raw: step.said,
        });
      else told.push({ who: "Code", words: ["It reminded the AI to work", ""], raw: step.said });
    }
    if (data.judged.length)
      told.push({
        who: "Code",
        words: [
          "It compared every line",
          "Plain sums, without AI. This is where a mistake is found.",
          judged(data),
        ],
      });
    return told;
  }

  /** Draws one step. */
  function item(part) {
    const [title, why, more] = part.words,
      one = el("li", "", part.who === "AI" ? "ai" : "code");
    one.append(el("span", part.who, "who"), el("h3", title));
    if (why) one.append(el("p", why));
    if (more) one.append(more);
    if (part.cost) one.append(el("p", part.cost, "cost"));
    if (part.raw) {
      const exact = el("details");
      exact.append(el("summary", "The exact words"), el("pre", part.raw));
      one.append(exact);
    }
    return one;
  }

  let playing = 0;
  globalThis.Thinking = {
    item,
    /** Shows all steps. Steps that are there already stay, so an open part does not close while you read. */
    draw(place, data) {
      playing++;
      const now = parts(data),
        marks = now.map((x) => JSON.stringify([x.who, x.words[0], x.raw, x.words[2]?.textContent]));
      if (place.dataset.bill !== data.bill) place.replaceChildren();
      place.dataset.bill = data.bill;
      now.forEach((part, i) => {
        if (place.children[i]?.dataset.mark === marks[i]) return;
        const one = item(part);
        one.dataset.mark = marks[i];
        if (place.children[i]) place.children[i].replaceWith(one);
        else place.append(one);
      });
      while (place.children.length > now.length) place.lastChild.remove();
    },
    /** Shows the steps one after another. `each` hears about every step. */
    async play(place, data, each = () => {}) {
      const mine = ++playing,
        calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
      place.replaceChildren();
      place.dataset.bill = "";
      for (const [i, part] of parts(data).entries()) {
        if (mine !== playing) return false;
        const one = item(part);
        one.classList.add("new");
        place.append(one);
        one.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" });
        each(part, i);
        await new Promise((done) => setTimeout(done, calm ? 0 : 1500));
      }
      return mine === playing;
    },
  };
})();
