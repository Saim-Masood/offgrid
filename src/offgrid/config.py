"""Every setting in one place: which model, how much time, how much output, where files go.

Used by:        nearly every file.
Start reading:  check_private(). cli.main() calls it before any command, so that no setting can send a bill away.
The idea:       one board with all the switches, instead of numbers hidden all over the building.
"""

import os
from pathlib import Path
from urllib.parse import urlparse

OLLAMA = os.environ.get("OFFGRID_OLLAMA", "http://127.0.0.1:11434")
MODEL = os.environ.get("OFFGRID_MODEL", "qwen3.5:4b")
EMBED_MODEL = "embeddinggemma"
CONTEXT_TOKENS = 8192
MODEL_SECONDS = 900  # a slow laptop reading a photo can need minutes

MOST_WORDS = 3000  # on a tiny, blurred photo the model once wrote without end

SANDBOX_IMAGE = "offgrid-sandbox"
SANDBOX_SECONDS = 45  # Docker Desktop sleeps when idle, and waking it took 16 seconds
MAX_OUTPUT_BYTES = 2_000_000

MAX_STEPS = 12
WORK = Path(os.environ.get("OFFGRID_WORK", "work"))


def check_private():
    """Refuse any setting that would send a shop's bills off this computer.

    1. Take the host name out of OLLAMA with urlparse. Allow only 127.0.0.1, localhost and ::1.
    2. Ollama can also run models on its own servers. Those model names end in "cloud". Refuse them.
    To refuse: raise SystemExit with a message that names the problem.
    """
    host = urlparse(OLLAMA).hostname
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise SystemExit(f"Refused: {host} is not this computer, and bills must not leave it.")
    if MODEL.endswith("cloud"):
        raise SystemExit(f"Refused: {MODEL} runs on Ollama's servers, not on this computer.")
