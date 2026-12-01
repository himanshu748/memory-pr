# Judge guide

## 1. One edge changes recall and review

Both sample vaults return the same two `postgres` keyword matches. With the restore drill's `DERIVED_FROM` edge to the nightly backup, Relate finds the drill two hops away and blocks the backup retraction. Remove only that edge: the drill drops out of connected recall, and the same retraction passes the default review.

[Try the one-edge check in your browser](https://memory-pr.vercel.app/#relationship-control), or run it from the repo root after [setup](README.md#setup-and-run). The local replay checks both outcomes without network access, a model, or credentials. The browser check also exposes the exact matching rows and the live Cypher witness path, with a downloadable JSON receipt.

```sh
python demo/ab/relationship_control.py
```

Deleting the edge is the control, not a fix. A third replay retires the now-obsolete drill with the backup: review passes and the historical edge remains.

The browser downloads the observations and a smaller graph fixture. It replays all three cases on that graph before offering the receipt, checking that keyword rows, hops, verdicts, and witnesses match the full vault. From the matching source checkout, verify a download offline with `node demo/ab/verify_relationship_receipt.mjs memory-pr-one-edge.json`. This is a reduced reproducer for this example, not a minimum-edge proof or a new benchmark.

## 2. `mempr demo`

Proves git merges a change the graph review blocks. The demo runs in a disposable clone and prints the review exactly as `mempr check` renders it.

```text
Scenario stale-clone: works from an old clone; git merges cleanly but the graph loses a note.
git: merge is clean
### 2. This merge would silently drop 3 links, 3 properties
<details><summary>Cypher for the rules that fired</summary>
MATCH (f:Fact)
WHERE NOT (f)-[:ASSERTED_BY]->(:Agent)
Result: git would merge this. The graph review blocks it.
```

## 3. `mempr search postgres`

Proves connected recall. The restore drill never says postgres, but is returned two hops along `DERIVED_FROM`.

```text
2 match(es), 3 connected fact(s) for 'postgres'.
  follows   payments-api restore-drill = quarterly-pg-restore  (2 hop(s))
```

## 4. Inspect the persistent `memory/` store

```bash
mempr query "MATCH (f:Fact)-[:ABOUT]->(e:Entity) RETURN e.name, f.predicate, f.value LIMIT 3"
```

```json
{"e.name": "checkout-web", "f.predicate": "runtime", "f.value": "node-22"}
```

## 5. Replay the held-out evaluation

The [preregistered PyPI handoff](demo/ab/held-out-evaluation.md) uses twelve release pairs not used in the earlier runtime trial. With the same strict citation policy in both arms, reviewed memory did not improve exact citations or reduce direct reads. The raw pairs show why: the recall response carries source IDs, not the exact URLs the policy required. This is a deterministic interface test, not another agent trial.

After exposing exact URLs in recall, the [separate preregistered follow-up](demo/ab/held-out-round-2.md) found 9 exact citations and 3 direct reads with reviewed memory, versus 6 exact citations and 6 direct reads with historical memory. Updates were seeded and source access was controlled. The first round remains unchanged.

## Judging criteria map

Use the existing criterion-by-criterion map in [docs/agents.md](docs/agents.md#for-judges). It covers Relate and connected context (30), Functionality and completeness (25), Usefulness (20), Documentation and reproducibility (15) and Creativity (10).
