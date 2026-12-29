// Reads a receipt with a printed table that was filled in by hand, whatever the order of its columns.
//
// Used by:        page.js (tableOf).
// Start reading:  read() at the end. It names the steps in order: ink, lines out, groups, columns, cells, bill.
// The idea:       a lock and many keys. Nobody says which column is the price. It tries them all, and keeps the three
//                 where the most rows multiply correctly. So it needs no words, and Urdu names do not matter.
(() => {
  /**
   * Ink from 0 to 1. Red and pink lines disappear, because only the red light is used.
   * Shadows too: each point is compared with its surroundings.
   */
  function inkOf(points, width, height) {
    const sums = new Float64Array((width + 1) * (height + 1)),
      reach = Math.round(width / 45),
      ink = new Float32Array(width * height);
    for (let y = 0; y < height; y++)
      for (let x = 0, row = 0; x < width; x++) {
        row += points[(y * width + x) * 4];
        sums[(y + 1) * (width + 1) + x + 1] = sums[y * (width + 1) + x + 1] + row;
      }
    for (let y = 0; y < height; y++)
      for (let x = 0; x < width; x++) {
        const left = Math.max(0, x - reach),
          right = Math.min(width, x + reach + 1),
          top = Math.max(0, y - reach),
          low = Math.min(height, y + reach + 1);
        const around =
          (sums[low * (width + 1) + right] -
            sums[top * (width + 1) + right] -
            sums[low * (width + 1) + left] +
            sums[top * (width + 1) + left]) /
          ((right - left) * (low - top));
        ink[y * width + x] = Math.min(
          1,
          Math.max(0, (1 - points[(y * width + x) * 4] / (around + 1) - 0.04) / 0.22),
        );
      }
    return ink;
  }

  /** Takes out long straight lines, also slightly sloping ones. */
  function withoutLines(ink, width, height) {
    // Half the size is enough to find lines, and eight times faster.
    const w = width >> 1,
      h = height >> 1,
      dark = new Uint8Array(w * h),
      marked = new Uint8Array(w * h),
      long = Math.round(w / 16);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++)
        dark[y * w + x] =
          Math.max(
            ink[(y * width + x) * 2],
            ink[(y * width + x) * 2 + 1],
            ink[(y * width + x) * 2 + width],
            ink[(y * width + x) * 2 + width + 1],
          ) > 0.35;
    const walk = (mark, length, count, one, side) => {
      for (let step = -12; step <= 12; step++) {
        const slope = step / 60,
          moved = Int32Array.from({ length }, (x, n) => Math.round(slope * n)),
          spare = Math.ceil(length * Math.abs(slope));
        for (let start = -spare; start < count + spare; start++) {
          let run = 0;
          for (let n = 0; n <= length; n++) {
            const at = start + moved[n];
            if (n < length && at >= 0 && at < count && dark[at * side + n * one]) {
              run++;
              continue;
            }
            if (run >= long) {
              for (let back = n - run; back < n; back++)
                marked[(start + moved[back]) * side + back * one] |= mark;
            }
            run = 0;
          }
        }
      }
    };
    walk(1, w, h, 1, w);
    walk(2, h, w, w, 1);
    const clean = ink.slice(),
      at = (x, y) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : marked[y * w + x]),
      thick = Math.round(width / 130);
    for (let y = 0; y < h * 2; y++)
      for (let x = 0; x < w * 2; x++) {
        const mx = x >> 1,
          my = y >> 1,
          lying = (at(mx, my) | at(mx, my - 1) | at(mx, my + 1)) & 1,
          standing = (at(mx, my) | at(mx - 1, my) | at(mx + 1, my)) & 2;
        if (!lying && !standing) continue;
        if (lying && standing) {
          clean[y * width + x] = 0;
          continue;
        } // a crossing of the table
        // Where a digit crosses the line there is ink on both sides, and it stays.
        const step = lying ? width : 1,
          bit = lying ? 1 : 2,
          i = y * width + x;
        const beyond = (way) => {
          for (let n = 1; n <= thick; n++) {
            const px = lying ? mx : (x + way * n) >> 1,
              py = lying ? (y + way * n) >> 1 : my;
            if (
              !(
                (at(px, py) | (lying ? at(px, py - 1) | at(px, py + 1) : at(px - 1, py) | at(px + 1, py))) &
                bit
              )
            )
              return ink[i + way * n * step] > 0.35;
          }
          return false;
        };
        if (!(beyond(-1) && beyond(1))) clean[i] = 0;
      }
    return clean;
  }

  /** Pieces of ink close to each other are one number. Gives the place of each, and for each script what it can be. */
  function groups(ink, width, height) {
    const all = Digits.pieces(ink, width, height)
      .filter(
        (x) =>
          x.points.length > (width / 170) ** 2 &&
          x.tall < width / 9 &&
          x.wide < width / 5 &&
          Math.max(x.tall, x.wide) > width / 130,
      )
      .sort((a, b) => a.left - b.left);
    const home = all.map((x, n) => n),
      root = (n) => (home[n] === n ? n : (home[n] = root(home[n])));
    all.forEach((a, i) => {
      for (let j = i + 1; j < all.length && all[j].left < a.right + width / 12; j++) {
        const b = all[j],
          tall = Math.max(a.tall, b.tall),
          shared = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (b.left - a.right < tall * 0.6 && shared > Math.min(a.tall, b.tall) * 0.5) home[root(j)] = root(i);
      }
    });
    const sets = new Map();
    all.forEach((x, n) => sets.set(root(n), [...(sets.get(root(n)) ?? []), x]));
    return [...sets.values()]
      .map((set) => {
        const box = around(set),
          heights = set
            .filter((x) => x.wide < x.tall * 2.2)
            .map((x) => x.tall)
            .sort((a, b) => a - b),
          tall = heights[Math.ceil(heights.length * 0.7) - 1];
        return tall > width / 75 && set.length <= 9 && box.right - box.left < tall * 8
          ? { ...box, tall, can: Numbers.read(ink, width, box, tall) }
          : null;
      })
      .filter(Boolean);
  }

  /** One box around several. */
  function around(set) {
    const left = Math.min(...set.map((x) => x.left)),
      right = Math.max(...set.map((x) => x.right)),
      top = Math.min(...set.map((x) => x.top)),
      bottom = Math.max(...set.map((x) => x.bottom));
    return { left, right, top, bottom, x: (left + right) / 2, y: (top + bottom) / 2 };
  }

  const LIMIT = 5; // how unlikely three numbers together may be
  const over = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0;

  /**
   * How the rows lie on the photo. Seen from an angle they are not parallel: they open like a fan. So the slope is
   * another one at the top than at the bottom. level: at what height a number's row starts, at the left edge.
   * at: the way back, how high that row is at x.
   */
  function rowsLie(slope, fan, high) {
    return {
      level: ({ x, y }) => (y - x * slope + (x * fan) / 2) / (1 + (x * fan) / high),
      at: (start, x) => start + x * (slope + fan * (start / high - 0.5)),
    };
  }

  /**
   * Which three columns are quantity, price and total? Those where the most rows multiply correctly.
   * Gives every answer that was found, the best first.
   */
  function solve(all) {
    const high = Math.max(1, ...all.map((x) => x.bottom)),
      found = [];
    for (const script of [0, 1])
      for (const fan of [0, -0.05, 0.05, -0.1, 0.1])
        for (let step = -8; step <= 8; step++) {
          const one = columns(all, rowsLie(step / 60, fan, high), script);
          if (one) found.push(smallerIsQuantity(one));
        }
    return found.sort((a, b) => b.worth - a.worth);
  }

  /** 3 x 250 and 250 x 3 are the same sum, so it cannot tell the two apart. Quantities are the smaller ones, all together. */
  function smallerIsQuantity(found) {
    const size = [...found.rows.values()].reduce(
      (sum, { fit }) => sum + Math.log(fit.quantity / fit.price),
      0,
    );
    if (size <= 0) return found;
    const swap = ({ q, p, fit, ...rest }) => ({
      ...rest,
      q: p,
      p: q,
      fit: { ...fit, quantity: fit.price, price: fit.quantity },
    });
    return {
      ...found,
      seed: swap(found.seed),
      rows: new Map([...found.rows].map(([t, one]) => [t, swap(one)])),
    };
  }

  /** Which three columns multiply? Each row that fits gives one vote. */
  function columns(all, lie, script) {
    const { level } = lie,
      some = all.filter((x) => x.can[script].length).sort((a, b) => level(a) - level(b)),
      threes = [];
    some.forEach((t) => {
      const row = some.filter(
        (x) => x !== t && Math.abs(level(x) - level(t)) < Math.max(x.tall, t.tall) * 0.75 && !over(x, t),
      );
      for (const q of row)
        for (const p of row) {
          if (q === p || over(p, q) || (t.x - p.x) * (t.x - q.x) < 0) continue; // the total stands at one end
          const fit = product(q.can[script], p.can[script], t.can[script]);
          if (fit)
            threes.push({
              q,
              p,
              t,
              fit,
              worth: (LIMIT + 1 - fit.cost) * evidence(fit),
            });
        }
    });
    let best = null;
    for (const seed of threes) {
      const rows = new Map();
      for (const one of threes)
        if (
          over(one.q, seed.q) &&
          over(one.p, seed.p) &&
          over(one.t, seed.t) &&
          !(rows.get(one.t)?.worth >= one.worth)
        )
          rows.set(one.t, one);
      const worth = [...rows.values()].reduce((sum, one) => sum + one.worth, 0);
      if (!best || worth > best.worth) best = { worth, rows, seed };
    }
    return best && { ...best, some, lie, script };
  }

  /**
   * How much a sum proves. 2 x 3 = 6 happens by luck all over a photo, 5 x 250 = 1250 nearly never. So it counts the
   * digits of the total. 1 x 80 = 80 only says that two numbers look alike, and counts half.
   */
  const evidence = ({ quantity, price, total }) =>
    (Math.log10(total + 1) / 2) * (quantity === 1 || price === 1 ? 0.5 : 1);

  /** The most likely quantity and price whose product is one of the totals. */
  function product(quantities, prices, totals) {
    let best = null;
    for (const t of totals)
      for (const p of prices)
        for (const q of quantities) {
          const cost = q.cost + p.cost + t.cost;
          if (q.value * p.value === t.value && cost < LIMIT && !(best?.cost <= cost))
            best = { quantity: q.value, price: p.value, total: t.value, cost };
        }
    return best;
  }

  /** The columns are known now. So look at every row of the table, also where the first reading saw nothing. */
  function cells(found, ink, width) {
    const { rows, some, lie, script } = found,
      { level } = lie,
      sets = [...rows.values()];
    const wide = (name) => ({
      left: Math.max(0, Math.min(...sets.map((x) => x[name].left)) - width / 60),
      right: Math.min(width - 1, Math.max(...sets.map((x) => x[name].right)) + width / 60),
    });
    const columns = { q: wide("q"), p: wide("p"), t: wide("t") },
      heights = sets.flatMap((x) => [x.q, x.p, x.t]).map((x) => x.bottom - x.top),
      tall = heights.sort((x, y) => x - y)[Math.floor(heights.length * 0.8)],
      inside = (x, column) => x.x > column.left && x.x < column.right,
      name = widestGap(Object.values(columns), width),
      size = (x) => x.bottom - x.top;
    const useful = some
      .filter((x) => Object.values(columns).some((column) => inside(x, column)))
      .filter((x) => size(x) > tall * 0.4 && size(x) < tall * 2);
    return lined(useful, level, tall).map((line) => {
      const middle = line.reduce((sum, x) => sum + level(x), 0) / line.length,
        out = {};
      for (const [key, column] of Object.entries(columns)) {
        const here = line.filter((x) => inside(x, column)),
          y = here.length ? around(here).y : lie.at(middle, (column.left + column.right) / 2);
        out[key] = cell(ink, width, column, y, tall, here, script);
      }
      out.name = nameInk(ink, width, name, (x) => lie.at(middle, x), tall);
      return out;
    });
  }

  /** The names stand where the numbers do not: in the widest gap beside or between the three columns. */
  function widestGap(columns, width) {
    const sorted = [...columns].sort((a, b) => a.left - b.left),
      gaps = [0, 1, 2, 3].map((n) => ({ left: sorted[n - 1]?.right ?? 0, right: sorted[n]?.left ?? width }));
    return gaps.sort((a, b) => b.right - b.left - (a.right - a.left))[0];
  }

  /**
   * The ink of one name, as a small straight picture: { points, wide, high }, or null. It follows the slope of the row.
   * Pieces near the upper or lower edge belong to the rows beside it, and flat ones are scraps of table lines. Of the
   * rest it keeps the largest group. Things beside the paper are few but huge, so no piece counts for more than a letter.
   */
  function nameInk(ink, width, { left, right }, rowAt, tall) {
    const from = Math.round(left),
      wide = Math.round(right) - from,
      half = Math.round(tall * 0.85),
      high = 2 * half,
      strip = new Float32Array(Math.max(0, wide * high));
    for (let x = 0; x < wide; x++) {
      const top = Math.round(rowAt(from + x)) - half;
      for (let y = 0; y < high; y++) strip[y * wide + x] = ink[(top + y) * width + from + x] ?? 0;
    }
    const pieces = Digits.pieces(strip, wide, high)
      .filter((x) => {
        const touches = x.top < 2 || x.bottom > high - 3,
          offMiddle = Math.abs((x.top + x.bottom) / 2 - half) / high;
        return (
          !(touches && offMiddle > 0.25) &&
          x.tall < high * 0.95 &&
          !(x.wide > 5 * x.tall && x.tall < tall * 0.15)
        );
      })
      .sort((a, b) => a.left - b.left);
    const groups = [];
    for (const piece of pieces) {
      const last = groups.at(-1);
      if (last && piece.left - last.right < tall * 1.2) {
        last.pieces.push(piece);
        last.right = Math.max(last.right, piece.right);
      } else groups.push({ pieces: [piece], right: piece.right });
    }
    const size = (group) =>
        group.pieces.reduce((sum, x) => sum + Math.min(x.points.length, (tall * tall) / 8), 0),
      best = groups.sort((a, b) => size(b) - size(a))[0];
    if (!best) return null;
    const box = around(best.pieces),
      edge = 12, // the letter reader wants white paper around the words
      out = { wide: box.right - box.left + 1 + 2 * edge, high: box.bottom - box.top + 1 + 2 * edge };
    out.points = new Float32Array(out.wide * out.high);
    for (const { points } of best.pieces)
      for (const at of points) {
        const x = (at % wide) - box.left + edge,
          y = Math.floor(at / wide) - box.top + edge;
        out.points[y * out.wide + x] = strip[at];
      }
    return out;
  }

  /** Numbers at the same height are one row. */
  function lined(numbers, level, tall) {
    const lines = [];
    for (const x of numbers.sort((a, b) => level(a) - level(b))) {
      const last = lines.at(-1),
        middle = last && last.reduce((sum, one) => sum + level(one), 0) / last.length;
      // Nobody writes exactly on a line. But two numbers of one column can never be the same row.
      const near = last && last.some((one) => over(one, x)) ? 0.35 : 0.9;
      if (last && level(x) - middle < tall * near) last.push(x);
      else lines.push([x]);
    }
    return lines;
  }

  /**
   * One place of the table, read in up to three ways: as it was found, the pieces of a broken number together,
   * and everything that stands in this place. Each value keeps its best chance. Empty places give null.
   */
  function cell(ink, width, column, y, tall, here, script) {
    const height = ink.length / width,
      box = {
        left: Math.round(column.left),
        right: Math.round(column.right),
        top: Math.max(0, Math.round(y - tall * 0.7)),
        bottom: Math.min(height - 1, Math.round(y + tall * 0.7)),
      };
    const w = box.right - box.left + 1,
      h = box.bottom - box.top + 1;
    if (h < 2) return null;
    const part = new Float32Array(w * h);
    for (let row = 0; row < h; row++)
      part.set(
        ink.subarray((box.top + row) * width + box.left, (box.top + row) * width + box.right + 1),
        row * w,
      );
    const pieces = Digits.pieces(part, w, h).filter(
      (x) =>
        x.points.length > (width / 170) ** 2 &&
        Math.max(x.tall, x.wide) > tall * 0.15 &&
        x.top < h * 0.8 &&
        x.bottom > h * 0.2,
    );
    if (!pieces.length && !here.length) return null;
    const readings = here.length === 1 ? [here[0].can[script]] : [],
      high = here.length ? Math.max(...here.map((x) => x.tall)) : tall * 0.8;
    if (here.length > 1) readings.push(Numbers.read(ink, width, around(here), high, true)[script]);
    if (pieces.length) {
      const { left, right } = around(pieces);
      const inBox = { left: left + box.left, right: right + box.left, top: box.top, bottom: box.bottom };
      readings.push(Numbers.read(ink, width, inBox, high, true)[script]);
    }
    const best = new Map();
    for (const { value, cost } of readings.flat()) if (!(best.get(value) <= cost)) best.set(value, cost);
    const can = [...best].map(([value, cost]) => ({ value, cost })).sort((a, b) => a.cost - b.cost);
    if (!can.length) return null;
    const place = here.length ? around(here) : { ...box, x: (box.left + box.right) / 2, y };
    return { ...place, can };
  }

  const PROVED = 3, // a row is worth this much if it multiplies,
    ALONE = 1, // and this much if there is only an amount
    STRETCH = 3; // how far the grand total may move us away from the most likely reading

  /** Everything one row can mean, the best first. */
  function meanings({ q, p, t }) {
    const all = [];
    for (const total of t?.can ?? []) {
      let best = null;
      for (const price of p?.can ?? [])
        for (const quantity of q?.can ?? []) {
          const cost = quantity.cost + price.cost + total.cost;
          if (quantity.value * price.value === total.value && !(best?.cost <= cost))
            best = { quantity: quantity.value, price: price.value, cost };
        }
      if (best && best.cost < LIMIT)
        all.push({ ...best, total: total.value, proved: true, worth: PROVED - best.cost });
      const likely = { quantity: q?.can[0].value ?? null, price: p?.can[0].value ?? null };
      if (q || p)
        all.push({
          ...likely,
          total: total.value,
          cost: total.cost,
          proved: false,
          worth: ALONE - total.cost,
        });
    }
    return all.sort((a, b) => b.worth - a.worth).slice(0, 16);
  }

  /**
   * Lines and grand total. Each row can mean several things: 4 x 8 = 32 and 4 x 80 = 320 both multiply.
   * So walk down the rows with every possible sum so far, until a number below is exactly one of these sums.
   */
  function bill(rows) {
    const lines = rows.map((row) => ({ row, can: meanings(row) }));
    let sums = new Map([[0, { worth: 0, picked: null, many: 0, proved: 0, rows: 0 }]]),
      free = 0, // what the most likely reading of each row would be worth
      best = null;
    for (const { row, can } of lines) {
      for (const { value, cost } of row.t?.can ?? []) {
        const way = sums.get(value);
        if (!way || way.many < 2 || free - way.worth + cost > STRETCH) continue;
        // With many unproved rows, some sum fits by chance. Then the total would prove nothing.
        if (way.proved * 2 <= way.rows || byChance(sums, way, value)) continue;
        if (!(best?.worth >= way.worth - cost))
          best = { ...way, worth: way.worth - cost, total: value, last: row.t };
      }
      const most = Math.max(0, can[0]?.worth ?? 0),
        next = new Map();
      const add = (sum, way) => {
        if (!(next.get(sum)?.worth >= way.worth)) next.set(sum, way);
      };
      free += most;
      for (const [sum, way] of sums) {
        // Printed words above the table can look like a row, so a row may be left out. Inside the table that is
        // nearly impossible: a real row would disappear, and perhaps the shop's mistake with it.
        const real = way.rows && row.q && row.p && row.t?.can[0].cost < 1.5;
        add(sum, real ? { ...way, worth: way.worth - 2.5 } : way);
        for (const one of can)
          add(sum + one.total, {
            worth: way.worth + one.worth,
            picked: { one, row, before: way.picked },
            many: way.many + strength(one),
            proved: way.proved + one.proved,
            rows: way.rows + 1,
          });
      }
      sums = new Map([...next].filter(([, way]) => free - way.worth <= STRETCH));
    }
    const picked = [];
    if (best) for (let at = best.picked; at; at = at.before) picked.unshift(at);
    else picked.push(...likeliest(lines));
    const after = rows.slice(rows.indexOf(picked.at(-1)?.row) + 1).find((row) => row.t?.can[0].cost < 1.5);
    return {
      fits: best !== null,
      // To compare two ways of joining the rows. A total that fits is worth more than some rows.
      worth: picked.reduce((sum, { one }) => sum + strength(one) * one.worth, best ? 10 : 0),
      proved: picked.filter(({ one }) => one.proved).length,
      total: best?.total ?? after?.t.can[0].value ?? null,
      totalPlace: best?.last ?? after?.t ?? null,
      lines: picked.map(({ one, row }) => ({
        quantity: one.quantity,
        price: one.price,
        total: one.total,
        // Only an amount: the grand total must prove it. Three numbers that do not multiply: ask a person.
        sure: one.proved
          ? best !== null || one.cost < 1
          : best !== null && !(row.q && row.p) && one.cost < 1.5,
        place: around([row.t, row.q, row.p].filter(Boolean)),
        nameInk: row.name,
      })),
    };
  }

  /** How much a row proves. 1 x 80 = 80 only says that two numbers look alike, so it counts half. */
  function strength({ proved, quantity, price }) {
    if (!proved) return 0;
    return quantity === 1 || price === 1 ? 0.5 : 1;
  }

  /**
   * A match is only a proof if it was unlikely. With small numbers nearly every sum can be reached:
   * if 20 other sums up to 40 were just as likely, hitting the total of 24 says nothing.
   */
  function byChance(sums, way, total) {
    let others = 0;
    for (const [sum, one] of sums)
      if (sum > total / 2 && sum < total * 1.5 && one.worth >= way.worth) others++;
    return others / total > 0.05;
  }

  /**
   * No grand total fits. Then a person must check, and needs to see every row. Start at the rows that multiply,
   * and go up and down as long as the next amount is near. The last amount can be the grand total: see bill().
   */
  function likeliest(lines) {
    const some = lines.filter(({ row, can }) => row.t && can.length),
      good = some.map(({ can }) => can[0].proved && can[0].worth > 0);
    let from = good.indexOf(true),
      to = good.lastIndexOf(true);
    if (from < 0) return [];
    const near = (a, b) =>
      b.row.t.y - a.row.t.y < 5 * Math.max(...[a, b].map(({ row: { t } }) => t.bottom - t.top));
    while (from > 0 && near(some[from - 1], some[from])) from--;
    while (to < some.length - 1 && near(some[to], some[to + 1])) to++;
    return some.slice(from, to + 1).map(({ row, can }) => ({ row, one: can[0] }));
  }

  const TRIES = 3; // each one more costs seconds

  /**
   * The whole way, from a picture to a bill. The first answer of solve() is not always the right one, so it finishes
   * a few that differ, and keeps the bill that explains the most. Gives null if fewer than two rows multiply.
   */
  function read(points, width, height) {
    const ink = withoutLines(inkOf(points, width, height), width, height),
      seen = new Set();
    let best = null;
    for (const found of solve(groups(ink, width, height))) {
      const same = [...found.rows.values()].map(({ q, p, t }) => [q.x, p.x, t.y]).join(";");
      if (found.rows.size < 2 || seen.size >= TRIES) break;
      if (seen.has(same)) continue;
      seen.add(same);
      const one = bill(cells(found, ink, width));
      if (!best || one.worth > best.worth) best = one;
      if (best.fits) break;
    }
    return best;
  }

  globalThis.Table = { read, inkOf, withoutLines, groups, solve, cells, bill };
})();
