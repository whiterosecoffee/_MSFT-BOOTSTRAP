# Review a change

1. Check the scope and its local index. A Learn listing, an implementation and a successful test are separate facts. Preserve original listing names and record redirects, archived sources and license gaps.
2. Run the three read-only commands below in a Git checkout. Inspect any tree, revision, file-set or byte mismatch before continuing. A source archive can verify included files and inventories, but lacks the parent Git index.
3. For application changes, copy the verified source to a temporary workspace, reproduce the unmodified control, then run the candidate with the same inputs. Include a failure case and a deliberately changed behavior. Compare requests and rendered results separately.
4. Check for external effects and skipped cases. Report the tested surface and scope of any performance measurement. Archive status, current support, live model quality and portability require their own evidence.
5. Review a candidate update in isolation. Update the affected pin, inventory, changes in provenance and results together. Preserve previous snapshots through Git history.

```sh
python3 -B bootstrap/catalog.py
python3 -B reference/inventory.py --verify
python3 -B reference/sources.py verify
```

[Learn updates](bootstrap/README.md) · [Source maintenance](reference/review.md) · [Client comparison](compatibility/twin-01/README.md) · [Skill evaluation](compatibility/skills-lab/review.md)
