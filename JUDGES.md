# Judge guide: three commands

Run these after the README setup. No network, model or credentials are needed.

## 1. `mempr demo`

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

## 2. `mempr search postgres`

Proves connected recall. The restore drill never says postgres, but is returned two hops along `DERIVED_FROM`.

```text
2 match(es), 3 connected fact(s) for 'postgres'.
  follows   payments-api restore-drill = quarterly-pg-restore  (2 hop(s))
```

## 3. Inspect the persistent `memory/` store

```bash
mempr query "MATCH (f:Fact)-[:ABOUT]->(e:Entity) RETURN e.name, f.predicate, f.value LIMIT 3"
```

```json
{"e.name": "checkout-web", "f.predicate": "runtime", "f.value": "node-22"}
```

## Judging criteria map

Use the existing criterion-by-criterion map in [docs/agents.md](docs/agents.md#for-judges). It covers Relate and connected context (30), Functionality and completeness (25), Usefulness (20), Documentation and reproducibility (15) and Creativity (10).
