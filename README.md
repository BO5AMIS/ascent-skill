# ASCENT

ASCENT is an Agent Skill for deciding whether a software change is genuinely better. Give it a research question and it guides a coding agent through owner discovery, baseline measurement, controlled experiments and a decision backed by reproducible evidence.

For example, a batching change can make fewer calls by dropping duplicate records. ASCENT treats preservation of every record as a mandatory gate. Its offline demo evaluates that change alongside a batching policy that preserves every occurrence. You can inspect the rejected candidate as well as the winner.

**v0.1.0 is experimental.** In 48 matched synthetic trials, ordinary agents passed 16/16, ASCENT instructions passed 12/16, and the full package passed 13/16. All conditions delivered the genuine improvement and avoided false promotion. The measured failures involved decision labels and repeated numeric fields. [Pilot results and actual outputs](docs/research/pilot.md)

## Try it

Use Python 3.10 or newer. From the cloned repository, run:

```sh
python examples/demo.py .ascent/demo
```

On Windows use `py -3 examples/demo.py .ascent/demo`. Open `.ascent/demo/report.html` for the comparisons and receipts. The same directory contains Markdown, JSON and a local ledger. The demo uses deterministic synthetic data and requires no account, network service or paid API.

## Use it in a repository

Copy the complete `skills/ascent` folder into your target project's `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Start a fresh session in the target repository. In Codex, mention `$ascent`. In Claude Code, invoke `/ascent`. For example:

> Use ASCENT to decide whether increasing our batch size reduces dispatches without losing records. Show the baseline and keep the evidence for any candidate you reject.

T3 uses the selected provider's discovery mechanism. Start a Codex or Claude session in the target project and use its provider-specific invocation. For hosts that accept file context, explicitly request the workflow in the installed SKILL.md. See [installation, update and removal](docs/installation.md).

## What happens during a run

The agent inspects the repository and interviews the owner about decisions the code cannot resolve. They agree on a versioned contract covering metrics, mandatory gates, scope, budget and stopping conditions. The agent measures the baseline, freezes the evaluator, explores competing approaches and reports every attempt. A valid result may be a verified improvement, a validated baseline, a redirection, an inconclusive comparison or a documented blocker.

```mermaid
flowchart TD
  O[Owner and research question] --> C[Approved contract and baseline]
  C --> H[Competing hypotheses]
  H --> R[Reserved experiment in isolated checkout]
  R --> E[Evaluator and mandatory gates]
  E --> L[Evidence ledger and decision]
  L -->|Budget remains| H
  L --> F[Final reproduction and owner report]
```

The portable skill contains the research procedure, optional references, templates and scripts. The host supplies model execution, worktrees and permissions. An embedded SQLite file gives the optional local toolkit transactional reservations and recovery without a database service. Use the manual ledger when a host can read instructions but cannot run scripts.

## Set limits and inspect findings

Start with the [owner contract template](skills/ascent/assets/templates/contract.md) and [executable example contract](skills/ascent/assets/example-contract.json). Set the attempt cap, maximum concurrency, per-attempt and total elapsed time, gate names, metric direction, minimum useful gain and minimum sample count. Agree separately on any cost, token, CPU/GPU or permissions limit that the host must enforce. A failed or interrupted attempt consumes its reservation.

The [CLI guide](skills/ascent/scripts/README.md) includes reservation, evaluation, recovery and report commands. Review `status` for the current champion and available budget. Use `report --format json` for the full event history. Compare the raw evidence, evaluator hash and decision receipt before accepting a candidate.

## Evidence and limits

The toolkit runs a pinned, owner-trusted evaluator and stores hashed inputs and decisions. All contracted gates must pass. The default numerical rule compares observed ranges and requires a meaningful gain against both the original baseline and the current champion. A model or human with unrestricted write access can replace a local ledger. Independent validation requires a real access boundary and protected cases.

The local numerical rule handles one primary metric. The skill also supports qualitative evaluation and constrained multi-objective comparisons through the contract and human-reviewed evidence. Four synthetic task families can test a narrow behavior claim. Broader efficacy and production impact require separate evidence.

Read the [development research](docs/research/discovery.md), [approved pilot contract](RESEARCH_CONTRACT.md), [research examples](docs/examples.md) and [contribution guide](CONTRIBUTING.md). ASCENT is distributed under the [MIT license](LICENSE).
