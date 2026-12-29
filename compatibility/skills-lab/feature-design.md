# One capability, two execution paths

## Decision

The same small operation may be useful across different hosts. Determine whether a specific host preserves its input, output, scope and failure behavior at an acceptable cost. Keep four facts separate.

| Layer | Input | Output | Evidence that would disprove compatibility |
|---|---|---|---|
| Knowledge | A vetted source and revision | A reference or procedure | Outdated, missing or unrelated guidance |
| Skill | A task and narrow description | Instructions available to the selected host | Wrong trigger, missing resource or metadata rejection |
| Function | Validated, scoped data | A typed result | Wrong version, dropped item or unjustified default |
| Workflow | Bound operations and a run ID | One designated result | Progress treated as final, duplicate output or wrong run |

The supplied example is an exact revision match. With requested keys kit@2 and box@3, an available kit@1 cannot satisfy kit@2. Keep both the matched and missing keys in request order. The skill describes this contract. The Python function implements it. Neither a successful load nor the deterministic tests establish that a model selects the skill correctly.

## Interface

- The caller validates scope and the input schema before binding. A Request carries an opaque run ID, demand, eligible keys and a bounded payload. The generic function expects distinct nonempty identifiers. Revision syntax belongs to the caller.
- The first executor computes a partition and emits an intermediate progress signal. A locally selected function takes Parts and returns a dictionary. The default returns the partition. For a compound test the caller can bind another reviewed function with build(project).
- The terminal reader accepts one output from finish with a typed Result bound to that run. Explicitly test that text, duplicates, a missing final output, a wrong sender and a different run fail. The caller checks the returned dictionary against its own expected output and schema.
- Store a receipt per requirement with the input revision, source versions, candidate, expected and observed values, verdict, timing and next action. Keep unverified evidence unknown. A match in a synthetic test supports further review.

## Choosing the next layer

Use a function when the decision is completely defined by structured input. Add a workflow for routing or explicit boundaries. Use a skill for reusable judgment or instructions. Use an agent only when the decision needs model judgment and a meaningful comparison is available. Treat a DTDL export as a separate representation test. Model relationships alone cannot prove correct execution.

For model trials, freeze a fresh set of matched tasks, with and without the skill. Include off-topic requests, a stale revision, missing evidence and a valid alternate phrasing. Measure correct activations, missed activations, false activations, exact result quality, latency, cost and unexpected effects separately. A missed protective condition blocks adoption even if speed improves. Do not use the demonstration answers as unseen evaluation cases.
