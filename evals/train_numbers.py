"""Trains the network that reads a whole handwritten number, and writes it to site/numbers-network.js.

    uv run --with torch --with numpy --with pillow python -m evals.train_numbers <folder> [numbers per round]

Used by:        you, once. The page only uses the result, through site/numbers.js.
Input:          the folder with MNIST (four .gz files), Hoda (hoda-train.cdb, hoda-test.cdb) and UHaT (uhat.npz).
                Where to get them: docs/RESULTS.md.
Start reading:  main() at the end. Shop writes the exercises, make_network() is the pupil, train() is the lessons.
The idea:       nobody has 300,000 labelled numbers from shops. But we have single digits by real people. So we set
                them side by side, the way a hurried shopkeeper would, and then we know every answer.
CTC:            the network slides over the picture and says something at each step: a digit, or "nothing new".
                CTC is the way to mark that: only the order of the digits counts, not where each one stands.
"""

import base64
import json
import random
import sys
import time
from pathlib import Path

import numpy
import torch
from PIL import Image, ImageDraw, ImageFont
from torch.nn import functional

from evals.draw_receipts import hoda_raw, mnist

HIGH, WIDE = 32, 144  # every number is shown to the network as a picture of this size
MIDDLE = HIGH // 2
ROUNDS, AT_ONCE = 16, 128
FONTS = ["segoepr.ttf", "segoesc.ttf", "Inkfree.ttf", "comic.ttf", "arial.ttf", "consola.ttf"]
WORDS = "abcdefghkmnpqrtuvwyABCDEFGHKLMNPRTUVWXY"


# --- The digits we start from -------------------------------------------------------------------------


def tight(picture: numpy.ndarray) -> numpy.ndarray | None:
    """Only the ink, without the empty paper around it. None if there is almost no ink."""
    ys, xs = numpy.nonzero(picture > 60)
    return picture[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1] if len(ys) > 3 else None


def bank(pictures: object, labels: object) -> list[list[numpy.ndarray]]:
    """Ten boxes: box 7 holds every picture of a 7."""
    boxes = [[] for _ in range(10)]
    for picture, label in zip(pictures, labels, strict=True):
        if (ink := tight(picture)) is not None:
            boxes[label].append(ink)
    return boxes


def typed(sign: str, font: str, thick: int = 0) -> numpy.ndarray:
    """One letter or digit in a font of this computer."""
    ink = Image.new("L", (70, 70))
    face = ImageFont.truetype(f"C:/Windows/Fonts/{font}", 34)
    ImageDraw.Draw(ink).text((12, 6), sign, font=face, fill=255, stroke_width=thick)
    return tight(numpy.asarray(ink))


def both(large: list, small: list, times: int) -> list:
    """Two banks as one. The small one is repeated, so that it is not drowned by the large one."""
    return [some + few * times for some, few in zip(large, small, strict=True)]


# --- Writing exercises --------------------------------------------------------------------------------


class Shop:
    """Invents numbers and writes them the way a busy shopkeeper does."""

    def __init__(self, western: list, urdu: list, letters: list, seed: int) -> None:
        """The digits of both scripts, some letters, and a seed: the same seed gives the same numbers."""
        self.western, self.urdu, self.letters, self.dice = western, urdu, letters, random.Random(seed)

    def number(self) -> str:
        """A number as it stands on receipts: one to five digits, and often a round one."""
        dice = self.dice
        length = dice.choice([1, 1, 2, 2, 3, 3, 3, 4, 4, 5])
        text = str(dice.randrange(10 ** (length - 1), 10**length))
        if length > 1 and dice.random() < 0.45:
            text = text[:-1] + dice.choice("005")
        if length > 2 and dice.random() < 0.2:
            text = text[:-2] + "00"
        return text

    def put(self, paper: numpy.ndarray, ink: numpy.ndarray, x: float, middle: float, high: float, wide: float) -> float:
        """Put one digit on the paper, at this place and size. Gives back where the next one can start."""
        size = (max(1, round(wide)), max(1, round(high)))
        glyph = numpy.asarray(Image.fromarray(ink).resize(size, Image.Resampling.BILINEAR))
        left, top = round(x), round(middle - high / 2)
        y0, y1 = max(0, top), min(HIGH, top + size[1])
        x0, x1 = max(0, left), min(WIDE, left + size[0])
        if y1 > y0 and x1 > x0:
            part = paper[y0:y1, x0:x1]
            numpy.maximum(part, glyph[y0 - top : y1 - top, x0 - left : x1 - left], out=part)
        return x + size[0]

    def comma(self) -> numpy.ndarray:
        """A zero as many people write it: a small hook or a dot."""
        dice, ink = self.dice, Image.new("L", (24, 24))
        draw = ImageDraw.Draw(ink)
        if dice.random() < 0.25:
            draw.ellipse((7, 7, 17, 17), fill=255)
        else:
            box = (dice.randint(-8, 6), dice.randint(0, 5), dice.randint(14, 21), dice.randint(17, 23))
            start, end = dice.randint(230, 330), dice.randint(50, 170)  # from a small hook to an open "U"
            draw.arc(box, start, end, fill=255, width=dice.choice([3, 4]))
        return tight(numpy.asarray(ink))

    def damage(self, paper: numpy.ndarray, end: float) -> None:
        """Scraps of table lines, and strokes that belong to the rows above and below."""
        dice = self.dice
        picture = Image.fromarray(paper)
        draw = ImageDraw.Draw(picture)
        if dice.random() < 0.25:  # a table line was taken out, and a bit of the digits with it
            y, slope = dice.randint(2, HIGH - 2), dice.uniform(-2, 2)
            draw.line((0, y, end, y + slope), fill=0, width=1)
        for _ in range(dice.choice([0, 0, 1, 3])):
            x, y = dice.randrange(WIDE), dice.choice([dice.randint(0, 5), dice.randint(HIGH - 6, HIGH)])
            to = (x + dice.randint(2, 30), y + dice.randint(-1, 1))
            draw.line((x, y, *to), fill=dice.randint(60, 220), width=1)
        for x in (dice.uniform(0, 6), end + dice.uniform(1, 14)):  # the frame of the table, left and right
            if dice.random() < 0.2:
                to = (x + dice.uniform(-2, 2), dice.randint(8, HIGH))
                draw.line((x, 0, *to), fill=dice.randint(120, 255), width=dice.choice([1, 1, 2]))
        for y in (dice.uniform(1, 6), dice.uniform(HIGH - 9, HIGH - 2)):  # and above and below
            if dice.random() < 0.15:
                to = (end + dice.uniform(-10, 12), y + dice.uniform(-2, 2))
                draw.line((dice.uniform(0, 12), y, *to), fill=dice.randint(60, 200), width=1)
        paper[:] = numpy.asarray(picture)
        if dice.random() < 0.3:  # a digit of the row above or below looks in
            some = dice.choice(self.western)
            self.put(paper, dice.choice(some), dice.uniform(0, max(1, end)), dice.choice([-5, HIGH + 5]), 18, 12)

    def word(self, paper: numpy.ndarray, x: float) -> float:
        """Letters instead of digits. The right answer is: nothing to read here."""
        dice = self.dice
        high = dice.uniform(12, 24)
        for _ in range(dice.randint(2, 8)):
            ink = dice.choice(self.letters)
            wide = high * ink.shape[1] / ink.shape[0]
            x = self.put(paper, ink, x, MIDDLE + dice.uniform(-2, 2), high, wide) + dice.uniform(-2, 2)
        return x

    def digits(self, paper: numpy.ndarray, x: float, text: str, urdu: bool, high: float) -> float:
        """One number in one handwriting: uneven, sometimes touching, sometimes with tiny zeros."""
        dice, some = self.dice, self.urdu if urdu else self.western
        narrow, gap = (
            dice.uniform(0.7, 1.15),
            dice.choice([dice.uniform(-4, 0), dice.uniform(-2, 3), dice.uniform(0, 8)]),
        )
        small_zero, rise = dice.random() < (0.85 if urdu else 0.5), dice.uniform(-3, 3)
        same_hand = [dice.choice(box) for box in some]
        for place, sign in enumerate(text):
            digit = int(sign)
            ink = same_hand[digit] if dice.random() < 0.5 else dice.choice(some[digit])
            tall = high * dice.uniform(0.82, 1.12)
            middle = MIDDLE + dice.uniform(-1.5, 1.5) + rise * place / len(text)
            if digit == 0 and small_zero:
                ink = ink if urdu or dice.random() < 0.3 else self.comma()
                tall = high * dice.choice([dice.uniform(0.25, 0.55), dice.uniform(0.45, 0.95)])
                middle += dice.uniform(-0.45, 0.2) * high * (0.3 if urdu else 1)
            wide = max(2, tall * ink.shape[1] / ink.shape[0] * narrow)
            x = self.put(paper, ink, x, middle, tall, min(wide, high * 1.1)) + max(-3, gap + dice.uniform(-1, 1.5))
        return x

    def slash(self, paper: numpy.ndarray, x: float, high: float) -> tuple[numpy.ndarray, float]:
        """The "/-" behind an amount. It is not a digit, and the network must learn to pass over it."""
        dice, picture = self.dice, Image.fromarray(paper)
        draw, x = ImageDraw.Draw(picture), x + dice.uniform(-1, 4)
        lean, thick = dice.uniform(2, 8), dice.choice([1, 2, 2])
        top, bottom = MIDDLE - high * dice.uniform(0.5, 0.9), MIDDLE + high * dice.uniform(0.4, 0.9)
        draw.line((x + lean, top, x, bottom), fill=255, width=thick)
        if dice.random() < 0.8:
            y = MIDDLE + dice.uniform(-3, 4)
            to = (x + lean + dice.uniform(5, 18), y + dice.uniform(-3, 2))
            draw.line((x + lean, y, *to), fill=255, width=thick)
        return numpy.array(picture), x + lean + 10

    def write(self) -> tuple[numpy.ndarray, list[int]]:
        """One exercise: the picture, and the right answer (1 to 10 western, 11 to 20 Urdu, empty for no number)."""
        dice, paper = self.dice, numpy.zeros((HIGH, WIDE), "uint8")
        kind, x = dice.random(), dice.uniform(2, 12)
        if kind < 0.08:
            self.damage(paper, self.word(paper, x))
            return paper, []
        if kind < 0.11:  # an empty cell
            self.damage(paper, 80)
            return paper, []
        urdu, text, high = kind < 0.45, self.number(), dice.uniform(15, 24)
        x = self.digits(paper, x, text, urdu, high)
        if not urdu and dice.random() < 0.35:
            paper, x = self.slash(paper, x, high)
        self.damage(paper, min(x, WIDE))
        return paper, [int(sign) + 1 + 10 * urdu for sign in text]


def exercises(shop: Shop, count: int) -> tuple[torch.Tensor, list[list[int]]]:
    """Many exercises at once, in the form that the network takes."""
    pictures, answers = zip(*(shop.write() for _ in range(count)), strict=True)
    return torch.from_numpy(numpy.stack(pictures))[:, None], list(answers)


def spoiled(x: torch.Tensor) -> torch.Tensor:
    """Leaned and stretched, thin or thick, and unsharp as in a poor photo."""
    n = len(x)
    lean, wide, tall = (torch.rand(n) - 0.4) * 0.16, 0.9 + torch.rand(n) * 0.25, 0.88 + torch.rand(n) * 0.3
    first = torch.stack([wide, lean, (wide - 1) + (torch.rand(n) - 0.5) * 0.04], 1)
    second = torch.stack([torch.zeros(n), tall, (torch.rand(n) - 0.5) * 0.12], 1)
    grid = functional.affine_grid(torch.stack([first, second], 1), list(x.shape), align_corners=False)
    x = functional.grid_sample(x, grid, align_corners=False)
    for change, some in enumerate(torch.randperm(n).chunk(6)):  # the last part stays as it is
        if change == 0:  # a thick pen
            x[some] = functional.max_pool2d(x[some], (2, 2), 1, 1)[:, :, :HIGH, :WIDE]
        elif change in (1, 4):  # a thin pen, as on most real receipts
            x[some] = 0.5 * x[some] - 0.5 * functional.max_pool2d(-x[some], 3, 1, 1)
        elif change in (2, 3):  # a small, unsharp photo
            part = random.choice([0.35, 0.5, 0.65])
            small = functional.interpolate(x[some], scale_factor=part, mode="area")
            x[some] = functional.interpolate(small, size=(HIGH, WIDE), mode="bilinear")
    x = x * (0.75 + torch.rand(n, 1, 1, 1) * 0.75)
    # The page makes ink fully black, and paper fully white. That gives real strokes hard edges.
    hard = 1 + 4 * torch.rand(n, 1, 1, 1) * (torch.rand(n, 1, 1, 1) < 0.6)
    return ((x - 0.4) * hard + 0.4).clamp(0, 1)


# --- The network --------------------------------------------------------------------------------------


def make_network() -> torch.nn.Sequential:
    """Four layers that look for strokes and shapes, then two that name the digit at each of 36 steps."""
    layers, before = [], 1
    for channels, pool in ((16, (2, 2)), (32, (2, 2)), (64, (2, 1)), (96, (2, 1))):
        layers += [torch.nn.Conv2d(before, channels, 3, padding=1), torch.nn.BatchNorm2d(channels), torch.nn.ReLU()]
        layers += [torch.nn.MaxPool2d(pool)]
        before = channels
    # What is left is two points high. The last two layers look at it whole, and at the neighbours left and right.
    layers += [torch.nn.Conv2d(before, 128, (2, 5), padding=(0, 2)), torch.nn.BatchNorm2d(128), torch.nn.ReLU()]
    layers += [torch.nn.Conv2d(128, 21, (1, 3), padding=(0, 1))]  # 21: nothing, ten western, ten Urdu
    return torch.nn.Sequential(*layers)


def said(network: torch.nn.Module, x: torch.Tensor) -> list[list[int]]:
    """What the network reads. The same sign twice in a row counts once, and 0 means "nothing new"."""
    with torch.no_grad():
        best = torch.cat([network(some).squeeze(2).argmax(1) for some in x.split(500)])
    return [[sign for n, sign in enumerate(row) if sign and (n == 0 or sign != row[n - 1])] for row in best.tolist()]


def correct(answers: list, truth: list) -> float:
    """The share of numbers with every digit right. 5,200 read as 5,280 is wrong."""
    return sum(a == b for a, b in zip(answers, truth, strict=True)) / len(truth)


def train(network: torch.nn.Sequential, shop: Shop, count: int, test: tuple) -> None:
    """New exercises in every round: read, compare with the answer, change each weight a little."""
    start, test_x, test_y = time.monotonic(), *test
    teacher = torch.optim.AdamW(network.parameters(), 0.004, weight_decay=0.01)
    pace = torch.optim.lr_scheduler.OneCycleLR(teacher, 0.004, total_steps=ROUNDS * (count // AT_ONCE + 1))
    for round_ in range(1, ROUNDS + 1):
        x, y = exercises(shop, count)
        network.train()
        total = 0.0
        for some in torch.randperm(count).split(AT_ONCE):
            guess = network(spoiled(x[some].float() / 255)).squeeze(2).permute(2, 0, 1).log_softmax(2)
            answers = [y[n] for n in some]
            signs = torch.tensor([sign for answer in answers for sign in answer])
            lengths = torch.tensor([len(answer) for answer in answers])
            steps = torch.full((len(some),), guess.shape[0])
            wrong = functional.ctc_loss(guess, signs, steps, lengths, zero_infinity=True)
            teacher.zero_grad()
            wrong.backward()
            torch.nn.utils.clip_grad_norm_(network.parameters(), 5)
            teacher.step()
            pace.step()
            total += wrong.item() * len(some)
        network.eval()
        good, seconds = correct(said(network, test_x[:1500]), test_y[:1500]), time.monotonic() - start
        print(f"round {round_}: loss {total / count:.3f}, {good:.1%} whole numbers right, {seconds:.0f} s", flush=True)


# --- Writing it down for the page ---------------------------------------------------------------------


def without_norm(network: torch.nn.Sequential) -> list[torch.nn.Conv2d]:
    """Folds each BatchNorm into the layer before it, so that the page needs only one kind of layer."""
    folded, layers = [], [*network, None]
    for layer, after in zip(layers, layers[1:], strict=False):
        if not isinstance(layer, torch.nn.Conv2d):
            continue
        if isinstance(after, torch.nn.BatchNorm2d):
            size = after.weight / (after.running_var + after.eps).sqrt()
            layer.weight.copy_(layer.weight * size[:, None, None, None])
            layer.bias.copy_((layer.bias - after.running_mean) * size + after.bias)
            # From now on the BatchNorm changes nothing, so that the network here can still be tested.
            after.weight.fill_(1)
            after.bias.fill_(0)
            after.running_mean.fill_(0)
            after.running_var.fill_(1 - after.eps)
        folded.append(layer)
    return folded


def small(layer: torch.nn.Conv2d) -> dict:
    """One layer for the page: one byte for each weight instead of four, and exact numbers for the few biases."""
    scale = float(layer.weight.abs().max()) / 127
    steps = (layer.weight / scale).round()
    layer.weight.copy_(steps * scale)  # so that the test below measures what the page really gets
    layer.bias.copy_(torch.tensor([round(value, 4) for value in layer.bias.tolist()]))
    return {
        "shape": list(layer.weight.shape),
        "scale": scale,
        "bytes": base64.b64encode(steps.to(torch.int8).numpy().tobytes()).decode(),
        "bias": [round(value, 4) for value in layer.bias.tolist()],
    }


def main() -> None:
    """Collect the digits, train, make the network small, test it on digits it never saw, and write the file."""
    torch.manual_seed(1)
    random.seed(1)
    torch.set_num_threads(6)
    folder, count = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 60_000
    uhat = numpy.load(folder / "uhat.npz", allow_pickle=False)  # a pickle could run code

    fonts = [[typed(str(digit), font, thick) for font in FONTS for thick in (0, 1)] for digit in range(10)]
    western = both(bank(*mnist(folder, "train")), fonts, 60)
    urdu_few = bank(uhat["x_digits_train"], uhat["y_digits_train"])
    urdu = both(bank(*hoda_raw(folder / "hoda-train.cdb")), urdu_few, 6)
    letters = [ink for ink in map(tight, uhat["x_chars_train"][::5]) if ink is not None]
    letters += [typed(sign, font) for font in FONTS for sign in WORDS for _ in range(25)]
    shop = Shop(western, urdu, letters, 1)

    # The exam uses only the test files: other people, whose digits the network never saw.
    test_few = bank(uhat["x_digits_test"], uhat["y_digits_test"])
    test_urdu = both(bank(*hoda_raw(folder / "hoda-test.cdb")), test_few, 6)
    test_letters = [ink for ink in map(tight, uhat["x_chars_test"]) if ink is not None]
    test_x, test_y = exercises(Shop(bank(*mnist(folder, "t10k")), test_urdu, test_letters, 99), 4000)
    test_x = test_x.float() / 255

    network = make_network()
    train(network, shop, count, (test_x, test_y))
    with torch.no_grad():
        layers = [small(layer) for layer in without_norm(network)]

    answers = said(network, test_x)
    kinds = {
        "western": [n for n, y in enumerate(test_y) if y and y[0] < 11],
        "Urdu": [n for n, y in enumerate(test_y) if y and y[0] > 10],
        "no number": [n for n, y in enumerate(test_y) if not y],
    }
    for name, picked in kinds.items():
        good = correct([answers[n] for n in picked], [test_y[n] for n in picked])
        print(f"{good:.1%} of {len(picked)} whole test numbers right: {name}")
    text = "// Made by evals/train_numbers.py. Do not edit.\nglobalThis.NumberWeights = " + json.dumps(layers) + ";\n"
    Path("site/numbers-network.js").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
