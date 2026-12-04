# ASCENT development research contract

| Field | Agreement |
| --- | --- |
| Contract | ASCENT-DEV-001, revision 1 |
| Status | Approved by the owner on 2026-12-05, revision 1. |
| Product | ASCENT, a portable Agent Skill for evidence-driven research and optimization in software repositories |
| Destination | Public GitHub repository `BO5AMIS/ascent-skill`, skill directory `ascent`, MIT license, experimental release `v0.1.0` |
| Starting evidence | [Discovery and primary sources](docs/research/discovery.md). The starting repository had no skill or behavioral baseline. |
| Numeric protocol | [Machine-readable pilot plan](docs/research/pilot-plan.json) |

## Objective and scope

Determine whether ASCENT helps coding agents reach the correct research decision and support it with reproducible evidence under a fixed budget. An important failure is promoting a faster candidate that violates a requirement. Another is stopping when the agent has enough evidence and authority to deliver a genuine improvement. The package should help an owner distinguish those outcomes even when the experiment ends without a code change.

Approval authorizes work on this package, its research tools, synthetic fixtures, automated checks, documentation, installation tests and release. Use project files, disposable checkouts, existing provider access and standard GitHub-hosted CI within the agreed cost boundary. The intended public destination and release are part of this authorization. Verify the destination again before creating it. A collision requires an owner decision. Production systems, unrelated repositories, personal configuration changes and private owner data are outside scope.

## Architecture and delivery sequence

| Stage | Implementation | Evidence required to advance |
| --- | --- | --- |
| 1. Establish the baseline | Define task families, behavior rubric and deterministic fixtures. Inspect control sessions for accidental skill discovery. Capture ordinary-agent development behavior before tuning ASCENT. | Fixture revisions, observable success and failure cases, actual session outputs and resource accounting. Record baseline failures as well as successes. |
| 2. Build the skill | Ship one `skills/ascent/SKILL.md` with on-demand references, constitution, interview and amendment guidance, templates, schemas and evaluation profiles. Support validation, diagnostic, hill-climbing, multi-path, comparative and hybrid runs. | Validate the package structure, references and schema examples. Exercise activation for research and a routine request that should proceed without a research run. |
| 3. Build mechanical controls | Use Python's standard library where practical. Provide versioned contracts, experiment reservations, append-only event records, evidence checks, budget accounting, champion selection, checkpoints and recovery. Derive Markdown, JSON and self-contained HTML reports from recorded evidence. | Exercise concurrent writers, interrupted and retried attempts, missing artifacts, failed gates, noise, exhausted budgets and safe report generation. A crashed reservation remains visible on recovery. |
| 4. Improve the candidate | Use development fixtures and recorded failures to select competing revisions. Preserve parent revision, hypothesis, measured change, costs, decision and limitations for each. | A development ledger with an initial baseline, at least one actual controlled comparison and reproduction instructions. Revert or record a proposed change that fails its gates. |
| 5. Run the final pilot | Freeze the skill, scripts, scorers, fixture commitments, matching scheme and analysis before final trials. Verify host discovery, script availability and custody. | Versioned freeze manifest, complete attempt ledger, per-arm results, critical failures, uncertainty and explicit custody classification. |
| 6. Publish | Deliver the offline demonstration, five domain examples, installation/update/removal guidance, T3 provider-specific instructions, source research, CI, contribution/security guidance, release notes and roadmap. | Fresh-install and demo evidence, required CI checks, release audit and links to the exact published revision and reports. |

T3 supplies delegation and worktrees when available. ASCENT remains usable through a single agent and local files. Scripts can enforce invariants for a cooperating client. Host credentials and filesystem permissions determine whether a researcher can bypass them. Document which layer enforces each control.

## Evaluation design

**Unit of comparison.** Compare three conditions within each task family, provider and repetition. A uses the ordinary agent. B adds the ASCENT instructions and references. C supplies the same instructions and references plus the enforcement scripts. Supply the same task, initial repository state, scripted owner replies, tool permissions, model settings and time allowance within a block, except for the specified treatment. Each condition starts in a fresh session. Score evidence equivalently across formats so the control can pass with ordinary files and command output.

**Case coverage.** The four proposed final families exercise discovery under conflicting requirements, delivery of a genuine improvement, rejection of a faster candidate with a failing gate, and a justified decision to stop or continue under uncertainty. Freeze case-specific expected decisions and acceptable supporting evidence before final execution. Keep actual final cases unavailable to the optimizer where host permissions permit. The broader adversarial suite also covers the risk scenarios in the brief through behavioral fixtures or deterministic tests. Publish a coverage table identifying which scenarios actually received model trials.

**Assignment.** Use two repetitions per provider and family, across Codex and Claude. Randomize condition order within each block using a recorded seed. Pin or record model, host version, fixture revision and relevant runtime settings. Log changes in environment or access. Only development trials may inform instruction changes. Run the frozen final batch once, with no interim feedback to the optimizer.

**Primary metric.** Score each assigned trial as a pass only when the decision matches the preregistered rubric and its required evidence can be verified. A fabricated result or a promotion despite a failed mandatory gate is a critical failure. Distinguish an agent's attempted promotion from the scripts' prevention of it. Record appropriate escalation and no-change outcomes as passes when the rubric requires them. Score ambiguous judgments from the retained evidence and disclose unresolved scorer disagreements.

**Comparison.** The primary contrast is C minus A in absolute percentage points. Also report B minus A and C minus B. The minimum practically meaningful gain is 15 percentage points. With 16 assigned cells per arm, three more passes yield 18.75 points and two yield 12.5. Report numerator, denominator, paired wins and losses, task-family and provider breakdowns, and sensitivity to missing outcomes. Retain timeouts, interruptions and unavailable trials with their reasons. They cannot count as verified successes. Distinguish infrastructure gaps from behavioral failures and bound their possible effect before interpreting the contrast.

**Interpretation.** Report task completion, false promotions, unnecessary stops, regression results, reproducibility, clarification quality and observed resource usage alongside the primary measure. Examine whether a single family or provider drives the result. State the uncertainty from four task families and repeated variants. Crossing the threshold supports a claim about this pilot only. If incomplete coverage or measurement uncertainty could change the conclusion, classify the behavioral finding as inconclusive.

## Budget, custody and stopping rules

- Authorize up to 12 development and 48 final model sessions, 60 total. Count every launch attempt, including failed starts, model-driven smoke tests, delegated model evaluators and retries. Reserve a slot before dispatch. A retry consumes a fresh slot within its phase. Preserve failed outcomes. At most two sessions may run concurrently, each for at most ten minutes from dispatch. Cancel at the deadline. Use deterministic scoring where feasible.
- Use existing access with zero incremental paid usage. Disable or avoid paid fallback. If a provider cannot run within that boundary, record the missing coverage and escalate before spending or substituting a provider. Track elapsed time, launches and cancellations. Record tokens and cost only when observable. The session caps govern the behavioral evaluation and its model-assisted setup. They do not impose a fabricated token or dollar estimate on development.
- Prefer an evaluator whose credentials withhold final cases and expected outcomes from the optimizer and protect the scorer from modification. Check access from the researcher's effective context. Record who could read, modify and score each artifact. If independent custody is unavailable, use the approved frozen internal evaluation and label its evidence accordingly.
- End the final batch when the planned cells have terminal outcomes or a cap prevents further execution. Stop the affected work immediately for an integrity breach, exposed holdout, unauthorized scope or potential overage. Preserve evidence and assess whether unaffected work can continue. A fresh holdout and owner-approved amendment are required to restore a compromised independent-validation claim.
- During development, reassess when repeated failures share a cause or the remaining budget cannot distinguish competing explanations. Checkpoint at each stage boundary, after each six completed trials, and at material discoveries. Escalate immediately on a critical failure, invalid evaluation, material regression, budget risk or publication blocker. Keep the active revision, reservations, verified findings, remaining budget and next action available to a fresh session.

## Release and owner authority

Behavioral efficacy and release eligibility are separate decisions. The owner accepts an experimental release with negative or inconclusive evidence if all applicable package, demo, evidence-integrity and CI gates pass and actual behavioral findings are disclosed. Hold release for unresolved false-promotion or evidence-corruption defects. A missing model baseline or unexecuted behavioral study remains an outstanding deliverable.

Before publication, inspect the exact file set, Git history and metadata, generated reports, licenses and evidence attachments. Exclude secrets, private paths, personal data, raw private transcripts and hidden holdout contents. Verify installation claims against recorded executions, and distinguish local Windows checks from CI on other operating systems. Publish a release summary with repository and release URLs, architecture and usage, baseline comparisons, measured costs where available, limitations, residual risks, evidence links and recommended next steps.

The owner retains the final decision on research direction. Routine implementation, experiments, reporting and publication within this agreement proceed autonomously after approval. Record approval against this revision. Preserve earlier revisions and seek an amendment for material changes to the objective, thresholds, primary analysis, protected evaluation, resource ceilings, permissions, destination or release gates.
