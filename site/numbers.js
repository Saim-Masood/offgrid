// Reads one whole handwritten number, without cutting it into digits. The network is from evals/train_numbers.py.
//
// Used by:        table.js, for every number on a receipt with a printed table.
// Start reading:  read() at the end. steps() runs the network, texts() turns its answer into numbers.
// The idea:       a finger that slides from left to right and says at each step: a 5, a 2, or nothing new.
//                 So "5200/-" can be read even if it is one connected stroke.
(() => {
  const HIGH = 32,
    POOLS = [
      [2, 2],
      [2, 2],
      [2, 1],
      [2, 1],
    ];
  let layers = null;
  const load = () =>
    (layers ??= NumberWeights.map(({ shape, scale, bytes, bias }) => ({
      shape,
      bias,
      weight: Float32Array.from(
        Int8Array.from(atob(bytes), (x) => x.charCodeAt(0)),
        (x) => x * scale,
      ),
    })));

  /**
   * One layer that looks at a small window of points, everywhere. data: channels, then rows, then columns.
   * It takes three neighbours in one step, and that makes it more than twice as fast as one by one.
   */
  function look({ data, many, high, wide }, { shape: [to, from, kh, kw], weight, bias }, last) {
    const padY = kh === 3 ? 1 : 0,
      padX = kw >> 1,
      outHigh = high + 2 * padY - kh + 1,
      out = new Float32Array(to * outHigh * wide),
      row = new Float32Array(wide + kw + 2); // one row with empty paper at both ends
    for (let f = 0; f < many; f++)
      for (let y = 0; y < high; y++) {
        const start = (f * high + y) * wide;
        row.set(data.subarray(start, start + wide), padX);
        if (!row.some((x) => x !== 0)) continue; // empty paper adds nothing
        for (let ky = 0; ky < kh; ky++) {
          const outY = y + padY - ky;
          if (outY < 0 || outY >= outHigh) continue;
          for (let c = 0; c < to; c++) {
            const w = ((c * from + f) * kh + ky) * kw,
              o = (c * outHigh + outY) * wide;
            for (let kx = 0; kx < kw; kx += 3) {
              const w0 = weight[w + kx],
                w1 = kx + 1 < kw ? weight[w + kx + 1] : 0,
                w2 = kx + 2 < kw ? weight[w + kx + 2] : 0;
              for (let x = 0; x < wide; x++)
                out[o + x] += w0 * row[x + kx] + w1 * row[x + kx + 1] + w2 * row[x + kx + 2];
            }
          }
        }
      }
    const size = outHigh * wide;
    for (let i = 0; i < out.length; i++) {
      const value = out[i] + bias[Math.floor(i / size)];
      out[i] = last || value > 0 ? value : 0;
    }
    return { data: out, many: to, high: outHigh, wide };
  }

  /** Keeps only the strongest point of each small block. */
  function shrink({ data, many, high, wide }, [py, px]) {
    const h = Math.floor(high / py),
      w = Math.floor(wide / px),
      out = new Float32Array(many * h * w);
    for (let c = 0; c < many; c++)
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          let most = -Infinity;
          for (let dy = 0; dy < py; dy++)
            for (let dx = 0; dx < px; dx++)
              most = Math.max(most, data[(c * high + y * py + dy) * wide + x * px + dx]);
          out[(c * h + y) * w + x] = most;
        }
    return { data: out, many, high: h, wide: w };
  }

  /** For each step from left to right: how likely "nothing new" and each of the 20 digits is. */
  function steps(points, wide) {
    let now = { data: points, many: 1, high: HIGH, wide };
    load().forEach((layer, n, all) => {
      now = look(now, layer, n === all.length - 1);
      if (POOLS[n]) now = shrink(now, POOLS[n]);
    });
    return Array.from({ length: now.wide }, (x, t) => {
      const some = Array.from({ length: 21 }, (y, c) => now.data[c * now.wide + t]),
        most = Math.max(...some),
        all = some.map((v) => Math.exp(v - most)),
        sum = all.reduce((a, b) => a + b, 0);
      return all.map((v) => v / sum);
    });
  }

  /** The most likely texts for one script (0 western, 1 Urdu). Follows the best few beginnings at the same time. */
  function texts(chances, script, most = 14) {
    let beams = new Map([["", [1, 0]]]); // text: how likely, ending in "nothing", and ending in its last digit
    for (const step of chances) {
      const next = new Map(),
        add = (text, which, p) => {
          const one = next.get(text) ?? [0, 0];
          one[which] += p;
          next.set(text, one);
        };
      for (const [text, [rest, digit]] of beams) {
        add(text, 0, (rest + digit) * step[0]);
        for (let d = 0; d < 10; d++) {
          const p = step[1 + d + 10 * script];
          if (p < 1e-4) continue; // read() throws such unlikely texts away in any case
          if (text.endsWith(String(d))) {
            add(text, 1, digit * p);
            add(text + d, 1, rest * p);
          } else add(text + d, 1, (rest + digit) * p);
        }
      }
      beams = new Map([...next].sort((a, b) => b[1][0] + b[1][1] - a[1][0] - a[1][1]).slice(0, most * 2));
      const sum = [...beams.values()].reduce((all, [a, b]) => all + a + b, 0);
      for (const one of beams.values()) {
        one[0] /= sum;
        one[1] /= sum;
      }
    }
    return [...beams]
      .map(([text, [a, b]]) => ({ text, cost: -Math.log(a + b + 1e-12) }))
      .sort((a, b) => a.cost - b.cost);
  }

  // How much of a point lands 5 to the left ... 5 to the right. Measured: 1.5 helped most, 2.5 did harm.
  const BLUR = Array.from({ length: 11 }, (_, n) => Math.exp(-((n - 5) ** 2) / (2 * 1.5 ** 2)) / 3.759);

  /** Spreads every point over its neighbours, as a camera does that is out of focus. */
  function blur(points, wide) {
    for (const [dx, dy] of [
      [1, 0],
      [0, 1],
    ]) {
      const from = points;
      points = from.map((_, i) => {
        const x = i % wide,
          y = (i - x) / wide;
        return BLUR.reduce((sum, share, n) => {
          const px = x + (n - 5) * dx,
            py = y + (n - 5) * dy;
          return px < 0 || py < 0 || px >= wide || py >= HIGH ? sum : sum + share * from[py * wide + px];
        }, 0);
      });
    }
    return points;
  }

  /**
   * Takes blur away (the Richardson-Lucy method). It guesses the sharp picture, blurs the guess, and compares that
   * with the photo. Where the photo is darker, the guess gets darker. After some rounds the two agree.
   * It only gathers ink that is in the photo. It never draws a new digit: that would be inventing money.
   */
  function unblur(points, wide) {
    let guess = points;
    for (let round = 0; round < 15; round++) {
      const seen = blur(guess, wide),
        wrong = blur(
          points.map((v, i) => (v + 0.001) / (seen[i] + 0.001)),
          wide,
        );
      guess = guess.map((v, i) => Math.min(1, v * wrong[i]));
    }
    return guess;
  }

  /** Joins the answers of several looks. A number that all of them saw is more likely than one that one look saw. */
  function together(looks) {
    const chance = new Map();
    for (const { text, cost } of looks.flat())
      chance.set(text, (chance.get(text) ?? 0) + Math.exp(-cost) / looks.length);
    return [...chance]
      .map(([text, p]) => ({ text, cost: -Math.log(p + 1e-12) }))
      .sort((a, b) => a.cost - b.cost);
  }

  /** Cuts a box out of the photo, in the size that the network knows: digits 20 points high. */
  function cut(ink, width, box, tall) {
    const size = 20 / tall,
      wide = Math.min(240, Math.max(24, Math.ceil((box.right - box.left + 1) * size) + 14)) & ~3,
      points = new Float32Array(HIGH * wide),
      height = ink.length / width;
    const top = (box.top + box.bottom) / 2 - HIGH / 2 / size,
      step = 1 / size;
    for (let y = 0; y < HIGH; y++)
      for (let x = 0; x < wide; x++) {
        let sum = 0,
          count = 0;
        const x0 = box.left + (x - 7) * step,
          y0 = top + y * step;
        for (let sy = Math.round(y0); sy < Math.max(Math.round(y0) + 1, Math.round(y0 + step)); sy++)
          for (let sx = Math.round(x0); sx < Math.max(Math.round(x0) + 1, Math.round(x0 + step)); sx++) {
            count++;
            if (sx >= box.left && sx <= box.right && sy >= 0 && sy < height) sum += ink[sy * width + sx];
          }
        points[y * wide + x] = sum / count;
      }
    return [points, wide];
  }

  /**
   * Reads what stands in a box. tall: how high the digits are there.
   * Gives for each script a list of { value, cost }, the most likely first. A cost of 0 would be certain.
   * closely: look four times, as it is, without the blur, larger and smaller. Only for the places that count,
   * because it takes four times as long.
   */
  function read(ink, width, box, tall, closely = false) {
    const [points, wide] = cut(ink, width, box, tall),
      pictures = [[points, wide]];
    if (closely)
      pictures.push(
        [unblur(points, wide), wide],
        cut(ink, width, box, tall * 0.85),
        cut(ink, width, box, tall * 1.18),
      );
    const looks = pictures.map((picture) => steps(...picture));
    return [0, 1].map((script) =>
      together(looks.map((chances) => texts(chances, script)))
        .filter(({ text, cost }) => cost < 7 && /^[1-9]\d{0,6}$/.test(text))
        .slice(0, 14)
        .map(({ text, cost }) => ({ value: Number(text), cost: cost * 0.7 })),
    );
  }

  globalThis.Numbers = { read, steps, texts, blur, unblur };
})();
