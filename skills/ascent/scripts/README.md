# ASCENT local research toolkit

ASCENT records a frozen research contract, reserves attempts before dispatch, evaluates captured evidence, and compares each eligible candidate with the baseline and current champion. The CLI uses Python 3.9+ and its standard library. It stores each run in a local SQLite file named `ascent.sqlite3`. Use a filesystem that supports SQLite locking and journaling.

## Run the offline example

From the repository root in PowerShell, use a fresh directory for `$run`. On Unix, use `python3` in place of `py -3` and substitute paths for the PowerShell variables.

```powershell
$cli = "skills/ascent/scripts/ascent.py"
$assets = "skills/ascent/assets"
$run = "batch-demo"
py -3 $cli init --run $run --contract "$assets/example-contract.json"
py -3 $cli reserve --run $run --kind baseline --candidate serial --hypothesis "Measure individual dispatches"
py -3 $cli finish --run $run --id 1 --result "$assets/example-result.json"
py -3 $cli reserve --run $run --kind candidate --candidate grouped --parent serial --hypothesis "Four items per dispatch"
py -3 $cli finish --run $run --id 2 --result "$assets/example-candidate-result.json"
py -3 $cli checkpoint --run $run --next-action "Review the measured batch policy"
py -3 $cli validate --run $run
py -3 $cli report --run $run --format markdown
```

The pinned evaluator checks every occurrence in order on workloads of 12, 13 and 14 items. The baseline uses 12, 13 and 14 dispatches. Grouping uses 3, 4 and 4. The median gain is 9 dispatches. The smallest observed separation is 8 dispatches, above the contracted minimum of 2. The receipt promotes attempt 2.

## Command reference

```text
ascent.py init --run DIR --contract FILE
ascent.py reserve --run DIR --kind {baseline,candidate} --candidate NAME --hypothesis TEXT [--parent NAME] [--request-key KEY]
ascent.py finish --run DIR --id N --result FILE
ascent.py status --run DIR
ascent.py checkpoint --run DIR [--next-action TEXT]
ascent.py recover --run DIR [--id N --reason TEXT]
ascent.py validate (--contract FILE | --result FILE | --run DIR)
ascent.py report --run DIR [--format {json,markdown,html}] [--out NEWFILE]
ascent.py extract --run DIR --sha256 HEX --out NEWFILE
```

- **init** validates the contract, hashes the approved evaluator beside the contract file, and stores its bytes and the canonical contract in a new ledger. Existing runs reject reinitialization. Amend a contract by approving a new revision and initializing a new run. Preserve the old run for comparison.
- **reserve** returns a numeric `id`, an absolute Unix `deadline`, and the champion at reservation. The first verified attempt must be a baseline. A failed baseline can be retried with a fresh reservation. A candidate may cite any finished candidate name as its parent. An optional request key makes an identical reservation request idempotent, including concurrent requests. A fresh launch or retry needs a fresh slot. Duplicate names are recorded.
- **finish** receives a schema-valid submission, stores its artifact bytes, claims the attempt, runs the pinned evaluator for completed submissions, and appends a terminal receipt. Repeating the same terminal submission returns that receipt. A malformed submission produces a CLI error and leaves a reserved attempt available for correction. Missing files, mismatched hashes, absent evidence, invalid evaluator output and evaluator failure yield an `unverified` receipt. A failed mandatory gate yields `rejected`. Terminal decisions also include `baseline`, `promoted`, `retained`, `expired`, `failed`, `cancelled` and `interrupted`. Read `decision` to determine the research outcome.
- **status** shows active and expired IDs, charged and remaining slots, remaining wall time and concurrency, baseline, champion, last checkpoint, next action and plateau indicator. **checkpoint** appends the current state and handoff action. An explicit checkpoint is appropriate at a stage boundary or material discovery.
- **recover** lists outstanding reservations and interrupted evaluation claims. After checking the worker has stopped, use `--id N --reason TEXT` to close one as interrupted. It remains charged. Every retry uses a new reservation. An identical recovery action returns the same receipt.
- **validate** checks the bundled JSON Schema vocabulary, portable paths and referenced file hashes for a document. For a run it checks SQLite integrity, the event hash chain, the canonical contract and submission digests, and archived evidence and evaluator bytes. Standalone document validation resolves external files. Run validation reads the archived copies and does not execute the evaluator.
- **report** defaults to Markdown on stdout. JSON includes the full event stream. Markdown and self-contained HTML include attempt summaries, comparisons, failed gates, evidence hashes, the frozen contract, receipts and checkpoints. `--out` requires a new path. Review free-text summaries and hypotheses for disclosure before sharing.
- **extract** writes an archived artifact or the pinned evaluator to a new file by SHA-256. Reconstruct relative evidence paths from the receipt's submission in the JSON report. Re-evaluate by passing that evidence manifest to the extracted evaluator on stdin from the reconstructed evidence directory.

The CLI prints JSON on stdout except for report rendering. Successful recording exits 0, including negative or inconclusive research outcomes. Invalid input, exhausted capacity, integrity errors and filesystem errors exit 2. Argument syntax errors print argparse usage. All timestamps and elapsed durations use seconds. The toolkit records observed elapsed time, attempts and terminal outcomes. The caller tracks external provider usage where observable.

## Contract and evidence protocol

Use the adjacent `assets/contract.schema.json` and `assets/result.schema.json` for editor or external validation. The CLI reads those schemas at runtime. It additionally checks path portability, case-insensitive path collisions, file availability, byte sizes and hashes. JSON input rejects duplicate properties and non-finite numbers. The canonical digest is SHA-256 of Python JSON with sorted keys, ASCII escaping and compact separators. Artifact hashes cover original bytes.

The contract pins one approved Python evaluator by its exact file hash. It sets the scalar metric name, unit, direction, minimum absolute effect, minimum sample count, mandatory gates, attempt count, concurrency, per-attempt seconds, run seconds and plateau length. The example evaluator and its protected workload fit in one file. A reproducible custom evaluator should contain or verify its fixed workload and compute gates and measurements from the submitted artifact. An evaluator that simply echoes researcher-supplied scores defeats this trust boundary.

A result supplies `version`, an `outcome` of `completed`, `failed` or `cancelled`, a free-text `summary`, and `evidence` entries with `path` and `sha256`. Completed work requires at least one artifact to receive a measurement. A failed or cancelled attempt may submit an empty evidence array. Each path is relative to the result file's directory. Use forward slashes, ASCII letters and digits, spaces, dots, underscores and hyphens. The reader rejects absolute paths, dot components, reserved Windows device names, trailing dots or spaces, linked or reparse components, nonregular files, files over 16 MiB, and bundles over 64 MiB.

`finish` launches the archived evaluator with the same Python interpreter in isolated mode. Its working directory contains the captured evidence, reproduced under the declared relative paths. Stdin is a UTF-8 JSON object with a single `evidence` array identical to the submission's. On success the evaluator must exit 0 and return exactly one JSON object on stdout, for example

```json
{"metric":"dispatches","samples":[3,4,4],"gates":{"preserve_occurrences":true}}
```

Every contracted gate must appear with a literal boolean. The metric name must match. Each numeric sample must be finite with magnitude at most 1e100. The evaluator must return at least the contracted sample count. Only the evaluator can supply observations. A researcher-supplied trust flag, metric or gate field in a result fails schema validation.

## Decision and recovery rules

The first fully evidenced, gate-passing baseline becomes the initial champion. Each candidate is compared under the write lock with both the baseline and the champion at completion. For minimization, the conservative gain is the reference minimum minus the candidate maximum. For maximization it is the candidate minimum minus the reference maximum. Both gains must meet the frozen minimum effect. Reports also give the signed improvement in medians. Overlapping ranges, insufficient effects and previously evaluated artifact content retain the champion. The range test is a conservative decision heuristic and makes no statistical confidence claim.

The duplicate indicator compares sets of captured content hashes across evaluated attempts. The plateau indicator counts consecutive terminal candidates without promotion, including rejected or interrupted attempts. It signals a point to revisit the research plan. The contract owner decides whether to stop.

SQLite transactions serialize charging, claims and champion decisions. The evaluator runs outside the write transaction so independent attempts can proceed. A crash before submission leaves a reservation. A crash during evaluation leaves a durable claim and snapshot. The deadline applies at admission to evaluation and at promotion. External dispatch and cancellation remain the host's responsibility. Expired claims continue to consume concurrency until explicitly closed. Use one local run per phase when phases have separate budgets.

The event chain links canonical record hashes. SQLite triggers reject updates and deletes to recorded events and blobs. These controls assume cooperating clients and a trusted host clock. An account with write access to the database can replace it or rewrite its chain. Independent custody requires separate filesystem permissions or an externally retained checkpoint digest. Python isolated mode controls imports. The evaluator still runs with the current account's permissions. Pin and review its source before initializing a run.

## Mechanical checks

```powershell
py -3 -B skills/ascent/scripts/test_ascent.py -v
```

These checks use temporary directories and include real subprocess contention. They exercise promotion, gate failure, overlapping measurements, receipt retries, missing artifacts, invalid paths, budget exhaustion, interrupted evaluation, recovery, export and report escaping.
