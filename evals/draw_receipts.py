"""Draws ten kinds of difficult receipt photos, with known answers, to test the public page.

    uv run --with numpy python -m evals.draw_receipts <digits folder> <new folder> <first number> <count of each kind>

Used by:        you, before evals/page.mjs. The two training scripts take their loaders (mnist, hoda) from here.
Input:          only the *test* files of MNIST, Hoda and UHaT. The networks learned from the other files.
Comes out:      photos, and answers.json with what really stands on each one.
Start reading:  receipt() makes one photo in two steps: write it on paper, then photograph it badly.
The idea:       a driving test on a practice ground. Rain, night and bad roads are made on purpose, and because we
                built the road, we know exactly what the right answer is.
"""

import gzip
import json
import math
import random
import sys
from pathlib import Path

import numpy
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ITEMS = {
    "Milk": 280,
    "Sugar 1kg": 150,
    "Atta 5kg": 620,
    "Biskut": 95,
    "Chai patti": 350,
    "Soap": 80,
    "Cheeni 5kg": 735,
    "Tel 1L": 520,
    "Namak": 60,
    "Daal masoor": 290,
    "Rice 1kg": 340,
    "Surf": 430,
}
NEAT = ["segoepr.ttf", "segoesc.ttf", "comic.ttf"]
# kind: fonts, how much each word jumps, how much the paper bends the strokes
KINDS = {
    "faded_print": (["consola.ttf"], 0, 0),
    "neat_hand": (NEAT, 3, 0),
    "messy_hand": (["segoesc.ttf", "Inkfree.ttf", "BRADHITC.TTF"], 7, 3),
    "doctor": (["MISTRAL.TTF", "FRSCRIPT.TTF", "JUICE___.TTF"], 6, 5),
    "real_digits": (["segoepr.ttf", "Inkfree.ttf"], 3, 0),
    "bad_photo": (NEAT, 3, 0),
    "sideways": (NEAT, 3, 0),
    "not_a_receipt": (["segoepr.ttf"], 0, 0),
    "table": ([], 0, 0),
    "urdu_table": ([], 0, 0),
}
PAPER = (244, 240, 228)


def centred(picture: numpy.ndarray) -> numpy.ndarray:
    """As MNIST does it: 20 points for the longest side, and the middle of the ink in the middle."""
    ink = Image.fromarray(picture)
    ink = ink.crop(ink.getbbox())
    size = 20 / max(ink.size)
    ink = ink.resize([max(1, round(side * size)) for side in ink.size], Image.Resampling.BOX if size < 1 else 2)
    weight = numpy.asarray(ink, "float32") + 1e-6
    middle_y, middle_x = (numpy.indices(weight.shape) * weight).sum((1, 2)) / weight.sum()
    out = Image.new("L", (28, 28))
    out.paste(ink, (round(13.5 - middle_x), round(13.5 - middle_y)))
    return numpy.asarray(out)


def mnist(folder: Path, name: str) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Western digits by American pupils and office workers. name is "train" or "t10k" (the test file)."""
    pictures = gzip.decompress((folder / f"{name}-images-idx3-ubyte.gz").read_bytes())[16:]
    labels = gzip.decompress((folder / f"{name}-labels-idx1-ubyte.gz").read_bytes())[8:]
    return numpy.frombuffer(pictures, "uint8").reshape(-1, 28, 28), numpy.frombuffer(labels, "uint8").astype("int64")


def hoda_raw(path: Path) -> tuple[list[numpy.ndarray], list[int]]:
    """Persian digits. Each row of a picture is stored as "so many white points, so many black, so many white"."""
    data, at = path.read_bytes(), 1024
    pictures, labels = [], []
    while at < len(data):
        label, width, height = data[at + 1], data[at + 2], data[at + 3]
        at += 6
        picture = numpy.zeros((height, width), "uint8")
        for row in picture:
            x, black = 0, False
            while x < width:
                row[x : x + data[at]] = 255 * black
                x, black, at = x + data[at], not black, at + 1
        pictures.append(picture)
        labels.append(label)
    return pictures, labels


def hoda(path: Path) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Persian digits, centred like MNIST, so that one network can learn both."""
    pictures, labels = hoda_raw(path)
    return numpy.stack([centred(x) for x in pictures]), numpy.array(labels, "int64")


def real_digits(folder: Path) -> dict[str, dict[str, list[bytes]]]:
    """Digits by real people, for each script, and Urdu letters. None of them was used for training."""
    uhat = numpy.load(folder / "uhat.npz", allow_pickle=False)
    out = {}
    for script, (pictures, labels) in {
        "western": mnist(folder, "t10k"),
        "urdu": hoda(folder / "hoda-test.cdb"),
        "uhat": ([centred(x) for x in uhat["x_digits_test"]], uhat["y_digits_test"]),
    }.items():
        out[script] = {str(digit): [] for digit in range(10)}
        for picture, label in zip(pictures, labels, strict=True):
            out[script][str(label)].append(picture.tobytes())
    out["letters"] = [centred(x).tobytes() for x in uhat["x_chars_test"]]
    return out


def bent(photo: Image.Image, dice: random.Random, power: float) -> Image.Image:
    """Bends the strokes, as a hurried hand does."""
    width, height = photo.size
    a, b, c, d = (dice.uniform(0, 6.3) for _ in range(4))

    def at(x: int, y: int) -> tuple[float, float]:
        return (
            x + power * math.sin(y / 37 + a) + power * 0.7 * math.sin(x / 53 + b),
            y + power * math.sin(x / 41 + c) + power * 0.6 * math.sin(y / 29 + d),
        )

    mesh = []
    for x in range(0, width, 45):
        for y in range(0, height, 45):
            right, low = min(width, x + 45), min(height, y + 45)
            mesh.append(((x, y, right, low), (*at(x, y), *at(x, low), *at(right, low), *at(right, y))))
    return photo.transform(photo.size, Image.Transform.MESH, mesh, Image.Resampling.BICUBIC, fillcolor=PAPER)


def not_a_receipt(dice: random.Random, number: int) -> Image.Image:
    """Coloured spots, or a note to oneself. The right answer is: nothing to check here."""
    photo = Image.new("RGB", (900, 700), tuple(dice.randrange(90, 240) for _ in range(3)))
    draw = ImageDraw.Draw(photo)
    for _ in range(dice.choice([0, 25, 60])):
        x, y = dice.randrange(900), dice.randrange(700)
        colour = tuple(dice.randrange(256) for _ in range(3))
        draw.ellipse((x, y, x + dice.randrange(20, 200), y + dice.randrange(20, 200)), fill=colour)
    if number % 3 == 0:
        font = ImageFont.truetype("C:/Windows/Fonts/segoepr.ttf", 44)
        for n, text in enumerate(["Call Ali at 5", "Meeting 14 March", "Buy milk and eggs", "Room 204"]):
            draw.text((60, 80 + n * 70), text, font=font, fill=(30, 30, 30))
    return photo


def content(dice: random.Random) -> dict:
    """What stands on one bill: three to five goods, and in half of the bills one wrong total."""
    rows = []
    for name, price in dice.sample(list(ITEMS.items()), dice.randint(3, 5)):
        quantity = dice.choice([1, 2, 3, 4, 5, 6, 10, 12])
        rows.append([name, quantity, price, quantity * price])
    wrong = dice.randrange(len(rows)) if dice.random() < 0.5 else None
    if wrong is not None:
        rows[wrong][3] += dice.choice([50, 100, 200])
    return {"rows": rows, "total": sum(row[3] for row in rows), "wrong": wrong}


def paste_digits(
    photo: Image.Image, word: str, x: float, y: int, ink: tuple, digits: dict, dice: random.Random
) -> float:
    """A number out of digits by real people, glued side by side. Gives back where the next word starts."""
    for sign in word:
        digit = Image.frombytes("L", (28, 28), dice.choice(digits[sign])).resize((62, 62))
        left, _, right, _ = digit.point(lambda v: 255 * (v > 60)).getbbox()
        digit = digit.crop((left, 0, right, 62))
        photo.paste(Image.new("RGB", digit.size, ink), (int(x), y - 4 + dice.randint(-3, 3)), digit)
        x += digit.width + dice.randint(1, 6)
    return x + 16


def written(kind: str, number: int, bill: dict, digits: dict, dice: random.Random) -> Image.Image:
    """A receipt without a table, written on blank paper in one of the difficult ways."""
    fonts, jump, power = KINDS[kind]
    font = ImageFont.truetype(f"C:/Windows/Fonts/{fonts[number % len(fonts)]}", 60 if kind == "doctor" else 44)
    style = dice.choice(["{}   {} x {} = {}", "{}   {}   {}   {}"])
    texts = ["Al Noor Store", "", *(style.format(*row) for row in bill["rows"]), "", f"Total   {bill['total']}"]
    photo = Image.new("RGB", (980, 150 + len(texts) * 84), PAPER)
    draw = ImageDraw.Draw(photo)
    ink = (165, 160, 158) if kind == "faded_print" else dice.choice([(30, 40, 110), (35, 35, 45)])
    for n, text in enumerate(texts):
        x, y = 50 + dice.randint(-jump, jump) * 2, 60 + n * 84
        for word in text.split(" "):
            if kind == "real_digits" and word.isdigit():
                x = paste_digits(photo, word, x, y, ink, digits, dice)
            elif kind == "messy_hand":
                for sign in word:
                    draw.text((x, y + dice.randint(-jump, jump)), sign, font=font, fill=ink)
                    x += draw.textlength(sign, font=font) * dice.uniform(0.86, 1.08)
                x += 18
            else:
                draw.text((x, y + dice.randint(-jump, jump)), word, font=font, fill=ink)
                x += draw.textlength(word + " ", font=font)
    if power:
        photo = bent(photo, dice, power)
    if kind == "doctor":  # crossed out here and there
        for _ in range(2):
            ends = [(dice.randrange(photo.width), dice.randrange(photo.height)) for _ in range(2)]
            ImageDraw.Draw(photo).line(ends, fill=ink, width=2)
    return photo


def handwritten_number(
    paper: Image.Image, text: str, x: float, y: int, ink: tuple, some: dict, dice: random.Random
) -> None:
    """Digits by real people. Some shopkeepers write a zero as a small comma, and "/-" behind the amount."""
    comma = some["comma"]
    for sign in text:
        if sign == "0" and comma and some["script"] == "western":
            ImageDraw.Draw(paper).arc((x - 6, y + 12, x + 9, y + 34), 270, 70, fill=ink, width=4)
            x += 17
            continue
        digit = Image.frombytes("L", (28, 28), dice.choice(some[sign])).resize((56, 56))
        if some["script"] == "urdu" and sign == "0":
            digit = digit.resize((22, 22))
        left, top, right, low = digit.point(lambda v: 255 * (v > 60)).getbbox()
        digit = digit.crop((left, top, right, low))
        paper.paste(
            Image.new("RGB", digit.size, ink), (int(x), y + (48 - digit.height) // 2 + dice.randint(-3, 3)), digit
        )
        x += digit.width + dice.randint(-1, 6)
    if some["dash"]:
        ImageDraw.Draw(paper).line((x + 14, y - 6, x + 3, y + 48), fill=ink, width=4)
        ImageDraw.Draw(paper).line((x + 20, y + 24, x + 48, y + 20), fill=ink, width=4)


def table(kind: str, bill: dict, digits: dict, dice: random.Random) -> Image.Image:
    """A printed form: amount, price, quantity, name. So from right to left, as in many shops in Pakistan."""
    script = "urdu" if kind == "urdu_table" else "western"
    numbers = dice.choice(["urdu", "uhat"]) if script == "urdu" else "western"
    some = {**digits[numbers], "script": script, "comma": dice.random() < 0.5, "dash": False}
    colour = dice.choice([(70, 80, 75), (200, 90, 95)])
    ink = dice.choice([(35, 45, 120), (30, 30, 40)])
    height, lines = dice.choice([76, 84]), len(bill["rows"]) + dice.randint(1, 4)
    paper = Image.new("RGB", (1000, 260 + (lines + 1) * height), dice.choice([(244, 240, 228), (200, 232, 214)]))
    draw = ImageDraw.Draw(paper)
    edges = [30, 300, 500, 620, 970]
    for x in edges:
        draw.line((x, 130, x, 130 + lines * height), fill=colour, width=3)
    for n in range(lines + 1):
        draw.line((30, 130 + n * height, 970, 130 + n * height), fill=colour, width=3)
    dash = script == "western" and dice.random() < 0.5
    used = sorted(dice.sample(range(lines), len(bill["rows"])))
    for place, (_, quantity, price, amount) in zip(used, bill["rows"], strict=True):
        y = 130 + place * height + (height - 50) // 2
        handwritten_number(paper, str(amount), 50 + dice.randint(0, 20), y, ink, {**some, "dash": dash}, dice)
        handwritten_number(paper, str(price), 330 + dice.randint(0, 20), y, ink, some, dice)
        handwritten_number(paper, str(quantity), 530 + dice.randint(0, 20), y, ink, some, dice)
        x = 930
        for _ in range(dice.randint(3, 6)):
            letter = Image.frombytes("L", (28, 28), dice.choice(digits["letters"])).resize((46, 46))
            x -= 42
            paper.paste(Image.new("RGB", letter.size, ink), (x, y), letter)
    handwritten_number(paper, str(bill["total"]), 60, 150 + lines * height, ink, {**some, "dash": dash}, dice)
    return paper


def photographed(kind: str, paper: Image.Image, dice: random.Random) -> Image.Image:
    """From paper to photo: a shadow, a slight turn, a little blur, and for bad_photo very little light."""
    shadow = Image.linear_gradient("L").resize(paper.size).point(lambda v: 175 + v * 80 // 255)
    photo = ImageChops.multiply(paper, Image.merge("RGB", [shadow] * 3))
    photo = photo.rotate(dice.uniform(-2.5, 2.5), Image.Resampling.BICUBIC, expand=True, fillcolor=(120, 96, 74))
    photo = photo.filter(ImageFilter.GaussianBlur(2.6 if kind == "bad_photo" else 0.8))
    if kind == "bad_photo":
        photo = photo.point(lambda v: v * 0.45)
    return photo.rotate(90, expand=True) if kind == "sideways" else photo


def receipt(kind: str, number: int, digits: dict[str, list[bytes]]) -> tuple[Image.Image, dict]:
    """One photo and its answer. The same kind and number always give the same photo."""
    dice = random.Random(f"{kind}{number}")
    if kind == "not_a_receipt":
        return not_a_receipt(dice, number), {"kind": kind, "rows": [], "total": None, "wrong": None}
    bill = content(dice)
    if kind in ("table", "urdu_table"):
        return photographed(kind, table(kind, bill, digits, dice), dice), {"kind": kind, **bill}
    return photographed(kind, written(kind, number, bill, digits["western"], dice), dice), {"kind": kind, **bill}


def main() -> None:
    """Draw them all, and write the answers beside them."""
    digits, folder = real_digits(Path(sys.argv[1])), Path(sys.argv[2])
    first, count = int(sys.argv[3]), int(sys.argv[4])
    folder.mkdir(parents=True)
    answers = {}
    for kind in KINDS:
        for number in range(first, first + count):
            photo, answers[f"{kind}-{number}"] = receipt(kind, number, digits)
            photo.save(folder / f"{kind}-{number}.jpg", quality=45 if kind == "bad_photo" else 80)
    (folder / "answers.json").write_text(json.dumps(answers), encoding="utf-8")
    print(len(answers), "photos in", folder)


if __name__ == "__main__":
    main()
