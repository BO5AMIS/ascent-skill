# Reports and handoffs

At every attempt reserve an ID before execution, then append a terminal event and supporting evidence. Recover orphaned reservations by checking the worker and host first. Record interruption or cancellation after confirming its status. Retain the slot's resource charge. Never overwrite old observations.

Checkpoint at the agreed cadence, usually after five to ten experiments and at material discoveries. Include original baseline, current verified champion, absolute/relative effect, counts by decision, important failures, new risks, budget spent and remaining, current strategy and owner decisions. Surface integrity failures, invalid data, contradictions, significant regressions, scope changes, unexpected discoveries and exhausted budgets immediately through an authorized channel or at the next interaction.

For a final report include an executive decision, goal, assumptions, contract and amendments, methods, original baseline, candidate comparison, complete experiment history, successes, failures and surprises. Explain statistical and practical significance, independent validation and its limits, regressions/security, maintenance impact, evidence quality, resource use, limitations, reproduction steps, next actions and references. Add human interpretation to the toolkit's generated tables. Record the outcome:

- **OPTIMIZED** requires meaningful verified improvement and passing gates.
- **VALIDATED** means the baseline met requirements against the alternatives actually tested.
- **REDIRECTED** identifies evidence for a different objective or bottleneck.
- **INCONCLUSIVE** means the comparison could not settle the question.
- **BLOCKED** identifies a material dependency that prevents safe or meaningful continuation.

Preserve a private evidence archive. Before sharing a report inspect filenames, commands, paths, metadata, output and referenced artifacts for sensitive content. Exclude hidden cases. Keep redacted copies distinct from originals and document redactions. Publish only under the owner's authorization.

Use the [portable experiment schema](../assets/experiment.schema.json) to annotate a mechanical receipt with the source revision, commands, provenance and human findings. Store each annotation under its reserved ID and preserve earlier versions. Positive gain means improvement in the contracted direction. The toolkit divides by the absolute reference median for relative gain and records an unavailable percentage when it is zero.

On handoff include contract version, champion, competing candidates, rejected hypotheses, verified findings, unresolved reservations, remaining budget and next priority. A new session should reconcile durable records before dispatching work.
