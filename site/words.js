// Finds out which product a name on the bill means, in English and in Urdu.
//
// Used by:        page.js, as Words.match(). Nothing is loaded and nothing is sent.
// Start reading:  match() at the end. It compares the name with every product on the shop's own list.
// The idea:       a shopkeeper who hears "roast" on a bad telephone line. Three things help: the letters (nearly the
//                 same word), the sound (روسٹ and Roast are both r-s-t), and the meaning (چینی is sugar).
"use strict";
(() => {
  // Words of a local shop that mean the same. Letters and sound can never know that چاول is rice.
  const SAME = [
    "sugar cheeni chini shakar چینی شکر",
    "rice chawal چاول",
    "flour atta aata آٹا",
    "milk doodh دودھ",
    "tea chai چائے",
    "oil tel تیل",
    "ghee گھی",
    "salt namak نمک",
    "soap sabun صابن",
    "lentils lentil daal dal دال",
    "red masoor مسور",
    "bread roti روٹی",
    "naan nan نان",
    "eggs egg anda anday انڈا انڈے",
    "chicken murgh murghi مرغ مرغی",
    "meat gosht گوشت",
    "water pani واٹر پانی",
    "cold thanda کولڈ ٹھنڈا",
    "drink bottle ڈرنک بوتل",
    "yogurt yoghurt dahi دہی",
    "onion onions pyaz پیاز",
    "potato potatoes aloo آلو",
    "tomato tomatoes tamatar ٹماٹر",
    "chilli chili mirch مرچ",
    "biscuit biscuits biskut بسکٹ",
    "almond almonds badam بادام",
    "pulao pilaf palao پلاؤ",
    "skewer seekh سیخ",
    "dozen darjan درجن",
    "green kahwa qahwa کہوہ قہوہ",
  ].map((words) => words.split(" "));

  // What each Urdu letter sounds like. Vowels are left out: every spelling treats them in another way.
  const SOUND = Object.fromEntries(
    "b:ب p:پ t:تٹط s:ثسصش j:ج c:چ h:حہھ k:خکق d:دڈ z:ذزژضظ r:رڑ g:غگ f:ف l:ل m:م n:نں v:و"
      .split(" ")
      .flatMap((pair) => [...pair.slice(2)].map((letter) => [letter, pair[0]])),
  );

  /** One spelling for letters that look alike on a computer but are stored in different ways. */
  const plain = (text) =>
    text
      .toLowerCase()
      .replace(/[يى]/g, "ی")
      .replace(/ك/g, "ک")
      .replace(/[ةۃ]/g, "ہ")
      .replace(/[\u064b-\u065f\u0670]/g, "");
  const words = (text) => plain(text).match(/\d+|[a-z]+|[\u0621-\u06d3]+/g) ?? [];

  /** Only the consonants: روسٹ and Roast both give "rst". */
  const sound = (word) =>
    [...word]
      .map((letter) => SOUND[letter] ?? letter)
      .join("")
      .replace(/sh/g, "s")
      .replace(/ch/g, "c")
      .replace(/[qx]/g, "k")
      .replace(/w/g, "v")
      .replace(/[^bcdfghjklmnprstvz]/g, "")
      .replace(/(.)\1+/g, "$1");

  /** How alike two words are: 1 is the same, 0 is nothing in common. Counts how many letters must be changed. */
  function alike(one, other) {
    let row = Array.from({ length: other.length + 1 }, (_, n) => n);
    [...one].forEach((letter, i) => {
      const next = [i + 1];
      for (let j = 1; j <= other.length; j++)
        next[j] = Math.min(next[j - 1] + 1, row[j] + 1, row[j - 1] + (letter !== other[j - 1]));
      row = next;
    });
    return 1 - row[other.length] / Math.max(one.length, other.length, 1);
  }

  /** The group of a word in SAME, or -1. One wrong letter in a longer word is forgiven. */
  const meaning = (word) =>
    SAME.findIndex((group) =>
      group.some((one) => one === word || (one.length > 3 && alike(one, word) >= 0.75)),
    );

  /** Letters, sound or meaning: the best of the three. A size must be the same: 5 kg is not 1 kg. */
  function closeness(one, other) {
    if (one === other) return 1;
    if (/\d/.test(one + other)) return 0;
    const [m, n] = [meaning(one), meaning(other)],
      [a, b] = [sound(one), sound(other)];
    if (m >= 0 && n >= 0 && m !== n) return 0; // tel is oil, and never tea
    return Math.max(
      alike(one, other),
      m >= 0 && m === n ? 0.95 : 0,
      a.length > 1 && b.length > 1 ? 0.9 * alike(a, b) : 0,
    );
  }

  /** Each word looks for its best partner on the other side. Long words count for more than short ones. */
  function score(name, product) {
    let [a, b] = [words(name), words(product)];
    const sized = [a, b].map((all) => all.some((word) => /\d/.test(word))),
      noSize = (all) => all.filter((word) => !/^(\d+|kg|gm?|ml|l|ltr|pcs)$/.test(word));
    if (sized[0] !== sized[1]) [a, b] = [noSize(a), noSize(b)]; // only one of them names a size
    if (!a.length || !b.length) return 0;
    const side = (from, to) => {
      const all = from.reduce((sum, word) => sum + word.length, 0);
      return (
        from.reduce((sum, word) => sum + word.length * Math.max(...to.map((x) => closeness(word, x))), 0) /
        all
      );
    };
    return (side(a, b) + side(b, a)) / 2;
  }

  /** The shop's list: one product in each line, with its agreed price behind the last comma, if it has one. */
  function products(text) {
    return text
      .split("\n")
      .map((line) => /^\s*(.*?)\s*(?:[,،\t]\s*([\d.]+)\s*)?$/.exec(line))
      .filter((found) => found?.[1])
      .map(([, name, price]) => ({ name, price: price ? Number(price) : null }));
  }

  /**
   * The product that a name most likely means, or null. sure: it is close, and no other product is nearly as close.
   * If it is not sure, a person must choose. A wrong product means a wrong price, and that accuses an honest shop.
   */
  function match(name, list) {
    const all = list
      .map((product) => ({ ...product, score: score(name, product.name) }))
      .sort((a, b) => b.score - a.score);
    if (!all.length || all[0].score < 0.45) return null;
    return { ...all[0], sure: all[0].score >= 0.65 && all[0].score - (all[1]?.score ?? 0) >= 0.1 };
  }

  globalThis.Words = { match, products, score, sound };
})();
