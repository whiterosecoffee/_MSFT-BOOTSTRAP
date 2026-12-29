# Microsoft application twin

Read the [compatibility guidance](../AGENTS.md), [state](state.json), [feature design](feature-design.md) and [repository review](../../review.md). Keep public application definitions here. Private records, service access, approval and registration belong to their respective owners.

1. Start from a specific obligation, input or observed difference. Look up its identity in [objects.json](objects.json) or run `audit.py --trace`. Follow parents for purpose and incoming dependencies for the comparison set.
2. Prefer a change to one field or operation. Declare a new variant in state with its input and output before implementing it. Edit the smallest source definition in [design.json](design.json), [fields.json](fields.json) or the relevant generator. Retain failing evidence and both original revisions.
3. Rebuild and test as described in the [runbook](README.md). Review generated changes and use the matching owner model to check any proposed return. Treat a changed interface or writer as a review point.
4. Record the measured boundary, counterexample and next decision. Keep simulation, successful registration and live acceptance separate. A candidate handoff carries no authority.
