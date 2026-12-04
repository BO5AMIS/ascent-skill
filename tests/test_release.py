import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/ascent/scripts"
sys.path.insert(0, str(SCRIPTS))
from ledger import compare


def load_tests(loader, tests, pattern):
    spec = importlib.util.spec_from_file_location("ascent_mechanical_tests", SCRIPTS / "test_ascent.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tests.addTests(loader.loadTestsFromModule(module))
    return tests


class ReleaseTests(unittest.TestCase):
    def test_demo_exports_all_decisions_and_relative_gain(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp) / "run"
            subprocess.run([sys.executable, ROOT / "examples/demo.py", run], check=True, capture_output=True)
            data = json.loads((run / "report.json").read_text(encoding="utf-8"))
            receipts = [a["receipt"] for a in data["attempts"]]
            self.assertEqual([r["decision"] for r in receipts], ["baseline", "rejected", "promoted"])
            self.assertAlmostEqual(receipts[-1]["comparisons"]["baseline"]["relative_gain_percent"], 900 / 13)
            self.assertTrue((run / "report.html").is_file())
            self.assertTrue((run / "report.md").is_file())

    def test_zero_reference_and_maximize(self):
        metric = {"direction": "maximize", "min_effect": 1}
        cmp = compare({"samples": [2, 2]}, {"samples": [0, 0]}, metric)
        self.assertTrue(cmp["meaningful"])
        self.assertIsNone(cmp["relative_gain_percent"])
