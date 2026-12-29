"""Turns a supplier's file (.txt, .pdf or photo) into plain text.

Used by:        cli.py for a whole folder, server.py for the page (put saves an uploaded file).
Start reading:  load() goes through a folder, open_bill() takes one file, read_text() does the reading.
The idea:       a stranger's letter is opened outside the house. PDFs and photos are only opened in the sandbox,
                because a file can be built to attack the program that opens it.
"""

import csv
import hashlib
import re
from pathlib import PurePosixPath

from . import config, sandbox
from .case import Bill, money, plain

READ_PDF = """
import io, sys
from pypdf import PdfReader
pages = PdfReader(io.BytesIO(sys.stdin.buffer.read())).pages
sys.stdout.reconfigure(encoding="utf-8")
print("\\n".join(page.extract_text(extraction_mode="layout") for page in pages))
"""
# Turns the photo the right way up, shrinks it, and drops hidden data such as the shop's location.
CLEAN_PHOTO = """
import io, sys
from PIL import Image, ImageFilter, ImageOps
photo = Image.open(io.BytesIO(sys.stdin.buffer.read()))
photo.draft("RGB", (1400, 1400))  # decode it small: 108 megapixels do not fit in the sandbox
photo = ImageOps.exif_transpose(photo).convert("RGB")
photo.thumbnail((1000, 1400))
grow = min(1000 / photo.width, 1400 / photo.height)
if grow > 1.2:  # a small photo, for example from WhatsApp: larger letters with clearer edges, nothing invented
    photo = photo.resize((round(photo.width * grow), round(photo.height * grow)), Image.Resampling.LANCZOS)
    photo = photo.filter(ImageFilter.UnsharpMask(radius=grow, percent=100, threshold=2))
clean = Image.new("RGB", photo.size)
clean.paste(photo)
clean.save(sys.stdout.buffer, "JPEG")
"""
PHOTOS = (".jpg", ".jpeg", ".png")


def kept_text(data):
    """Where the words of this file are kept. The name is a fingerprint of the file's content."""
    return config.WORK / "read" / f"{hashlib.sha256(data).hexdigest()}.txt"


def is_read(path):
    """True if the words are known already, so opening it needs no sandbox and no model."""
    return path.suffix.lower() == ".txt" or kept_text(path.read_bytes()).exists()


def read_text(path, model):
    """The words on a bill. Suppliers' files are only ever opened inside the sandbox.

    1. .txt is done already.
    2. For the rest, look in config.WORK / "read" for text kept from last time. Name the file after the
       SHA-256 of the data, so a changed photo is read again and an unchanged one never is.
    3. .pdf: sandbox.run(READ_PDF, data). Photo: model.read_photo(sandbox.run(CLEAN_PHOTO, data)).
    4. Keep the text, then return it.
    """
    if path.suffix.lower() == ".txt":
        # Strange letters become �, which a person can see. One odd file must not stop all the others.
        return path.read_text(encoding="utf-8", errors="replace")
    data = path.read_bytes()
    kept = kept_text(data)
    if kept.exists():
        return kept.read_text(encoding="utf-8")
    if path.suffix.lower() == ".pdf":
        text = sandbox.run(READ_PDF, data).decode()
    else:
        text = in_rows(model.read_photo(sandbox.run(CLEAN_PHOTO, data)))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(text, encoding="utf-8", newline="\n")
    # Not `text`: reading turns \r into \n. Other words give another run id, and a finished check would be lost.
    return kept.read_text(encoding="utf-8")


# Total, price, name and quantity, each on a line of its own. The price can be missing, or stand before the name.
STACKED = re.compile(r"^([\d,]+)(?:/-)?\n(?:([\d,]+)(?:/-)?[ \n])?(\D.*)\n(\d+)$", re.M)


def in_rows(text):
    """Put what the model copied from a photo in one order: name | quantity | price | total.

    Many forms run from right to left. Then the total comes first, in the same row or on a row of its own.
    A number only moves, it is never changed. And it only moves if the sums say that this is the order.
    """

    def one_row(found):
        total, price, name, quantity = found.groups()
        if price and money(price) * money(quantity) != money(total):
            name, price = f"{price} {name}", None  # "18 cm brush": the number belongs to the name
        if quantity == "1":
            price = total  # shops leave the price out, because one piece costs what the row costs
        return f"{name} | {quantity} | {price or '?'} | {total}"

    stacked = STACKED.findall(text)
    if sum(bool(p) and money(p) * money(q) == money(t) for t, p, _, q in stacked) >= 2:
        return STACKED.sub(one_row, text)

    # "Tea | ? | ? | ?" is printed on the form, but was not bought. The model filled such rows with their neighbours.
    text = re.sub(r"^.+?(\| *\? *){3}\|?\n", "", text, flags=re.M)
    lines = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in text.splitlines()]
    whole = [[money(n) for n in line[1:]] for line in lines if len(line) == 4 and all(map(is_number, line[1:]))]
    if sum(a == b * c for a, b, c in whole) <= sum(a * b == c for a, b, c in whole):
        return text
    return "\n".join(
        " | ".join([line[0], *reversed(line[1:])]) if len(line) == 4 and is_number(line[1]) else " | ".join(line)
        for line in lines
    )


def is_number(cell):
    return bool(re.fullmatch(r"\d[\d,]*(\.\d+)?", cell))


def read_received(path):
    """What the shop counted: a CSV with the name as written on the bill, and the quantity."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {plain(row["name"]): money(row["quantity"]) for row in csv.DictReader(f)}


def open_bill(path, model):
    """One file becomes one Bill, with what the shop counted if there is a .received.csv beside it."""
    received = read_received(path.with_suffix(".received.csv"))
    return Bill(path.stem, read_text(path, model), received, path.suffix.lower() in PHOTOS)


KINDS = (".txt", ".pdf", *PHOTOS)


def files(folder):
    """The bills in a folder, always in the same order."""
    return [path for path in sorted(folder.iterdir()) if path.suffix.lower() in KINDS]


def put(folder, name, data):
    """Save a file that came through the page, and return its new path. It is not opened here.

    The name was chosen by a stranger: keep letters, digits, space, - and _ only. So no other folder, no
    hidden file, and no second ending. A number is added instead of writing over a bill.
    """
    kind = PurePosixPath(name.replace("\\", "/")).suffix.lower()
    if kind not in KINDS:
        raise ValueError("Use a photo (.jpg, .png), a .pdf or a .txt file.")
    stem = re.sub(r"[^\w \-]+", " ", PurePosixPath(name.replace("\\", "/")).stem).strip()[:60]
    # Windows treats names such as CON and NUL as devices, whatever the ending.
    stem = f"bill {stem}".strip() if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d|)", stem) else stem
    taken, free, n = {path.stem.lower() for path in files(folder)}, stem, 2
    while free.lower() in taken:
        free, n = f"{stem} {n}", n + 1
    path = folder / f"{free}{kind}"
    with path.open("xb") as f:
        f.write(data)
    return path


def load(folder, model, only=None):
    """All bills in a folder, or only one. A file that cannot be opened is named, never skipped in silence."""
    bills = []
    for path in files(folder):
        if only not in (None, path.stem):
            continue
        try:
            bills.append(open_bill(path, model))
        except sandbox.SandboxError:  # one broken file must not stop the check of all the others
            print(f"{path.name}  CANNOT BE OPENED, check it yourself")
    return bills
