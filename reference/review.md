# Maintain the reference collection

Run from this directory. Use [the source lock](sources.lock.json) to select an entry and [the baseline](baseline.lock.json) to verify its local files.

- `inventory.py --verify` reconstructs Git trees from the path, object ID and mode in each compressed JSONL partition. A raw entry stores these three values in that order. It also checks catalog entry points, submodule URLs and, in a Git checkout, the recorded Git links against the pinned revisions. This verifies inventory identity independently of downloading every blob.
- `sources.py verify` checks the exact file set and SHA-256 digests. `fetch` fills missing files and refuses to replace unexpected bytes. The original license and notice files are part of this check.

## Updating one source


1. Use `python3 sources.py drift` on a networked Git client. It compares the recorded default branches to GitHub without updating files. Exit 0 means unchanged, 1 means differences and 2 means at least one lookup failed. The connected GitHub API is another way to resolve the exact default branch and commit. Check releases separately from HEAD.
2. To inspect an existing pin, run `python3 sources.py checkout MicrosoftDocs/mcp ../../upstream-cache`. It fetches a detached single revision outside the project. Each repository stays independent. A large repository can require substantial disk space.
3. To stage a new pin, verify its full SHA against the official repository and obtain a separate checkout containing it. Run `python3 stage.py MicrosoftDocs/mcp ../../candidate-checkout FULL_COMMIT_SHA ../../review-output` with a fresh output directory. It uses Git objects, ignores working-tree edits, writes the path delta, a replacement partition and a proposed source entry. For materialized sources it recomputes selected asset hashes. Missing files block the proposed asset list. Inspect new relevant files, licensing, renamed paths, branch changes and release notes manually. The Learn skills subtree includes new files automatically.
4. Review each added, moved or changed file before use. Keep the current locks and frozen copy intact. In an isolated candidate, replace only the selected repository keys and update the corresponding Git link, partition, catalog paths, date and reviewed entry points. For included files, fetch into a fresh directory with `sources.py fetch --to .local/candidate`, verify the bytes and apply the reviewed file changes to `originals/`. Recheck sample bytes against each claimed SDK release. Update the release pins, dependencies and tests if needed.
5. Reproduce the unmodified control, rerun affected tests and check the composite output. Compare contrary cases and the plain implementation. Record regressions, unresolved differences and the person responsible for any acceptance. Promote reviewed changes together. Revert by selecting the previous lock, partition and snapshot.

No scheduler, connection, deployment or spending permission is installed. The local candidate builder expects trusted repository attribution from the caller.
