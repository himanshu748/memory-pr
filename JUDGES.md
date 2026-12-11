# Judge guide

## First 60 seconds

1. **0–35 seconds:** Open the [merge challenge](https://memory-pr.vercel.app/#walkthrough). Select **Check Git merge**, **Check the graph**, then **Replay the repair**. Git finds no text conflict; Relate blocks the proposed migration until the outdated procedures are retired while keeping their historical edges.
2. **35–60 seconds:** Read the three held-out rows below the challenge. Round 1 matched across arms: **6/12 exact citations and 6 direct reads**. Rounds 2 and 3 each went **6/12 → 9/12 exact citations** and **6 → 3 direct reads**. Round 3 uses four locked Flask release commits and includes unchanged facts that still need an exact target citation. [Round 1 raw](demo/ab/held-out-results.json) · [Round 2 raw](demo/ab/held-out-round-2-results.json) · [Round 3 method and raw results](demo/ab/held-out-round-3.md). Compare arms within a round: these are seeded deterministic replays, not agent trials.

## 1. One edge changes recall and review

Both sample vaults return the same two `postgres` keyword matches. With the restore drill's `DERIVED_FROM` edge to the nightly backup, Relate finds the drill two hops away and blocks the backup retraction. Remove only that edge: the drill drops out of connected recall, and the same retraction passes the default review.

[Try the one-edge check in your browser](https://memory-pr.vercel.app/#relationship-control), or run it from the repo root after [installing from the checkout](README.md#reproduce-from-a-checkout). The local replay checks both outcomes without network access, a model, or credentials. The browser check also exposes the exact matching rows and the live Cypher witness path, with a downloadable JSON receipt.

```sh
python demo/ab/relationship_control.py
```

Deleting the edge is the control, not a fix. A third replay retires the now-obsolete drill with the backup: review passes and the historical edge remains.

The browser downloads the observations and a smaller graph fixture. It replays all three cases on that graph before offering the receipt, checking that keyword rows, hops, verdicts, and witnesses match the full vault. From the matching source checkout, verify a download offline with `node demo/ab/verify_relationship_receipt.mjs memory-pr-one-edge.json`. This is a reduced reproducer for this example, not a minimum-edge proof or a new benchmark.

## 2. `mempr demo`

On the judge site, open [Commit explorer](https://memory-pr.vercel.app/#history). Choose the CockroachDB proposal and inspect the new database fact: its `SOURCE` and `SUPERSEDES` edges appear beside the review findings for stale dependencies. The snapshots are Relate exports from the bundled fictional Git replay; findings describe the proposed merge, not a claim that the source still reflects production.

Start at the baseline, then step through the eight revisions using the commit controls. The proposals branch independently from the baseline; they are not successive production changes.

Proves git merges a change the graph review blocks. Install the published CLI once, then run the demo in a disposable clone; it prints the review exactly as `mempr check` renders it.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install mempr
mempr demo
```

Expected output:

```text
Scenario stale-clone: works from an old clone; git merges cleanly but the graph loses a note.
git: merge is clean
### 2. This merge would silently drop 3 links, 3 properties
<details><summary>Cypher for the rules that fired</summary>
MATCH (f:Fact)
WHERE NOT (f)-[:ASSERTED_BY]->(:Agent)
Result: git would merge this. The graph review blocks it.
```

**Why PR #60 says "4 properties" and `mempr demo` says "3 properties".** Both run the same stale-clone edit: the base branch adds `verified: by-auditor` to the Postgres fact, and an agent working from an older clone stamps `verified` too, which leaves the key twice in the merged note so Relate reads it as empty. In PR #60 the agent is `auditor`, so both branches wrote the same value and `verified = by-auditor` is listed with the other lost properties: 3 links, 4 properties. In `mempr demo` the agent is `demo` and writes `verified: by-demo`, so the review reports that property separately under **Both branches changed the same property**, and the dropped list shows 3 links, 3 properties. Same rule and the same lost links; the fourth property is counted under a different finding. The browser walkthrough's copy of the note also has a `body` line, so the page lists 3 links, 5 properties for the same edit.

## 3. `mempr search postgres`

Proves connected recall. The restore drill never says postgres, but is returned two hops along `DERIVED_FROM`.

```text
2 match(es), 3 connected fact(s) for 'postgres'.
  follows   payments-api restore-drill = quarterly-pg-restore  (2 hop(s))
```

## 4. Explain the backup fact before changing it

From the repository root after [setup](README.md#setup-and-run), call the same
`explain_fact` MCP tool an agent would call:

```bash
python demo/explain_fact.py --ref f1928a8852c60dafcc648f708c7892469f7cce27
```

The script asks for `payments-api--backup-job--nightly-pg-dump`. Selected fields
from the actual `detail` response:

```json
{
  "status": "active",
  "source_urls": ["demo/project/services/payments-api/service.yaml"],
  "derived_from": [
    {"fact": "payments-api--database--postgres-15", "status": "active"}
  ],
  "used_by": [
    {"fact": "payments-api--restore-drill--quarterly-pg-restore", "status": "active"}
  ],
  "returned_by_recall": true
}
```

The backup cites the bundled service manifest and depends on the database
fact. The restore drill depends on the backup, so its note is worth checking
before you propose a replacement. The full response prints `snapshot.commit`;
reuse it as `ref` for another read of the same vault. This is a local read of
the bundled example, not live source verification or a new agent trial.
`explain_fact` shows only direct links; the [one-edge replay](#1-one-edge-changes-recall-and-review)
above demonstrates the multi-hop check. If your clone is shallow and lacks
the example commit, omit `--ref` to read your checked-out revision instead.

## 5. Inspect the persistent `memory/` store

```bash
mempr query "MATCH (f:Fact)-[:ABOUT]->(e:Entity) RETURN e.name, f.predicate, f.value LIMIT 3"
```

```json
{"e.name": "checkout-web", "f.predicate": "runtime", "f.value": "node-22"}
```

## 6. Scan a real public repository

```bash
mempr scan GoogleCloudPlatform/microservices-demo --months 12
```

The command reads the repository at two commits, prints the literal values that moved, and reports the review before and after explicit supersession. In the December 5 cloud validation run it found 17 earlier facts and 12 newer values; the unsuperseded review blocked and the superseded review passed. Add `--json` for the complete graphs, reviews and source links. The scan reads public GitHub files and writes nothing. Anonymous GitHub API quota can be exhausted on a shared network; if the command reports a rate limit, set `GITHUB_TOKEN` and rerun it.

## 7. Replay the held-out evaluation

The [preregistered PyPI handoff](demo/ab/held-out-evaluation.md) uses twelve release pairs not used in the earlier runtime trial. With the same strict citation policy in both arms, reviewed memory did not improve exact citations or reduce direct reads. The raw pairs show why: the recall response carries source IDs, not the exact URLs the policy required. This is a deterministic interface test, not another agent trial.

After exposing exact URLs in recall, the [separate preregistered follow-up](demo/ab/held-out-round-2.md) found 9 exact citations and 3 direct reads with reviewed memory, versus 6 exact citations and 6 direct reads with historical memory. Updates were seeded and source access was controlled. The first round remains unchanged.

## Judging criteria map

Use the existing criterion-by-criterion map in [docs/agents.md](docs/agents.md#for-judges). It covers Relate and connected context (30), Functionality and completeness (25), Usefulness (20), Documentation and reproducibility (15) and Creativity (10).
