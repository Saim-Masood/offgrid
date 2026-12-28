"""Trains the small digit network of the public page and writes it to site/digits-network.js.

uv run --with torch --with numpy --with pillow python -m evals.train_digits <folder with the four MNIST files>
"""

import base64
import gzip
import json
import random
import sys
from pathlib import Path

import numpy
import torch
from PIL import Image, ImageDraw, ImageFont

FONTS = ["segoepr.ttf", "segoesc.ttf", "Inkfree.ttf", "comic.ttf", "arial.ttf"]
NOT_DIGITS = "xx××==+aecdhkmnprtuvwyAEHKMNPRTUVWX"  # not l, o, s, z: nobody can tell them from 1, 0, 5, 2


def mnist(folder: Path, name: str) -> tuple[torch.Tensor, torch.Tensor]:
    pictures = gzip.decompress((folder / f"{name}-images-idx3-ubyte.gz").read_bytes())[16:]
    labels = gzip.decompress((folder / f"{name}-labels-idx1-ubyte.gz").read_bytes())[8:]
    x = numpy.frombuffer(pictures, numpy.uint8).reshape(-1, 1, 28, 28).astype("float32") / 255
    return torch.from_numpy(x), torch.from_numpy(numpy.frombuffer(labels, numpy.uint8).astype("int64"))


def centred(ink: Image.Image) -> Image.Image:
    """As MNIST does it: 20 points for the longest side, and the middle of the ink in the middle."""
    ink = ink.crop(ink.getbbox())
    size = 20 / max(ink.size)
    ink = ink.resize([max(1, round(side * size)) for side in ink.size], Image.Resampling.BILINEAR)
    weight = numpy.asarray(ink, "float32") + 1e-6
    middle_y, middle_x = (numpy.indices(weight.shape) * weight).sum((1, 2)) / weight.sum()
    out = Image.new("L", (28, 28))
    out.paste(ink, (round(13.5 - middle_x), round(13.5 - middle_y)))
    return out


def letters(count: int, dice: random.Random) -> torch.Tensor:
    """The eleventh answer, "not a digit": letters and signs that stand between the numbers."""
    out = []
    for _ in range(count):
        ink = Image.new("L", (120, 120))
        font = ImageFont.truetype(f"C:/Windows/Fonts/{dice.choice(FONTS)}", 60)
        ImageDraw.Draw(ink).text(
            (30, 15), dice.choice(NOT_DIGITS), font=font, fill=255, stroke_width=dice.choice([0, 0, 1, 2])
        )
        out.append(
            numpy.asarray(centred(ink.rotate(dice.uniform(-14, 14), Image.Resampling.BILINEAR)), "float32") / 255
        )
    return torch.from_numpy(numpy.stack(out)[:, None])


def bent(x: torch.Tensor) -> torch.Tensor:
    """Turned, leaned, stretched, moved: a hurried hand. So the network cannot learn the pictures by heart."""
    n = len(x)
    turn, lean = (torch.rand(n) - 0.5) * 0.5, (torch.rand(n) - 0.5) * 0.5
    wide, tall = 0.85 + torch.rand(n) * 0.35, 0.85 + torch.rand(n) * 0.35
    first = torch.stack([wide * turn.cos(), -turn.sin() + lean, (torch.rand(n) - 0.5) * 0.2], 1)
    second = torch.stack([turn.sin(), tall * turn.cos(), (torch.rand(n) - 0.5) * 0.2], 1)
    grid = torch.nn.functional.affine_grid(torch.stack([first, second], 1), list(x.shape), align_corners=False)
    return torch.nn.functional.grid_sample(x, grid, align_corners=False)


def main() -> None:
    torch.manual_seed(1)
    torch.set_num_threads(4)
    folder = Path(sys.argv[1])
    x, y = mnist(folder, "train")
    signs = letters(9_000, random.Random(1))
    # The last 5,000 digits and 1,000 signs are kept back, to see during training how it goes.
    x, y = torch.cat([signs, x]), torch.cat([torch.full((len(signs),), 10), y])
    check_x, check_y = torch.cat([x[:1000], x[-5000:]]), torch.cat([y[:1000], y[-5000:]])
    x, y = x[1000:-5000], y[1000:-5000]

    network = torch.nn.Sequential(
        torch.nn.Conv2d(1, 12, 5, stride=2, padding=2),
        torch.nn.ReLU(),
        torch.nn.Conv2d(12, 24, 5, stride=2, padding=2),
        torch.nn.ReLU(),
        torch.nn.Flatten(),
        torch.nn.Linear(24 * 49, 48),
        torch.nn.ReLU(),
        torch.nn.Linear(48, 11),
    )
    rounds, size = 8, 128
    steps = rounds * (len(x) // size + 1)
    teacher = torch.optim.AdamW(network.parameters(), 0.004)
    slower = torch.optim.lr_scheduler.OneCycleLR(teacher, 0.004, total_steps=steps)
    for round_ in range(rounds):
        for some in torch.randperm(len(x)).split(size):
            wrong = torch.nn.functional.cross_entropy(network(bent(x[some])), y[some], label_smoothing=0.02)
            teacher.zero_grad()
            wrong.backward()
            teacher.step()
            slower.step()
        with torch.no_grad():
            right = (network(check_x).argmax(1) == check_y).float().mean()
            print(f"round {round_ + 1}: {right:.2%} right on kept back pictures", flush=True)

    # One byte for each weight makes the download four times smaller.
    layers = []
    with torch.no_grad():
        for weights in network.parameters():
            scale = float(weights.abs().max()) / 127
            small = (weights / scale).round().clamp(-127, 127)
            weights.copy_(small * scale)
            layers.append({"scale": scale, "bytes": base64.b64encode(small.to(torch.int8).numpy().tobytes()).decode()})
        test_x, test_y = mnist(folder, "t10k")
        right = (network(test_x).argmax(1) == test_y).float().mean()
    print(f"{right:.2%} right on the 10,000 test digits, which were never used for training")
    text = "// Made by evals/train_digits.py. Do not edit.\nglobalThis.DigitWeights = " + json.dumps(layers) + ";\n"
    Path("site/digits-network.js").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
