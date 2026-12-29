"""The commands you type: offgrid open, check, review, watch, trace, speed and doctor.

Used by:        you. pyproject.toml says that the word "offgrid" starts main().
Start reading:  main() picks the command. check_bill() is the heart: open the journal, then let loop.py work.
The idea:       the reception of the shop. It does little itself, but knows which room to send you to.
"""

import argparse
import shutil
import subprocess
from pathlib import Path

from . import approval, checks, config, inbox, journal, loop, prices, server, trace
from .case import Case
from .model import ModelError, Ollama, ask
from .tools import SPECS, Tools

SAMPLES = Path(__file__).parent / "samples"


def recall(bill, agreed, db):
    """What the journal knows about this bill. Asks no model."""
    case, first = Case(bill), loop.opening(bill)
    # The tool descriptions are part of the prompt too. Without them, a better one would reuse old answers.
    log = journal.Journal(db, journal.run_id([*first, *SPECS], agreed), case)
    return case, log, log.load(), first


def check_bill(bill, price_list, model, db):
    """Check one bill, or carry on from where a crash stopped it."""
    case, log, messages, first = recall(bill, price_list.prices, db)
    if not messages:
        messages = first
        log.save(first, kind="start")
    loop.work(Tools(case, price_list), messages, model, log.save)
    return case, log.run


def watch(args):
    """Work on one bill and show every step as it happens."""
    model = Ollama()
    price_list = prices.PriceList(prices.load(args.prices), model)
    bill = inbox.open_bill(args.bill, model)
    case, messages = Case(bill), loop.opening(bill)

    def show(new, **info):
        for message in new:
            print(f"\n[{message['role']}] {message['content']}")
            for call in message.get("tool_calls") or []:
                print(f"  {call['function']['name']} {call['function'].get('arguments')}")
        if "seconds" in info:
            print(f"  ({info['seconds']:.0f}s, read {info['read']}, {info['cached']} from cache)")

    show(messages)
    loop.work(Tools(case, price_list), messages, model, show)
    db = journal.connect()
    for finding in checks.findings(case, price_list.by_id) if case.done else []:
        approval.propose(db, finding)
        print(f"\nPROBLEM line {finding.line}: {finding.why}")


def matches(case, price_by_id):
    """Every line next to the agreed price it was compared with, also when nothing is wrong.

    A wrong match or a skipped discount gives no finding, so only a person can see it, and only here.
    """
    rows = []
    for n, (line, chosen) in enumerate(zip(case.lines, case.chosen, strict=True), 1):
        price = price_by_id.get(chosen)
        fair = case.worked.get(n, line.quantity * price.price) if price else "?"
        agreed = f"{price.name} {price.terms}".strip() if price else "NO MATCH"
        rows.append(f"  line {n}  {line.name} -> {agreed}  fair {fair}  charged {line.line_total}")
    return rows


def check_folder(folder, price_file, db, only=None):
    """Check every bill and put the problems on the waiting list. Gives each result as soon as it is known."""
    model, cases = Ollama(), []
    price_list = prices.PriceList(prices.load(price_file), model)
    for bill in inbox.load(folder, model, only):
        case, run = check_bill(bill, price_list, model, db)
        found = checks.findings(case, price_list.by_id) if case.done else []
        for finding in found:
            approval.propose(db, finding)
        cases.append(case)
        yield case, run, found, price_list.by_id
    for finding in checks.repeated_bills(cases):
        approval.propose(db, finding)


def check(args):
    """offgrid check: every bill in a folder, with one report in the terminal."""
    for case, run, found, by_id in check_folder(args.folder, args.prices, journal.connect()):
        bill = case.bill
        note = f"{len(found)} problems" if case.done else "NOT FINISHED, check it yourself"
        if bill.from_photo:
            note += ", read from a photo, so compare it with the paper"
        print(f"{bill.id}  run {run}  {note}")
        if case.done:
            print("\n".join(matches(case, by_id)))
    print("Next: offgrid review")


def review(args):
    """offgrid review: ask about each waiting problem, then write the letter to the supplier."""
    db = journal.connect()
    for id, finding, seen in approval.waiting(db):
        print(f"\n{finding['bill']} line {finding['line']}: {finding['kind']}\n  {finding['why']}")
        print(f"  charged Rs {finding['charged']}, should be Rs {finding['expected']}")
        answer = input("  Send this to the supplier? y, n, or Enter to decide later: ").strip().lower()
        if answer in ("y", "n"):
            approval.decide(db, id, seen, approved=answer == "y")
    path = config.WORK / "report.md"
    path.write_text(approval.report(db), encoding="utf-8")
    print(f"\nWrote {path}")


def open_desk(args):
    """offgrid open: the same work on a page in the browser. Without a folder it shows sample bills."""
    folder, price_file = args.folder, args.prices
    if bool(folder) != bool(price_file):
        raise SystemExit("Give a folder and --prices, or neither to try the sample bills.")
    if not folder:
        config.WORK = config.WORK / "try"  # so that samples never mix with a shop's own decisions
        folder, price_file = config.WORK / "bills", SAMPLES / "prices.csv"
        if not folder.exists():
            shutil.copytree(SAMPLES / "bills", folder)
    server.serve(folder, price_file, check_folder, recall)


def show_trace(args):
    """offgrid trace: what happened in one run, step by step."""
    print(trace.timeline(journal.connect(), args.run))


def speed(args):
    """offgrid speed: how fast the model writes on this computer."""
    model = Ollama()
    model.chat([{"role": "user", "content": "Hi"}])  # the first call also loads the model, so do not time it
    reply = model.chat([{"role": "user", "content": "Count from 1 to 60 in words."}])
    print(f"{config.MODEL}: {reply.tokens_written / reply.seconds:.1f} tokens a second")


def missing(rebuild=False):
    """The commands that would fix what is not set up yet. Rebuild also replaces an old sandbox."""
    commands = []
    try:
        installed = {m["model"].removesuffix(":latest") for m in ask("/api/tags")["models"]}
    except ModelError:
        raise SystemExit("Start Ollama first.") from None
    for name in (config.MODEL, config.EMBED_MODEL):
        if name not in installed:
            commands.append(["ollama", "pull", name])
    docker = shutil.which("docker")
    if not docker or subprocess.run([docker, "info"], capture_output=True).returncode:  # noqa: S603
        raise SystemExit("Start Docker Desktop first.")
    # Really start it. When Docker Desktop sleeps to save energy, "image inspect" says the image is missing.
    try_it = [docker, "run", "--rm", "--network=none", "--pull=never", config.SANDBOX_IMAGE, "true"]
    if rebuild or subprocess.run(try_it, capture_output=True).returncode:  # noqa: S603
        commands.append(["docker", "build", "-t", config.SANDBOX_IMAGE, str(Path(__file__).parent)])
    return commands


def doctor(args):
    """offgrid doctor: say what is missing, and with --fix install it."""
    for command in missing(rebuild=args.fix):
        print(("RUN  " if args.fix else "FIX  ") + " ".join(command))
        if args.fix:
            subprocess.run(command, check=True)  # noqa: S603
    if args.fix or not missing():
        print("ok   everything is ready")


def main():
    """Read what was typed, refuse unsafe settings, then start the function for that command."""
    parser = argparse.ArgumentParser(prog="offgrid", description="Checks supplier bills without the internet.")
    commands = parser.add_subparsers(required=True)
    for name, action in (("speed", speed), ("review", review)):
        commands.add_parser(name).set_defaults(action=action)
    p = commands.add_parser("doctor")
    p.add_argument("--fix", action="store_true")
    p.set_defaults(action=doctor)
    p = commands.add_parser("watch")
    p.add_argument("bill", type=Path)
    p.add_argument("--prices", type=Path, required=True)
    p.set_defaults(action=watch)
    p = commands.add_parser("check")
    p.add_argument("folder", type=Path)
    p.add_argument("--prices", type=Path, required=True)
    p.set_defaults(action=check)
    p = commands.add_parser("open")
    p.add_argument("folder", type=Path, nargs="?")
    p.add_argument("--prices", type=Path)
    p.set_defaults(action=open_desk)
    p = commands.add_parser("trace")
    p.add_argument("run")
    p.set_defaults(action=show_trace)
    args = parser.parse_args()
    config.check_private()
    args.action(args)


if __name__ == "__main__":
    main()
