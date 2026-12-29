// Turns the words of any bill into lines, and checks the sums. Only text in, facts out: no page, no network.
//
// Used by:        page.js. The tests run it alone, with Node.js.
// Start reading:  read() for printed text, readTwice() for handwriting, judge() for the sums.
// The idea:       a receipt proves itself. Quantity x price must be the total, and all totals must be the grand total.
//                 So the sums show which numbers were read correctly, and where to ask a person.
// A plain script, not a module, so that it also works when the page is opened as a file.
(() => {
  const NUMBER = /\d[\d,]*(?:\.\d+)?/g;
  const UNIT = /^\s?(?:kg|g|gm|gms|ml|l|ltr|litre|liter|cm|mm|m|oz|lb|lbs|%|pack|roll|ply|sheets)\b|^%/i;
  const LABELS =
    /\/\s?(?:kg|g|l|lb|pc|ea)\b|\b(?:qty|quantity|rate|price|amt|amount|pcs|pc|nos|each|ea|rs|pkr|inr|usd|eur|gbp|for|of|at|x)\b\.?|\/-|[|@=*:×$€£₹©]/gi;
  // Only at the start of a row. "Tel 555 0192" is a phone, but "Tel 1L 2 520" and "Zaiqa Tel 1L" are oil.
  const NOT_A_LINE =
    /^\W*(?:bill|invoice|inv|receipt|date|time|(?:tel|phone|ph|mobile)\b[\s\d:.+()-]*$|supplier|cashier|till|table|order|cash|change|card|visa|mastercard|paid|payment|tendered|balance|items?|thank|note|www|vat no|gst no|ntn|address)\b/i;
  const TOTAL = /\b(?:total|amount due|balance due|to pay)\b/i;
  const SUBTOTAL = /\bsub\s*-?\s*total\b/i;
  const ADDED = /\b(?:tax|gst|vat|service|delivery|freight|tip)\b/i;
  const TAKEN = /\b(?:discount|less|off|saving|savings)\b/i;

  /** "1,440" is 1440, "3,50" is 3.5, "1,20,000" is 120000. Anything else is null. */
  function number(text) {
    const plain = String(text)
      .trim()
      .replace(/,(\d{1,2})$/, (all, end, at, whole) =>
        whole.includes(".") || whole.indexOf(",") !== at ? all : `.${end}`,
      )
      .replaceAll(",", "");
    return /^\d+(?:\.\d+)?$/.test(plain) ? Number(plain) : null;
  }

  const last = (row) => number((row.match(NUMBER) ?? []).at(-1) ?? "");

  /** Which three of these numbers are quantity, price and total? The three where a x b comes nearest to c. */
  function sort(values, row) {
    if (values.length === 1) return { quantity: 1, price: null, total: values[0] };
    if (values.length === 2) {
      // "Biscuits B 95 385": a photo reader took the 3 for a letter. Say that it is missing. Never guess.
      if (/\s[A-Z|lo]\s+\d/.test(row)) return { quantity: null, price: values[0], total: values[1] };
      const small = Number.isInteger(values[0]) && values[0] < 1000 ? 0 : 1;
      return { quantity: values[small], price: null, total: values[1 - small] };
    }
    let best = null;
    values.forEach((total, t) =>
      values.forEach((a, i) =>
        values.forEach((b, j) => {
          if (i >= j || i === t || j === t || !total) return;
          const wrong = Math.abs(a * b - total) / total;
          if (!best || wrong < best.wrong) best = { wrong, quantity: a, price: b, total };
        }),
      ),
    );
    if (!best) return { quantity: 1, price: null, total: values.at(-1) };
    // "30 x 48": both orders exist. A price has decimals, or a price word in front of it.
    const rate = number(/(?:rate|price|@|\bat)\s*:?\s*(?:rs\.?)?\s*(\d[\d,.]*\d|\d)/i.exec(row)?.[1] ?? "");
    const swap =
      rate !== null
        ? rate === best.quantity && rate !== best.price
        : !Number.isInteger(best.quantity) && Number.isInteger(best.price);
    return swap
      ? { quantity: best.price, price: best.quantity, total: best.total }
      : { quantity: best.quantity, price: best.price, total: best.total };
  }

  /** rows: the text of each row. Gives the lines, the printed total, and what was added or taken off. */
  function read(rows) {
    const bill = { lines: [], total: null, totalRow: null, added: 0, taken: 0 };
    let waiting = null; // a name whose numbers stand on the next row
    rows.forEach((whole, at) => {
      const row = whole.replace(/^\s*\d+[).]\s+(?=\D)/, "");
      if (SUBTOTAL.test(row)) return;
      if (TOTAL.test(row) && !/\bitems?\b/i.test(row)) {
        if (last(row) !== null) [bill.total, bill.totalRow] = [last(row), at];
        return;
      }
      if (bill.lines.length && ADDED.test(row) && last(row) !== null) return void (bill.added += last(row));
      if (bill.lines.length && TAKEN.test(row) && last(row) !== null) return void (bill.taken += last(row));
      if (NOT_A_LINE.test(row) || bill.total !== null) return void (waiting = null);

      const values = [];
      const name = row
        .replace(NUMBER, (found, place) => {
          const before = row[place - 1] ?? " ";
          const after = row.slice(place + found.length),
            weighed = found.includes(".") && /^\s?(?:kg|g|l|lb)\s*[@x×]/i.test(after); // "0.452 kg @ 1.10", but not "Soap 100g @ 80"
          if (
            (UNIT.test(after) && !weighed) ||
            /[a-z]/i.test(before) ||
            /^(?!x\s)[a-z]/i.test(after.replace(/^\s?(?:kg|g|l|lb)\s*[@x×].*/i, ""))
          )
            return found; // "190 g" belongs to the name
          const value = number(found);
          if (value === null) return found;
          values.push(value);
          return " | ";
        })
        .replace(LABELS, " ")
        .replace(/[\s,.;_~-]+$|^[\s,.;_~-]+/g, "")
        .replace(/\s{2,}/g, " ")
        .trim();
      const named = /[\p{L}]{2}/u.test(name);
      if (named && !values.length) waiting = { name, at };
      else if (values.length === 1 && /^\s*\d+\s/.test(row))
        return; // "12 High Street": a number in front is no price
      else if (values.length && (named || waiting)) {
        bill.lines.push({
          name: named ? name : waiting.name,
          rows: named ? [at] : [waiting.at, at],
          ...sort(values, row),
        });
        waiting = null;
      }
    });
    return bill;
  }

  // Handwriting. A reader takes some digits for other signs. These are guesses, so a sum must prove them.
  const LOOKS_LIKE = {
    O: "0",
    o: "0",
    D: "0",
    Q: "0",
    p: "0",
    "¢": "60",
    "©": "62",
    G: "6",
    b: "6",
    l: "1",
    I: "1",
    i: "1",
    "|": "1",
    T: "71",
    F: "7",
    "#": "7",
    S: "5",
    s: "5",
    B: "83",
    Z: "2",
    z: "2",
    R: "2",
    E: "86",
    "&": "86",
    q: "9",
    g: "9",
    A: "4",
  };

  const LONG_SHOT = 2.5; // with enough long shots, some sum always fits by chance

  /** Every number that this sign group can be, with how many signs had to be guessed. "1L" and "5kg" are none. */
  function guesses(piece) {
    const core = piece.replace(/^[xX×@=:~®«»-]+|[xX/.,:;~_-]+$/g, "").replaceAll(",", "");
    if (
      !core ||
      core.length > 7 ||
      /^[\dlIS](?:kg|g|gm|ml|l|ltr)$/i.test(core) ||
      !/\d/.test(core + (core.length === 1 ? "0" : ""))
    )
      return [];
    let all = [{ text: "", cost: 0 }];
    for (const [at, sign] of [...core].entries()) {
      const before = all;
      if (/[\d.]/.test(sign)) all = all.map((x) => ({ text: x.text + sign, cost: x.cost }));
      else if (LOOKS_LIKE[sign])
        all = all.flatMap((x) =>
          [...LOOKS_LIKE[sign]].map((digit) => ({ text: x.text + digit, cost: x.cost + 1 })),
        );
      else return [];
      if (at && at === core.length - 1 && !/\d/.test(sign))
        all = [...all, ...before.map((x) => ({ text: x.text, cost: x.cost + 1 }))]; // "1550p" can be 1550 and a stroke
    }
    return all
      .filter((x) => /^\d+(?:\.\d+)?$/.test(x.text) && Number(x.text) > 0)
      .map((x) => ({ value: Number(x.text), cost: x.cost }))
      .sort((a, b) => a.cost - b.cost)
      .slice(0, 12); // more would take minutes on a strange photo
  }

  /** The numbers of one row, from two readings. Only what was read by at least one of them can come out. */
  function prove(readings, digits = []) {
    let best = null,
      rival = false;
    const places = readings.map((row) =>
      row
        .replace(/([\d\w])\s*[=×]\s*/g, "$1 = ")
        .split(/[\s=]+/)
        .map(guesses)
        .filter((x) => x.length)
        .slice(-6),
    );
    // The two readings can only be mixed place by place if they saw equally many numbers.
    const mixed =
      places.length === 2 && places[0].length === places[1].length
        ? [places[0].map((x, i) => [...x, ...places[1][i]])]
        : places;
    if (digits.length >= 3)
      mixed.push(digits.slice(-3).map((all) => all.filter((one) => one.cost < LONG_SHOT))); // the third witness, the digit network
    for (const row of mixed)
      row.forEach((totals, k) =>
        row.slice(0, k).forEach((prices, j) =>
          row.slice(0, j).forEach((quantities) => {
            for (const t of totals)
              for (const p of prices)
                for (const q of quantities) {
                  if (Math.abs(q.value * p.value - t.value) > 0.011) continue;
                  const one = {
                    quantity: q.value,
                    price: p.value,
                    total: t.value,
                    cost: q.cost + p.cost + t.cost,
                  };
                  const other =
                    best &&
                    [best.quantity, best.price, best.total].join() !==
                      [one.quantity, one.price, one.total].join();
                  if (!best || one.cost < best.cost) [best, rival] = [one, false];
                  else if (other && one.cost === best.cost) rival = true;
                }
          }),
        ),
      );
    return rival ? null : best;
  }

  /** How many groups next to each other look like a number, also a badly read one such as "\\&O"?
   * Not "1kg", a date, a time or a phone. And in "Shop 14 Street 7" the numbers stand apart. */
  function signs(row) {
    let run = 0,
      longest = 0;
    for (const piece of row
      .replace(/(^|[\s\d])[xX×](?=[\s\d])/g, "$1 ")
      .split(/[\s=]+/)
      .filter(Boolean)) {
      const like =
        /[\d\\|/©®¢£#&$§%¥€]/.test(piece) &&
        !/^\W*\p{L}{3}|^\W*[\dlIS]+\s?(?:kg|g|gm|ml|l|ltr)\W*$|^\d{1,4}[-/.:]\d{1,2}(?:[-/.:]\d{1,4})?$|^\+?0\d{2,}/iu.test(
          piece,
        );
      run = like ? run + 1 : 0;
      longest = Math.max(longest, run);
    }
    return longest;
  }

  /** No sum fits. Then take the last three numbers as they stand, quantity, price, total, for a person to look at. */
  function inOrder(readings, digits) {
    const read = readings.map((row) =>
        row
          .split(/[\s=]+/)
          .map(guesses)
          .filter((x) => x.length),
      ),
      cost = (groups) => groups.slice(-3).reduce((sum, all) => sum + all[0].cost, 0);
    const agree =
      read.length === 2 &&
      read.every((x) => x.length >= 3 && cost(x) === 0) &&
      read[0].slice(-3).every((all, n) => all[0].value === read[1].at(n - 3)[0].value);
    // The network goes first when it is sure of itself, but not against two readings that agree.
    const [most] =
      !agree && digits.length >= 3 && cost(digits) < 1.5
        ? [digits]
        : read.toSorted((a, b) => b.length - a.length);
    if (most.length < 3) return {};
    const [quantity, price, total] = most
      .slice(-3)
      .map((all) => all.toSorted((a, b) => a.cost - b.cost)[0].value);
    return { quantity, price, total };
  }

  /** A photo, read twice. rows: [{ first, second, digits }], digits from the network in digits.js, or missing. A line is `sure` if its own sum proves the numbers. */
  function readTwice(rows) {
    const either = rows.map((row) => row.first || row.second),
      bill = read(either),
      other = read(rows.map((row) => row.second || row.first));
    // "ITEM QTY PRICE TOTAL" is a heading, so the word alone is not enough: a number must follow it.
    const isTotal = (text) =>
      (TOTAL.test(text) && !SUBTOTAL.test(text) && /\d/.test(text)) ||
      (/^\W*[t7][o0][tfl]\w{0,2}\b/i.test(text) && signs(text) === 1);
    const totalAt = rows.findIndex((row) => isTotal(row.first) || isTotal(row.second)),
      lines = [];
    rows.forEach((row, at) => {
      if ((totalAt >= 0 && at >= totalAt) || NOT_A_LINE.test(either[at]) || ADDED.test(either[at])) return;
      const plain = bill.lines.find((x) => x.rows.includes(at)),
        spare = other.lines.find((x) => x.rows.includes(at)),
        digits = row.digits ?? [],
        proof = prove([row.first, row.second].filter(Boolean), digits);
      // A scrawl: a name, and at least two groups that look like numbers. Show the row, and let a person type it.
      const scrawl =
        Math.max(signs(row.first), signs(row.second)) >= 2 && /\p{L}{2}/u.test(row.first + " " + row.second);
      const base =
        plain ??
        spare ??
        (scrawl ? { name: either[at].replace(/\s+\S*[^\p{L}\s].*$/u, "").trim(), rows: [at] } : null);
      if (!base || (!proof && !scrawl)) return;
      if (proof)
        lines.push({
          ...base,
          quantity: proof.quantity,
          price: proof.price,
          total: proof.total,
          sure: true,
          guessed: proof.cost > 0.3,
        });
      else
        lines.push({
          ...base,
          quantity: null,
          price: null,
          total: null,
          ...inOrder([row.first, row.second], digits),
          sure: false,
        });
      // The sum fits, but the network clearly sees another total. That may be the shop's mistake, misread as the right number.
      const seen = digits.length >= 3 ? digits.at(-1)[0] : null;
      if (
        proof &&
        seen &&
        seen.cost < 0.3 &&
        seen.value !== proof.total &&
        digits.at(-2)[0].value === proof.price
      )
        lines.at(-1).sure = false;
      // Every total that this row could have. The grand total may prove one of them later.
      lines.at(-1).others = [row.first, row.second]
        .flatMap((x) =>
          (
            x
              .split(/[\s=]+/)
              .map(guesses)
              .filter((all) => all.length)
              .at(-1) ?? []
          ).map((one) => one.value),
        )
        .concat((digits.at(-1) ?? []).filter((one) => one.cost < 3).map((one) => one.value));
    });
    const sum = lines.reduce((all, line) => all + (line.total ?? 0), 0);
    const totals =
      totalAt < 0
        ? []
        : [rows[totalAt].first, rows[totalAt].second]
            .flatMap((x, at) =>
              guesses(x.replace(/^.*?t[o0]ta[l1i]\s*|^\W*\p{L}\S*\s+/iu, "").replaceAll(" ", "")).concat(
                at === 0 ? (rows[totalAt].digits?.at(-1) ?? []) : [],
              ),
            )
            .sort((a, b) => a.cost - b.cost)
            .map((one) => one.value);
    const total = totals.find((x) => same(x, sum)) ?? totals[0] ?? bill.total ?? other.total;
    // A misread total can fit its own line by chance. Then the grand total is wrong by exactly the difference.
    if (total !== null && !same(total, sum))
      for (const line of lines)
        if (line.others.some((x) => same(x - line.total, total - sum))) line.sure = false;
    // "1 x 420 = 420" proves little: the same digit is easily misread twice. Without the grand total, both readings must agree.
    // And a digit that was guessed from a letter needs the grand total too.
    if (total === null || !same(total, sum))
      for (const line of lines) {
        const row = rows[line.rows.at(-1)],
          alone = [row.first, row.second].map((x) => prove([x])?.total);
        if (line.guessed || (line.quantity === 1 && alone.some((x) => x !== line.total))) line.sure = false;
      }
    // One line in doubt: the grand total says what it must be. Offer that, if the reader saw it too. A person still decides.
    const doubtful = lines.filter((line) => !line.sure),
      rest = lines.reduce((all, line) => all + (line.sure ? line.total : 0), 0);
    if (doubtful.length === 1 && total !== null)
      doubtful[0].total = doubtful[0].others.find((x) => same(x, total - rest)) ?? doubtful[0].total;
    for (const line of lines) line.name = line.name.replace(/\s+\S*\d{3}\S*$|\s+\S*[\\/|®©¢£#&§%¥€].*$/, "");
    return {
      ...bill,
      lines,
      total,
      totalRow: totalAt < 0 ? null : totalAt,
      totalSure:
        total !== null &&
        same(
          total,
          lines.reduce((all, line) => all + (line.total ?? 0), 0),
        ),
    };
  }

  const same = (a, b) => Math.abs(a - b) < 0.011; // shops round to the nearest cent
  const show = (n) => n.toLocaleString("en", { maximumFractionDigits: 2 });

  /** Every sum again. A line may have `agreed`, the price a person knows they agreed. */
  function judge(bill) {
    const found = [],
      seen = new Map();
    let sum = 0;
    bill.lines.forEach((line, n) => {
      const { quantity, price, total, agreed } = line;
      if (total !== null) sum += total;
      if (line.sure === false) {
        // Never accuse a shop because of a number that may be misread. Ask first.
        const known = [quantity, price, total].every((x) => x !== null),
          fits = known && same(quantity * price, total);
        const why = !known
          ? "Not every number could be read. Please fill in what is missing."
          : fits
            ? `This sum is right, but then the bill's total is not. Is ${show(total)} really written here?`
            : `Is this what it says? ${show(quantity)} x ${show(price)} is ${show(quantity * price)}, but it reads ${show(total)}.`;
        return void found.push({ line: n, over: 0, ask: true, doubt: true, known, why });
      }
      if (total === null)
        return void found.push({ line: n, over: 0, ask: true, why: "The total is missing." });
      if (quantity !== null && price !== null && !same(quantity * price, total))
        found.push({
          line: n,
          over: Math.max(0, total - quantity * price),
          ask: total < quantity * price,
          why: `${show(quantity)} x ${show(price)} is ${show(quantity * price)}, not ${show(total)}.${total < quantity * price ? " You paid less. A discount?" : ""}`,
        });
      if (quantity === null)
        found.push({
          line: n,
          over: 0,
          ask: true,
          why: "The quantity is missing, so this line is not checked.",
        });
      const each = price ?? (quantity ? total / quantity : null);
      if (agreed != null && quantity !== null && each !== null && each - agreed > 0.011)
        found.push({
          line: n,
          over: quantity * (each - agreed),
          why: `Charged ${show(each)} each, agreed ${show(agreed)}.`,
        });
      const key = JSON.stringify([line.name.toLowerCase().replace(/\W/g, ""), quantity, total]);
      if (seen.has(key))
        found.push({
          line: n,
          over: 0,
          ask: true,
          why: `The same as line ${seen.get(key) + 1}. Did you get it twice?`,
        });
      else seen.set(key, n);
    });
    // Some shops print tax that is already inside the prices, so both ways of adding are honest.
    const ways = [sum, sum + bill.added, sum - bill.taken, sum + bill.added - bill.taken];
    const open = found.some((one) => one.doubt);
    if (bill.total === null && bill.totalSure === false && bill.lines.length && !open)
      found.push({
        line: null,
        over: 0,
        ask: true,
        doubt: true,
        known: true,
        yes: "It has no total",
        why: "No total was read. If there is one on the paper, fill it in below.",
      });
    if (bill.total !== null && bill.lines.length && !open && !ways.some((way) => same(way, bill.total))) {
      if (bill.totalSure === false)
        found.push({
          line: null,
          over: 0,
          ask: true,
          doubt: true,
          known: true,
          why: `The lines add up to ${show(ways[3])}. Is the total really ${show(bill.total)}? If it is, look for a line that is missing here, and add it.`,
        });
      else
        found.push({
          line: null,
          over: Math.max(0, bill.total - ways[3]),
          ask: bill.total < ways[3],
          why: `The lines add up to ${show(ways[3])}, the bill says ${show(bill.total)}.`,
        });
    }
    const checked = bill.lines.filter(
      (x) => x.sure !== false && x.quantity !== null && x.price !== null && x.total !== null,
    ).length;
    return { found, sum, checked };
  }

  globalThis.Bill = { read, readTwice, judge, number, show };
})();
