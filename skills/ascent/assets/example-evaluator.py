"""Evaluate a batching policy against a workload owned by the contract author."""
import json
import sys
from pathlib import Path


def main():
    evidence = json.load(sys.stdin)["evidence"]
    if len(evidence) != 1:
        raise ValueError("expected one policy artifact")
    policy = json.loads(Path(evidence[0]["path"]).read_text(encoding="utf-8"))
    batch = policy["batch_size"]
    if type(batch) is not int or batch < 1:
        raise ValueError("batch_size must be a positive integer")
    mode = policy["mode"]
    if mode not in ("all", "unique"):
        raise ValueError("unknown policy")
    intact = True
    samples = []
    for count in (12, 13, 14):
        workload = [i % 5 for i in range(count)]
        outgoing = workload if mode == "all" else list(dict.fromkeys(workload))
        batches = [outgoing[i:i + batch] for i in range(0, len(outgoing), batch)]
        intact &= [item for group in batches for item in group] == workload
        samples.append(len(batches))
    print(json.dumps({"metric": "dispatches", "samples": samples,
                      "gates": {"preserve_occurrences": intact}}))


if __name__ == "__main__":
    main()
