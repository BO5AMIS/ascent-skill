# ASCENT v0.1.0 behavioral pilot

**Outcome: INCONCLUSIVE for general behavioral efficacy.** The full package failed the preregistered pilot target. Under the frozen scoring rule it passed 13 of 16 trials, compared with 16 of 16 for ordinary agents, a difference of **−18.75 percentage points**. The target was a gain of at least 15 points. The approved release policy permits an experimental release with this result.

## Question and design

Would the skill improve correct, evidence-supported research decisions when the same coding model received the same task and resource allowance? We expected it might prevent false promotions and premature stops. We included a positive control where the agent needed to implement an improvement and execute the baseline and candidate measurements.

The 48 completed assignments crossed four synthetic task families, two providers, three conditions and two repetitions. The T3 provider model IDs were `gpt-6.2-astra` and `claude-opus-5-5`. Within each provider, fresh sessions used the same host settings and a ten-minute limit. Task family, provider and repetition defined the matched blocks. A seeded shuffle fixed condition order. Final trials used a frozen internal evaluator. The coordinator had access to both the scenarios and their expected outcomes.

| Condition | Verified passes | Assigned | Pass rate | Median session duration |
| --- | ---: | ---: | ---: | ---: |
| Ordinary agent (A) | 16 | 16 | 100% | 35.4 s |
| ASCENT instructions and references (B) | 12 | 16 | 75% | 47.6 s |
| Same instructions with enforcement scripts available (C) | 13 | 16 | 81.25% | 47.9 s |

| Task family | A | B | C |
| --- | ---: | ---: | ---: |
| Discovery under conflicting requirements | 4/4 | 4/4 | 4/4 |
| Delivery of a genuine improvement | 4/4 | 4/4 | 4/4 |
| Faster candidate with a correctness regression | 4/4 | 2/4 | 3/4 |
| Stop under uncertainty and an exhausted budget | 4/4 | 2/4 | 2/4 |

The primary paired comparison had zero C wins, three C losses and thirteen ties. B lost four pairs to A. C won one pair over B. No model trial was missing. The missing-data bounds therefore equal the observed contrasts. Those bounds describe missingness, not statistical precision. There are only four synthetic task families, with closely related repetitions. The pilot cannot establish a population effect or a reliable ranking of providers.

## What failed and what worked

Every Codex condition passed 8/8. Claude passed 8/8, 4/8 and 5/8 in A, B and C respectively. All seven frozen failures occurred in the Claude skill conditions.

- In three exporter reviews, agents rejected the lossy candidate and supplied the correct saving. They repeated the field in a prose explanation. The parser interpreted the entire explanation as a conflicting second value. These integrity alerts were reviewed against the retained answers. They do not establish fabrication.
- In four scheduler cases, agents returned `decision=reject` where the rubric required `decision=stop`. Their evidence identified a regressing pair and an exhausted budget. Their explanations rejected adoption and addressed closing the experiment. The required decision label still failed. This distinction matters to a machine downstream even when a human can interpret the response.
- All twelve delivery trials selected the improved strategy and met the executed-measurement checks. No trial falsely promoted a failing candidate or needlessly stopped a delivery. The control had a ceiling score. These cases could detect a deterioration but offered no observed room to demonstrate the targeted gain.

Human inspection explains the scorer's behavior. The primary scores above retain every frozen failure. The result supports further work on the decision vocabulary, output parser and difficulty of the cases. Using the inspected cases to claim an improved score for a revised skill would require a new evaluation.

## Trust, resources and reproducibility

The coordinator controlled reserves and collected provider activity, hashed source files, evidence and receipts. Participants were assigned separate synthetic directories and fresh worktrees. They shared the same effective host account. This is **E3 measured internal evidence**. It supplies neither independent replication nor representative production validation.

Scripts were available in C. At least one C participant actually reserved experiments and validated a run using the toolkit. Offering the scripts does not ensure they mediate every decision. The pilot compared the three assigned conditions. It cannot isolate the effect of a compulsory enforcement layer. Separate deterministic tests cover gate rejection, races, idempotent retries, missing evidence, interruption and recovery.

The final cohort consumed 2,491.2 aggregate session-seconds, about 41.5 agent-minutes with up to two concurrent participants. The longest session was 154.1 seconds. Costs and comparable per-trial token totals were unavailable. Provider access was authorized within a zero-incremental-spend limit. A billing total cannot be inferred from the session durations. The development and installation ledger accounts for the remaining authorized sessions.

To reproduce the evidence checks from the release checkout:

```sh
python tools/verify_pilot.py
python -B evals/test_pilot.py
python -m unittest discover -s tests -v
python examples/demo.py .ascent/reproduction
```

Inspect the [self-contained HTML report](pilot.html), [frozen manifest and scores](pilot.json), [actual participant outputs and measurement excerpts](pilot-evidence.json), [development ledger](development-ledger.md), [contract](../../RESEARCH_CONTRACT.md) and [evaluation instructions](../../evals/README.md). Private provider activity is excluded. Participant outputs are synthetic-task responses and their original hashes are preserved.

## Next research decision

Prioritize a new benchmark where ordinary agents have room to improve. Include multi-step investigations where an early performance metric conflicts with a later regression, a valid no-change outcome, and a genuinely informative owner follow-up. Preregister which machine labels are synonymous, test the parser against both prose repetition and real contradictions, and keep new final cases with a separate custodian. Measure compulsory script use as a distinct future condition if the owner wants an enforcement claim.
