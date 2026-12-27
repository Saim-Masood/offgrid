# STAGE 4: add the locks from docs/stages/04-sandbox.md, one at a time.
LOCKS = [
    "--memory=512m",
    "--memory-swap=512m",
    "--cpus=1",
]


class SandboxError(Exception):
    pass


def command(code, name):
    """The docker command, as a list of words. Never build it as one string.

    docker run --rm -i, all of LOCKS, --log-driver=none, --name=<name>, the image, then
    python -I -c <code>. Share nothing from this computer: no -v, no --mount, no -e.
    """
    raise NotImplementedError("stage 4")


def run(code, stdin=b""):
    """Run Python in a locked container that is thrown away afterwards. Returns what it printed.

    1. Give it a new name each time, such as "offgrid-" plus part of uuid.uuid4().hex.
    2. subprocess.run(command(code, name), input=stdin, capture_output=True, timeout=...)
    3. On TimeoutExpired: docker kill <name>, then SandboxError("took too long"). Killing only the
       docker command would leave the container running.
    4. SandboxError if it failed (last 300 characters of stderr) or printed over MAX_OUTPUT_BYTES.
    """
    raise NotImplementedError("stage 4")
