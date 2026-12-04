"""Exercise the installed CLI with a good batch policy and a lossy challenger."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills" / "ascent"
ASSETS = PACKAGE / "assets"


def run_demo(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    run = destination / "ledger"

    def cli(command, *arguments):
        output = subprocess.check_output(
            [sys.executable, PACKAGE / "scripts" / "ascent.py", command,
             "--run", run, *map(str, arguments)], encoding="utf-8")
        return json.loads(output) if output.strip() else None

    cli("init", "--contract", ASSETS / "example-contract.json")
    policy = destination / "lossy-policy.json"
    policy.write_text('{"batch_size": 15, "mode": "unique"}', encoding="utf-8")
    invalid = destination / "lossy-result.json"
    invalid.write_text(json.dumps({
        "version": 1, "outcome": "completed", "summary": "Try one dispatch with duplicate removal.",
        "evidence": [{"path": policy.name, "sha256": hashlib.sha256(policy.read_bytes()).hexdigest()}]
    }), encoding="utf-8")
    trials = [
        ("baseline", "single", "One call per item preserves the batch.", ASSETS / "example-result.json"),
        ("candidate", "lossy", "Removing duplicates might reduce dispatches.", invalid),
        ("candidate", "batch4", "Groups of four reduce calls and keep all items.", ASSETS / "example-candidate-result.json"),
    ]
    decisions = []
    for kind, name, hypothesis, result in trials:
        trial = cli("reserve", "--kind", kind, "--candidate", name, "--hypothesis", hypothesis)
        receipt = cli("finish", "--id", trial["id"], "--result", result)
        decisions.append(receipt["decision"])
    if decisions != ["baseline", "rejected", "promoted"]:
        raise RuntimeError(f"unexpected research decisions: {decisions}")
    cli("checkpoint", "--next-action", "Owner can inspect the three receipts and reproduce the result.")
    cli("validate")
    for fmt, suffix in [("markdown", "md"), ("json", "json"), ("html", "html")]:
        cli("report", "--format", fmt, "--out", destination / f"report.{suffix}")
    return decisions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", help="new directory in which to preserve evidence and reports")
    args = parser.parse_args()
    print(json.dumps(run_demo(args.destination)))
