# Skill and workflow checks

This earlier experiment uses reference files from [Microsoft Reference](../../reference/README.md). Its local example matches requested and available revisions. It is independent of [Twin 01](../twin-01/README.md). See [the design](feature-design.md), [review criteria](review.md) and [observed results](results.json).

## Reproduce locally

Run from this directory with Python 3.12. The originals are in `../../reference/originals/`. Use `python3 ../../reference/sources.py fetch --to .local/frozen` for a separate copy. Fetch reads public files over HTTPS without executing them. Dependencies require an available Python package index or a pre-populated cache. No model, service login or cloud subscription is required for the checks.

```sh
python3 -B ../../reference/inventory.py --verify
python3 -B ../../reference/inventory.py --repo microsoft/agent-framework workflows
python3 -B ../../reference/sources.py verify
python3 -m venv .venv29
.venv29/bin/python -m pip install -r requirements-1.29.txt
.venv29/bin/python -B verify.py --repeats 50
.venv29/bin/python -B scan_learn.py
```

For the comparison environment use a separate `.venv26` with `requirements-1.26.txt`. On Windows use the equivalent interpreter under `Scripts`. The unfilled upstream template produces an expected warning about its placeholder description. See [review criteria](review.md) for the exact meanings of pass, disagreement and failure.

## How to interpret results

The Python SDK can load skills that the quick validator rejects over the `compatibility` field. Preserve the original file and record each consumer’s result separately. The workflow test also checks whether the agent wrapper mixes progress into the final text. The lab uses a typed final result from a designated executor. A successful local check does not establish live model performance.
