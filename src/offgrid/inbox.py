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
from PIL import Image, ImageOps
photo = Image.open(io.BytesIO(sys.stdin.buffer.read()))
photo.draft("RGB", (1400, 1400))  # decode it small: 108 megapixels do not fit in the sandbox
photo = ImageOps.exif_transpose(photo).convert("RGB")
photo.thumbnail((1000, 1400))
clean = Image.new("RGB", photo.size)
clean.paste(photo)
clean.save(sys.stdout.buffer, "JPEG")
"""
PHOTOS = (".jpg", ".jpeg", ".png")


def kept_text(data):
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
        text = model.read_photo(sandbox.run(CLEAN_PHOTO, data))
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(text, encoding="utf-8", newline="\n")
    # Not `text`: reading turns \r into \n. Other words give another run id, and a finished check would be lost.
    return kept.read_text(encoding="utf-8")


def read_received(path):
    """What the shop counted: a CSV with the name as written on the bill, and the quantity."""
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {plain(row["name"]): money(row["quantity"]) for row in csv.DictReader(f)}


def open_bill(path, model):
    received = read_received(path.with_suffix(".received.csv"))
    return Bill(path.stem, read_text(path, model), received, path.suffix.lower() in PHOTOS)


KINDS = (".txt", ".pdf", *PHOTOS)


def files(folder):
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
    bills = []
    for path in files(folder):
        if only not in (None, path.stem):
            continue
        try:
            bills.append(open_bill(path, model))
        except sandbox.SandboxError:  # one broken file must not stop the check of all the others
            print(f"{path.name}  CANNOT BE OPENED, check it yourself")
    return bills
