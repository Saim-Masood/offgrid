"""Draws eight kinds of difficult receipt photos, with known answers, to test the public page.

uv run python -m evals.draw_receipts <MNIST folder> <new folder> <first number> <how many of each kind>
The digits come from the MNIST *test* files only. The network in site/ learned from the training files.
"""

import gzip
import json
import math
import random
import sys
from pathlib import Path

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
}
PAPER = (244, 240, 228)


def real_digits(folder: Path) -> dict[str, list[bytes]]:
    pictures = gzip.decompress((folder / "t10k-images-idx3-ubyte.gz").read_bytes())[16:]
    labels = gzip.decompress((folder / "t10k-labels-idx1-ubyte.gz").read_bytes())[8:]
    out = {str(digit): [] for digit in range(10)}
    for n, label in enumerate(labels):
        out[str(label)].append(pictures[n * 784 : n * 784 + 784])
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
    for sign in word:
        digit = Image.frombytes("L", (28, 28), dice.choice(digits[sign])).resize((62, 62))
        left, _, right, _ = digit.point(lambda v: 255 * (v > 60)).getbbox()
        digit = digit.crop((left, 0, right, 62))
        photo.paste(Image.new("RGB", digit.size, ink), (int(x), y - 4 + dice.randint(-3, 3)), digit)
        x += digit.width + dice.randint(1, 6)
    return x + 16


def written(kind: str, number: int, bill: dict, digits: dict, dice: random.Random) -> Image.Image:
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


def photographed(kind: str, paper: Image.Image, dice: random.Random) -> Image.Image:
    shadow = Image.linear_gradient("L").resize(paper.size).point(lambda v: 175 + v * 80 // 255)
    photo = ImageChops.multiply(paper, Image.merge("RGB", [shadow] * 3))
    photo = photo.rotate(dice.uniform(-2.5, 2.5), Image.Resampling.BICUBIC, expand=True, fillcolor=(120, 96, 74))
    photo = photo.filter(ImageFilter.GaussianBlur(2.6 if kind == "bad_photo" else 0.8))
    if kind == "bad_photo":
        photo = photo.point(lambda v: v * 0.45)
    return photo.rotate(90, expand=True) if kind == "sideways" else photo


def receipt(kind: str, number: int, digits: dict[str, list[bytes]]) -> tuple[Image.Image, dict]:
    dice = random.Random(f"{kind}{number}")
    if kind == "not_a_receipt":
        return not_a_receipt(dice, number), {"kind": kind, "rows": [], "total": None, "wrong": None}
    bill = content(dice)
    return photographed(kind, written(kind, number, bill, digits, dice), dice), {"kind": kind, **bill}


def main() -> None:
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
