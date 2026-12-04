# Discovery and challenge

Read repository instructions, architecture, recent changes, source, tests, benchmarks, past optimization records and known debt. Check whether a prior claim came from a representative environment. Make a small table of verified facts with source, assumptions with consequences, and gaps with an owner or a way to measure.

Ask at most ten initial questions. Use fewer when the owner or repository already resolved a topic. Prioritize the questions whose answers can reverse a decision. Cover the objective and motivation, measurable success, competing priorities and gates, scope, data, representative cases, budget, autonomy and escalation where still unknown. For a costly choice, explain the trade-off and give a recommendation the owner can accept.

For example, a checkout team might ask for a faster payment confirmation. Existing tests show the endpoint must retain idempotency. Measure retries and ask which latency percentile matters under peak load. If the owner asks to skip reconciliation while calling payment integrity mandatory, explain the contradiction and propose testing a cache that preserves reconciliation. Perform cheap unrelated inspections while that question is open.

Follow up when a contradiction or a new fact changes the experiment. Classify each open issue as blocking, important but manageable, low risk or resolved. Stop questioning once the owner can authorize a credible comparison. Record delegated assumptions with their consequences. For a small review with supplied inputs, evaluate those inputs directly, state the limited scope and report what additional evidence would change the decision.
