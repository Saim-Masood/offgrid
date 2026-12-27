import csv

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
raise NotImplementedError("stage 10: Pillow code that reads stdin and writes a clean JPEG to stdout")
"""
PHOTOS = (".jpg", ".jpeg", ".png")


def read_text(path, model):
    """The words on a bill. Suppliers' files are only ever opened inside the sandbox.

    1. .txt is done already.
    2. For the rest, look in config.WORK / "read" for text kept from last time. Name the file after the
       SHA-256 of the data, so a changed photo is read again and an unchanged one never is.
    3. .pdf: sandbox.run(READ_PDF, data). Photo: model.read_photo(sandbox.run(CLEAN_PHOTO, data)).
    4. Keep the text, then return it.
    """
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8")
    raise NotImplementedError("stage 10")


def read_received(path):
    """What the shop counted: a CSV with the name as written on the bill, and the quantity."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {plain(row["name"]): money(row["quantity"]) for row in csv.DictReader(f)}


def open_bill(path, model):
    received = read_received(path.with_suffix(".received.csv"))
    return Bill(path.stem, read_text(path, model), received, path.suffix.lower() in PHOTOS)


def load(folder, model):
    kinds = (".txt", ".pdf", *PHOTOS)
    return [open_bill(path, model) for path in sorted(folder.iterdir()) if path.suffix.lower() in kinds]
