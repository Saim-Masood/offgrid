"""Trains the network that reads one single digit, and writes it to site/digits-network.js.

    uv run --with torch --with numpy --with pillow python -m evals.train_digits <folder>

Used by:        you, once. The page only uses the result, through site/digits.js.
Input:          the folder with MNIST (four .gz files), Hoda (hoda-train.cdb, hoda-test.cdb) and UHaT (uhat.npz).
                Where to get them: docs/RESULTS.md.
Start reading:  main() at the end: collect the pictures, learn in rounds, test, make it small, write the file.
The idea:       flash cards. Show a picture, compare the answer, change every weight a little. Many thousand times.
"""

import base64
import json
import random
import sys
from pathlib import Path

import numpy
import torch
from PIL import Image, ImageDraw, ImageFont
from torch.nn import functional

from evals.draw_receipts import centred, hoda, mnist

FONTS = ["segoepr.ttf", "segoesc.ttf", "Inkfree.ttf", "comic.ttf", "arial.ttf"]
NOT_DIGITS = "xx××==+aecdhkmnprtuvwyAEHKMNPRTUVWX"  # not l, o, s, z: nobody can tell them from 1, 0, 5, 2
SKIP = -100  # "no right answer here": this picture teaches only the other script


def letters(count: int) -> numpy.ndarray:
    """Letters and signs that stand between the numbers, in fonts."""
    dice, out = random.Random(1), []
    for _ in range(count):
        ink = Image.new("L", (120, 120))
        font = ImageFont.truetype(f"C:/Windows/Fonts/{dice.choice(FONTS)}", 60)
        width = dice.choice([0, 0, 1, 2])
        ImageDraw.Draw(ink).text((30, 15), dice.choice(NOT_DIGITS), font=font, fill=255, stroke_width=width)
        out.append(centred(numpy.asarray(ink.rotate(dice.uniform(-14, 14), Image.Resampling.BILINEAR))))
    return numpy.stack(out)


def lesson(pictures: numpy.ndarray, western: object, urdu: object) -> tuple[torch.Tensor, torch.Tensor]:
    """Each picture has two right answers, one for each script. 10 is "not a digit"."""
    answers = numpy.empty((len(pictures), 2), "int64")
    answers[:, 0], answers[:, 1] = western, urdu
    return torch.from_numpy(pictures.astype("float32") / 255)[:, None], torch.from_numpy(answers)


def spoiled(x: torch.Tensor) -> torch.Tensor:
    """Turned, leaned, stretched, thin or thick, and small as in a poor photo. So nothing is learned by heart."""
    n = len(x)
    turn, lean = (torch.rand(n) - 0.5) * 0.5, (torch.rand(n) - 0.5) * 0.6
    wide, tall = 0.85 + torch.rand(n) * 0.4, 0.85 + torch.rand(n) * 0.35
    first = torch.stack([wide * turn.cos(), -turn.sin() + lean, (torch.rand(n) - 0.5) * 0.2], 1)
    second = torch.stack([turn.sin(), tall * turn.cos(), (torch.rand(n) - 0.5) * 0.2], 1)
    grid = functional.affine_grid(torch.stack([first, second], 1), list(x.shape), align_corners=False)
    x = functional.grid_sample(x, grid, align_corners=False)
    for some, change in zip(torch.randperm(n).split(n // 6 + 1), range(6), strict=False):
        if change == 0:
            x[some] = functional.max_pool2d(x[some], 3, 1, 1)
        elif change == 1:
            x[some] = 0.4 * x[some] - 0.6 * functional.max_pool2d(-x[some], 3, 1, 1)
        elif change in (2, 3):
            small = functional.interpolate(x[some], size=random.choice([9, 11, 14]), mode="area")
            x[some] = functional.interpolate(small, size=28, mode="bilinear")
            x[some] = x[some] / x[some].amax((1, 2, 3), keepdim=True).clamp(min=0.2)
    return x


def right(network: torch.nn.Module, x: torch.Tensor, y: torch.Tensor, script: int) -> float:
    """The share of digits it reads correctly in one script."""
    with torch.no_grad():
        return (network(x).view(-1, 2, 11)[:, script].argmax(1) == y[:, script]).float().mean().item()


def main() -> None:
    """Collect, train, make small, test, write."""
    torch.manual_seed(1)
    random.seed(1)
    torch.set_num_threads(4)
    folder = Path(sys.argv[1])
    uhat = numpy.load(folder / "uhat.npz", allow_pickle=False)
    pictures, labels = mnist(folder, "train")
    persian, persian_labels = hoda(folder / "hoda-train.cdb")
    urdu = numpy.stack([centred(x) for x in uhat["x_digits_train"]])
    urdu_letters = numpy.stack([centred(x) for x in uhat["x_chars_train"][::3]])
    # Urdu digits are few, so they are shown four times. An Urdu letter is no digit in either script.
    lessons = [
        lesson(pictures, labels, SKIP),
        lesson(persian, SKIP, persian_labels),
        *[lesson(urdu, SKIP, uhat["y_digits_train"])] * 4,
        lesson(letters(9_000), 10, 10),
        lesson(urdu_letters, 10, 10),
    ]
    x, y = (torch.cat(part) for part in zip(*lessons, strict=True))
    tests = {
        "MNIST, western digits": (lesson(*mnist(folder, "t10k"), SKIP), 0),
        "Hoda, Persian digits": (lesson(hoda(folder / "hoda-test.cdb")[0], SKIP, hoda(folder / "hoda-test.cdb")[1]), 1),
        "UHaT, Urdu digits": (
            lesson(numpy.stack([centred(x) for x in uhat["x_digits_test"]]), SKIP, uhat["y_digits_test"]),
            1,
        ),
    }
    print(len(x), "pictures to learn from", flush=True)

    network = torch.nn.Sequential(
        torch.nn.Conv2d(1, 16, 5, stride=2, padding=2),
        torch.nn.ReLU(),
        torch.nn.Conv2d(16, 32, 5, stride=2, padding=2),
        torch.nn.ReLU(),
        torch.nn.Flatten(),
        torch.nn.Linear(32 * 49, 64),
        torch.nn.ReLU(),
        torch.nn.Linear(64, 22),
    )
    rounds, size = 8, 192
    teacher = torch.optim.AdamW(network.parameters(), 0.004)
    slower = torch.optim.lr_scheduler.OneCycleLR(teacher, 0.004, total_steps=rounds * (len(x) // size + 1))
    for round_ in range(rounds):
        total = 0.0
        for some in torch.randperm(len(x)).split(size):
            guess, answer = network(spoiled(x[some])).view(-1, 11), y[some].view(-1)
            wrong = functional.cross_entropy(guess, answer, label_smoothing=0.02, ignore_index=SKIP)
            teacher.zero_grad()
            wrong.backward()
            teacher.step()
            slower.step()
            total += wrong.item() * len(some)
        print(f"round {round_ + 1}: loss {total / len(x):.3f}", flush=True)

    # One byte for each weight makes the download four times smaller.
    layers = []
    with torch.no_grad():
        for weights in network.parameters():
            scale = float(weights.abs().max()) / 127
            small = (weights / scale).round().clamp(-127, 127)
            weights.copy_(small * scale)
            layers.append({"scale": scale, "bytes": base64.b64encode(small.to(torch.int8).numpy().tobytes()).decode()})
    for name, ((test_x, test_y), script) in tests.items():
        print(f"{right(network, test_x, test_y, script):.2%} of {len(test_x)} never used for training: {name}")
    text = "// Made by evals/train_digits.py. Do not edit.\nglobalThis.DigitWeights = " + json.dumps(layers) + ";\n"
    Path("site/digits-network.js").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
