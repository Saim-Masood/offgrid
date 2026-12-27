import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from offgrid import config
from offgrid.model import ModelError, Ollama

SENT = []


class FakeOllama(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SENT.append((self.path, body))
        if body["model"] == "missing":
            self.reply(404, {"error": "model 'missing' not found"})
        elif self.path == "/api/embed":
            self.reply(200, {"embeddings": [[0.6, 0.8] for _ in body["input"]]})
        else:
            message = {"role": "assistant", "content": "salaam"}
            counts = {"prompt_eval_count": 50, "prompt_eval_cached_count": 40, "eval_count": 7}
            self.reply(200, {"message": message, **counts})

    def reply(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


@pytest.fixture(autouse=True)
def fake_ollama(monkeypatch):
    server = HTTPServer(("127.0.0.1", 0), FakeOllama)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(config, "OLLAMA", f"http://127.0.0.1:{server.server_port}")
    SENT.clear()
    yield
    server.shutdown()


HELLO = [{"role": "user", "content": "hello"}]


def test_sends_the_conversation_and_returns_the_reply():
    reply = Ollama().chat(HELLO)
    path, body = SENT[0]
    assert (path, body["messages"], body["model"]) == ("/api/chat", HELLO, config.MODEL)
    assert reply.message == {"role": "assistant", "content": "salaam"}
    assert (reply.tokens_read, reply.tokens_cached, reply.tokens_written) == (50, 40, 7)
    assert reply.seconds > 0


def test_settings_that_keep_it_fast_and_repeatable():
    Ollama().chat(HELLO)
    body = SENT[0][1]
    assert body["stream"] is False
    assert body["think"] is False
    assert body["options"]["temperature"] == 0
    assert body["options"]["num_ctx"] == config.CONTEXT_TOKENS


def test_tools_and_answer_shape_are_sent_only_when_given():
    Ollama().chat(HELLO)
    Ollama().chat(HELLO, tools=[{"a": 1}], schema={"type": "object"})
    assert "tools" not in SENT[0][1] and "format" not in SENT[0][1]
    assert SENT[1][1]["tools"] == [{"a": 1}] and SENT[1][1]["format"] == {"type": "object"}


def test_embeds_several_texts_at_once():
    assert Ollama().embed(["a", "b"]) == [[0.6, 0.8], [0.6, 0.8]]


def test_ollamas_own_error_message_reaches_you(monkeypatch):
    monkeypatch.setattr(config, "MODEL", "missing")
    with pytest.raises(ModelError, match="not found"):
        Ollama().chat(HELLO)


def test_a_stopped_ollama_gives_a_clear_error(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA", "http://127.0.0.1:9")
    with pytest.raises(ModelError, match="no answer"):
        Ollama().chat(HELLO)


@pytest.mark.parametrize(
    ("name", "value"),
    [("OLLAMA", "http://192.168.1.5:11434"), ("OLLAMA", "https://ollama.com"), ("MODEL", "qwen3.5:cloud")],
)
def test_refuses_anything_that_sends_bills_away(monkeypatch, name, value):
    monkeypatch.setattr(config, name, value)
    with pytest.raises(SystemExit):
        config.check_private()
