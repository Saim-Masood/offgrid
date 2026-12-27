import io
import subprocess

from PIL import Image

from offgrid import inbox

from .conftest import BILL, ScriptedModel


class PhotoReader(ScriptedModel):
    def __init__(self):
        super().__init__()
        self.photos = []

    def read_photo(self, jpeg):
        self.photos.append(jpeg)
        return BILL


def photo(path, size=(3000, 2000)):
    image = Image.new("RGB", size, "white")
    details = image.getexif()
    details[0x010E] = "SHOP-LOCATION"
    image.save(path, "JPEG", exif=details)


def test_text_bills_and_what_was_received(tmp_path):
    (tmp_path / "b1.txt").write_text(BILL, encoding="utf-8")
    (tmp_path / "b1.received.csv").write_text("name,quantity\nNoor  SABUN 100g,12\n", encoding="utf-8")
    (tmp_path / "notes.docx").write_bytes(b"ignored")
    bills = inbox.load(tmp_path, None)
    assert [b.id for b in bills] == ["b1"]
    assert bills[0].received == {"noor sabun 100g": 12}


def test_photos_are_shrunk_and_lose_their_hidden_details(tmp_path, no_docker):
    photo(tmp_path / "b1.jpg")
    model = PhotoReader()
    bill = inbox.load(tmp_path, model)[0]
    clean = Image.open(io.BytesIO(model.photos[0]))
    assert max(clean.size) <= 1400 and clean.width <= 1000
    assert b"SHOP-LOCATION" not in model.photos[0]
    assert bill.text == BILL and bill.from_photo


def test_a_slow_photo_is_read_only_once(tmp_path, no_docker):
    photo(tmp_path / "b1.jpg")
    model = PhotoReader()
    inbox.load(tmp_path, model)
    inbox.load(tmp_path, model)
    assert len(model.photos) == 1


def test_reads_a_pdf(tmp_path, no_docker):
    (tmp_path / "b1.pdf").write_bytes(tiny_pdf("12 pcs Noor Soap @ 80 = 960"))
    assert "Noor Soap @ 80 = 960" in inbox.load(tmp_path, None)[0].text


def test_suppliers_files_are_opened_only_in_the_sandbox(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("offgrid.sandbox.run", lambda code, stdin=b"": opened.append(stdin) or b"text")
    monkeypatch.setattr(subprocess, "run", None)
    (tmp_path / "b1.pdf").write_bytes(b"%PDF-evil")
    inbox.load(tmp_path, None)
    assert opened == [b"%PDF-evil"]


def tiny_pdf(text):
    """The smallest useful PDF: one page, one line of text."""
    stream = f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET".encode()
    parts = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf, places = b"%PDF-1.4\n", []
    for n, part in enumerate(parts, 1):
        places.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (n, part)
    table = b"".join(b"%010d 00000 n \n" % place for place in places)
    end = b"xref\n0 6\n0000000000 65535 f \n%strailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF"
    return pdf + end % (table, len(pdf))
