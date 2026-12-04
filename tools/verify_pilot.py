"""Replay published counts and verify the frozen source and evidence manifests."""
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evals"))
from analysis import report


def verify():
    data = json.loads((ROOT / "docs/research/pilot.json").read_bytes())
    evidence = json.loads((ROOT / "docs/research/pilot-evidence.json").read_bytes())
    manifest = data["manifest"]
    for name, sha in manifest["files"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha, name
    assert len(set(c["id"] for c in data["cells"])) == len(data["cells"]) == 48
    assert {r["id"] for r in evidence} == {c["id"] for c in data["cells"]}
    evidence_by_id = {r["id"]: r for r in evidence}
    rebuilt = []
    for cell in data["cells"]:
        receipt = evidence_by_id[cell["id"]]
        assert receipt["original_answer_sha256"] == cell.get("answer_sha256")
        if receipt["answer"] is not None and not receipt["redacted"]:
            assert hashlib.sha256(receipt["answer"].encode("utf-8")).hexdigest() == cell["answer_sha256"]
        rebuilt.append({"id":cell["id"],"status":cell["status"],
                        "evidence":json.dumps({"score":cell["score"]}) if "score" in cell else "{}"})
    replay = report(manifest, rebuilt)
    for key in ("arms", "by_family", "by_provider", "contrasts", "freeze_sha256"):
        assert replay[key] == data[key], key
    print("Verified frozen source hashes, 48 assignment receipts and all published score contrasts.")


if __name__ == "__main__":
    verify()
