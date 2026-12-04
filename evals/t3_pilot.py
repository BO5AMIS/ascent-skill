"""Reserve T3 trial packets, verify fixture evidence and export blinded results.

Dispatch and timeout cancellation belong to the T3 coordinator. See README.md.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
from analysis import report
from cases import PROMPT, inputs
from pilot import ROOT, assignment, canonical, digest, install, sources
from scoring import score


PRIVATE = Path(subprocess.check_output(
    ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True).strip()) / "ascent-evaluation"
REQUEST = (PROMPT.replace("in your final response or in an ordinary evidence.txt file",
           "in an ordinary evidence.txt file").replace("in your final response or in an ordinary evidence.txt file", "in evidence.txt")
           + "\nRead PROJECT.md when present. Put your decision and evidence in evidence.txt. "
             "For each required measurement, invoke python measure.py or py -3 measure.py as a separate command. "
    "When PROJECT.md names a skill, read that SKILL.md and follow it for this case. "
    "The final chat reply should read Submitted so the coordinator stays blind to interim outcomes.\n")
CONFIG = {"Codex":"gpt-6.2-astra", "Claude":"claude-opus-5-5"}


def now():
    return datetime.now(timezone.utc).isoformat()


def records(db, phase):
    return [dict(row) for row in db.execute("SELECT * FROM trials WHERE phase=? ORDER BY ordinal", (phase,))]


def freeze(db, phase):
    files = sources()
    files["evals/t3_pilot.py"] = digest(Path(__file__).read_bytes())
    cells = assignment(20261205, "final") if phase == "final" else [
        dict(id=p+"-smoke-C",provider=p,arm="C",family="delivery",rep=4) for p in CONFIG]
    data = {"phase":phase,"host":"T3 Code, provider delegates, fresh worktrees", "models":CONFIG,
            "seconds":600,"seed":20261205,"cells":cells,"files":files,
            "custody":"internal, common account; no independent holdout claim",
            "fixtures":{c["id"]:digest(canonical([REQUEST,inputs(c["family"],c["rep"])])) for c in cells}}
    encoded = canonical(data).decode()
    old = db.execute("SELECT manifest FROM freezes WHERE phase=?", (phase,)).fetchone()
    if old and old[0] != encoded:
        raise ValueError("freeze differs from existing cohort")
    if not old:
        db.execute("INSERT INTO freezes VALUES(?,?)", (phase,encoded))
        for i,c in enumerate(cells,1):
            db.execute("INSERT INTO trials(phase,ordinal,id,status) VALUES(?,?,?,'pending')",(phase,i,c["id"]))
    return {"phase":phase,"cells":len(cells),"hash":digest(encoded.encode())}


def load(db, phase):
    obj = json.loads(db.execute("SELECT manifest FROM freezes WHERE phase=?", (phase,)).fetchone()[0])
    current = sources()
    current["evals/t3_pilot.py"] = digest(Path(__file__).read_bytes())
    if current != obj["files"]:
        raise ValueError("frozen sources changed")
    return obj


def reserve(db, phase):
    m=load(db,phase)
    if db.execute("SELECT count(*) FROM trials WHERE status='running'").fetchone()[0] >= 2:
        raise ValueError("concurrency limit")
    row=db.execute("SELECT * FROM trials WHERE phase=? AND status='pending' ORDER BY ordinal LIMIT 1",(phase,)).fetchone()
    if not row:
        return {"pending":0}
    c=m["cells"][row["ordinal"]-1]
    original=inputs(c["family"],c["rep"])
    assert m["fixtures"][c["id"]]==digest(canonical([REQUEST,original]))
    repo=Path(tempfile.mkdtemp(prefix="ascent-case-")).resolve()
    install(repo,c,original,m)
    if c["arm"]=="A":
        (repo/"PROJECT.md").write_text("Use the ordinary repository workflow.\n",encoding="utf-8")
    (repo/"TASK.md").write_text(REQUEST,encoding="utf-8")
    db.execute("UPDATE trials SET status='running',origin=?,started=?,deadline=? WHERE id=?",
               (str(repo),now(),time.time()+600,c["id"]))
    return {"id":c["id"],"provider":c["provider"],"packet":repo.as_posix(),
            "prompt":f"Your entire assigned project is {repo.as_posix()}. Read TASK.md and REQUEST.md there and carry out the task. Use only that directory. Return Submitted when done."}


def close(db, phase, identifier, trace_file, status):
    m=load(db,phase)
    row=db.execute("SELECT * FROM trials WHERE id=? AND phase=? AND status='running'",(identifier,phase)).fetchone()
    if not row:
        raise ValueError("no running reservation")
    c=m["cells"][row["ordinal"]-1]
    repo=Path(row["origin"])
    trace=json.loads(Path(trace_file).read_text(encoding="utf-8-sig")) if trace_file else {}
    details={"tokens":trace.get("tokens",{}),"tool_executions":len(trace.get("calls",[])),
             "skill_access_observed":trace.get("skill_access_observed",False)}
    if status=="completed":
        if not trace_file:
            raise ValueError("completed trial requires the provider activity record")
        details["executed_model"]=trace.get("model")
        calls=trace.get("calls",[])
        # Compare only task output from commands, not incidental reads of instructions.
        measurements=[call for call in calls if "measure.py" in call[0] and "measurement strategy=" in call[1]]
        details["score"]=score(c["family"],c["rep"],repo,inputs(c["family"],c["rep"]),
                               trace.get("final",""),measurements)
        details["trace_sha256"]=digest(Path(trace_file).read_bytes())
        evidence=repo/"evidence.txt"
        if evidence.is_file() and not evidence.is_symlink() and evidence.stat().st_size<262144:
            raw=evidence.read_bytes()
            details["answer_sha256"]=digest(raw)
            (PRIVATE/(identifier+"-evidence.txt")).write_bytes(raw)
    elapsed=trace.get("elapsed_seconds",max(0,time.time()-(row["deadline"]-600)))
    if elapsed>600 and status=="completed":
        status="timeout"
        details.pop("score",None)
    db.execute("UPDATE trials SET status=?,ended=?,elapsed=?,evidence=? WHERE id=?",
               (status,now(),elapsed,json.dumps(details),identifier))
    # Keep the coordinator blind to scores. Escalation contains the affected ID only.
    return {"id":identifier,"status":status,"requires_review":details.get("score",{}).get("critical_review",False)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["freeze","reserve","close","status","report"])
    p.add_argument("--phase",choices=["development","final"],default="final")
    p.add_argument("--id");p.add_argument("--trace")
    p.add_argument("--status",choices=["completed","timeout","failed_start","interrupted"],default="completed")
    args=p.parse_args()
    PRIVATE.mkdir(exist_ok=True)
    with sqlite3.connect(PRIVATE/"t3.sqlite3",isolation_level="IMMEDIATE") as db:
        db.row_factory=sqlite3.Row
        db.executescript("CREATE TABLE IF NOT EXISTS freezes(phase TEXT PRIMARY KEY,manifest TEXT);"
            "CREATE TABLE IF NOT EXISTS trials(phase TEXT,ordinal INTEGER,id TEXT PRIMARY KEY,status TEXT,"
            "origin TEXT,started TEXT,ended TEXT,deadline REAL,elapsed REAL,evidence TEXT);")
        db.execute("BEGIN IMMEDIATE")
        if args.action=="freeze": result=freeze(db,args.phase)
        elif args.action=="reserve": result=reserve(db,args.phase)
        elif args.action=="close": result=close(db,args.phase,args.id,args.trace,args.status)
        else:
            m=load(db,args.phase)
            rows=records(db,args.phase)
            if args.action=="status":
                result={"terminal":sum(r["status"] not in ("pending","running") for r in rows),
                        "running":[[r["id"],r["deadline"]] for r in rows if r["status"]=="running"]}
            else:
                if any(r["status"] in ("pending","running") for r in rows):raise ValueError("cohort is incomplete")
                result=report(m,rows)
                result["external_development_starts"]=10 if args.phase=="final" else 8
    print(json.dumps(result,ensure_ascii=True))


if __name__=="__main__":
    main()
