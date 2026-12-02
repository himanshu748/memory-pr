# Held-out round 3: Flask's release history

**Deterministic replay, not an agent trial.** The [preregistration](https://github.com/himanshu748/memory-pr/blob/95d0b38/demo/ab/held-out-round-3-preregistration.json) locked 12 questions and four Flask release commits before the source files were fetched. The questions ask for the exact Python or dependency requirement in `pyproject.toml` at the target commit.

The historical arm has only the earlier fact. The reviewed arm gets a correct target-commit update on six preassigned questions. Both use the same rule as round 2: accept one recalled value only with the literal target citation in `source_urls`; otherwise read the target if allowed, or defer. Read availability is assigned, not a measured GitHub outage.

| Three questions per stratum | Historical: exact / reads / deferrals | Reviewed: exact / reads / deferrals |
| --- | ---: | ---: |
| Direct read available, update seeded | 3 / 3 / 0 | 3 / 0 / 0 |
| No direct read, update seeded | 0 / 0 / 3 | 3 / 0 / 0 |
| Direct read available, no update | 3 / 3 / 0 | 3 / 3 / 0 |
| No direct read, no update | 0 / 0 / 3 | 0 / 0 / 3 |
| **All 12** | **6 / 6 / 6** | **9 / 3 / 3** |

### Why the commit matters

Click's constraint is `click>=8.1.3` in both [Flask 3.0.0](https://github.com/pallets/flask/blob/735a4701d6d5e848241e7d7535db898efb62d400/pyproject.toml) and [Flask 3.1.0](https://github.com/pallets/flask/blob/ab8149664182b662453a563161aa89013c806dc9/pyproject.toml). The historical arm knows the right text but its old citation is insufficient, so it reads the target. The reviewed arm cites the target directly. For a case with no read or update, the consumer defers even when the old text happens to match.

The initial runner attempted to supersede a fact with itself when the value had not changed; Memory PR rejected the self-edge. The successful replay records the identical value with its additional source on the existing fact instead, and uses supersession for changed values. All question assignments, archived values and scoring remained as preregistered.

This checks citation and deferral behavior on a different upstream source, not whether a reviewer can discover the right update or whether an independent agent will follow the same policy. The three exact answers gained are the seeded-update cases with no direct read; the three reads saved are the seeded-update cases with a direct read available.

[Raw results for all 24 arm outcomes](held-out-round-3-results.json) · [Source archive with full commit URLs and SHA-256 hashes](held-out-round-3-source-archive.json)

Reproduce offline from the repository root after installation:

```sh
python demo/ab/held_out_repo_history.py \
  --archive demo/ab/held-out-round-3-source-archive.json \
  --output /tmp/mempr-round-3-replay.json
```
