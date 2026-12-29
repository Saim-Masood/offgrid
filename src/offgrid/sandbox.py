"""Runs dangerous things in a locked container: code written by the model, and files from strangers.

Used by:        tools.py (the model's sums) and inbox.py (PDFs and photos).
Start reading:  LOCKS, each one stops a real attack. Then run(), which starts it, watches the clock and stops it.
The idea:       a glass box for experiments. No internet, no files of yours, and thrown away afterwards.
"""

import subprocess
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import config

LOCKS = [
    "--network=none",
    "--read-only",
    "--tmpfs=/tmp:size=64m,noexec",
    "--user=10001:10001",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--pids-limit=64",
    "--pull=never",
    "--memory=512m",
    "--memory-swap=512m",
    "--cpus=1",
]


class SandboxError(Exception):
    """The code failed, ran too long or printed too much. Nothing outside the box was touched."""


def command(code, name):
    """The docker command, as a list of words. Never build it as one string.

    docker run --rm -i, all of LOCKS, --log-driver=none, --name=<name>, the image, then
    python -I -c <code>. Share nothing from this computer: no -v, no --mount, no -e.
    """
    return [
        *("docker", "run", "--rm", "-i", *LOCKS, "--log-driver=none", f"--name={name}"),
        *(config.SANDBOX_IMAGE, "python", "-I", "-c", code),
    ]


def run(code, stdin=b""):
    """Run Python in a locked container that is thrown away afterwards. Returns what it printed.

    1. Give it a new name each time, such as "offgrid-" plus part of uuid.uuid4().hex.
    2. Start command(code, name) and read at most MAX_OUTPUT_BYTES + 1 from each of its outputs.
    3. Out of time: docker kill <name>, then SandboxError("took too long"). Killing only the
       docker command would leave the container running.
    4. SandboxError if it failed (last 300 characters of stderr) or printed over MAX_OUTPUT_BYTES.
    """
    name, limit = f"offgrid-{uuid.uuid4().hex[:12]}", config.MAX_OUTPUT_BYTES
    with tempfile.TemporaryFile() as given, ThreadPoolExecutor(2) as readers:
        given.write(stdin)
        given.seek(0)
        process = subprocess.Popen(  # noqa: S603
            command(code, name), stdin=given, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        # Never read past the limit: --memory protects the container, not this program.
        parts = [readers.submit(stream.read, limit + 1) for stream in (process.stdout, process.stderr)]
        late = too_big = False
        try:
            # One at a time: code that prints without end keeps its second output open and silent.
            too_big = any(len(part.result()) > limit for part in as_completed(parts, config.SANDBOX_SECONDS))
        except TimeoutError:
            late = True
        if late or too_big:
            process.kill()  # first, because docker kill hangs while a full pipe is still attached
            subprocess.run(["docker", "kill", name], capture_output=True)  # noqa: S603, S607
            raise SandboxError("printed too much" if too_big else "took too long")
        printed, errors = [part.result() for part in parts]
        if process.wait():
            # Ask Docker itself. The code's exit number or words could be faked to stop a whole night's work.
            image = ["docker", "image", "inspect", config.SANDBOX_IMAGE]
            if subprocess.run(image, capture_output=True).returncode:  # noqa: S603
                raise SystemExit("Docker is not ready. Start it, run: offgrid doctor --fix, then try again.")
            raise SandboxError(errors.decode(errors="replace")[-300:])
        return printed
