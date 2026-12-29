// Finds single digits in a row and reads each one with the small network from evals/train_digits.py.
//
// Used by:        page.js (digitsOf), as a third witness beside the two readings of the letter reader.
//                 table.js uses pieces() to find ink that hangs together.
// Start reading:  numbers() at the end. pieces() cuts, centred() makes the picture, chances() is the network.
// The idea:       a post office that sorts by one digit at a time. It proposes, the sums in bill.js decide.
(() => {
  const NOT_A_DIGIT = 10;

  /** Pieces of ink that hang together, each with its place. ink: 0 (paper) to 1 (ink), row by row. */
  function pieces(ink, width, height) {
    const seen = new Uint8Array(width * height),
      out = [];
    for (let start = 0; start < ink.length; start++) {
      if (seen[start] || ink[start] < 0.4) continue;
      const points = [start];
      seen[start] = 1;
      for (let n = 0; n < points.length; n++) {
        const x = points[n] % width,
          y = (points[n] - x) / width;
        for (let dy = -1; dy <= 1; dy++)
          for (let dx = -1; dx <= 1; dx++) {
            const at = (y + dy) * width + x + dx;
            if (x + dx < 0 || x + dx >= width || y + dy < 0 || y + dy >= height || seen[at] || ink[at] < 0.4)
              continue;
            seen[at] = 1;
            points.push(at);
          }
      }
      out.push(boxed(points, width));
    }
    return out;
  }

  /** The smallest box around some ink. */
  function boxed(points, width) {
    let left = Infinity,
      right = 0,
      top = Infinity,
      bottom = 0;
    for (const at of points) {
      const x = at % width,
        y = (at - x) / width;
      left = Math.min(left, x);
      right = Math.max(right, x);
      top = Math.min(top, y);
      bottom = Math.max(bottom, y);
    }
    return { points, left, right, top, bottom, wide: right - left + 1, tall: bottom - top + 1 };
  }

  /** The same picture form as in MNIST: 28 x 28, longest side 20, the middle of the ink in the middle. */
  function centred(piece, ink, width) {
    const size = 20 / Math.max(piece.wide, piece.tall),
      small = new Float32Array(784),
      out = new Float32Array(784);
    let weight = 0,
      sumX = 0,
      sumY = 0;
    for (const at of piece.points) {
      const x = at % width,
        y = (at - x) / width;
      small[
        Math.min(19, Math.floor((y - piece.top) * size)) * 28 +
          Math.min(19, Math.floor((x - piece.left) * size))
      ] += ink[at] * size * size;
    }
    for (let i = 0; i < 784; i++) {
      small[i] = Math.min(1, small[i]);
      weight += small[i];
      sumX += small[i] * (i % 28);
      sumY += small[i] * Math.floor(i / 28);
    }
    const moveX = Math.round(13.5 - sumX / weight),
      moveY = Math.round(13.5 - sumY / weight);
    for (let y = 0; y < 20; y++)
      for (let x = 0; x < 20; x++)
        if (y + moveY >= 0 && y + moveY < 28 && x + moveX >= 0 && x + moveX < 28)
          out[(y + moveY) * 28 + x + moveX] = small[y * 28 + x];
    return out;
  }

  let layers = null;
  /** The numbers the network learned, unpacked only once. */
  function weights() {
    return (layers ??= DigitWeights.map(({ scale, bytes }) =>
      Float32Array.from(
        Int8Array.from(atob(bytes), (x) => x.charCodeAt(0)),
        (x) => x * scale,
      ),
    ));
  }

  /** One layer that looks at 5 x 5 points at a time, and takes every second place. */
  function look(input, from, size, weight, bias) {
    const to = bias.length,
      half = size / 2,
      out = new Float32Array(to * half * half);
    for (let c = 0; c < to; c++)
      for (let y = 0; y < half; y++)
        for (let x = 0; x < half; x++) {
          let sum = bias[c];
          for (let f = 0; f < from; f++)
            for (let ky = 0; ky < 5; ky++) {
              const row = y * 2 + ky - 2;
              if (row < 0 || row >= size) continue;
              for (let kx = 0; kx < 5; kx++) {
                const column = x * 2 + kx - 2;
                if (column >= 0 && column < size)
                  sum += input[(f * size + row) * size + column] * weight[((c * from + f) * 5 + ky) * 5 + kx];
              }
            }
          out[(c * half + y) * half + x] = Math.max(0, sum);
        }
    return out;
  }

  /** One full layer: every output is a weighted sum of all inputs. */
  function mix(input, weight, bias) {
    const out = Float32Array.from(bias),
      many = input.length;
    for (let i = 0; i < many; i++)
      if (input[i]) for (let n = 0; n < out.length; n++) out[n] += input[i] * weight[n * many + i];
    return out;
  }

  /** Two lists, for western and for Urdu digits: how likely each of the ten is, and at place 10 "not a digit". picture: 28 x 28 points. */
  function chances(picture) {
    const [w1, b1, w2, b2, w3, b3, w4, b4] = weights();
    const hidden = mix(look(look(picture, 1, 28, w1, b1), b1.length, 14, w2, b2), w3, b3).map((x) =>
        Math.max(0, x),
      ),
      last = mix(hidden, w4, b4);
    return [last.slice(0, 11), last.slice(11)].map((some) => {
      const most = Math.max(...some),
        all = Array.from(some, (x) => Math.exp(x - most)),
        sum = all.reduce((a, b) => a + b, 0);
      return all.map((x) => x / sum);
    });
  }

  /** The numbers in one row, from left to right. Each is a list of what it can be, the cheapest guess first. */
  function numbers(ink, width, height) {
    let all = pieces(ink, width, height).filter(
      (x) => x.wide < width / 3 && x.points.length > 12 && Math.max(x.wide, x.tall) > height / 8,
    );
    all = all.filter((x) => !(x.top === 0 && x.bottom === height - 1 && x.wide < x.tall * 0.4)); // the edge of the paper, or a ruled line
    if (!all.length || all.length > 80) return []; // 80 pieces are no row of a receipt, and would take seconds
    const tall = all.map((x) => x.tall).sort((a, b) => a - b)[Math.floor(all.length * 0.6)];
    all = all
      .sort((a, b) => a.left - b.left)
      .reduce((done, one) => {
        // the hat of a 5, and the two lines of "="
        const before = done.at(-1),
          shared = before ? Math.min(before.right, one.right) - one.left + 1 : 0;
        if (before && shared > Math.min(before.wide, one.wide) * 0.6)
          done[done.length - 1] = boxed(before.points.concat(one.points), width);
        else done.push(one);
        return done;
      }, []);
    const known = all
      .filter((x) => Math.max(x.wide, x.tall) > tall * 0.45)
      .flatMap((piece) => {
        const whole = { piece, chance: chances(centred(piece, ink, width))[0] },
          halves =
            piece.wide > piece.tall * 1.1
              ? cut(piece, width).map((half) => ({
                  piece: half,
                  chance: chances(centred(half, ink, width))[0],
                }))
              : [];
        const best = (x) => Math.max(...x.chance.slice(0, 10));
        return halves.length && Math.min(...halves.map(best)) > Math.max(0.6, best(whole)) ? halves : [whole];
      });
    const groups = [];
    let end = -Infinity;
    for (const { piece, chance } of known) {
      const digit = chance.indexOf(Math.max(...chance)) !== NOT_A_DIGIT;
      if (piece.left - end > tall * 0.38 || !groups.length) groups.push([]);
      groups.at(-1).push(digit ? chance : null);
      end = piece.right;
    }
    // "5kg" and names hold letters, so the whole group is no number.
    return groups
      .filter((group) => group.length <= 7 && group.every(Boolean))
      .map(guesses)
      .filter((all) => all.length); // a zero alone is no amount, so nothing is left to guess
  }

  /** Two digits that touch: cut where the least ink is. */
  function cut(piece, width) {
    const ink = new Array(piece.wide).fill(0);
    for (const at of piece.points) ink[(at % width) - piece.left]++;
    const from = Math.floor(piece.wide * 0.3),
      middle = ink.slice(from, Math.ceil(piece.wide * 0.7)),
      place = piece.left + from + middle.indexOf(Math.min(...middle));
    const halves = [
      piece.points.filter((at) => at % width <= place),
      piece.points.filter((at) => at % width > place),
    ];
    return halves.every((x) => x.length > 12) ? halves.map((x) => boxed(x, width)) : [];
  }

  /** cost 0 is certain, 1 is a doubt, 3 is a long shot. */
  function guesses(group) {
    let all = [{ text: "", cost: 0 }];
    for (const chance of group) {
      const digits = chance
        .slice(0, 10)
        .map((p, digit) => ({ digit, cost: -Math.log(p + 1e-9) }))
        .filter((x) => x.cost < 4);
      all = all
        .flatMap((x) => digits.map(({ digit, cost }) => ({ text: x.text + digit, cost: x.cost + cost })))
        .sort((a, b) => a.cost - b.cost)
        .slice(0, 12);
    }
    return all.filter((x) => Number(x.text) > 0).map(({ text, cost }) => ({ value: Number(text), cost }));
  }

  globalThis.Digits = { chances, numbers, pieces, boxed, centred };
})();
