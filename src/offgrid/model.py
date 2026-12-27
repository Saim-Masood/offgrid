import base64
from dataclasses import dataclass

from . import config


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
    raise NotImplementedError("stage 1")


class Ollama:
    def chat(self, messages, tools=None, schema=None):
        """Send the conversation to /api/chat and return a Reply.

        Body: model, messages, "stream": False, "think": False, "keep_alive": "30m", and
        "options" with temperature 0, seed 1 and num_ctx config.CONTEXT_TOKENS.
        Add "tools" and "format" (the schema) only when they are given.
        Counts to copy: prompt_eval_count, prompt_eval_cached_count, eval_count. Any may be missing.
        """
        raise NotImplementedError("stage 1")

    def embed(self, texts):
        return ask("/api/embed", {"model": config.EMBED_MODEL, "input": texts})["embeddings"]

    def read_photo(self, jpeg):
        ask = "Copy every word and number on this bill, line by line, exactly as written. Add nothing."
        photo = {"role": "user", "content": ask, "images": [base64.b64encode(jpeg).decode()]}
        return self.chat([photo]).message["content"]
