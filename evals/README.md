# Behavioral evaluation

The versioned research contract defines the primary outcome and resources. The release experiment uses four small synthetic task families, two models, two repetitions, and three conditions. The control can provide evidence in an ordinary file. Both skill conditions include the identical instructions and references. The full condition also makes scripts, schemas and templates available. Installation gives the participant access to these resources. Actual execution of a script is a separate observation.

## Offline reproduction

Run `python -B evals/test_pilot.py` for deterministic fixture, scorer, process-tree and budget tests. Run `python -B evals/pilot.py dry-run` to inspect the CLI-adapter study design without launching a model. The published final evaluation uses the T3 adapter; these adapters have different host conditions.

## Repeating the T3 pilot

Use a fresh local Git clone, available providers and an approved budget. Keep the scoring checkout and private evidence away from participants. In the release run the coordinator and participants used the same account, with instructions limiting participants to distinct temporary projects. The resulting evidence has internal custody. Distribute only the task directory, ideally using filesystem restrictions when available.

1. Run `python -B evals/t3_pilot.py freeze`. It commits a manifest to the local research database inside Git's private directory. The manifest hashes the skill, operational scripts, fixtures and scorer, and fixes the seeded order.
2. Call `python -B evals/t3_pilot.py reserve` before each launch. Dispatch the printed prompt to the specified provider using a fresh T3 worktree with the recorded model and settings. Keep the host task handle and deadline. The reservation cap is two concurrent participants. Each may run for ten minutes from dispatch. The host coordinator must cancel it at that deadline.
3. On a terminal notification, collect the final message, completed shell commands, stdout and known exit status from T3 activity. Normalize the command events into a private JSON object with `calls` as arrays of command, output and a success Boolean. Include `model`, `elapsed_seconds`, `final`, and any measured `tokens`. Record `skill_access_observed` from available activity and disclose limitations in what the host exposes. Exclude internal reasoning. Participant decisions remain in their own evidence.txt. Keep this archive private.
4. Run `python -B evals/t3_pilot.py close --id CELL --trace PRIVATE_TRACE.json`. For an interrupted or unstarted assignment supply the corresponding terminal status. Preserve the original reservation. Inspect a flagged critical incident for evidence integrity, then document the disposition without changing the frozen scorer. During a handoff reconcile running cells with host tasks before dispatching more.
5. After all 48 cells have terminal outcomes, run `python -B evals/t3_pilot.py report`. Keep the machine score, including plausible false negatives. Describe human review separately. The original release used Codex with high reasoning effort and the Claude provider's default effort. A new host or model revision forms a new cohort.

The opt-in CLI adapter has its own `freeze`, `run --subscription-only`, `report` and `unavailable` entry points. Check subscription access, effective permissions and discoverability in development before freezing a final cohort. Development smoke tests in this project identified host-specific limitations in that adapter. Use synthetic data, avoid copying sensitive account state into a shared directory, and clean up any interrupted temporary credential copies before reusing a machine.
