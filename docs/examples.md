# Research examples

## Runnable synthetic batching experiment

Run `python examples/demo.py .ascent/demo` from a checkout with Python 3.10 or newer. On Windows use `py -3 examples/demo.py .ascent/demo`. Supply a new directory on a second run. Open its report.html or inspect report.json and the underlying ledger. Every result comes from executing the pinned evaluator on three fixed input sizes. The metric is the number of dispatches, with preservation of every input occurrence as a mandatory gate. This model of batching makes no latency claim.

The [recorded demo receipts](research/demo-receipts.json) retain the baseline, loser and promoted candidate from a real Windows execution. The [portable annotation](research/demo-experiment.json) records the effect, gates, method, provenance and limitation for the accepted policy.

## Illustrative requests

| Field | Owner's decision | Controlled comparison | Gate or limit |
| --- | --- | --- | --- |
| Algorithms | Adopt a new range lookup? | Compare answers with a simple oracle on seeded interval queries. Count comparisons on held-out shapes. | Identical inclusive endpoint semantics, including empty ranges. |
| Runtime | Change connection pooling? | Replay the same synthetic request distribution in randomized paired blocks. Measure p95 and memory under identical limits. | Healthy retries and bounded connections under loss. |
| UI and UX | Change a checkout form? | Observe task completion and actual errors on mobile and desktop. Retain screenshots, interaction traces and consented human feedback where available. | Keyboard completion, accessible names and existing billing behavior. |
| Architecture | Split a persistence interface? | Make the same maintenance change in both branches. Compare affected modules, recovery steps and dependency direction. | Round-trip existing data and rollback support. |
| Agent workflow | Add a reviewer before promotion? | Randomize matched requests across frozen variants, score from execution traces, and disclose shared custody. | No fabricated results, hidden-case exposure or unauthorized work. |

These five requests illustrate how to design a run. The batch demo and development pilot have separate measured evidence.
