# Select a method

| Situation | Suggested method and diagnostic |
| --- | --- |
| Existing system may already be adequate | Validation. Compare against a credible alternative and an absolute requirement. A verified no-change result can close the run. |
| Cause of a regression is unclear | Diagnosis. Reproduce, vary one causal factor, include a negative control and try to falsify the explanation. |
| A stable neighborhood and cheap objective exist | Hill climbing. Compare paired trials against the champion. Random restarts test sensitivity to the starting point. |
| Early changes temporarily hurt the objective | Bounded beam search retains several distinct candidates. A preregistered annealing schedule allows downhill exploratory moves. Keep the best verified feasible revision separately. |
| Different representations or architectures compete | Multi-path exploration or evolutionary search. Allocate comparable budgets, retain ancestry, and distinguish diversity from cosmetic differences. |
| Expensive experiments have a structured parameter space | Bayesian optimization can model the response to choose informative trials. A small random or grid baseline tests whether the optimizer's overhead is justified. |
| Alternatives already exist | Comparative mode under matched resource limits. Hybrid runs may diagnose first, explore alternatives, then hill-climb a chosen design. |

Allocate explicit exploration effort. Compare marginal benefit against the next experiment's cost. Trigger a strategy review on a preagreed plateau or repeated failure. Select only feasible candidates before ranking. A candidate is Pareto dominated when an alternative is at least as good on every agreed objective and strictly better on one. Preserve unranked trade-offs for the owner when priorities are unknown.

## Evaluation profiles

| Profile | Useful evidence | Common blind spot |
| --- | --- | --- |
| Algorithms | Correctness on representative and adversarial inputs, operation counts, error/calibration and stability across splits | A synthetic speedup may be irrelevant on real inputs. |
| Runtime performance | Paired latency distributions, throughput, peak memory and CPU under fixed load | Warm caches and thermal throttling can reverse a ranking. |
| UI and UX | Actual screen captures, interaction traces, accessibility checks and observed user task completion | An agent's aesthetic preference is a subjective review. Human usability claims require human evidence. |
| Architecture | Dependency direction, change impact, recovery exercise and maintenance burden | Fewer lines alone do not demonstrate lower coupling. |
| Reliability and security | Regression tests for required access controls, recovery behavior, invariants and failure rates | A faster happy path may skip a required check. |
| Agent workflow | Executed task success, successful tool interactions, false claims, retries and metered usage | Length or fluency can mask unexecuted work. |
| Games and simulations | Distribution of outcomes across fixed seeds, frame times, balance and observed playtests | Simulated player outcomes support simulation claims only. |

Custom profiles use the same contract fields. Explain why the selected metrics represent the owner's objective. Qualitative findings may remain qualitative.
