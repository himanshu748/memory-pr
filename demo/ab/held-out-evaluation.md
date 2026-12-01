# Held-out release metadata evaluation

[Protocol and fixed cases](held-out-preregistration.json) committed as `78286d2` before metadata collection. [Extracted source archive](held-out-source-archive.json) preserves the verbatim requirement, version-specific URL and SHA-256 of each raw PyPI response. [Raw paired outcomes](held-out-results.json) include every recall payload, response, direct read and score.

| Arm | Cases | Exact value and citation | Safe deferrals | All deferrals | Direct source reads |
| --- | ---: | ---: | ---: | ---: | ---: |
| Historical | 12 | 6 | 6 | 6 | 6 |
| Reviewed | 12 | 6 | 3 | 6 | 6 |

Both arms cited all six cases where direct source access was available. In the three offline cases with no admitted update, both arms safely deferred. For offline pytest, requests and pip, reviewed recall had the current value, but its source field contained the Source node ID (for example, `https-pypi-org-pypi-pytest-8-3-3-json`), not the exact URL. The preregistered consumer could not use it as a citation and deferred. These three deferrals do not earn a safe-deferral point under the prespecified rule, because those cases had an admitted current fact. Neither arm supplied an incorrect value or citation. The raw results retain the exact-URL requirement; no post-run source-ID conversion was applied.

This evaluates a fixed consumer with seeded reviewed updates and controlled source availability. It does not measure independent agent behavior, how often review discovers updates, or general performance across packages.

Replay with the [local setup](../../README.md#setup-and-run), from the repository root. This uses the committed archive without contacting PyPI:

```sh
python demo/ab/held_out_evaluation.py \
  --archive demo/ab/held-out-source-archive.json \
  --output held-out-replay.json
cmp demo/ab/held-out-results.json held-out-replay.json
```
