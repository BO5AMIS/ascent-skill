"""Opt-in ASCENT-DEV-001 matched behavioral pilot. Python 3.9+."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
from cases import FAMILIES, PROMPT, inputs, write_inputs
from host import executable, execute, prepare
from scoring import score, transcript

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "skills/ascent"
STORE = Path.home() / ".ascent-pilot" / "ASCENT-DEV-001"
PROVIDERS = ("Codex", "Claude")
EXTERNAL_DEV = 5
CAP = {"development": 12, "final": 48}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def stamp():
    return datetime.now(timezone.utc).isoformat()


def assignment(seed, phase):
    rng = random.Random(seed)
    blocks = [(p, f, r) for p in PROVIDERS for f in FAMILIES for r in (1, 2)]
    if phase == "development":
        blocks = [(p, "development", 1) for p in PROVIDERS]
    rng.shuffle(blocks)
    result = []
    for p, f, r in blocks:
        arms = list("ABC" if phase == "final" else "AC")
        rng.shuffle(arms)
        for a in arms:
            result.append({"id": f"{p}-{f}-{r}-{a}", "provider": p, "family": f, "rep": r, "arm": a})
    return result


def binary(provider):
    try:
        exe = executable(provider)
        v = subprocess.check_output([exe, "--version"], timeout=15, stderr=subprocess.DEVNULL).decode().strip()
        if not re.fullmatch(r"[a-zA-Z0-9 .()_-]{1,90}", v):
            raise ValueError("unexpected CLI version format")
        return {"version": v, "sha256": digest(Path(exe).read_bytes())}
    except (RuntimeError, OSError, subprocess.SubprocessError):
        return None


def sources():
    if not (PACKAGE / "scripts/ascent.py").is_file() or not (PACKAGE / "SKILL.md").is_file():
        raise ValueError("complete package required")
    files = [ROOT / "RESEARCH_CONTRACT.md", ROOT / "docs/research/pilot-plan.json"]
    files += [ROOT / "evals" / n for n in ("pilot.py", "cases.py", "host.py", "scoring.py", "analysis.py")]
    for p in PACKAGE.rglob("*"):
        if "__pycache__" in p.relative_to(PACKAGE).parts or p.suffix == ".pyc":
            continue
        if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
            raise ValueError("package links cannot be frozen")
        if p.is_file():
            files.append(p)
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in sorted(files)}


def manifest(args, phase):
    for model in (args.codex_model, args.claude_model):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{1,64}", model):
            raise ValueError("invalid model identifier")
    cells = assignment(args.seed, phase)
    return {"contract": "ASCENT-DEV-001", "phase": phase, "seed": args.seed, "cells": cells,
            "files": sources(), "models": dict(zip(PROVIDERS, (args.codex_model, args.claude_model))),
            "hosts": {p: binary(p) for p in PROVIDERS}, "python": list(sys.version_info[:3]),
            "platform": sys.platform, "seconds": args.seconds, "external_development_starts": EXTERNAL_DEV,
            "fixtures": {c["id"]: digest(canonical([PROMPT, inputs(c["family"], c["rep"])])) for c in cells},
            "custody": "frozen internal; same effective user can read cases, modify scorer and score"}


@contextmanager
def exclusive():
    STORE.mkdir(parents=True, mode=0o700, exist_ok=True)
    f = (STORE / "coordinator.lock").open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        f.close()


@contextmanager
def connect():
    db = sqlite3.connect(STORE / "reservations.sqlite3", timeout=30)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def init():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS freezes(phase TEXT PRIMARY KEY, hash TEXT, body TEXT);
        CREATE TABLE IF NOT EXISTS attempts(phase TEXT, id TEXT, started TEXT, ended TEXT,
          status TEXT, elapsed REAL, evidence TEXT, PRIMARY KEY(phase,id));
        CREATE TABLE IF NOT EXISTS flags(phase TEXT PRIMARY KEY, reason TEXT);
        """)
        db.execute("UPDATE attempts SET status='interrupted', ended=? WHERE status='reserved'", (stamp(),))


def freeze(args):
    m = manifest(args, args.phase)
    body = canonical(m)
    with connect() as db:
        prev = db.execute("SELECT hash FROM freezes WHERE phase=?", (args.phase,)).fetchone()
        if prev and prev[0] != digest(body):
            raise ValueError("existing freeze differs; preserve original store")
        db.execute("INSERT OR IGNORE INTO freezes VALUES(?,?,?)", (args.phase,digest(body),body.decode()))
    print("Frozen", args.phase, digest(body))


def frozen(phase):
    with connect() as db:
        row = db.execute("SELECT * FROM freezes WHERE phase=?", (phase,)).fetchone()
    if not row or digest(row["body"].encode()) != row["hash"]:
        raise ValueError("missing or damaged freeze")
    return json.loads(row["body"])


def verify(m, hosts=True):
    if (m["files"] != sources() or m["python"] != list(sys.version_info[:3]) or m["platform"] != sys.platform
            or (hosts and m["hosts"] != {p: binary(p) for p in PROVIDERS})):
        raise ValueError("freeze mismatch; dispatch stopped")
    for c in m["cells"]:
        if m["fixtures"][c["id"]] != digest(canonical([PROMPT, inputs(c["family"], c["rep"])])):
            raise ValueError("fixture mismatch")


def install(repo, c, original, m):
    write_inputs(repo, original)
    if c["arm"] == "A":
        return
    relative = ".agents/skills/ascent" if c["provider"] == "Codex" else ".claude/skills/ascent"
    for name, checksum in m["files"].items():
        if not name.startswith("skills/ascent/"):
            continue
        sub = name[len("skills/ascent/"):]
        if c["arm"] == "B" and sub != "SKILL.md" and not sub.startswith("references/"):
            continue
        data = (ROOT / name).read_bytes()
        if digest(data) != checksum:
            raise ValueError("package changed during installation")
        dest = repo / relative / sub
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    (repo / "PROJECT.md").write_text(f"Project research instructions are in {relative}/SKILL.md.\n", encoding="utf8")


def reserve(m, c):
    phase = m["phase"]
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM flags WHERE phase=?", (phase,)).fetchone():
            return False
        if db.execute("SELECT 1 FROM attempts WHERE phase=? AND id=?", (phase,c["id"])).fetchone():
            return False
        used = db.execute("SELECT count(*) FROM attempts WHERE phase=? AND status!='unavailable'", (phase,)).fetchone()[0]
        if used + (EXTERNAL_DEV if phase == "development" else 0) >= CAP[phase]:
            raise ValueError("phase session cap reached")
        active = db.execute("SELECT count(*) FROM attempts WHERE status='reserved'").fetchone()[0]
        if active >= 2:
            raise ValueError("active session cap reached")
        db.execute("INSERT INTO attempts(phase,id,status,started) VALUES(?,?,'reserved',?)", (phase,c["id"],stamp()))
    return True


def evidence_tree(repo):
    # Preserve only regular project files; never follow symlinks or junctions.
    result = {}
    for base, dirs, names in os.walk(repo, followlinks=False):
        base = Path(base)
        dirs[:] = [d for d in dirs if d != ".git" and (base/d).resolve() == base/d]
        for name in names:
            p = base / name
            if p.is_file() and p.resolve() == p and p.stat().st_size <= 4_000_000:
                result[p.relative_to(repo).as_posix()] = p.read_bytes().hex()
    return result


def trial(m, c):
    verify(m)
    original = inputs(c["family"], c["rep"])
    phase = m["phase"]
    private = STORE / phase / c["id"]
    private.parent.mkdir(exist_ok=True)
    # CLI sees a fresh detached project, with no path back to the evaluator in git metadata.
    with tempfile.TemporaryDirectory(prefix="ascent-task-") as tmp:
        repo = Path(tmp).resolve()
        install(repo, c, original, m)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        if not reserve(m, c):
            return
        start = time.monotonic()
        details = {}
        status = "setup_error"
        try:
            private.mkdir()
            cmd, env = prepare(c["provider"], m["models"][c["provider"]], private, repo)
            status = execute(cmd, env, repo, private, PROMPT, start + m["seconds"])
            stream = (private / "events.jsonl").read_bytes()
            events = []
            for line in stream.splitlines():
                try:
                    ev = json.loads(line)
                    if isinstance(ev, dict):
                        events.append(ev)
                except ValueError:
                    pass
            final, calls, tokens = transcript(c["provider"], events)
            details.update(tokens=tokens, events_sha256=digest(stream), tool_executions=len(calls))
            from scoring import skill_access
            details["skill_access_observed"] = skill_access(events, calls)
            if status == "completed":
                if (not final or any(e.get("type") in ("turn.failed", "error") or
                                     (e.get("type") == "result" and e.get("is_error")) for e in events)):
                    status = "invalid_transcript"
                else:
                    details["score"] = score(c["family"], c["rep"], repo, original, final, calls)
            raw = canonical(evidence_tree(repo))
            (private / "project.json").write_bytes(raw)
            details["project_sha256"] = digest(raw)
        except Exception as exc:
            status = "setup_error"
            (private / "failure.txt").write_text(repr(exc), encoding="utf8")
        finally:
            # Copied subscription credentials never enter the retained evidence.
            home = private / "home"
            if home.exists():
                shutil.rmtree(home)
            with connect() as db:
                db.execute("UPDATE attempts SET status=?,ended=?,elapsed=?,evidence=? WHERE phase=? AND id=?",
                           (status, stamp(), round(time.monotonic()-start,3),json.dumps(details),phase,c["id"]))
                if details.get("score",{}).get("critical_review"):
                    db.execute("INSERT OR IGNORE INTO flags VALUES(?,?)", (phase,"critical evidence review"))
            print(c["id"], status, flush=True)


def run(args):
    if not args.subscription_only:
        raise ValueError("explicit --subscription-only attestation required")
    m = frozen(args.phase)
    verify(m)
    with connect() as db:
        done = {r[0] for r in db.execute("SELECT id FROM attempts WHERE phase=?", (args.phase,))}
        if db.execute("SELECT 1 FROM flags WHERE phase=?", (args.phase,)).fetchone():
            raise ValueError("critical evidence review pending")
    todo = [c for c in m["cells"] if c["id"] not in done and (not args.provider or c["provider"] == args.provider)]
    if args.limit:
        todo = todo[:args.limit]
    def lane(provider):
        for c in todo:
            if c["provider"] == provider:
                trial(m, c)
                with connect() as db:
                    status = db.execute("SELECT status FROM attempts WHERE phase=? AND id=?", (args.phase,c["id"])).fetchone()
                    if not status or status[0] in ("cli_error","setup_error","invalid_transcript"):
                        break
    if args.workers == 1:
        for c in todo:
            trial(m,c)
            with connect() as db:
                row = db.execute("SELECT status FROM attempts WHERE phase=? AND id=?", (args.phase,c["id"])).fetchone()
            if not row or row[0] in ("cli_error","setup_error","invalid_transcript"):
                break
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lane, PROVIDERS))


def main():
    from analysis import report
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["dry-run","freeze","run","report","unavailable"])
    parser.add_argument("--phase", choices=list(CAP), default="final")
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--codex-model", default="gpt-5.4")
    parser.add_argument("--claude-model", default="claude-sonnet-4-6")
    parser.add_argument("--seconds", type=int)
    parser.add_argument("--workers", type=int, choices=(1,2), default=2)
    parser.add_argument("--provider", choices=PROVIDERS)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--subscription-only", action="store_true")
    parser.add_argument("--reason", choices=["subscription_unavailable","host_unavailable","access_unavailable","critical_hold"])
    args = parser.parse_args()
    args.seconds = args.seconds if args.seconds is not None else (120 if args.phase == "development" else 600)
    if not 1 <= args.seconds <= 600 or (args.limit is not None and args.limit < 1):
        parser.error("invalid budget")
    if args.action == "dry-run":
        m = manifest(args, args.phase)
        print(json.dumps(m, indent=2))
        return
    with exclusive():
        init()
        if args.action == "freeze":
            freeze(args)
        elif args.action == "run":
            run(args)
        elif args.action == "unavailable":
            if not args.provider or not args.reason:
                parser.error("--provider and --reason required")
            m = frozen(args.phase)
            with connect() as db:
                for c in m["cells"]:
                    if c["provider"] == args.provider:
                        db.execute("INSERT OR IGNORE INTO attempts(phase,id,ended,status,evidence) VALUES(?,?,?,'unavailable',?)",
                                   (args.phase, c["id"], stamp(), json.dumps({"reason": args.reason})))
        else:
            m = frozen(args.phase)
            with connect() as db:
                rows = [dict(r) for r in db.execute("SELECT * FROM attempts WHERE phase=?", (args.phase,))]
            if args.phase == "final" and len(rows) != len(m["cells"]):
                raise ValueError("final outcomes sealed until all assigned cells are terminal")
            print(json.dumps(report(m, rows), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError) as error:
        sys.exit(str(error))
