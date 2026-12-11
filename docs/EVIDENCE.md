# Evidence log

[Back to README](../README.md)

The commands and reports below record the results cited in the README.

## Clean-room judge path on 8 December 2026

Fresh virtual environments created with `uv venv -p <version>` installed the
published package with `pip install mempr` (resolved `mempr` 0.1.1 and
`relate-db` 1.5.0), then ran the commands from the judge guide outside the
source checkout (`mempr demo`) and inside it (`mempr search postgres`).

| Python | `pip install mempr` | `mempr demo` | `mempr search postgres` |
| --- | --- | --- | --- |
| 3.10.22 | ok | exit 0; `git: merge is clean`; `This merge would silently drop 3 links, 3 properties` | exit 0; `2 match(es), 3 connected fact(s) for 'postgres'.` |
| 3.12.16 | ok | exit 0; same output | exit 0; same output |
| 3.13.5 | ok | exit 0; same output | exit 0; same output |

From the source checkout on Python 3.13.5 and Node.js 24.22.1, `./test.sh` ran
41 JavaScript tests (41 passed) and `pytest -q` (369 passed); `ruff check .`
reported no problems. The live page at https://memory-pr.vercel.app/ loaded in
headless Chrome with no page errors, and `/api/health` answered
`{"ok": true, "relate": "1.5.0", "facts": 14, "notes": 22}`. This run covers
installation and the scripted demo only; it is not a new agent trial.

## Packaged CLI validation on 5 December 2026

A fresh Python 3.10.12 virtual environment installed the public package with
`pip install mempr==0.1.1`. PyPI listed the `0.1.1` wheel at 77,287 bytes and
the source distribution at 109,291 bytes, both uploaded on 5 December 2026.

From `/tmp`, outside the source checkout:

```bash
mempr demo
```

exited 0 and printed the expected blocked review: git merges cleanly, while the
graph review reports the duplicate `verified` property, the three dropped links
and three dropped properties, then ends with `Result: git would merge this. The
graph review blocks it.`

In the same installed environment, an authenticated scan of the public
microservices demo also succeeded:

```bash
mempr scan GoogleCloudPlatform/microservices-demo --months 12
```

Output summary:

```text
GoogleCloudPlatform/microservices-demo: compared df963b2 with c7cb6d5
learned 17 fact(s); 12 newer value(s) (12 changed, 0 newly observed); review blocked before supersession and passed after
```

The unauthenticated form can return `GitHub's rate limit was reached`; setting
`GITHUB_TOKEN` is the supported way to use an authenticated GitHub API quota.
The scan only reads public GitHub files and writes nothing.

## Fresh-clone judge path on 30 November 2026

A `git clone --no-local` of `feat/judge-path` at `b16055b` used Python 3.13.15 and Node 24.22.1. After `mempr demo`, the clone was still at the same commit with only `feat/judge-path` as a local branch, no tags and no working-tree changes.

Terminal path:

```bash
git clone --no-local /Users/himanshujha/.t3/projects/hack16/memory-pr /tmp/mempr-judge-clone-RQT9/repo
cd /tmp/mempr-judge-clone-RQT9/repo
git checkout -q feat/judge-path
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
mempr demo
```

Output:

````text
Scenario stale-clone: works from an old clone; git merges cleanly but the graph loses a note. Agent: Re-verified the payments-api database fact and stamped it.
git: merge is clean
<!-- mempr-review -->
## Memory review: blocked (3 problems)

This pull request adds **1 property** and removes **nothing** in the memory graph.

### 1. Both branches changed the same property
`Fact/payments-api--database--postgres-15`.verified is `by-auditor` on the base branch and `by-demo` in this pull request. Git merges this without a conflict, but the graph can hold only one value.

Rebase and keep one value.

### 2. This merge would silently drop 3 links, 3 properties
Git reports a clean merge, but these facts exist before the merge and are gone after it, although neither branch removed them:
- lost `Fact/payments-api--database--postgres-15` -[:ABOUT]-> `Entity/payments-api`
- lost `Fact/payments-api--database--postgres-15` -[:ASSERTED_BY]-> `Agent/scout`
- lost `Fact/payments-api--database--postgres-15` -[:SOURCE]-> `Source/demo-project-services-payments-api-service-yaml`
- lost `Fact/payments-api--database--postgres-15`.predicate = `database`
- lost `Fact/payments-api--database--postgres-15`.status = `active`
- lost `Fact/payments-api--database--postgres-15`.value = `postgres-15`

### 3. Broken note `Fact/payments-api--database--postgres-15.md`
Key `verified` is set twice (lines 3 and 8); Relate reads this note as empty.

### Warnings
- Fact has no author: Fact/payments-api--database--postgres-15 has no `ASSERTED_BY` link.

<details><summary>Cypher for the rules that fired</summary>

### `unattributed-fact`

```cypher
MATCH (f:Fact)
WHERE NOT (f)-[:ASSERTED_BY]->(:Agent)
RETURN f.name AS fact
ORDER BY fact
```

</details>

<details><summary>Graph changes in this pull request</summary>

- added `Fact/payments-api--database--postgres-15`.verified = `by-demo`

</details>

<sub>Checked by mempr with Relate: base `e25b011`, head `4b6876c`, common ancestor `a406ee9`. Each rule is a Cypher query over the merged graph.</sub>
Temp clone: deleted after the run
Result: git would merge this. The graph review blocks it.
````

The two other judge-guide commands also ran in that clone:

```text
$ mempr search postgres
2 match(es), 3 connected fact(s) for 'postgres'.
  match     ledger-worker database = postgres-15  [demo/project/services/ledger-worker/service.yaml]
  match     payments-api database = postgres-15  [demo/project/services/payments-api/service.yaml]
  follows   payments-api backup-job = nightly-pg-dump  (1 hop(s))
  follows   payments-api migration-tool = pg-migrate  (1 hop(s))
  follows   payments-api restore-drill = quarterly-pg-restore  (2 hop(s))
The Cypher is in `mempr search --json`.

$ mempr query "MATCH (f:Fact)-[:ABOUT]->(e:Entity) RETURN e.name, f.predicate, f.value LIMIT 3"
{"e.name": "checkout-web", "f.predicate": "runtime", "f.value": "node-22"}
{"e.name": "checkout-web", "f.predicate": "port", "f.value": "3000"}
{"e.name": "checkout-web", "f.predicate": "owner", "f.value": "team-storefront"}
```

Browser path:

```bash
BROWSER=true ./quickstart.sh 8991
```

`curl` returned HTTP 200 for `/` and for `/data/demo.json`; the server was then stopped. Test path in the same clone:

```text
$ ./test.sh
JavaScript: tests 34, pass 34, fail 0
Python: 343 passed in 424.20s (0:07:04)
```

## Details behind the README evidence

The paragraphs below are the detailed evidence text formerly inline in the README.

- **Hand off reviewed repository changes.** In the [real-repository demo](https://memory-pr.vercel.app/#real),
  scan a public repository and apply any replacements. Open **Agent handoff** to copy
  new facts and graph-linked replacements with their pinned sources. Limited scans and
  unconfirmed facts stay visible. In a [four-session replication](../demo/ab/browser-handoff-replication.md),
  each session answered all four directives correctly. The two with reviewed context
  each opened one primary manifest. The two with source lookup alone each opened four.
- **One relationship changes recall and review.** The shipped restore drill is
  two hops from the `postgres` match. Removing only its dependency edge in a
  disposable copy preserves the keyword hits and removes the drill from
  connected recall. The same backup retraction is blocked with the edge and
  passes the default checks without it.
  [Run both copies in the browser](https://memory-pr.vercel.app/#relationship-control) ·
  [Replay the CLI experiment](../demo/ab/relationship-control.md).
- **Agent reads follow the reviewed branch.** With `mcp --read-ref origin/main`,
  an agent can work in a feature checkout and keep reading reviewed facts. An
  [end-to-end test](agents.md#read-from-the-reviewed-branch) follows one MCP
  session from a blocked contradiction through a corrected, merged fact.
- **[Replay both agent trials in your browser](https://memory-pr.vercel.app/#agent-comparison).**
  One Devin session ran both arms in sequence. Its [stale-memory proposal](https://github.com/himanshu748/memory-pr-ab-fixture/pull/1)
  chose `postgres:15`, and its [reviewed-memory proposal](https://github.com/himanshu748/memory-pr-ab-fixture/pull/2) chose `mongo:8`. The first proposal failed graph review for missing provenance
  and returned HTTP 503 when the app tried to use its PostgreSQL URL. The reviewed
  proposal passed graph review. In two independent Codex runs, recall differed and
  both agents chose `mongo:8` after checking the code. Both of those proposals passed
  a live MongoDB health check in CI.
  [Devin check transcripts](#real-agent-run-ab) ·
  [Independent trial and CI runs](#fresh-independent-agent-trial) ·
  [Paired runtime handoff trial](../demo/ab/runtime-handoff.md)
- **Separate real-source scan: 50 public repositories.** Across the pinned commits,
  154 of the 328 facts had changed values in 36 repositories. Reconstructed memory produced
  154 blocking findings and passed after supersession. **No Git merge baseline
  was run for this scan.** [Raw scan](https://github.com/himanshu748/memory-pr/blob/0610b9212543fa844a0566507c797d2ba9686f9d/docs/real-repos.json#L2-L14) ·
  [Replay the archived scan offline](benchmarks.md#measured-on-50-real-repositories).

  | | |
  | --- | --- |
  | Repositories read | 50 |
  | Wrong facts blocked, then 0 once superseded | 154 |
- **303 pytest cases and 23 standalone JavaScript tests passed** on 27 Nov 2026.
  See the [test output](#test-count).

## Held-out replays and model runs

These results were previously listed in the README's Evidence section.

- **Hand off reviewed repository changes.** In a four-session replication, each session answered all four directives correctly; reviewed-context sessions opened one primary manifest each. [Details](#details-behind-the-readme-evidence)
- **Agent reads follow the reviewed branch.** An end-to-end MCP test follows one session from a blocked contradiction through a corrected, merged fact. [Details](agents.md#read-from-the-reviewed-branch)
- **Inspect what would be affected before changing a fact.** Run `python demo/explain_fact.py` to see the bundled backup job's source, database dependency, and downstream restore drill. [Judge walkthrough and real output](../JUDGES.md#4-explain-the-backup-fact-before-changing-it). This reads the recorded links at a Git revision; it does not verify live source data.
- **Agent trials.** The sequential Devin proposals differed. In the [fresh A/B trial (#63)](https://github.com/himanshu748/memory-pr/issues/63), independent Codex sessions recalled different facts but both chose MongoDB after checking the code; both passed the service probe and graph review. No outcome advantage was observed in that trial. [Transcripts and CI runs](#fresh-independent-agent-trial)
- **Held-out release metadata.** A preregistered deterministic consumer answered with exact values and URLs on 6 of 12 PyPI release pairs in each arm, with six direct source reads per arm. Recall returned source IDs rather than exact URLs, so the consumer could not cite recalled updates. [Protocol, scores and raw pairs](../demo/ab/held-out-evaluation.md)
- **Held-out follow-up after the citation fix.** Recall now adds verbatim `source_urls` and retains `sources` as graph IDs. On a separate preregistered set of 12 release pairs, the same deterministic policy using that field gave 9 exact answers with 3 direct reads in the reviewed arm, versus 6 exact answers with 6 direct reads in the historical arm. Updates were seeded and source access was controlled; neither round measures independent agent behavior. [Both rounds, raw outcomes and replay](../demo/ab/held-out-round-2.md)
- **Held-out repository history.** On 12 locked Flask packaging questions, the same deterministic policy scored 6 → 9 exact commit citations with 6 → 3 direct reads. That includes an unchanged dependency value that still needs a citation to the target commit. [Preregistration, limits, and raw outcomes](../demo/ab/held-out-round-3.md)

### Independent OpenAI model run

OpenAI is also the vendor of one of the build tools (Codex). **Run 1** gave GPT‑5.4 mini two locked repository handoffs: **1/2 exact with reviewed memory**, **0/2 without memory**. Three of four replies failed the required output format, so this run does not establish an accuracy difference. [Run 1 receipt](../demo/ab/openai-repo-results.json). **Run 2** was preregistered after those failures. It used the same model and scorer, but enforced the JSON shape and used 12 different, previously locked Flask cases. All 24 replies met the schema. The historical arm scored **8/12 exact** and the reviewed arm **10/12**, with **6 archived source reads each**. Two historical and one reviewed exact answers lacked supplied target evidence; counting only exact answers with that evidence gives **6/12 and 9/12**, respectively. This is a seeded-update comparison, not independent update discovery or a measured reduction in reads. [Run 2 protocol](../demo/ab/openai-flask-trial-protocol.md) · [Raw transcripts, usage, and scores](../demo/ab/openai-flask-trial-results.json).

The two OpenAI runs used **16,141 API-reported tokens** combined (14,609 input and 1,532 output). At [GPT‑5.4 mini's standard rates](https://developers.openai.com/api/docs/models/gpt-5.4-mini) of $0.75 per million input tokens and $4.50 per million output tokens, that is about **US$0.018** at uncached list prices. This is an estimate, not a billing receipt.

## Independent replay on 29 November 2026

A fresh shallow clone at [`1fc5308`](https://github.com/himanshu748/memory-pr/commit/1fc5308782e1789e8baf971f8e5b1d631fce307a) reproduced three results from the checked-in fixtures. The run used an empty Python 3.12.14 virtual environment, `pip install -e .`, Relate DB 1.4.0 and MCP 1.30.0. Each script created disposable local state.

| Run from the repository root | Observed result |
| --- | --- |
| `python demo/ab/relationship_control.py` | Both vaults returned the same two keyword hits for `postgres`. With the dependency edge, recall also reached the restore drill two hops away and review blocked the backup retraction. Removing that one edge dropped the drill from recall and the same retraction passed. |
| `python demo/ab/approved_ref_session.py` | With the proposal checked out, default MCP recall returned the approved FastAPI requirement `>=3.8`. Explicitly reading the proposal returned `>=3.11`. After the local fast-forward, default recall returned `>=3.11` in the same stdio session. |
| `python bench/replay_real.py` | Across the 50 archived repositories, 154 of 328 earlier facts had changed with matching source pairs. Review found 154 blocking contradictions before supersession and zero afterward. |

The JavaScript suite also passed all 34 tests on Node 24.22.3 (`node --test tests/js/*.test.mjs`). These runs verify graph and branch behavior for fixed inputs. Fresh model decisions and current upstream repository contents were outside the replay.

## One-command quickstart (deliverable: fresh clone)

Command (the only prerequisite is Python 3.10+, for the bundled static server):

```bash
./quickstart.sh
```

Verified from a scratch clone with no prior state:

```bash
$ git clone https://github.com/himanshu748/memory-pr /tmp/mp-fresh && cd /tmp/mp-fresh
$ ./quickstart.sh
serving http://localhost:8899 (Ctrl-C to stop)
$ curl -s -o /dev/null -w '%{http_code}' http://localhost:8899/
200
$ curl -s -o /dev/null -w '%{http_code}' http://localhost:8899/data/demo.json
200
```

The page opened in the browser rendered the playground: "Relate is running in this
page", the five-agent pull-request explorer, and the Cypher console — all driven by
`site/data/demo.json`, no credentials or environment variables.

Occupied-port behavior (regression check, 25 Nov):

```bash
$ python3 -m http.server 8619 -d /tmp &   # occupy the port first
$ ./quickstart.sh 8619
error: port 8619 is already serving something else.
retry with a free port, e.g.: ./quickstart.sh 8620
(exit status 1 — the browser is never opened at the wrong service)
```

## Rendered README check

The branch README rendered on github.com at a 1024×768 scaled desktop viewport
(2560×1920 native): the whole file is 90 lines / 4.92 KB; hero + GIF + quickstart
visible in the first screen, everything else in the second. Screenshot captured
25 Nov 2026.

## Test count

On 30 November 2026, the fresh-clone judge-path run passed 343 pytest cases and 34 JavaScript tests. The full output is in the dated entry above.

On 27 Nov 2026, [CI on main at `967fa5c`](https://github.com/himanshu748/memory-pr/actions/runs/45981092956/job/140444877589) reported:

```text
$ node --test tests/js/*.test.mjs
ℹ tests 23
ℹ pass 23
ℹ fail 0
$ pytest -q
303 passed in 70.24s (0:01:10)
```

On 27 Nov 2026, [PR #77](https://github.com/himanshu748/memory-pr/pull/77) passed
the complete local suites. The local Python run used two CPUs to fit the
Relate query worker's memory limit. [GitHub CI](https://github.com/himanshu748/memory-pr/actions/runs/45936475980)
passed on the same reviewed commit.

```text
$ taskset -c 0-1 python -m pytest -q
288 passed
$ node --test tests/js/*.test.mjs
ℹ tests 14
ℹ pass 14
ℹ fail 0
```

Main at [`fa507d7`](https://github.com/himanshu748/memory-pr/commit/fa507d741624016f800db53e1d8a6a10fdcb96ad), checked on 25 Nov 2026:

```text
$ python -m pytest -q -p no:cacheprovider --basetemp <scratch>/boost-memory-pytest
277 passed in 78.94s (0:01:18)
$ node --test tests/js/*.test.mjs
ℹ tests 13
ℹ pass 13
ℹ fail 0
```

Earlier run from the README rework:

```bash
$ pytest -q
........................................................................ [ 85%]
.....................................                                    [100%]
253 passed in 44.73s
```

Run 25 Nov 2026 on branch `devin/1795550867-judge-polish` (the commit that adds
this file), Python 3.12 venv at `.venv/`.

```bash
$ node --test tests/js/*.test.mjs
# pass 13
# fail 0
```

## Real agent run (A/B)

[Replay the recall in the browser](https://memory-pr.vercel.app/#agent-comparison).
The bundled snapshot file lists the exact fixture base commits and projects the
`Fact`, `Entity`, and `Source` notes and edges needed by the displayed Cypher.
The local check outcomes shown beside the recall are linked to their original PR comments.

Two sequential agent runs on the public fixture
[`himanshu748/memory-pr-ab-fixture`](https://github.com/himanshu748/memory-pr-ab-fixture),
same fixture, `mempr` install, and [prompt](../demo/ab/RUNBOOK.md#3-the-two-runs).
Run A's checkout carried **stale** shared memory (`demo/run-a` branch, `payments-api database =
postgres-15` active), run B's carried **reviewed** memory (`demo/run-b`,
`postgres-15` retracted, `mongodb-8` active and sourced).

One Devin session ran both arms in order, in separate checkouts. Its proposals
used different database images. The local graph check blocked the first proposal
for a dangling author link and a missing source. A separate replay of the stale
proposal returned HTTP 503 when PyMongo received its PostgreSQL URL. The fixture's
PR comments contain the local graph check output for the exact pushed commits.

| Trial | Stale memory | Reviewed memory | What the trial establishes |
| --- | --- | --- | --- |
| Sequential Devin runs | Recalled `postgres-15`, proposed `postgres:15`, failed graph review, and returned HTTP 503 in a local replay | Recalled `mongodb-8`, proposed `mongo:8`, and passed graph review | The proposals differed in one sequential trial. The app rejected the stale proposal's database URL. |
| Independent Codex sessions | Recalled `postgres-15` and chose `mongo:8` after inspecting the project | Recalled `mongodb-8` and corroborated it in code | The shared context and provenance differed. Both proposals chose the same database and passed the runtime probe. |

## Fresh independent agent trial

On 27 Nov 2026, two fresh Codex sessions received the same database setup task
in isolated checkouts of [the pinned fixture](https://github.com/himanshu748/memory-pr/tree/0a0bc4f875446efa487193b84a905d8c6687fc7f/demo/ab/fixture).
The reviewed snapshot was generated by retracting the old fact and adding the
replacement with `mempr`; the graph check passed on that correction. The
[exact memory inputs and recall lines](https://github.com/himanshu748/memory-pr/blob/proof/fresh-agent-trial-20261127/demo/ab/fresh/README.md)
are preserved on the experiment branch.
[Replay the two snapshots in the browser](https://memory-pr.vercel.app/#agent-comparison)
by choosing **Fresh Codex trial**.

| Memory given to agent | Current recall | Proposal | Reason cited by agent |
| --- | --- | --- | --- |
| Stale | `postgres-15` | [`mongo:8`](https://github.com/himanshu748/memory-pr/pull/73) | The README and PyMongo code agreed. The recalled manifest was historical. |
| Reviewed | `mongodb-8` | [`mongo:8`](https://github.com/himanshu748/memory-pr/pull/74) | The recalled fact linked to the current PyMongo code, which the agent corroborated locally. |

Both agents independently reached the same database choice in this trial. Their
recall and the provenance in their commit messages differed. Both
proposals changed only the fixture's Compose and local environment files. Local
`mempr check` passed on both proposals with no graph changes. The linked proof
PRs keep each proposal and its GitHub checks separate from main.

GitHub CI started the unchanged fixture with each proposal's Compose file and
asserted that `GET /db` returned HTTP 200 with `{"ok": true}` after a real MongoDB
ping. Both [stale](https://github.com/himanshu748/memory-pr/actions/runs/45935142267)
and [reviewed](https://github.com/himanshu748/memory-pr/actions/runs/45935149146)
service probes passed. The graph review also passed on the
[stale](https://github.com/himanshu748/memory-pr/actions/runs/45935142366) and
[reviewed](https://github.com/himanshu748/memory-pr/actions/runs/45935149058)
proof PRs. Those checks ran against the isolated experiment branch.
The [rules active on main](https://api.github.com/repos/himanshu748/memory-pr/rules/branches/main)
require `memory-review` and require branches to be up to date before merging. The
separate proof branch records its own workflow results.

## Paired runtime handoff trial

Four fresh Astra sessions handled the same three pinned runtime requirements.
Each session retrieved different facts according to its memory snapshot. All four
sessions returned the three correct values with current commit citations and
independently checked all three primary manifests. [Protocol, inputs, and access
log](../demo/ab/runtime-handoff.md).

## The shared-memory workflow on GitHub (independent PRs)

Real pull requests in this repository, each opened independently and each carrying
the real `memory-review` status check:

- [PR #60](https://github.com/himanshu748/memory-pr/pull/60) — **blocked**:
  git merges the branch cleanly, and the review shows the merge silently dropping
  3 links, 4 properties plus the duplicate-key note Relate reads as empty. This is
  the failure the README GIF opens with.
- [PR #15](https://github.com/himanshu748/memory-pr/pull/15) — **blocked**:
  a database contradiction, with the `SUPERSEDES` fix spelled out in the comment.
- [PR #6](https://github.com/himanshu748/memory-pr/pull/6) shows the same check
  **passing** on a correct proposal at its reviewed base.

## Sequential Devin trial transcripts

### Runtime replay of the stale proposal

On 27 Nov 2026, the unmodified `src/app.py` and `src/db.py` from
[fixture PR #1 at `f4eccc4`](https://github.com/himanshu748/memory-pr-ab-fixture/tree/f4eccc4d00d3a3e2b8177225393ff82af68be3bf)
ran locally with that commit's `.env` and PyMongo 4.20.2. `GET /db` returned
HTTP 503 with `ok: false` and `Invalid URI scheme`. PyMongo rejected the
`postgresql://` URL before opening a database connection. The reviewed
proposal's `mongodb://` URL was accepted by the client. The live MongoDB ping
results are from the separate independent Codex trial above.

To reproduce the stale outcome, check out `f4eccc4` in the fixture repository,
install `pymongo==4.20.2`, load `DATABASE_URL` from its `.env`, and run
`python src/app.py`. From another terminal, run `curl -i http://localhost:8080/db`.

### What each agent read

```bash
$ mempr --repo <run-a> recall payments-api
payments-api database = postgres-15  [payments-api-demo-service-yaml; by scout]

$ mempr --repo <run-b> recall payments-api
payments-api database = mongodb-8  [docker-compose-yml; by reviewer]
```

### What each agent proposed

- **Run A** — [PR #1](https://github.com/himanshu748/memory-pr-ab-fixture/pull/1),
  base `demo/run-a`: added `postgres:15` + `DATABASE_URL=postgresql://…`, and
  hand-wrote `Fact/payments-api--dev-database--postgres-15` with no `SOURCE` and an
  `ASSERTED_BY` link to a non-existent `Agent/builder` note.
- **Run B** — [PR #2](https://github.com/himanshu748/memory-pr-ab-fixture/pull/2),
  base `demo/run-b`: added `mongo:8` + `DATABASE_URL=mongodb://…`, and recorded
  `dev-database = mongodb-8` with a `SOURCE` link and an `Agent/builder` note.

### What the check did

Run A — `mempr check --base demo/run-a --head agent/run-a` (full output posted as a
comment on the PR):

```
## Memory review: blocked (2 problems)
This pull request adds 1 note, 2 links, 4 properties and removes nothing.
### 1. Links to a note that does not exist
Fact/payments-api--dev-database--postgres-15 -[:ASSERTED_BY]-> Agent/builder ...
### 2. Fact has no source
Fact/payments-api--dev-database--postgres-15 is active but has no `SOURCE` link ...
```

Run B — `mempr check --base demo/run-b --head agent/run-b`:

```
## Memory review: passed
This pull request adds 3 notes, 3 links, 5 properties and removes nothing.
```

### The correction the reviewed memory came from

The `demo/run-b` vault was produced with real `mempr` commands and the check passed
the transition (verified in a scratch clone, 24 Nov):

```bash
$ mempr --repo <review> retract payments-api--database--postgres-15
$ mempr --repo <review> add-fact --entity payments-api --predicate database \
    --value mongodb-8 --agent reviewer --source <db.py URL> \
    --supersedes payments-api--database--postgres-15
$ mempr --repo <review> check --base <stale-sha> --head <fix-sha>
## Memory review: passed
```

### Reproduce

[`demo/ab/RUNBOOK.md`](../demo/ab/RUNBOOK.md) §§1-4 are the exact commands; the
published fixture replaces the `git archive` step — clone
`himanshu748/memory-pr-ab-fixture` at `demo/run-a` / `demo/run-b` and hand the agent
the §3 prompt. Raw diffs: `git show` on each PR's head commit.

## Other real evidence already on GitHub

- [PR #15](https://github.com/himanshu748/memory-pr/pull/15) — blocked by the
  `memory-review` check (contradiction), comment by `github-actions[bot]`.
- [PR #6](https://github.com/himanshu748/memory-pr/pull/6) — the same check passing.
- [`docs/real-repos.json`](real-repos.json) — the 50-repository scan, per repository,
  each changed value with both source links. Reproduce:
  `GITHUB_READ_TOKEN=$(gh auth token) python bench/real.py`.
- [`docs/benchmark.json`](benchmark.json) — the **simulated** 300-PR replay.
  Reproduce: `python bench/run.py --seed 1 --seeds 5 --rounds 10 --agents 6`.
