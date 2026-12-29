# Review skill and workflow checks

Verify the [reference collection](../../reference/review.md) before reproducing the tests.

- `verify.py` compares SDK samples, skill loading, authoring checks, two layers of manifest validation and Waza schema shape. It also measures a direct operation and the typed workflow. It fails on errors in the selected path. Use `--strict` to fail on any listed difference too. Inspect the observations even on success. The Waza example is a schema-checked mock configuration. Its grader was checked locally with matching and nonmatching output. No Waza CLI or model run is claimed.
- `scan_learn.py` reads each package separately with the SDK. It records the original validator verdict, then tests the validator against a disposable copy that omits the compatibility line only. That diagnostic copy must never be used as a skill or promoted. A load checks discovery and readable instructions. It does not test remote links, authentication or tool behavior.
- Inspect release-specific latency as a local observation. One warm-up precedes the recorded trials at each size, order alternates, and graph construction is outside the timer. A single run on one machine does not rank SDK releases.
