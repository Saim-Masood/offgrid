import base64
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import config

# Ignores proxy settings: a proxy would carry the bills to another computer, past check_private.
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class ModelError(Exception):
    pass


@dataclass
class Reply:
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
    def chat(self, messages, tools=None, schema=None):
        """Send the conversation to /api/chat and return a Reply.

        Body: model, messages, "stream": False, "think": False, "keep_alive": "30m", and
        "options" with temperature 0, seed 1 and num_ctx config.CONTEXT_TOKENS.
        Add "tools" and "format" (the schema) only when they are given.
        Counts to copy: prompt_eval_count, prompt_eval_cached_count, eval_count. Any may be missing.
        """
        body = {
            "model": config.MODEL,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {"temperature": 0, "seed": 1, "num_ctx": config.CONTEXT_TOKENS},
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
        return ask("/api/embed", {"model": config.EMBED_MODEL, "input": texts})["embeddings"]

    def read_photo(self, jpeg):
        ask = "Copy every word and number on this bill, line by line, exactly as written. Add nothing."
        photo = {"role": "user", "content": ask, "images": [base64.b64encode(jpeg).decode()]}
        return self.chat([photo]).message["content"]
