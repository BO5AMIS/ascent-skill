"""Transactional append-only storage and the research decision rule."""
import contextlib
import math
import sqlite3
import statistics
import time
from pathlib import Path

from protocol import Invalid, canonical, digest, fingerprint, parse


@contextlib.contextmanager
def database(directory, create=False):
    root = Path(directory)
    if create:
        root.mkdir(parents=True, exist_ok=True)
    path = (root / "ascent.sqlite3").resolve()
    db = sqlite3.connect(path.as_uri() + ("?mode=rwc" if create else "?mode=rw"),
                         uri=True, isolation_level=None, timeout=30)
    try:
        db.execute("PRAGMA synchronous=FULL")
        yield db
    finally:
        db.close()


@contextlib.contextmanager
def transaction(db, write=True):
    db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def setup(db):
    if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
        raise Invalid("run already initialized or database is occupied")
    db.execute("CREATE TABLE events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, "
               "hash TEXT NOT NULL UNIQUE)")
    db.execute("CREATE TABLE blobs(hash TEXT PRIMARY KEY, bytes BLOB NOT NULL)")
    for table in ("events", "blobs"):
        for action in ("UPDATE", "DELETE"):
            db.execute(f"CREATE TRIGGER protect_{table}_{action} BEFORE {action} ON {table} "
                       "BEGIN SELECT RAISE(ABORT, 'immutable record'); END")


def save_blob(db, raw):
    hash_value = digest(raw)
    db.execute("INSERT OR IGNORE INTO blobs VALUES (?,?)", (hash_value, raw))
    return hash_value


def blob(db, hash_value):
    row = db.execute("SELECT bytes FROM blobs WHERE hash=?", (hash_value,)).fetchone()
    if not row or digest(row[0]) != hash_value:
        raise Invalid(f"missing or corrupt stored artifact: {hash_value}")
    return row[0]


def append(db, event, **fields):
    last = db.execute("SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
    record = dict(fields, seq=(last[0] + 1 if last else 1), prev=last[1] if last else None,
                  event=event, at=time.time())
    db.execute("INSERT INTO events VALUES (?,?,?)",
               (record["seq"], canonical(record), fingerprint(record)))
    return record


def replay(db):
    events, attempts = [], {}
    head = baseline = champion = None
    streak = 0
    for seq, body, event_hash in db.execute("SELECT seq,body,hash FROM events ORDER BY seq"):
        record = parse(body)
        if (seq != len(events) + 1 or record["seq"] != seq or record["prev"] != head or
                fingerprint(record) != event_hash):
            raise Invalid("event chain integrity failure")
        events.append(record)
        head = event_hash
        event = record["event"]
        if event == "reserved":
            attempts[record["id"]] = dict(record, state="reserved")
        elif event == "evaluating":
            attempts[record["id"]].update(state="evaluating", submission=record)
        elif event == "finished":
            attempts[record["id"]].update(state="finished", receipt=record)
            if record["decision"] == "baseline":
                baseline = champion = record["id"]
            if record["decision"] == "promoted":
                champion = record["id"]
                streak = 0
            elif attempts[record["id"]]["kind"] == "candidate":
                streak += 1
    if not events or events[0]["event"] != "initialized":
        raise Invalid("missing initialization")
    init = events[0]
    if fingerprint(init["contract"]) != init["contract_digest"]:
        raise Invalid("contract digest mismatch")
    return dict(events=events, attempts=attempts, head=head, baseline=baseline,
                champion=champion, streak=streak, init=init, contract=init["contract"])


def snapshot(state):
    budget = state["contract"]["budget"]
    attempts = state["attempts"]
    now = time.time()
    active = [a["id"] for a in attempts.values() if a["state"] != "finished"]
    checkpoint = next((e for e in reversed(state["events"]) if e["event"] == "checkpoint"), {})
    champion = attempts.get(state["champion"], {})
    return dict(contract_id=state["contract"]["id"], revision=state["contract"]["revision"],
                contract_digest=state["init"]["contract_digest"], head=state["head"],
                baseline=state["baseline"], champion=state["champion"],
                champion_candidate=champion.get("candidate"),
                champion_median=champion.get("receipt", {}).get("median"),
                next_action=checkpoint.get("next_action"), last_checkpoint=checkpoint.get("seq"),
                active=active, expired=[i for i in active if now >= attempts[i]["deadline"]],
                attempts_used=len(attempts), attempts_remaining=budget["max_attempts"]-len(attempts),
                concurrency_remaining=budget["max_concurrent"]-len(active),
                seconds_remaining=max(0, state["init"]["at"] + budget["run_seconds"]-now),
                nonimproving_streak=state["streak"],
                plateau=state["streak"] >= state["contract"]["plateau_after"])


def reserve(db, args):
    state = replay(db)
    attempts, contract = state["attempts"], state["contract"]
    request = dict(kind=args.kind, candidate=args.candidate, hypothesis=args.hypothesis,
                   parent=args.parent, request_key=args.request_key)
    if not args.candidate.strip() or not args.hypothesis.strip():
        raise Invalid("candidate and hypothesis must be nonempty")
    if args.request_key:
        for a in attempts.values():
            if a.get("request_key") == args.request_key:
                if any(a[k] != v for k, v in request.items()):
                    raise Invalid("request key already used for different reservation")
                return state["events"][a["seq"] - 1]
    status = snapshot(state)
    if min(status["attempts_remaining"], status["concurrency_remaining"],
           status["seconds_remaining"]) <= 0:
        raise Invalid("budget exhausted (attempts, concurrency, or run deadline)")
    if args.kind == "baseline" and (state["baseline"] or status["active"]):
        raise Invalid("a baseline already exists or an attempt is active")
    if args.kind == "candidate" and not state["baseline"]:
        raise Invalid("establish a verified baseline first")
    if args.parent is not None and not any(
        a["candidate"] == args.parent and a["state"] == "finished" for a in attempts.values()
    ):
        raise Invalid("parent must identify a finished candidate or baseline")
    budget = contract["budget"]
    deadline = min(time.time() + budget["attempt_seconds"],
                   state["init"]["at"] + budget["run_seconds"])
    return append(db, "reserved", id=len(attempts)+1, **request, deadline=deadline,
                  champion_at_reservation=state["champion"],
                  duplicate_candidate=any(a["candidate"] == args.candidate for a in attempts.values()))


def grade(observation, contract):
    metric = contract["metric"]
    if not isinstance(observation, dict) or observation.keys() != {"metric", "samples", "gates"}:
        raise Invalid("invalid evaluator output fields")
    if observation["metric"] != metric["name"]:
        raise Invalid("evaluator reported the wrong metric")
    samples = observation["samples"]
    if (not isinstance(samples, list) or len(samples) < metric["min_samples"] or
            not all(type(v) in (int, float) and abs(v) <= 1e100 and math.isfinite(v)
                    for v in samples)):
        raise Invalid("insufficient or invalid metric observations")
    gates = observation["gates"]
    if not isinstance(gates, dict) or gates.keys() != set(contract["gates"]):
        raise Invalid("evaluator must return every contracted gate exactly once")
    if not all(type(v) is bool for v in gates.values()):
        raise Invalid("gate observations must be boolean")
    return all(gates.values())


def compare(observation, reference, metric):
    scores, prior = observation["samples"], reference["samples"]
    delta = statistics.median(scores) - statistics.median(prior)
    if metric["direction"] == "minimize":
        delta = -delta
        gap = min(prior) - max(scores)
    else:
        gap = min(scores) - max(prior)
    prior_median = statistics.median(prior)
    relative = 100 * delta / abs(prior_median) if prior_median else None
    return dict(median_gain=delta, relative_gain_percent=relative, conservative_gain=gap,
                meaningful=gap >= metric["min_effect"])


def finish_record(db, state, attempt, decision, reason, **details):
    submission = attempt.get("submission")
    return append(db, "finished", id=attempt["id"], contract_digest=state["init"]["contract_digest"],
                  decision=decision, reason=reason, reference_champion=state["champion"],
                  evaluator_sha256=state["contract"]["evaluator"]["sha256"],
                  result_hash=submission["result_hash"] if submission else None,
                  artifact_hashes=submission["captured"] if submission else [],
                  elapsed_seconds=max(0, time.time() - attempt["at"]), **details)


def decide(db, state, attempt, obs):
    ok = grade(obs, state["contract"])
    metric = state["contract"]["metric"]
    details = dict(observation=obs, median=statistics.median(obs["samples"]), comparisons={})
    verified_hashes = set()
    for key in ("baseline", "champion"):
        if state[key]:
            prior_attempt = state["attempts"][state[key]]
            for hash_value in prior_attempt["submission"]["captured"]:
                if hash_value not in verified_hashes:
                    blob(db, hash_value)
                    verified_hashes.add(hash_value)
            details["comparisons"][key] = compare(obs, prior_attempt["receipt"]["observation"], metric)
    duplicate = next((a["id"] for a in state["attempts"].values()
                      if a["state"] == "finished" and a.get("receipt", {}).get("observation")
                      and a["submission"]["evidence_key"] == attempt["submission"]["evidence_key"]), None)
    details["duplicate_of"] = duplicate
    if not ok:
        decision, reason = "rejected", "mandatory gate failed"
    elif time.time() >= attempt["deadline"]:
        decision, reason = "expired", "attempt deadline elapsed"
    elif attempt["kind"] == "baseline":
        decision, reason = "baseline", "baseline passed all gates"
    elif duplicate:
        decision, reason = "retained", "previously evaluated evidence"
    elif all(c["meaningful"] for c in details["comparisons"].values()):
        decision, reason = "promoted", "cleared both references by the minimum effect"
    else:
        decision, reason = "retained", "observed range does not clear minimum effect"
    return finish_record(db, state, attempt, decision, reason, **details)
