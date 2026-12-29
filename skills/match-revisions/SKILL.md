---
name: match-revisions
description: Compare two lists of versioned identifiers to find exact matches and missing revisions. Use for coverage checks when a newer or older version cannot substitute for a requested one.
---

# Match revisions

Accept a nonempty list of distinct requested keys and a list of eligible keys. Use the same scope for both. If scope is unclear, ask for it before comparing lists.

Use exact, case-sensitive equality of the whole key. Preserve request order in both lists. Report unserved requests even when none match. Do not substitute other revisions or infer permission to use a match.

Return one JSON object with arrays named `found` and `missing`. See [examples](references/examples.md) for a stale revision and an empty offer.
