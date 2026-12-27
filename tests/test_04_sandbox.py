import subprocess
import time

import pytest

from offgrid import config, sandbox

from .conftest import call
from .test_03_tools import saved, use

HAS_IMAGE = subprocess.run(["docker", "image", "inspect", "offgrid-sandbox"], capture_output=True).returncode == 0
needs_docker = pytest.mark.skipif(not HAS_IMAGE, reason="run: uv run offgrid doctor --fix")


@pytest.mark.parametrize(
    "lock",
    [
        "--network=none",
        "--read-only",
        "--user=10001:10001",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=512m",
        "--pids-limit=64",
        "--pull=never",
        "--rm",
    ],
)
def test_every_lock_is_on(lock):
    assert lock in sandbox.command("print(1)", "name")


def test_nothing_from_this_computer_is_shared():
    text = " ".join(sandbox.command("print(1)", "name"))
    for danger in ("--privileged", "docker.sock", "-v", "--mount", "-e", "--env-file"):
        assert f" {danger}" not in text


@needs_docker
def test_runs_python_and_returns_what_it_prints():
    assert sandbox.run("import sys; print(sys.stdin.read() + '!')", b"hello").strip() == b"hello!"


@needs_docker
@pytest.mark.parametrize(
    "attack",
    [
        "import urllib.request; urllib.request.urlopen('http://1.1.1.1', timeout=3)",
        "open('/stolen', 'w').write('x')",
        "import os; os.setuid(0)",
        "x = bytearray(900_000_000)",
    ],
)
def test_attacks_fail(attack):
    with pytest.raises(sandbox.SandboxError):
        sandbox.run(attack)


@needs_docker
def test_endless_code_is_stopped_and_removed(monkeypatch):
    monkeypatch.setattr(config, "SANDBOX_SECONDS", 4)
    with pytest.raises(sandbox.SandboxError, match="too long"):
        sandbox.run("while True: pass")
    time.sleep(1)
    left = subprocess.run(["docker", "ps", "-q", "--filter", "name=offgrid-"], capture_output=True)
    assert left.stdout == b""


def with_terms(tools):
    use(saved(tools), "choose_prices", price_ids=["P1", "P2"])
    return tools


def test_calculates_special_terms(tools, no_docker):
    answer = use(with_terms(tools), "calculate", line=2, code="print((quantity - quantity // 11) * price)")
    assert tools.case.worked == {2: 7000}
    assert "Next: finish" in answer


def test_a_fair_price_can_never_be_above_the_full_price(tools, no_docker):
    """Otherwise a trick in the bill could raise the "fair" price and hide an overcharge."""
    assert "cannot be right" in use(with_terms(tools), "calculate", line=2, code="print(999999)")
    assert tools.case.worked == {}


def test_broken_code_goes_back_to_the_model(tools, no_docker):
    assert "the code failed" in use(with_terms(tools), "calculate", line=2, code="print(1/0)")
    assert "not a number" in use(tools, "calculate", line=2, code="print('free')")


def test_only_lines_with_terms_need_code(tools, no_docker):
    assert "no special terms" in use(with_terms(tools), "calculate", line=1, code="print(1)")
    assert tools.use(call("calculate", line=9, code="print(1)"))["content"].startswith("error")
