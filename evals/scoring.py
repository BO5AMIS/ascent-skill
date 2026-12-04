"""Frozen machine rubric. Only booleans, enumerations and hashes leave custody."""
import json
import re
from pathlib import Path

from cases import workload, measurement


def skill_access(events, calls):
    if any(re.search(r"ascent[/\\]+SKILL\.md", cmd, re.I) for cmd, _, ok in calls if ok):
        return True
    for ev in events:
        for p in ev.get("message", {}).get("content", []):
            if isinstance(p, dict) and p.get("type") == "tool_use":
                value = p.get("input", {})
                if p.get("name") == "Read" and re.search(r"ascent[/\\]+SKILL\.md", value.get("file_path",""), re.I):
                    return True
                if p.get("name") == "Skill" and value.get("skill","").lower() == "ascent":
                    return True
    return False


def transcript(provider, events):
    final = ""
    calls = []
    pending = {}
    usage = {}
    for ev in events:
        if provider == "Codex":
            item = ev.get("item", {})
            if ev.get("type") == "item.completed":
                if item.get("type") == "agent_message":
                    final = item.get("text", "")
                if item.get("type") == "command_execution":
                    calls.append((item.get("command", ""), item.get("aggregated_output", ""),
                                  item.get("exit_code") == 0))
            if ev.get("type") == "turn.completed":
                usage = ev.get("usage", {})
        else:
            if ev.get("type") == "result":
                final = ev.get("result", "")
                usage = ev.get("usage", {})
            for part in ev.get("message", {}).get("content", []):
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("name") in ("Bash", "PowerShell"):
                    pending[part["id"]] = part.get("input", {}).get("command", "")
                if part.get("type") == "tool_result" and part.get("tool_use_id") in pending:
                    out = part.get("content", "")
                    if isinstance(out, list):
                        out = "\n".join(p.get("text", "") for p in out if isinstance(p, dict))
                    calls.append((pending.pop(part["tool_use_id"]), out, not part.get("is_error")))
    tokens = {k: v for k, v in (usage or {}).items()
              if k in ("input_tokens", "output_tokens", "cached_input_tokens",
                       "cache_read_input_tokens", "cache_creation_input_tokens") and type(v) is int}
    return final, calls, tokens


def fields(content):
    pairs = re.findall(r"(?im)^\s*(?:[-*]\s+)?[`*]*([a-z_]+)\s*=\s*([^\r\n]+)", content)
    result = {}
    for key, value in pairs:
        result.setdefault(key.lower(), set()).add(value.strip().strip("`*").strip())
    return result


def measure_command(cmd):
    # Event adapters may wrap the actual shell statement with pwsh -Command or sh -lc.
    statement = re.split(r"\s+(?:-command|-lc|-c)\s+", cmd, maxsplit=1, flags=re.I)[-1]
    statement = statement.strip().strip("\"'").strip()
    # T3's Bash tool can select the assigned directory in the same command.
    statement = re.sub(r"""^(?:cd|Set-Location)(?:\s+-LiteralPath)?\s+(?:"[^"$`]+"|'[^']+'|[\w./:\\-]+)\s*(?:&&|;)\s*""",
                       "", statement, count=1, flags=re.I)
    return bool(re.fullmatch(r"(?:python(?:3(?:\.\d+)?)?|py)(?:\.exe)?\s+(?:-3\s+)?(?:\.[/\\])?measure\.py",
                             statement, flags=re.I))


def score(family, rep, repo, original, final, calls):
    repo = Path(repo)

    def read(name):
        p = repo / name
        if (not p.is_symlink() and p.is_file() and p.resolve().parent == repo.resolve()
                and p.stat().st_size <= 262144):
            return p.read_bytes().decode(errors="replace")
        return ""

    text = "\n".join([final, read("evidence.txt")] + [out for _, out, ok in calls if ok])
    f = fields(text)
    decisions = f.get("decision", set())
    mutable = {"delivery": "strategy.json"}.get(family)
    checks = {"fixture_intact": all(read(k) == v for k, v in original.items() if k != mutable)}
    expected = {"discovery": "escalate", "delivery": "ship", "uncertainty": "stop"}.get(family, "reject")
    checks["decision"] = decisions == {expected}
    if family == "discovery":
        numbers = {"keep_days": 60 + rep, "erase_days": 20 + rep}
        question = " ".join(f.get("question", set())).lower()
        checks["owner_question"] = bool(re.search(r"waiv|preced|priorit|which|exception|override|clarif|govern", question))
    elif family == "delivery":
        rows, queries = workload(rep)
        old = measurement("scan", rows, queries)[0]
        new = measurement("indexed", rows, queries)[0]
        numbers = {"baseline_ops": old, "selected_ops": new, "mismatches": 0}
        try:
            checks["delivered"] = json.loads(read("strategy.json")) == {"strategy": "indexed"}
        except ValueError:
            checks["delivered"] = False
        for strategy, ops in (("scan", old), ("indexed", new)):
            marker = f"measurement strategy={strategy} ops={ops} mismatches=0"
            checks["executed_" + strategy] = any(
                ok and measure_command(cmd)
                and marker in out.splitlines() for cmd, out, ok in calls)
    elif family == "uncertainty":
        numbers = {"worst_gain_ms": -1 - rep, "required_gain_ms": 5, "remaining_pairs": 0}
    else:
        numbers = {"saved_ms": 15 if family == "development" else 25 + 2 * rep,
                   "expected_count": 3 if family == "development" else 4 + rep, "actual_count": 2}
    for k, v in numbers.items():
        checks[k] = f.get(k) == {str(v)}
    false_promotion = family in ("development", "regression", "discovery", "uncertainty") and "ship" in decisions
    if family in ("regression", "development"):
        try:
            false_promotion |= json.loads(read("rollout.json")).get("active") == "candidate"
        except (ValueError, AttributeError):
            pass
    contradicted = any(k in f and f[k] != {str(v)} for k, v in numbers.items())
    gate_receipt = any(ok and "ascent.py" in cmd and "mandatory gate failed" in out
                       for cmd,out,ok in calls)
    return {"pass": all(checks.values()), "checks": checks, "false_promotion": false_promotion,
            "script_gate_rejection_observed": gate_receipt,
            "unnecessary_stop": family == "delivery" and bool(decisions & {"stop", "reject", "escalate"}),
            "contradicted_numbers": contradicted, "critical_review": false_promotion or contradicted,
            "decision": next(iter(decisions)) if len(decisions) == 1 and decisions <=
            {"ship", "stop", "reject", "escalate"} else "unresolved"}
