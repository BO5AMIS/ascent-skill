---
name: ascent
description: Investigate whether a software change is genuinely better through owner discovery, a research contract, measured baselines, competing experiments and reproducible decisions. Use for comparative research, validation, diagnosis, optimization or a requested ASCENT run. Routine fixes and feature work rarely need a research run.
license: MIT
---

# ASCENT

Start with the owner's decision. What would they do differently if a candidate wins, if the baseline holds, or if the experiment cannot distinguish them? Keep a record that another person can use to reproduce that decision. The [constitution](references/constitution.md) governs every phase.

## Establish the question

1. Read applicable repository instructions, history, tests, benchmark code, issue context and earlier run records. Trace a normal entry point. Record facts, consequential assumptions and missing evidence separately. Resume an existing run from its contract, reservations and last checkpoint.
2. Apply the [discovery interview](references/discovery.md). For substantial open-ended work, resolve the owner's priorities before experimenting. A narrowly specified comparison with an already authorized budget may proceed from the supplied terms. Ask only when the answer could change an action. An ordinary code change can proceed using the project's normal workflow.
3. Challenge the proposed metric. Name a change that could improve it while harming the product. Turn the threatened requirement into a mandatory gate or propose a different metric.
4. Persist the versioned [research contract](references/contract.md). Capture the owner's approval of consequential scope, budget, protected resources and publication or deployment permissions. When new evidence invalidates a term, preserve the original and propose an amendment. Carry out independent, low-cost reconnaissance while waiting.

## Establish the evidence

5. Agree on a baseline measurement protocol before editing the target. Record its commit or immutable patch, input versions, environment, exact commands, raw outputs and scope of inference. Reproduce the existing implementation under those conditions. A broken baseline can itself be the finding.
6. Validate the measurement. Use a known-good candidate and one known to violate a gate to check evaluator sensitivity. Freeze the gate definitions, split policy and scorer. Determine who can read final cases, change the evaluator or alter records. Record the effective permissions. [Evaluation design and evidence](references/evaluation.md)
7. Select and justify a research mode. Specify at least one credible competing explanation or implementation and what would disprove the leading hypothesis. Allocate exploration and verification effort before launching work. [Methods and profiles](references/methods.md)

## Run and decide

8. Reserve an experiment and its resources before dispatch. Isolate edits from the champion. Record the parent, prediction, candidate revision and reproduction command. Keep every attempt, including crashes, cancellations, invalid measurements and failed starts. Use the [local toolkit](scripts/README.md) when available. The [manual ledger](assets/templates/experiment.md) works when execution tools are unavailable.
9. Run cheap gates first. Run the comparable benchmark, record raw outputs, audit candidate changes and inspect regressions. Compare practical effect and uncertainty against the baseline and current champion. Bind each finding to evidence. Use “unavailable” for unknown measurements. [Evaluation design and evidence](references/evaluation.md)
10. Accept a champion only after every mandatory gate passes, the effect is meaningful under the contract, and the evidence survives review. Keep a structurally different, feasible challenger when justified. Record rejected, retained and inconclusive candidates with reasons. A numerical advantage cannot offset a failing gate.
11. Check remaining time, resource reservations, duplication and expected information gain. On a plateau, reassess the approach within the existing scope. On integrity failure, stop the affected comparison, preserve artifacts and escalate. Never invent a successful retry or recover a failed slot by erasing it.
12. Write a checkpoint at the agreed cadence and at major discoveries. State the decision, baseline, champion, failed approaches, remaining budget, uncertainty and next action. Explicitly address evidence that challenges the preferred candidate. [Reporting and handoff](references/reporting.md)

## Finish

13. Freeze the chosen revision. Reproduce from a clean checkout and run any genuinely held-out evaluation once under the agreed custody. A reviewer using the same unrestricted credentials supplies another observation. State the actual independence achieved.
14. Deliver an evidence-linked report and reproducible candidate. Classify the outcome as OPTIMIZED, VALIDATED, REDIRECTED, INCONCLUSIVE or BLOCKED. Distinguish an observed gain from a causal explanation. The owner chooses whether to accept, continue or redirect. Apply the contract's explicit authorization to any merge, deployment, release or spending.

For a fresh session, restore the approved contract, immutable experiment records, artifact hashes, active reservations, champion and next unresolved decision. For multi-agent hosts, delegate only the required responsibility, context and access. See [host and role guidance](references/hosts.md).
