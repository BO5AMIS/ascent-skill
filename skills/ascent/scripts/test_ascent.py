"""Mechanical-control regression checks. Run with py -3 -B test_ascent.py."""
import json
import hashlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import ascent
from ledger import database
from protocol import ASSETS, Invalid


class Toolkit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run = self.root / "run"
        self.assets = self.root / "fixtures"
        shutil.copytree(ASSETS, self.assets)
        self.contract_path = self.assets / "example-contract.json"
        self.result_path = self.assets / "example-result.json"
        self.candidate_path = self.assets / "example-candidate-result.json"

    def cli(self, cmd, *args):
        parts = [cmd, "--run", str(self.run), *map(str, args)]
        return ascent.dispatch(ascent.parser().parse_args(parts))

    def init(self):
        self.cli("init", "--contract", self.contract_path)

    def reserve(self, name, *args, kind="candidate"):
        return self.cli("reserve", "--kind", kind, "--candidate", name,
                        "--hypothesis", "measure", *args)["id"]

    def finish(self, number, path):
        return self.cli("finish", "--id", number, "--result", path)

    def baseline(self):
        self.init()
        num = self.reserve("base", kind="baseline")
        self.assertEqual(self.finish(num, self.result_path)["decision"], "baseline")

    def test_demo_retries_archive_and_reports(self):
        self.baseline()
        i = self.reserve("batch", "--request-key", "batch")
        self.assertEqual(i, self.reserve("batch", "--request-key", "batch"))
        with self.assertRaises(Invalid):
            self.reserve("other", "--request-key", "batch")
        receipt = self.finish(i, self.candidate_path)
        self.assertEqual(receipt["decision"], "promoted")
        self.assertEqual(receipt["comparisons"]["champion"]["conservative_gain"], 8)
        self.assertEqual(self.finish(i, self.candidate_path), receipt)
        with self.assertRaises(Invalid):
            self.finish(i, self.result_path)
        j = self.reserve("batch", "--parent", "batch")
        duplicate = self.finish(j, self.candidate_path)
        self.assertEqual((duplicate["decision"], duplicate["duplicate_of"]), ("retained", i))
        self.cli("checkpoint", "--next-action", "</pre><script>attack()</script>~~~~")
        shutil.rmtree(self.assets)
        self.assertTrue(self.cli("validate")["valid"])
        for fmt in ["json", "markdown", "html"]:
            target = self.root / fmt
            self.cli("report", "--format", fmt, "--out", target)
            content = target.read_text(encoding="utf-8")
            if fmt == "html":
                self.assertNotIn("<script>", content)
                self.assertIn("&lt;script&gt;", content)
            elif fmt == "json":
                self.assertEqual(json.loads(content)["status"]["champion"], i)
            else:
                self.assertIn("~~~~~json", content)
        target = self.root / "restored.json"
        self.cli("extract", "--sha256", receipt["artifact_hashes"][0], "--out", target)
        self.assertEqual(target.read_bytes(), (ASSETS / "example-candidate.json").read_bytes())
        with database(self.run) as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM events")

    def test_rejected_fast_candidate_and_missing_evidence(self):
        self.baseline()
        policy = self.assets / "example-candidate.json"
        policy.write_text('{"batch_size":99,"mode":"unique"}', encoding="ascii")
        result = json.loads(self.candidate_path.read_bytes())
        result["evidence"][0]["sha256"] = hashlib.sha256(policy.read_bytes()).hexdigest()
        self.candidate_path.write_text(json.dumps(result))
        rec = self.finish(self.reserve("lossy"), self.candidate_path)
        self.assertEqual(rec["decision"], "rejected")
        self.assertGreater(rec["comparisons"]["champion"]["median_gain"], 0)
        policy.unlink()
        rec = self.finish(self.reserve("missing"), self.candidate_path)
        self.assertEqual(rec["decision"], "unverified")
        result["evidence"] = []
        self.candidate_path.write_text(json.dumps(result))
        rec = self.finish(self.reserve("empty"), self.candidate_path)
        self.assertEqual(rec["decision"], "unverified")
        self.assertTrue(self.cli("status")["plateau"])
        self.assertEqual(self.cli("status")["champion"], 1)

    def test_absent_gate_self_report_and_noise(self):
        self.baseline()
        claims = json.loads(self.candidate_path.read_bytes())
        claims["trusted"] = True
        payload = self.assets / "claimed.json"
        payload.write_text(json.dumps(claims))
        num = self.reserve("claimed")
        with self.assertRaises(Invalid):
            self.finish(num, payload)
        output = {"metric": "dispatches", "samples": [1, 2, 14], "gates": {}}
        with patch.object(ascent, "run_evaluator", return_value=output):
            self.assertEqual(self.finish(num, self.candidate_path)["decision"], "unverified")
            output["gates"]["preserve_occurrences"] = True
            rec = self.finish(self.reserve("overlap"), self.candidate_path)
            self.assertEqual(rec["decision"], "retained")
            self.assertGreater(rec["comparisons"]["baseline"]["median_gain"], 2)
        self.assertEqual(self.cli("status")["champion"], 1)

    def test_unsafe_paths_and_pinned_evaluator(self):
        contract = json.loads(self.contract_path.read_bytes())
        for path in ("../a", "a\\b", "/root", "C:foo", "aux.txt", "sub/../x", "f:ads"):
            with self.subTest(path=path):
                contract["evaluator"]["path"] = path
                self.contract_path.write_text(json.dumps(contract))
                with self.assertRaises(Invalid):
                    self.init()
        shutil.copy(ASSETS / "example-contract.json", self.contract_path)
        (self.assets / "example-evaluator.py").write_text("raise AssertionError")
        with self.assertRaises(Invalid):
            self.init()
        shutil.copy(ASSETS / "example-evaluator.py", self.assets / "example-evaluator.py")
        self.init()
        (self.assets / "example-evaluator.py").write_text("raise AssertionError")
        i = self.reserve("base", kind="baseline")
        self.assertEqual(self.finish(i, self.result_path)["decision"], "baseline")

    def test_interruption_deadline_and_budget(self):
        contract = json.loads(self.contract_path.read_bytes())
        contract["budget"]["max_attempts"] = 3
        self.contract_path.write_text(json.dumps(contract))
        self.baseline()
        i = self.reserve("crash")
        with patch.object(ascent, "run_evaluator", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.finish(i, self.candidate_path)
        self.assertEqual(self.cli("recover")[0]["state"], "evaluating")
        self.assertEqual(self.cli("recover", "--id", i, "--reason", "host restart")["decision"],
                         "interrupted")
        j = self.reserve("late")
        with patch.object(ascent.time, "time", return_value=1e11):
            self.assertEqual(self.finish(j, self.candidate_path)["decision"], "expired")
        with self.assertRaises(Invalid):
            self.reserve("over budget")
        self.assertEqual(self.cli("status")["champion"], 1)

    def test_concurrent_process_reservations(self):
        self.baseline()
        def worker(n):
            return subprocess.run([sys.executable, "-B", ascent.__file__, "reserve", "--run",
                                   str(self.run), "--candidate", str(n), "--kind", "candidate",
                                   "--hypothesis", "capacity"], capture_output=True)
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(worker, range(4)))
        self.assertEqual(sorted(x.returncode for x in results), [0, 0, 2, 2])
        self.assertEqual(sorted(self.cli("status")["active"]), [2, 3])
        self.assertTrue(self.cli("validate")["valid"])

    def test_racing_champion_decisions(self):
        self.baseline()
        ids = [self.reserve(name) for name in ("first", "second")]
        def worker(number):
            output = subprocess.check_output([sys.executable, "-B", ascent.__file__, "finish",
                        "--run", str(self.run), "--id", str(number), "--result",
                        str(self.candidate_path)])
            return json.loads(output)
        with ThreadPoolExecutor(2) as pool:
            receipts = list(pool.map(worker, ids))
        self.assertEqual(sorted(r["decision"] for r in receipts), ["promoted", "retained"])
        retained = next(r for r in receipts if r["decision"] == "retained")
        self.assertEqual(retained["reference_champion"], retained["duplicate_of"])
        self.assertEqual(retained["reference_champion"], self.cli("status")["champion"])


if __name__ == "__main__":
    unittest.main()
