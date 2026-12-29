"""The only file that talks to the AI, which is Ollama on this same computer.

Used by:        cli.py, mcp_server.py and evals/. loop.py gets the finished Ollama object handed in.
Start reading:  ask() sends one web request. Ollama.chat() is the conversation, embed() turns names into numbers.
The idea:       one phone line. With another model or program, only this file changes.
"""

import base64
import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import config
from .case import money

# Ignores proxy settings: a proxy would carry the bills to another computer, past check_private.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


COPY = "Copy every word and number on this bill, line by line, exactly as written. Add nothing."
# For a printed form that was filled in by hand. Asked only to copy, the model can leave out the columns.
COPY_ROWS = (
    "Copy this bill. It is a printed form that was filled in by hand, and its columns may run from right to left. "
    "First copy the shop and the bill number. Then write one row for each item that has handwritten numbers "
    "beside it: name | quantity | price | total. Copy each number exactly as written, also if it looks wrong. "
    "Write ? for what is empty or cannot be read. Leave out items without numbers. Last, write TOTAL and the "
    "final total."
)


class ModelError(Exception):
    """The model gave no answer. The message says what to do about it."""


@dataclass
class Reply:
    """One answer of the model, and what it cost. The counts show where the time went."""

    message: dict
    tokens_read: int
    tokens_cached: int
    tokens_written: int
    seconds: float


def ask(path, body=None):
    """One plain web request to Ollama on this computer. No body means "just read".

    1. Turn body into JSON bytes, or None. Build a urllib.request.Request for config.OLLAMA + path.
    2. Open it with timeout=config.MODEL_SECONDS and return the JSON answer.
    3. HTTPError: raise ModelError with the first 300 characters Ollama sent. Catch it before URLError.
    4. URLError or TimeoutError: raise ModelError("no answer from Ollama: ...").
    """
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(config.OLLAMA + path, data, {"Content-Type": "application/json"})
    try:
        with DIRECT.open(request, timeout=config.MODEL_SECONDS) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise ModelError(error.read().decode()[:300]) from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise ModelError(f"no answer from Ollama: {error}") from error


class Ollama:
    """The three things we ask the AI for: talk, compare meanings, read a photo."""

    def chat(self, messages, tools=None, schema=None):
        """Send the conversation to /api/chat and return a Reply.

        Body: model, messages, "stream": False, "think": False, "keep_alive": "30m", and
        "options" with temperature 0, seed 1, num_ctx config.CONTEXT_TOKENS and num_predict config.MOST_WORDS.
        Add "tools" and "format" (the schema) only when they are given.
        Counts to copy: prompt_eval_count, prompt_eval_cached_count, eval_count. Any may be missing.
        """
        body = {
            "model": config.MODEL,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {
                "temperature": 0,
                "seed": 1,
                "num_ctx": config.CONTEXT_TOKENS,
                "num_predict": config.MOST_WORDS,
            },
        }
        if tools:
            body["tools"] = tools
        if schema:
            body["format"] = schema
        started = time.perf_counter()
        answer = ask("/api/chat", body)
        return Reply(
            answer["message"],
            answer.get("prompt_eval_count", 0),
            answer.get("prompt_eval_cached_count", 0),
            answer.get("eval_count", 0),
            time.perf_counter() - started,
        )

    def embed(self, texts):
        """Each text becomes a list of numbers. Texts with a similar meaning get similar numbers."""
        return ask("/api/embed", {"model": config.EMBED_MODEL, "input": texts})["embeddings"]

    def read_photo(self, jpeg):
        """The words on a photo. The picture was cleaned in the sandbox before.

        One question does not fit every bill, so the sums judge the first answer. If nothing in it multiplies,
        the columns were probably left out, and the second question asks for them.
        """
        photo = [base64.b64encode(jpeg).decode()]
        copied = self.chat([{"role": "user", "content": COPY, "images": photo}]).message["content"]
        if multiplies(copied):
            return copied
        return self.chat([{"role": "user", "content": COPY_ROWS, "images": photo}]).message["content"]


def multiplies(text):
    """Are there two places where three numbers in a row are quantity x price = total, in either direction?

    1 x 80 = 80 does not count: two equal numbers next to each other happen by chance.
    """
    numbers = [money(n) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]
    threes = zip(numbers, numbers[1:], numbers[2:], strict=False)
    return sum(1 not in (a, b, c) and (a * b == c or a == b * c) for a, b, c in threes) >= 2
