#!/usr/bin/env python3
"""Offline research reservations, evidence verification and reports."""
import argparse
import json
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from ledger import (append, blob, database, decide, finish_record, replay, reserve,
                    save_blob, setup, snapshot, transaction)
from protocol import (MAX_TOTAL, Invalid, canonical, capture, fingerprint, parse,
                      validate_document)
from reporting import render


def read_doc(path, kind):
    return validate_document(parse(Path(path).read_bytes()), kind)


def evidence(root, items):
    contents = {}
    total = 0
    for item in items:
        raw = capture(root, item)
        total += len(raw)
        if total > MAX_TOTAL:
            raise Invalid("evidence bundle exceeds 64 MiB")
        contents[item["sha256"]] = raw
    return contents


def run_evaluator(script, result, contents, deadline):
    # The approved evaluator is executable code trusted by the contract owner.
    with tempfile.TemporaryDirectory(prefix="ascent-") as tmp:
        evaluator = Path(tmp) / "evaluator.py"
        evaluator.write_bytes(script)
        inputs = Path(tmp) / "evidence"
        inputs.mkdir()
        for item in result["evidence"]:
            path = inputs / item["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents[item["sha256"]])
        timeout = deadline - time.time()
        if timeout <= 0:
            raise Invalid("attempt deadline elapsed")
        # Only evidence is passed across the evaluator interface. The researcher
        # cannot supply a score, a gate decision or an executable command here.
        completed = subprocess.run([sys.executable, "-I", "-B", str(evaluator)],
                                   input=canonical({"evidence": result["evidence"]}).encode(),
                                   cwd=inputs, capture_output=True, timeout=timeout, check=False)
        if completed.returncode:
            raise Invalid(f"evaluator exited with code {completed.returncode}")
        return parse(completed.stdout)


def initialize(db, args):
    contract = read_doc(args.contract, "contract")
    source = capture(Path(args.contract).parent, contract["evaluator"])
    with transaction(db):
        setup(db)
        save_blob(db, source)
        return append(db, "initialized", contract=contract, contract_digest=fingerprint(contract))


def lookup(state, number):
    if number not in state["attempts"]:
        raise Invalid("unknown reservation")
    return state["attempts"][number]


def submit(db, args):
    result = read_doc(args.result, "result")
    result_hash = fingerprint(result)
    with transaction(db):
        state = replay(db)
        a = lookup(state, args.id)
        if a["state"] != "reserved":
            if a.get("submission", {}).get("result_hash") != result_hash:
                raise Invalid("reservation already closed or claimed by another submission")
            if a["state"] == "finished":
                return a["receipt"]
            raise Invalid("evaluation in progress; recover explicitly after interruption")
        contents = {}
        issue = None
        try:
            contents = evidence(Path(args.result).parent, result["evidence"])
        except (OSError, Invalid) as exc:
            # Avoid storing private absolute paths from system errors.
            issue = str(exc) if isinstance(exc, Invalid) else "evidence unreadable or missing"
        for raw in contents.values():
            save_blob(db, raw)
        a["submission"] = append(db, "evaluating", id=args.id, result=result, result_hash=result_hash,
                                 captured=sorted(contents), evidence_key=fingerprint(sorted(contents)))
        if issue:
            return finish_record(db, state, a, "unverified", issue)
        if result["outcome"] != "completed":
            return finish_record(db, state, a, result["outcome"], "submitted terminal outcome")
        if not contents:
            return finish_record(db, state, a, "unverified", "no evidence artifacts")
        if time.time() >= a["deadline"]:
            return finish_record(db, state, a, "expired", "attempt deadline elapsed")
        script = blob(db, state["contract"]["evaluator"]["sha256"])
    try:
        observation = run_evaluator(script, result, contents, a["deadline"])
    except (Invalid, OSError, ValueError, RecursionError, subprocess.TimeoutExpired) as exc:
        issue = str(exc) if isinstance(exc, Invalid) else type(exc).__name__
    with transaction(db):
        state = replay(db)
        a = lookup(state, args.id)
        if a["state"] == "finished":
            return a["receipt"]  # Explicit recovery won the race.
        if issue:
            decision = "expired" if time.time() >= a["deadline"] else "unverified"
            return finish_record(db, state, a, decision, issue)
        try:
            return decide(db, state, a, observation)
        except Invalid as exc:
            return finish_record(db, state, a, "unverified", str(exc))


def recover(db, args):
    state = replay(db)
    if args.id is None:
        if args.reason:
            raise Invalid("--reason requires --id")
        return [a for a in state["attempts"].values() if a["state"] != "finished"]
    if not args.reason or not args.reason.strip():
        raise Invalid("--id requires a nonempty --reason")
    a = lookup(state, args.id)
    if a["state"] == "finished":
        if a["receipt"]["decision"] == "interrupted" and a["receipt"]["reason"] == args.reason:
            return a["receipt"]
        raise Invalid("reservation already closed")
    return finish_record(db, state, a, "interrupted", args.reason)


def verify(db, state):
    integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise Invalid("SQLite integrity check failed")
    validate_document(state["contract"], "contract")
    blob(db, state["contract"]["evaluator"]["sha256"])
    referenced = {state["contract"]["evaluator"]["sha256"]}
    for attempt in state["attempts"].values():
        submission = attempt.get("submission")
        if submission:
            result = validate_document(submission["result"], "result")
            if fingerprint(result) != submission["result_hash"]:
                raise Invalid("submission digest mismatch")
            referenced.update(submission["captured"])
            receipt = attempt.get("receipt", {})
            if "observation" in receipt and (
                not submission["captured"] or set(submission["captured"]) !=
                {item["sha256"] for item in result["evidence"]}
            ):
                raise Invalid("observation lacks captured evidence")
    for hash_value in referenced:
        blob(db, hash_value)
    return dict(valid=True, events=len(state["events"]), blobs=len(referenced), head=state["head"])


def dispatch(args):
    if args.command == "validate":
        if args.contract:
            document = read_doc(args.contract, "contract")
            capture(Path(args.contract).parent, document["evaluator"])
            return dict(valid=True, digest=fingerprint(document))
        if args.result:
            document = read_doc(args.result, "result")
            evidence(Path(args.result).parent, document["evidence"])
            if document["outcome"] == "completed" and not document["evidence"]:
                raise Invalid("completed submission lacks evidence")
            return dict(valid=True, digest=fingerprint(document))
    with database(args.run, args.command == "init") as db:
        if args.command == "init":
            return initialize(db, args)
        if args.command == "finish":
            return submit(db, args)
        with transaction(db, write=args.command in {"reserve", "recover", "checkpoint"}):
            if args.command == "reserve":
                return reserve(db, args)
            if args.command == "recover":
                return recover(db, args)
            state = replay(db)
            if args.command == "status":
                return snapshot(state)
            if args.command == "checkpoint":
                return append(db, "checkpoint", status=snapshot(state), next_action=args.next_action)
            if args.command == "validate":
                return verify(db, state)
            if args.command == "extract":
                raw = blob(db, args.sha256)
                with Path(args.out).open("xb") as stream:
                    stream.write(raw)
                return dict(sha256=args.sha256, bytes=len(raw))
            if args.command == "report":
                verify(db, state)
                output = render(state, args.format)
                if args.out:
                    with Path(args.out).open("x", encoding="utf-8", newline="\n") as stream:
                        stream.write(output)
                else:
                    sys.stdout.write(output)
                return None


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    subs = root.add_subparsers(dest="command", required=True)
    def command(name, help_text):
        p = subs.add_parser(name, help=help_text)
        p.add_argument("--run", required=True, help="local run directory")
        return p
    command("init", "freeze a contract and approved evaluator").add_argument("--contract", required=True)
    p = command("reserve", "charge a slot before starting work")
    p.add_argument("--kind", required=True, choices=["baseline", "candidate"])
    p.add_argument("--candidate", required=True)
    p.add_argument("--hypothesis", required=True)
    p.add_argument("--parent")
    p.add_argument("--request-key")
    p = command("finish", "capture evidence and evaluate a reservation")
    p.add_argument("--id", type=int, required=True)
    p.add_argument("--result", required=True)
    command("status", "show budget, outstanding work and champion")
    command("checkpoint", "record a handoff snapshot").add_argument("--next-action", default="")
    p = command("recover", "list outstanding work or mark one attempt interrupted")
    p.add_argument("--id", type=int)
    p.add_argument("--reason")
    p = command("report", "derive a report from the ledger")
    p.add_argument("--format", choices=["json", "markdown", "html"], default="markdown")
    p.add_argument("--out", help="write a new UTF-8 file")
    p = command("extract", "export stored evaluator or evidence bytes")
    p.add_argument("--sha256", required=True)
    p.add_argument("--out", required=True)
    p = subs.add_parser("validate", help="verify a contract, submission or entire run")
    source = p.add_mutually_exclusive_group(required=True)
    for name in ("contract", "result", "run"):
        source.add_argument("--" + name)
    return root


if __name__ == "__main__":
    try:
        output = dispatch(parser().parse_args())
        if output is not None:
            print(json.dumps(output, indent=2, allow_nan=False))
    except (OSError, sqlite3.Error, ValueError, UnicodeError, RecursionError, OverflowError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        sys.exit(2)
