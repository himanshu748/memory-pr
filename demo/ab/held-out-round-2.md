# Held-out release metadata: exact recall citations

[Round 2 preregistration](held-out-round-2-preregistration.json) was committed as `e60636e` before collecting any round 2 metadata. This uses 12 different PyPI packages with the same four strata and scoring as [round 1](held-out-evaluation.md). The only policy input change is reading the exact `source_urls` field rather than the graph IDs in `sources`; the required match is still literal.

| Round | Arm | Cases | Exact value and citation | Safe deferrals | Direct source reads |
| --- | --- | ---: | ---: | ---: | ---: |
| 1: source IDs | Historical | 12 | 6 | 6 | 6 |
| 1: source IDs | Reviewed | 12 | 6 | 3 | 6 |
| 2: exact source URLs | Historical | 12 | 6 | 6 | 6 |
| 2: exact source URLs | Reviewed | 12 | 9 | 3 | 3 |

In round 2, reviewed recall avoided three direct reads when the primary source was available and cited three current releases when it was unavailable. Both arms deferred on all three offline cases without an admitted update. The other three historical deferrals were safe because that arm did not have current facts. Neither arm gave an incorrect value or citation.

These are within-round comparisons. The cases are different between rounds, and round 2 was designed after the citation issue was observed. Reviewed facts were seeded, not discovered by independent review or a model. This tests whether a strict consumer can use reviewed provenance, not how often real agents do.

- Round 1: [source archive](held-out-source-archive.json) and [raw results](held-out-results.json), unchanged.
- Round 2: [source archive](held-out-round-2-source-archive.json) and [raw results](held-out-round-2-results.json), including every case, arm, recall response, citation, direct read and score.

Replay from the repo root after [setup](../../README.md#setup-and-run), without contacting PyPI:

```sh
python demo/ab/held_out_evaluation.py --round 2 \
  --archive demo/ab/held-out-round-2-source-archive.json \
  --output round-2-replay.json
cmp demo/ab/held-out-round-2-results.json round-2-replay.json
```
