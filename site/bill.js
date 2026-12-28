// Turns the words of any bill into lines, and checks the sums. No AI, no page, no network: only text in, facts out.
// A plain script, so that it also works when the page is opened as a file.
(() => {
  const NUMBER = /\d[\d,]*(?:\.\d+)?/g;
  const UNIT = /^\s?(?:kg|g|gm|gms|ml|l|ltr|litre|liter|cm|mm|m|oz|lb|lbs|%|pack|roll|ply|sheets)\b|^%/i;
  const LABELS = /\/\s?(?:kg|g|l|lb|pc|ea)\b|\b(?:qty|quantity|rate|price|amt|amount|pcs|pc|nos|each|ea|rs|pkr|inr|usd|eur|gbp|for|of|at|x)\b\.?|\/-|[|@=*:×$€£₹©]/gi;
  // Only at the start of a row: "Tel 555 0192" is a phone, but "Zaiqa Tel 1L" is oil.
  const NOT_A_LINE = /^\W*(?:bill|invoice|inv|receipt|date|time|tel|phone|ph|mobile|supplier|cashier|till|table|order|cash|change|card|visa|mastercard|paid|payment|tendered|balance|items?|thank|note|www|vat no|gst no|ntn|address)\b/i;
  const TOTAL = /\b(?:total|amount due|balance due|to pay)\b/i;
  const SUBTOTAL = /\bsub\s*-?\s*total\b/i;
  const ADDED = /\b(?:tax|gst|vat|service|delivery|freight|tip)\b/i;
  const TAKEN = /\b(?:discount|less|off|saving|savings)\b/i;

  /** "1,440" is 1440, "3,50" is 3.5, "1,20,000" is 120000. Anything else is null. */
  function number(text) {
    const plain = String(text).trim().replace(/,(\d{1,2})$/, (all, end, at, whole) => (whole.includes(".") || whole.indexOf(",") !== at ? all : `.${end}`)).replaceAll(",", "");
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
    values.forEach((total, t) => values.forEach((a, i) => values.forEach((b, j) => {
      if (i >= j || i === t || j === t || !total) return;
      const wrong = Math.abs(a * b - total) / total;
      if (!best || wrong < best.wrong) best = { wrong, quantity: a, price: b, total };
    })));
    if (!best) return { quantity: 1, price: null, total: values.at(-1) };
    // "30 x 48": both orders exist. A price has decimals, or a price word in front of it.
    const rate = number(/(?:rate|price|@|\bat)\s*:?\s*(?:rs\.?)?\s*(\d[\d,.]*\d|\d)/i.exec(row)?.[1] ?? "");
    const swap = rate !== null ? rate === best.quantity && rate !== best.price : !Number.isInteger(best.quantity) && Number.isInteger(best.price);
    return swap ? { quantity: best.price, price: best.quantity, total: best.total } : { quantity: best.quantity, price: best.price, total: best.total };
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
          const after = row.slice(place + found.length), weighed = found.includes(".") && /^\s?(?:kg|g|l|lb)\s*[@x×]/i.test(after); // "0.452 kg @ 1.10", but not "Soap 100g @ 80"
          if ((UNIT.test(after) && !weighed) || /[a-z]/i.test(before) || /^(?!x\s)[a-z]/i.test(after.replace(/^\s?(?:kg|g|l|lb)\s*[@x×].*/i, ""))) return found; // "190 g" belongs to the name
          const value = number(found);
          if (value === null) return found;
          values.push(value);
          return " | ";
        })
        .replace(LABELS, " ").replace(/[\s,.;_~-]+$|^[\s,.;_~-]+/g, "").replace(/\s{2,}/g, " ").trim();
      const named = /[\p{L}]{2}/u.test(name);
      if (named && !values.length) waiting = { name, at };
      else if (values.length === 1 && /^\s*\d+\s/.test(row)) return; // "12 High Street": a number in front is no price
      else if (values.length && (named || waiting)) {
        bill.lines.push({ name: named ? name : waiting.name, rows: named ? [at] : [waiting.at, at], ...sort(values, row) });
        waiting = null;
      }
    });
    return bill;
  }

  const same = (a, b) => Math.abs(a - b) < 0.011; // shops round to the nearest cent
  const show = (n) => n.toLocaleString("en", { maximumFractionDigits: 2 });

  /** Every sum again. A line may have `agreed`, the price a person knows they agreed. */
  function judge(bill) {
    const found = [], seen = new Map();
    let sum = 0;
    bill.lines.forEach((line, n) => {
      const { quantity, price, total, agreed } = line;
      if (total === null) return void found.push({ line: n, over: 0, ask: true, why: "The total is missing." });
      sum += total;
      if (quantity !== null && price !== null && !same(quantity * price, total))
        found.push({ line: n, over: Math.max(0, total - quantity * price), ask: total < quantity * price, why: `${show(quantity)} x ${show(price)} is ${show(quantity * price)}, not ${show(total)}.${total < quantity * price ? " You paid less. A discount?" : ""}` });
      if (quantity === null) found.push({ line: n, over: 0, ask: true, why: "The quantity is missing, so this line is not checked." });
      const each = price ?? (quantity ? total / quantity : null);
      if (agreed != null && quantity !== null && each !== null && each - agreed > 0.011)
        found.push({ line: n, over: quantity * (each - agreed), why: `Charged ${show(each)} each, agreed ${show(agreed)}.` });
      const key = JSON.stringify([line.name.toLowerCase().replace(/\W/g, ""), quantity, total]);
      if (seen.has(key)) found.push({ line: n, over: 0, ask: true, why: `The same as line ${seen.get(key) + 1}. Did you get it twice?` });
      else seen.set(key, n);
    });
    // Some shops print tax that is already inside the prices, so both ways of adding are honest.
    const ways = [sum, sum + bill.added, sum - bill.taken, sum + bill.added - bill.taken];
    if (bill.total !== null && bill.lines.length && !ways.some((way) => same(way, bill.total)))
      found.push({ line: null, over: Math.max(0, bill.total - ways[3]), ask: bill.total < ways[3], why: `The lines add up to ${show(ways[3])}, the bill says ${show(bill.total)}.` });
    const checked = bill.lines.filter((x) => x.quantity !== null && x.price !== null && x.total !== null).length;
    return { found, sum, checked };
  }

  globalThis.Bill = { read, judge, number, show };
})();
