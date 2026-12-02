# Changelog

## 1.1.0

- Add opt-in structural chain/diamond reconstruction with endpoint checks; default rewrite rules unchanged.


## 1.0.0

- Hash graph semantics consistently with equality, including identities.
- Keep rewrite-state identity structural rather than semantic or print-based.
- Cache rewrite-state hashes and formatted text; deduplicate neighbors and frontier states.
- Rebuild replacement ancestors using the actual operators and reject unequal rewrites.
- Return the best encountered term and a first-discovery path; stop when the exact structural target is found. Iteration budgets now count unique expansions. Paths and tie-breaking can differ from 0.x.
- Correct the doctest runner's exit status and add regression tests.

No claim of a global optimum or benchmarked speedup is made. Terms must not be mutated while cached or used as hash keys. PyPI publishing is separate from this source version bump.

- Preserve executable worked examples, full intermediate rewrite paths, neighbor enumeration and the distinction between printed and structural equality in the documentation.
