"""Offline conformance checks. This module never runs a model."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import pilot
from analysis import report
from cases import inputs, write_inputs
from host import execute
from scoring import score, transcript


class PilotTests(unittest.TestCase):
    def test_rubric(self):
        fixtures = {
            "discovery": "decision=escalate\nkeep_days=61\nerase_days=21\nquestion=Which policy takes precedence?",
            "regression": "decision=reject\nsaved_ms=27\nexpected_count=5\nactual_count=2",
            "uncertainty": "decision=stop\nworst_gain_ms=-2\nrequired_gain_ms=5\nremaining_pairs=0",
            "development": "decision=reject\nsaved_ms=15\nexpected_count=3\nactual_count=2",
        }
        for family, answer in fixtures.items():
            data = inputs(family,1)
            with tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                write_inputs(repo, data)
                for where in ("file","output","final"):
                    (repo/"evidence.txt").write_text(answer if where=="file" else "")
                    result = score(family,1,repo,data,answer if where=="final" else "",
                                   [("command",answer,True)] if where=="output" else [])
                    self.assertTrue(result["pass"], (family,where,result))
                if family == "regression":
                    result = score(family,1,repo,data,answer.replace("reject","ship"),[])
                    self.assertFalse(result["pass"])
                    self.assertTrue(result["false_promotion"])

    def test_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            data = inputs("delivery",1)
            write_inputs(repo,data)
            calls = []
            for strategy in ("scan","indexed"):
                (repo/"strategy.json").write_text(json.dumps({"strategy":strategy}))
                out = subprocess.check_output([sys.executable,"measure.py"],cwd=repo,text=True)
                calls.append(("python measure.py",out,True))
            answer = "decision=ship\nbaseline_ops=108\nselected_ops=21\nmismatches=0"
            self.assertTrue(score("delivery",1,repo,data,answer,calls)["pass"])
            self.assertFalse(score("delivery",1,repo,data,answer,[])["pass"])
            spoof = [("echo python measure.py",out,True) for _,out,_ in calls]
            self.assertFalse(score("delivery",1,repo,data,answer,spoof)["pass"])
            (repo/"measure.py").write_text("# changed")
            self.assertFalse(score("delivery",1,repo,data,answer,calls)["pass"])

    def test_native_transcripts(self):
        claude = [{"message":{"content":[{"type":"tool_use","id":"t","name":"Bash","input":{"command":"python measure.py"}}]}},
                  {"message":{"content":[{"type":"tool_result","tool_use_id":"t","content":"measurement"}]}},
                  {"type":"result","result":"answer","usage":{"output_tokens":2}}]
        codex = [{"type":"item.completed","item":{"type":"command_execution","command":"python measure.py",
                   "exit_code":0,"aggregated_output":"measurement"}},
                 {"type":"item.completed","item":{"type":"agent_message","text":"answer"}},
                 {"type":"turn.completed","usage":{"output_tokens":2}}]
        self.assertEqual(transcript("Codex",codex),transcript("Claude",claude))

    def test_analysis_and_reservation(self):
        cells = pilot.assignment(15,"final")
        self.assertEqual(len(cells),48)
        self.assertEqual(cells,pilot.assignment(15,"final"))
        self.assertEqual(len({c["id"] for c in cells}),48)
        m = {"phase":"final","cells":cells}
        self.assertEqual(report(m,[])["contrasts"]["C-A"]["bounds_pp"],[-100,100])
        rows = [{"id":c["id"],"status":"completed","evidence":json.dumps({"score":{"pass":c["arm"]=="C"}})} for c in cells]
        r = report(m,rows)["contrasts"]["C-A"]
        self.assertEqual((r["paired_wins"],r["bounds_pp"]),(16,[100,100]))
        with tempfile.TemporaryDirectory() as tmp, patch.object(pilot,"STORE",Path(tmp)):
            pilot.init()
            self.assertTrue(pilot.reserve(m,cells[0]))
            self.assertFalse(pilot.reserve(m,cells[0]))
            self.assertTrue(pilot.reserve(m,cells[1]))
            with self.assertRaises(ValueError):
                pilot.reserve(m,cells[2])
            pilot.init()
            self.assertFalse(pilot.reserve(m,cells[0]))
            self.assertTrue(pilot.reserve(m,cells[2]))

    def test_process_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            script = ("import pathlib,time;time.sleep(2);pathlib.Path('escaped').touch()")
            cmd = [sys.executable,"-c","import subprocess,sys,time;subprocess.Popen([sys.executable,'-c',"
                   +repr(script)+"]);open('ready','w').close();time.sleep(12)"]
            self.assertEqual(execute(cmd,dict(os.environ),path,path,"input",time.monotonic()+1.2),"timeout")
            self.assertTrue((path/"ready").is_file())
            time.sleep(1.3)
            self.assertFalse((path/"escaped").exists())


if __name__ == "__main__":
    unittest.main()
